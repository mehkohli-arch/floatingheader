"""Chantilly lace layer for the envelope invitation.

Reads the page geometry from invitation.scad (part="params"), draws the lace
with exact 2D geometry (shapely), and writes build/lace_sheet.scad, which
invitation.scad includes:

  lace_sheet2d()   the sheet: outline with scalloped picot edges, minus every
                   opening (net cells, half-stitch fill, eyelets, card slits)
  lace_cord2d()    raised cordonnet: the outlines of every motif, the scalloped
                   edge and the footing line, printed on the top face

Chantilly rules followed here
  * a fine, even hexagonal net ground made only of WHOLE cells: a cell is kept
    only if it lies entirely inside its zone and at least GAP clear of every
    motif, so nothing is ever sliced
  * motifs (flowers, leaves, stems, buds, a rose) are smooth closed shapes
    that read denser than the net; larger ones carry an inner "half-stitch"
    filling of small round openings, leaves an open vein
  * a scalloped edge finished with picots, and a straight footing on the
    inside of each border
Printability (0.4 mm nozzle, TPU): solid strands >= 0.45 mm, openings >= 0.72 mm.
"""
import json, math, os, re, subprocess, sys
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import Point, Polygon, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---------------- lace constants (mm) ----------------
NET_HOLE = 1.30            # net cell, across the flats
NET_P = 1.85               # net pitch -> 0.55 mm threads
CELL_R = NET_HOLE / (2 * math.cos(math.radians(30)))
GAP = 0.45                 # min solid between a net cell and a motif / zone edge
EDGE_CORD = 0.8            # solid band just inside the scalloped edge
FOOT = 1.0                 # solid footing line on the inside of each border
FILL_D, FILL_P = 0.74, 1.30   # half-stitch filling: small round openings
UNIT = 10.8                # scallop pitch (stretched to fit each run)
ROSE_R = 8.0               # corner scallop radius
RES = 24                   # circle resolution for buffers


def params():
    out = os.path.join(ROOT, "build", "params.echo")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["openscad", "-o", out, "-D", 'part="params"', os.path.join(ROOT, "invitation.scad")],
                   check=True, capture_output=True)
    txt = open(out).read()
    m = re.search(r'PARAMS(\{.*\})', txt)
    return json.loads(m.group(1).replace('\\"', '"'))


P = params()
X = P["X"]; y1b, y2a, y2b, y3a, y3t = P["y1b"], P["y2a"], P["y2b"], P["y3a"], P["y3t"]
SC = np.array(P["seal_c"]); SR = P["seal_r"]; LW = P["lace_w"]; FR = P["fold_rim"]


def circ(c, r, res=RES):
    return Point(c).buffer(r, resolution=res)


def stroke(pts, w):
    return LineString(pts).buffer(w / 2, resolution=12, cap_style=1, join_style=1)


def U(*gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return unary_union(gs) if gs else Polygon()


def hex_cell(c):
    return Polygon([(c[0] + CELL_R * math.cos(math.radians(90 + 60 * k)),
                     c[1] + CELL_R * math.sin(math.radians(90 + 60 * k))) for k in range(6)])


def rot(v, a):
    a = math.radians(a)
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def dirv(a):
    return np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])


# ---------------- motifs ----------------
# every motif returns dict(solid=..., holes=..., fill=..., lines=...)
#   solid: the motif's shape (kept solid, the net clears it by GAP)
#   holes: openings that belong to the motif (eyelets, veins)
#   fill : zone to be filled with half-stitch openings
#   lines: internal detail lines (part of the solid; also raised as cordonnet)
def M(solid, holes=None, fill=None, lines=None):
    return dict(solid=solid, holes=holes or Polygon(), fill=fill or Polygon(), lines=lines or Polygon())


OW = 0.62          # outline (cordonnet thread) width of every motif


def flower(c, r, n=5, a0=90, eyelet=True):
    """outlined flower: each petal is a thin outline around an open centre; the
    solid heart is tied to the outline by spokes between the petals"""
    c = np.array(c)
    pc = [c + 0.56 * r * dirv(a0 + k * 360 / n) for k in range(n)]
    petals = [circ(p, 0.43 * r, 24) for p in pc]
    heart = circ(c, 0.30 * r, 20)
    solid = U(*petals, heart)
    spokes = U(*[stroke([c, c + 0.95 * r * dirv(a0 + (k + 0.5) * 360 / n)], OW) for k in range(n)])
    opens = U(*[p.buffer(-OW) for p in petals]).difference(heart.buffer(OW)).difference(spokes)
    opens = U(*[g for g in getattr(opens, "geoms", [opens]) if g.area > 0.5])
    holes = U(opens, circ(c, 0.4, 16) if (eyelet and r >= 2.8) else None)
    return M(solid, holes)


def leaf(base, ang, L, W, vein=True):
    """pointed leaf from `base` along angle `ang`; open vein when wide enough"""
    base = np.array(base)
    r = (L * L / 4 + W * W / 4) / W
    mid = base + dirv(ang) * L / 2
    nrm = dirv(ang + 90)
    a = circ(mid + nrm * (r - W / 2), r, 48)
    b = circ(mid - nrm * (r - W / 2), r, 48)
    solid = a.intersection(b)
    inner = solid.buffer(-OW)
    holes = None
    if not inner.is_empty and inner.area > 0.4:
        if vein and W >= 3.3:      # two open halves either side of a midrib
            holes = inner.difference(stroke([base, base + dirv(ang) * L], 0.55))
        else:                      # one open lens
            holes = inner
    return M(solid, holes)


def bud(base, ang, L=1.9, W=1.15):
    base = np.array(base)
    return M(U(circ(base + dirv(ang) * (L - W / 2), W / 2, 16), stroke([base, base + dirv(ang) * (L - W / 2)], W * 0.55)))


def stem(pts, w=0.65):
    return M(stroke(pts, w))


def rose(c, R):
    """layered rose: 5 outlined outer petals, 5 outlined inner petals, an eyelet
    heart; outlines are solid threads, petals open"""
    c = np.array(c)
    op = [circ(c + 0.55 * R * dirv(90 + k * 72), 0.45 * R, 32) for k in range(5)]
    outer = U(*op, circ(c, 0.62 * R, 32))
    ip = [circ(c + 0.27 * R * dirv(126 + k * 72), 0.30 * R, 24) for k in range(5)]
    inner = U(*ip)
    heart = circ(c, 0.13 * R, 20)
    divs = U(*[stroke([c, c + 0.98 * R * dirv(126 + k * 72)], OW) for k in range(5)])      # between outer petals
    idivs = U(*[stroke([c, c + 0.6 * R * dirv(90 + k * 72)], OW) for k in range(5)])       # between inner petals
    lines = U(inner.exterior.buffer(OW / 2), divs, idivs).intersection(outer)
    o_open = outer.buffer(-OW).difference(inner.buffer(OW / 2)).difference(divs)
    i_open = inner.buffer(-OW).difference(heart.buffer(OW)).difference(idivs)
    holes = U(o_open, i_open, circ(c, 0.45, 16))
    holes = U(*[g for g in getattr(holes, "geoms", [holes]) if g.area > 0.4])
    return M(outer, holes=holes, lines=lines)


def render(motifs):
    solid = U(*[m["solid"] for m in motifs])
    holes = U(*[m["holes"] for m in motifs])
    lines = U(*[m["lines"] for m in motifs])
    fill = U(*[m["fill"] for m in motifs])
    return solid, holes, fill, lines


# ---------------- grids ----------------
def grid_pts(x0, x1, y0, y1, pitch):
    dy = pitch * math.sqrt(3) / 2
    pts = []
    j = 0
    y = y0
    while y <= y1:
        x = x0 + (j % 2) * pitch / 2
        while x <= x1:
            pts.append((x, y)); x += pitch
        j += 1; y += dy
    return np.array(pts) if pts else np.zeros((0, 2))


def keep_cells(pts, allowed, to_global=None):
    pa = prep(allowed)
    keep = []
    for p in pts:
        g = to_global(p) if to_global is not None else p
        if pa.contains(hex_cell(g)):
            keep.append(g)
    return np.array(keep) if keep else np.zeros((0, 2))


def no_orphans(cells, min_nb=2):
    if len(cells) < 3:
        return cells
    t = cKDTree(cells)
    cnt = np.array([len(t.query_ball_point(p, NET_P * 1.05)) - 1 for p in cells])
    return cells[cnt >= min_nb]


def fill_holes(zone):
    if zone.is_empty:
        return Polygon()
    x0, y0, x1, y1 = zone.bounds
    pz = prep(zone)
    hs = [circ(p, FILL_D / 2, 10) for p in grid_pts(x0, x1, y0, y1, FILL_P)]
    return U(*[h for h in hs if pz.contains(h)])


# ---------------- page ----------------
P1 = box(-X, 0, X, y1b)
P2 = box(-X, y2a, X, y2b)
P3 = U(box(-X, y3a, X, y3a + 0.01), circ(SC, SR, 64)).convex_hull
PANELS = U(P1, P2, P3)
KEEP_FOLDS = U(box(-X - 5, -5, X + 5, y1b - FR - 0.4), box(-X - 5, y2a + FR + 0.4, X + 5, y2b - FR - 0.4),
               box(-X - 5, y3a + FR + 0.4, X + 5, y3t + 5)).difference(circ(SC, SR + 2.5, 48))
GAPS = U(box(-X - 9, y1b, X + 9, y2a), box(-X - 9, y2b, X + 9, y3a))
CLIP = U(*[p.buffer(0.9, join_style=2) for p in (P1, P2, P3)]).difference(GAPS)

vL, vR = np.array(P["vdirL"]), np.array(P["vdirR"])
tL, tR = np.array(P["vtanL"]), np.array(P["vtanR"])
corners = [np.array([-X + ROSE_R, ROSE_R]), np.array([X - ROSE_R, ROSE_R])]


class Run:
    """one straight lace edge; local frame x along the edge, y into the page"""
    def __init__(self, p, q, m0, m1, inside, tail=0.0):
        p, q = np.array(p, float), np.array(q, float)
        self.u = (q - p) / np.linalg.norm(q - p)
        n0 = np.array([-self.u[1], self.u[0]])
        self.n = n0 if np.dot(n0, np.array(inside) - p) > 0 else -n0
        self.o = p + self.u * m0
        self.L = np.linalg.norm(q - p) - m0 - m1
        self.tail = tail
        self.s0 = m0 == 0            # starts at a fold
        self.s1 = m1 == 0            # ends at a fold
        self.k = max(1, round(self.L / UNIT)); self.Uu = self.L / self.k
        self.rs = 0.52 * self.Uu     # scallop radius (neighbours overlap a little)

    def g(self, geom):               # local geometry -> page
        u, n, o = self.u, self.n, self.o
        return affinity.affine_transform(geom, [u[0], n[0], u[1], n[1], o[0], o[1]])

    def gp(self, p):
        return self.o + self.u * p[0] + self.n * p[1]

    def centres(self):
        return [self.Uu * (k + 0.5) for k in range(self.k)]


# lace edges (same as invitation.scad's lace_edges)
def med_gap(rs):
    return math.sqrt((SR + rs + 1) ** 2 - (SR - rs) ** 2)


runs = [
    Run((-X, 0), (X, 0), 2 * ROSE_R, 2 * ROSE_R, (0, 30)),
    Run((-X, 0), (-X, y1b), 2 * ROSE_R, 0, (0, 40)), Run((X, 0), (X, y1b), 2 * ROSE_R, 0, (0, 40)),
    Run((-X, y2a), (-X, y2b), 0, 0, (0, y2a + 40)), Run((X, y2a), (X, y2b), 0, 0, (0, y2a + 40)),
]
mg = med_gap(0.52 * UNIT)
runs += [Run((-X, y3a), tL, 0, mg, (0, y3a + 15), tail=mg), Run((X, y3a), tR, 0, mg, (0, y3a + 15), tail=mg)]


def outline():
    strips, scallops = [], []
    for r in runs:
        x0 = r.Uu / 2 if r.s0 else -0.01
        x1 = r.L + r.tail if r.tail else (r.L - r.Uu / 2 if r.s1 else r.L + 0.01)
        strips.append(r.g(box(x0, -3, x1, r.rs)))
        for xc in r.centres():
            scallops.append(r.g(circ((xc, r.rs), r.rs, 48)))
            for a in range(200, 341, 12):      # picots
                scallops.append(r.g(circ((xc + r.rs * math.cos(math.radians(a)), r.rs + r.rs * math.sin(math.radians(a))), 0.52, 10)))
    for c in corners:
        sx = -1 if c[0] < 0 else 1
        strips.append(box(c[0] - ROSE_R, -1, c[0] + ROSE_R, 6.0))
        strips.append(box(X - 6.0, -1, X + 1, 2 * ROSE_R) if sx > 0 else box(-X - 1, -1, -X + 6.0, 2 * ROSE_R))
        scallops.append(circ(c, ROSE_R, 64))
        for a in range(0, 360, 12):
            scallops.append(circ(c + ROSE_R * dirv(a), 0.52, 10))
    med = U(circ(SC, SR, 96), *[circ(SC + SR * dirv(a), 0.62, 12) for a in range(0, 360, 12)])
    return U(PANELS.difference(U(*strips)), U(*scallops).intersection(CLIP), med)


OUT = outline()


# ---------------- border lace ----------------
def border(r):
    """zone, motifs and footing line for one run (all in page coordinates)"""
    rs, Uu, L = r.rs, r.Uu, r.L
    band = r.g(box(-0.01, -3, L + r.tail + 0.01, LW - FOOT))
    zone = band.intersection(OUT.buffer(-EDGE_CORD, join_style=1)).intersection(KEEP_FOLDS)
    mot = []
    ys, amp = LW - 5.2, 1.25
    xs_a = Uu * 0.5 if r.s0 or True else 0
    xs_b = L - Uu * 0.5 + (r.tail - 2.0 if r.tail else 0)
    def sy(x):
        return ys + amp * math.cos(2 * math.pi * (x - Uu * 0.5) / Uu + math.pi)   # low under each flower
    # flowers in the scallops, each on a short stem to the garland
    for xc in r.centres():
        fr = 3.0
        mot.append(flower(r.gp((xc, rs * 0.95)), fr, 5, a0=math.degrees(math.atan2(-r.n[1], -r.n[0]))))
        mot.append(stem([r.gp((xc, rs * 0.95 + fr * 0.8)), r.gp((xc, sy(xc)))], 0.6))
    # the garland: a wavy stem with leaf pairs and a bud at every crest
    xsg = np.arange(xs_a, xs_b + 1e-6, 0.5)
    mot.append(stem([r.gp((x, sy(x))) for x in xsg], 0.65))
    nl = int(round((xs_b - xs_a) / Uu))
    for i in range(nl):
        xc = xs_a + (i + 0.5) * Uu
        cp = r.gp((xc, sy(xc)))
        a_in = math.degrees(math.atan2(r.n[1], r.n[0]))       # angle pointing into the page
        a_u = math.degrees(math.atan2(r.u[1], r.u[0]))
        mot.append(leaf(cp, a_in + 180 + 55, 3.7, 2.1, vein=False))
        mot.append(leaf(cp, a_in + 180 - 55, 3.7, 2.1, vein=False))
        mot.append(bud(cp, a_in, 1.8, 1.1))
    solid, holes, fill, lines = render(mot)
    solid = solid.intersection(zone.buffer(0.3))
    foot = r.g(box(r.Uu * 0.5 if r.s0 else 0, LW - FOOT + 0.2, (r.L - r.Uu * 0.5 if r.s1 else r.L) + r.tail, LW - 0.25)).intersection(KEEP_FOLDS)
    return zone, solid, holes, fill, lines, foot


def corner_lace(c):
    zone = circ(c, ROSE_R - EDGE_CORD, 64).intersection(OUT)
    mot = [flower(c, 3.6, 6, a0=0)]
    for k in range(6):
        mot.append(circ_m(c + 5.6 * dirv(30 + k * 60), 0.55))
    solid, holes, fill, lines = render(mot)
    return zone, solid, holes, fill, lines


def circ_m(c, r):
    return M(circ(c, r, 12))


# ---------------- flap bouquet ----------------
def halfplane(p, d, n, off):
    """points on the n side of the line through p + n*off with direction d"""
    a = p + n * off
    return Polygon([a - d * 500, a + d * 500, a + d * 500 + n * 500, a - d * 500 + n * 500])


def flap_zone():
    z = P3.intersection(box(-X, y3a + FR + 1.0, X, y3t))
    for p, d in (((-X, y3a), vL), ((X, y3a), vR)):
        p = np.array(p, float)
        n0 = np.array([-d[1], d[0]])
        n = n0 if np.dot(n0, np.array([0, y3a + 15]) - p) > 0 else -n0
        z = z.intersection(halfplane(p, d, n, LW + 1.4))
    return z.difference(circ(SC, SR + 3.2, 64))


FC = np.array([0.0, y3a + 12.2])


def flap_bouquet():
    mot = [rose(FC, 6.2)]
    for s in (-1, 1):
        # broad leaves tucked under the rose
        mot.append(leaf(FC + np.array([s * 4.2, -2.6]), 90 - s * 108, 8.0, 3.5))
        mot.append(leaf(FC + np.array([s * 3.0, 3.6]), 90 - s * 52, 5.2, 2.5))
        # a sweeping stem to each side with leaves, buds and a small flower
        pts = [FC + np.array([s * (5.5 + t), -3.4 + 2.6 * math.sin(t / 26 * math.pi) - 0.04 * t]) for t in np.arange(0, 27, 0.6)]
        mot.append(stem(pts, 0.7))
        end = pts[-1]
        mot.append(flower(end + np.array([s * 2.6, 0.4]), 2.8, 5, a0=90))
        for t, up in ((9, 1), (15, -1), (21, 1)):
            q = pts[int(t / 0.6)]
            mot.append(leaf(q, (40 if up > 0 else -40) if s > 0 else (140 if up > 0 else 220), 3.6, 2.1, vein=False))
        q = pts[int(12 / 0.6)]
        mot.append(bud(q, 90 + s * (-25), 2.2, 1.2))
        q = pts[int(18.5 / 0.6)]
        mot.append(bud(q, 270 - s * 20, 2.0, 1.1))
    return mot


# ---------------- front panel: Chantilly semis (scattered sprigs) ----------------
SLITS = []
for sx in (-1, 1):
    for sy_ in (-1, 1):
        c = np.array([sx * P["insert_w"] / 2, P["insert_cy"] + sy_ * P["insert_h"] / 2])
        a = c + np.array([-sx * (P["slit_d"] + 1.6), 0]); b = c + np.array([0, -sy_ * (P["slit_d"] + 1.6)])
        SLITS.append((a, b, c))
STUD = np.array(P["stud_c"])


def p1_zone():
    z = box(-X + LW + 1.4, LW + 1.4, X - LW - 1.4, y1b - FR - 1.0)
    for a, b, c in SLITS:
        z = z.difference(LineString([a, b]).buffer(1.8)).difference(Polygon([a, b, c]).buffer(0.9))
    return z.difference(circ(STUD, 5.4, 48))


def sprig(c):
    c = np.array(c)
    return [flower(c, 2.6, 5, a0=90, eyelet=False), stem([c - np.array([0, 1.8]), c - np.array([0, 3.9])], 0.55),
            leaf(c - np.array([0, 3.4]), 215, 3.1, 2.15, vein=False), leaf(c - np.array([0, 3.4]), 325, 3.1, 2.15, vein=False)]


def p1_sprigs(zone):
    mot = []
    x0, y0, x1, y1 = zone.bounds
    pz = prep(zone.buffer(-1.0))
    j = 0
    y = y0 + 5.2
    while y < y1 - 3:
        x = -X + (j % 2) * 5.6
        while x < X:
            if x > x0 + 3 and x < x1 - 3:
                sp = sprig((x, y))
                if pz.contains(U(*[m["solid"] for m in sp])):
                    mot += sp
            x += 12.4
        j += 1; y += 10.6
    return mot


# ---------------- assemble ----------------
def main():
    holes, cords, solids = [], [], []
    cells_all = []
    # borders
    for r in runs:
        zone, solid, mh, fill, lines, foot = border(r)
        allowed = zone.difference(solid.buffer(GAP, resolution=12))
        H = r.rs  # grid in the run's own frame, rows parallel to the edge
        pts = grid_pts(-1, r.L + r.tail + 1, 0, LW, NET_P)
        cells = no_orphans(keep_cells(pts, allowed, r.gp))
        cells_all.append(cells)
        holes += [mh.intersection(solid), fill_holes(fill)]
        solids.append(solid)
        cords += [solid.difference(solid.buffer(-0.5)), lines, foot]
    # corners
    for c in corners:
        zone, solid, mh, fill, lines = corner_lace(c)
        allowed = zone.difference(solid.buffer(GAP))
        x0, y0, x1, y1 = zone.bounds
        cells = no_orphans(keep_cells(grid_pts(x0, x1, y0, y1, NET_P), allowed))
        cells_all.append(cells)
        holes.append(mh); solids.append(solid)
        cords += [solid.difference(solid.buffer(-0.5))]
    # flap
    fz = flap_zone()
    s, mh, fill, lines = render(flap_bouquet())
    s = s.intersection(fz.buffer(0.2))
    x0, y0, x1, y1 = fz.bounds
    cells_all.append(no_orphans(keep_cells(grid_pts(x0, x1, y0, y1, NET_P), fz.difference(s.buffer(GAP)))))
    holes += [mh.intersection(s), fill_holes(fill.intersection(s))]
    cords += [s.difference(s.buffer(-0.5)), lines.intersection(s)]
    # front panel
    pz = p1_zone()
    s, mh, fill, lines = render(p1_sprigs(pz))
    x0, y0, x1, y1 = pz.bounds
    cells_all.append(no_orphans(keep_cells(grid_pts(x0, x1, y0, y1, NET_P), pz.difference(s.buffer(GAP)))))
    holes.append(mh)
    cords.append(s.difference(s.buffer(-0.5)))
    # card slits
    for a, b, c in SLITS:
        holes.append(LineString([a, b]).buffer(0.45, resolution=8))
    cells = np.vstack([c for c in cells_all if len(c)])
    holes.append(U(*[hex_cell(p) for p in cells]))
    H = U(*holes)
    sheet = OUT.difference(H).buffer(0)
    # scalloped-edge cord: just inside the edge, only along the lace edges
    edge_zone = U(*[r.g(box(-1, -3, r.L + r.tail + 1, r.rs * 2 + 1)) for r in runs], *[circ(c, ROSE_R + 1) for c in corners])
    cords.append(OUT.difference(OUT.buffer(-0.5)).intersection(edge_zone).intersection(KEEP_FOLDS.buffer(1.5)))
    cord = U(*cords).intersection(sheet.buffer(-0.02)).buffer(0)
    write(sheet, cord, OUT, len(cells))


def scad_polys(name, geom):
    polys = [geom] if isinstance(geom, Polygon) else list(getattr(geom, "geoms", []))
    lines = [f"module {name}() union() {{"]
    for pg in polys:
        if pg.is_empty or pg.area < 1e-3:
            continue
        rings = [pg.exterior] + list(pg.interiors)
        pts, paths, i = [], [], 0
        for rg in rings:
            cs = list(rg.coords)[:-1]
            pts += cs
            paths.append(list(range(i, i + len(cs)))); i += len(cs)
        lines.append("  polygon(points=[" + ",".join(f"[{x:.4f},{y:.4f}]" for x, y in pts) + "], paths=" +
                     json.dumps(paths).replace(" ", "") + ");")
    lines.append("}")
    return "\n".join(lines)


def write(sheet, cord, outline, ncells):
    out = os.path.join(ROOT, "build", "lace_sheet.scad")
    with open(out, "w") as f:
        f.write("// generated by tools/chantilly.py -- do not edit by hand\n")
        f.write(scad_polys("lace_sheet2d", sheet) + "\n")
        f.write(scad_polys("lace_cord2d", cord) + "\n")
        f.write(scad_polys("lace_outline2d", outline) + "\n")
    print(f"wrote {out}: {ncells} net cells, sheet {sheet.area:.0f} mm2, cord {cord.area:.0f} mm2")


if __name__ == "__main__":
    main()
