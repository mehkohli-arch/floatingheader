"""Thread-drawn Chantilly lace for the envelope invitation.

Lace is drawn the way lace is made: everything is THREADS (stroked curves);
the space between them is open.
  ground net   honeycomb of 0.45 mm threads, ~2 mm openings (airy, like tulle)
  half-stitch  close parallel threads (0.45 mm, 0.67 mm gaps) filling every petal and
               leaf half, run out along the petal / slanting from the midrib; toile
               (solid) where a shape is too narrow, and in flower hearts
  cordonnet    0.75 mm outline threads drawing every petal, leaf and stem
  details      0.5 mm sepals, curls
  edge         a 1.0 mm scalloped edge thread with picot loops; double footing line
The net simply runs into the motif outlines and stops, as in real lace.

Writes ../build/preview_*.svg and ../build/lace_sheet.scad (lace_sheet2d,
lace_cord2d, lace_outline2d) for invitation.scad.
"""
import json, math, os, re
import numpy as np
from shapely.geometry import Point, Polygon, LineString, MultiLineString, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__)); WIP = os.path.dirname(HERE)
P = json.loads(re.search(r'PARAMS(\{.*\})', open(os.path.join(WIP, "build", "params.echo")).read()).group(1))
X = P["X"]; y1b, y2a, y2b, y3a, y3t = P["y1b"], P["y2a"], P["y2b"], P["y3a"], P["y3t"]
SC = np.array(P["seal_c"]); SR = P["seal_r"]; LW = P["lace_w"]; FR = P["fold_rim"]

NET_P, NET_W = 2.55, 0.45        # ground net: pitch, thread
FINE_P, FINE_W = 1.36, 0.42      # half-stitch
CORD, DETAIL, VINE, EDGE = 0.75, 0.5, 0.62, 1.0
MIN_OPEN = 0.3                   # openings narrower than 2x this are filled in


def U(*gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return unary_union(gs) if gs else Polygon()


def dirv(a):
    return np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])


def circ(c, r, res=32):
    return Point(c).buffer(r, resolution=res)


def stroke(pts, w):
    return LineString([tuple(p) for p in pts]).buffer(w / 2, resolution=8, cap_style=1, join_style=1)


def ring(poly, w):
    """a thread of width w drawn along a polygon's outline (inside it)"""
    return poly.difference(poly.buffer(-w))


def bez(p0, p1, p2, p3, n=24):
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def honeycomb(region, pitch, w, origin=(0, 0), ang=0.0):
    """honeycomb threads filling region"""
    if region.is_empty:
        return Polygon()
    x0, y0, x1, y1 = region.bounds
    cr = pitch / math.sqrt(3)                   # hexagon circumradius (cells share edges)
    dy = pitch * math.sqrt(3) / 2
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    span = math.hypot(x1 - x0, y1 - y0) / 2 + pitch * 2
    segs = []
    # project centre into lattice coords so the lattice is anchored at origin
    lx0 = (cx - origin[0]) * ca + (cy - origin[1]) * sa
    ly0 = -(cx - origin[0]) * sa + (cy - origin[1]) * ca
    j0, j1 = int((ly0 - span) / dy) - 1, int((ly0 + span) / dy) + 1
    for j in range(j0, j1):
        i0, i1 = int((lx0 - span) / pitch) - 1, int((lx0 + span) / pitch) + 1
        for i in range(i0, i1):
            lx = i * pitch + (j % 2) * pitch / 2; ly = j * dy
            gx = origin[0] + lx * ca - ly * sa; gy = origin[1] + lx * sa + ly * ca
            vs = [(gx + cr * math.cos(math.radians(90 + ang + 60 * k)), gy + cr * math.sin(math.radians(90 + ang + 60 * k))) for k in range(4)]
            segs += [(vs[0], vs[1]), (vs[1], vs[2]), (vs[2], vs[3])]   # three edges per cell: no duplicates
    net = MultiLineString(segs).intersection(region.buffer(w))
    return net.buffer(w / 2, resolution=4, cap_style=2, join_style=2).intersection(region)


GRILLE_P, GRILLE_W = 1.12, 0.45   # half-stitch (grille): parallel threads, 0.67 mm gaps


def grille(region, ang, pitch=GRILLE_P, w=GRILLE_W, origin=(0, 0)):
    """half-stitch as Chantilly makers work it: close parallel passive threads
    running one way through the motif (reads as shaded, cloth-like fill)"""
    if region.is_empty:
        return Polygon()
    x0, y0, x1, y1 = region.bounds
    c = np.array(origin, float); d = dirv(ang); n = dirv(ang + 90)
    span = math.hypot(x1 - x0, y1 - y0) + abs(np.dot(np.array([(x0 + x1) / 2, (y0 + y1) / 2]) - c, n)) + pitch
    k0 = int(math.floor((np.dot(np.array([(x0 + x1) / 2, (y0 + y1) / 2]) - c, n) - span) / pitch))
    mid = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    segs = []
    for k in range(k0, k0 + int(2 * span / pitch) + 2):
        o = c + n * (k * pitch + pitch / 2)
        o = o + d * np.dot(mid - o, d)
        segs.append((tuple(o - d * span), tuple(o + d * span)))
    return MultiLineString(segs).buffer(w / 2, cap_style=2, join_style=2).intersection(region)


HS_OPEN, HS_DENSE = 1.5, 1.22     # half-stitch net pitch: open (tips) / dense (bases), 0.45 threads


def halfstitch(region, ang, pitch=HS_OPEN, w=GRILLE_W, origin=(0, 0)):
    """half-stitch as it looks in Chantilly: a close lozenge net (two thread
    families crossing at 84 deg), much finer than the honeycomb ground, so a
    motif reads as a shaded, cloth-like area. Openings = pitch - w (>= 0.7)."""
    if region.is_empty:
        return Polygon()
    return U(grille(region, ang + 42, pitch, w, origin), grille(region, ang - 42, pitch, w, origin))


def shaded(piece, c, ang, r_split, origin=None):
    """dense half-stitch near the base (inside r_split of c), open toward the tip,
    with a fine contour thread marking the change (Chantilly shading lines)"""
    origin = c if origin is None else origin
    if piece.is_empty:
        return Polygon()
    inner = circ(c, r_split, 64)
    a, b = piece.intersection(inner), piece.difference(inner)
    line = inner.exterior.buffer(DETAIL / 2).intersection(piece)
    return U(halfstitch(a, ang, HS_DENSE, origin=origin), halfstitch(b, ang, HS_OPEN, origin=origin), line)


def solid_if_narrow(piece, fill):
    """too narrow for a net: dense toile (solid), as lace makers do"""
    return piece.buffer(0.02) if piece.buffer(-0.5).is_empty else fill


# ======================= motifs =======================
class Motif:
    """area: the motif's footprint (the ground net stays out of it)
    threads: everything drawn (outlines, details, fills)
    cord: the outline threads (raised as cordonnet on the top face)"""
    def __init__(self):
        self.area, self.threads, self.cord = [], [], []

    def add(self, other):
        self.area += other.area; self.threads += other.threads; self.cord += other.cord
        return self


def petal_poly(c, ang, L, W, n=20):
    c = np.array(c); d = dirv(ang); m = dirv(ang + 90); tip = c + d * L
    left = bez(c, c + d * L * 0.18 + m * W * 0.95, c + d * L * 0.82 + m * W * 0.75, tip, n)
    right = bez(tip, c + d * L * 0.82 - m * W * 0.75, c + d * L * 0.18 - m * W * 0.95, c, n)
    return Polygon(np.vstack([left, right[1:]])).buffer(0)


def round_petal(c, ang, L, W, n=20):
    """broad rounded petal (flowers): fuller at the tip"""
    c = np.array(c); d = dirv(ang); m = dirv(ang + 90); tip = c + d * L
    left = bez(c, c + d * L * 0.15 + m * W * 0.6, c + d * L * 1.05 + m * W * 1.05, tip, n)
    right = bez(tip, c + d * L * 1.05 - m * W * 1.05, c + d * L * 0.15 - m * W * 0.6, c, n)
    return Polygon(np.vstack([left, right[1:]])).buffer(0)


def flower(c, R, n=5, rot=90, fill=True):
    """Chantilly flower: each petal outlined in raised cordonnet and filled with
    half-stitch threads running out along the petal; a ringed, solid heart"""
    c = np.array(c); m = Motif()
    heart_r = R * 0.24
    pw = R * (0.9 if n <= 5 else 0.72)    # full petals that meet their neighbours
    pets = [round_petal(c + dirv(rot + k * 360 / n) * heart_r * 0.8, rot + k * 360 / n, R * 0.9, pw) for k in range(n)]
    # petals meet along radial cordonnet lines; each fills only its own wedge
    allp = U(*pets)
    wedge = lambda a: Polygon([tuple(c), tuple(c + dirv(a - 180 / n) * R * 3), tuple(c + dirv(a) * R * 3), tuple(c + dirv(a + 180 / n) * R * 3)])
    heart = circ(c, heart_r)
    m.area.append(U(allp, heart))
    seps = [stroke([c, c + dirv(rot + (k + 0.5) * 360 / n) * R * 1.5], CORD).intersection(allp) for k in range(n)]
    outl = U(ring(allp, CORD), *seps, ring(heart.buffer(CORD * 0.5), CORD))
    m.threads.append(outl); m.cord.append(outl)
    for k, p in enumerate(pets):
        a = rot + k * 360 / n
        pc = p.intersection(wedge(a)).buffer(-CORD * 0.7)
        m.threads.append(solid_if_narrow(pc, shaded(pc, c, a, R * 0.55) if R >= 6 else halfstitch(pc, a, HS_DENSE, origin=c)))
    m.threads.append(heart.buffer(CORD * 1.1))   # solid toile heart
    return m


def leaf(base, ang, L, W, veins=4):
    """cordonnet outline and midrib; each half filled with half-stitch threads
    slanting out from the midrib like veins (herringbone)"""
    base = np.array(base); m = Motif(); d = dirv(ang)
    poly = petal_poly(base, ang, L, W * 0.68)   # petal_poly's real width is ~0.74 x 2 x this
    m.area.append(poly)
    o = ring(poly, CORD); m.threads.append(o); m.cord.append(o)
    rib = stroke([base + d * L * 0.05, base + d * L * 0.9], DETAIL + 0.1)
    m.threads.append(rib); m.cord.append(rib.intersection(poly))
    inner = poly.buffer(-CORD * 0.7)
    nrm = dirv(ang + 90)
    for s in (-1, 1):
        half = inner.intersection(Polygon([base - d * 50, base + d * 50, base + d * 50 + nrm * s * 50, base - d * 50 + nrm * s * 50]))
        m.threads.append(solid_if_narrow(half, halfstitch(half, ang, HS_DENSE if s < 0 else HS_OPEN, origin=base)))
    return m


def bud(base, ang, L=3.6, W=2.2):
    base = np.array(base); m = Motif()
    poly = round_petal(base + dirv(ang) * L * 0.2, ang, L * 0.8, W * 0.6)
    m.area.append(poly)
    o = ring(poly, CORD); m.threads.append(o); m.cord.append(o)
    inner = poly.buffer(-CORD * 0.7)
    m.threads.append(solid_if_narrow(inner, halfstitch(inner, ang, HS_DENSE, origin=base)))
    for s in (-1, 1):   # sepals
        m.threads.append(stroke(bez(base, base + dirv(ang + s * 30) * L * 0.3, base + dirv(ang + s * 20) * L * 0.5,
                                    base + dirv(ang + s * 14) * L * 0.62, 10), DETAIL))
    return m


def vine(pts, w=VINE, curl=None):
    m = Motif(); s = stroke(pts, w); m.threads.append(s); m.cord.append(s); m.area.append(s.buffer(0.1))
    return m


def curl(c, r, a0, turns=1.15, sense=1, w=DETAIL):
    pts = [np.array(c) + dirv(a0 + sense * t * 360) * r * (1 - 0.6 * t / turns) for t in np.linspace(0, turns, 40)]
    m = Motif(); s = stroke(pts, w); m.threads.append(s); m.area.append(s.buffer(0.1)); return m


def rose(c, R):
    """Chantilly rose: scalloped outer cup (half-stitch), inner cup, spiral heart"""
    c = np.array(c); m = Motif()
    outer = U(*[circ(c + dirv(90 + k * 60) * R * 0.52, R * 0.5, 40) for k in range(6)], circ(c, R * 0.6))
    inner = U(*[circ(c + dirv(120 + k * 72) * R * 0.25, R * 0.3, 32) for k in range(5)])
    heart = circ(c, R * 0.2)
    m.area.append(outer)
    o = U(ring(outer, CORD), ring(inner, CORD), ring(heart, CORD * 0.8))
    m.threads.append(o); m.cord.append(o)
    # petal divisions on the outer cup
    for k in range(6):
        a = 120 + k * 60
        m.threads.append(stroke(bez(c + dirv(a) * R * 0.5, c + dirv(a + 8) * R * 0.7, c + dirv(a + 4) * R * 0.85, c + dirv(a) * R * 1.0, 10), DETAIL).intersection(outer))
    m.threads.append(halfstitch(outer.difference(inner.buffer(0.2)).buffer(-CORD * 0.6), 90, HS_OPEN, origin=c))
    m.threads.append(halfstitch(inner.difference(heart.buffer(0.2)).buffer(-CORD * 0.6), 90, HS_DENSE, origin=c))
    sp = [c + dirv(90 + t * 300) * R * (0.04 + 0.025 * t) for t in np.linspace(0, 5.2, 80)]
    m.threads.append(stroke(sp, DETAIL).intersection(heart.buffer(-0.2)))
    for k in range(5):   # inner cup centre lines
        a = 120 + k * 72
        m.threads.append(stroke([c + dirv(a) * R * 0.24, c + dirv(a) * R * 0.48], DETAIL).intersection(inner))
    return m


# ======================= page =======================
P1 = box(-X, 0, X, y1b); P2 = box(-X, y2a, X, y2b)
P3 = U(box(-X, y3a, X, y3a + 0.01), circ(SC, SR, 64)).convex_hull
vL, vR = np.array(P["vdirL"]), np.array(P["vdirR"]); tL, tR = np.array(P["vtanL"]), np.array(P["vtanR"])
ROSE_R = 6.5
corners = [np.array([-X + ROSE_R, ROSE_R]), np.array([X - ROSE_R, ROSE_R])]
GAPS = U(box(-X - 9, y1b, X + 9, y2a), box(-X - 9, y2b, X + 9, y3a))
SCAL_U, SCAL_D = 12.5, 3.0


class Run:
    def __init__(self, p, q, m0, m1, inside, tail=0.0):
        p, q = np.array(p, float), np.array(q, float)
        self.u = (q - p) / np.linalg.norm(q - p); n0 = np.array([-self.u[1], self.u[0]])
        self.n = n0 if np.dot(n0, np.array(inside) - p) > 0 else -n0
        self.o = p + self.u * m0; self.L = np.linalg.norm(q - p) - m0 - m1
        self.tail = tail; self.s0 = m0 == 0; self.s1 = m1 == 0
        self.k = max(1, round(self.L / SCAL_U)); self.Uu = self.L / self.k
        self.R = ((self.Uu / 2) ** 2 + SCAL_D ** 2) / (2 * SCAL_D)

    def g(self, geom):
        u, n, o = self.u, self.n, self.o
        return affinity.affine_transform(geom, [u[0], n[0], u[1], n[1], o[0], o[1]])

    def gp(self, p):
        return self.o + self.u * p[0] + self.n * p[1]

    def ga(self, a):
        v = self.u * math.cos(math.radians(a)) + self.n * math.sin(math.radians(a))
        return math.degrees(math.atan2(v[1], v[0]))

    def cx(self):
        return [self.Uu * (k + 0.5) for k in range(self.k)]

    def ang(self):
        return math.degrees(math.atan2(self.u[1], self.u[0]))


MG = 16.0
runs = [Run((-X, 0), (X, 0), 2 * ROSE_R, 2 * ROSE_R, (0, 30)),
        Run((-X, 0), (-X, y1b), 2 * ROSE_R, 0, (0, 40)), Run((X, 0), (X, y1b), 2 * ROSE_R, 0, (0, 40)),
        Run((-X, y2a), (-X, y2b), 0, 0, (0, y2a + 40)), Run((X, y2a), (X, y2b), 0, 0, (0, y2a + 40)),
        Run((-X, y3a), tL, 0, MG, (0, y3a + 15), tail=MG), Run((X, y3a), tR, 0, MG, (0, y3a + 15), tail=MG)]


def outline():
    strips, scal, picots = [], [], []
    for r in runs:
        x0 = r.Uu / 2 if r.s0 else -0.01
        x1 = r.L + r.tail if r.tail else (r.L - r.Uu / 2 if r.s1 else r.L + 0.01)
        strips.append(r.g(box(x0, -3, x1, SCAL_D)))
        for xc in r.cx():
            scal.append(r.g(circ((xc, r.R), r.R, 120)))
            for t in np.linspace(-0.36, 0.36, 5):
                a = 270 + math.degrees(math.asin(t * r.Uu / r.R))
                pc = np.array([xc, r.R]) + (r.R + 0.75) * dirv(a)
                picots.append(r.g(circ(pc, 1.05, 16).difference(circ(pc, 0.5, 12))))
    for c in corners:
        sx = -1 if c[0] < 0 else 1
        strips.append(box(c[0] - ROSE_R, -1, c[0] + ROSE_R, SCAL_D + 0.6))
        strips.append(box(X - SCAL_D - 0.6, -1, X + 1, 2 * ROSE_R) if sx > 0 else box(-X - 1, -1, -X + SCAL_D + 0.6, 2 * ROSE_R))
        scal.append(circ(c, ROSE_R, 96))
        for a in range(0, 360, 20):
            pc = c + (ROSE_R + 0.75) * dirv(a)
            if pc[1] < 1.0 or abs(pc[0]) > X - 1.0:
                picots.append(circ(pc, 1.05, 16).difference(circ(pc, 0.5, 12)))
    clip = U(*[p.buffer(2.5, join_style=2) for p in (P1, P2, P3)]).difference(GAPS)
    body = U(U(P1, P2, P3).difference(U(*strips)), U(*scal).intersection(clip), circ(SC, SR, 96))
    pic = U(*picots).intersection(clip).difference(body.buffer(-0.3))
    return body, pic


BODY, PICOTS = outline()

# solid (paper-like) areas: text panel, medallion, fold strips, stud disc, card-slit pads
SLITS = []
for sx in (-1, 1):
    for sy_ in (-1, 1):
        c = np.array([sx * P["insert_w"] / 2, P["insert_cy"] + sy_ * P["insert_h"] / 2])
        SLITS.append((c + np.array([-sx * (P["slit_d"] + 1.6), 0]), c + np.array([0, -sy_ * (P["slit_d"] + 1.6)])))
STUD = np.array(P["stud_c"])
TEXT = box(-X + LW, y2a + FR, X - LW, y2b - FR)
SOLID = U(TEXT, circ(SC, SR + 0.01, 96),
          box(-X - 3, y1b - FR, X + 3, y1b + 1), box(-X - 3, y2a - 1, X + 3, y2a + FR),
          box(-X - 3, y2b - FR, X + 3, y2b + 1), box(-X - 3, y3a - 1, X + 3, y3a + FR),
          circ(STUD, 4.6)).intersection(BODY)     # no card slits: the front stays all lace


# ======================= compositions =======================
def border(r):
    mots = []
    inward = r.ga(90)
    for i, xc in enumerate(r.cx()):
        c = r.gp((xc, 5.7))
        mots.append(flower(c, 4.1, 5, rot=inward + 180 + 36))
    # (the smaller page has no vine row: flowers in the scallops, net, footing)
    xa, xb = (r.Uu * 0.5, r.L - r.Uu * 0.5 + (r.tail * 0.7 if r.tail else 0))
    if False:
        xs = np.arange(xa, xb + 1e-6, 0.4)
        yv = lambda x: 13.2 + 0.9 * math.sin(2 * math.pi * (x - xa) / r.Uu)
        mots.append(vine([r.gp((x, yv(x))) for x in xs]))
        for k in range(int((xb - xa) / r.Uu) + 1):
            x = xa + (k + 0.5) * r.Uu
            if x > xb - 1:
                break
            p = r.gp((x, yv(x)))
            mots.append(leaf(p, r.ga(-90 - 44), 5.4, 3.3))
            mots.append(leaf(p, r.ga(-90 + 44), 5.4, 3.3))
            mots.append(bud(p, r.ga(90), 3.0, 1.9))
    zone = r.g(box(-0.01, -3, r.L + r.tail + 0.01, LW - 1.6))
    footing = r.g(U(box(r.Uu / 2 if r.s0 else -0.01, LW - 1.55, (r.L - r.Uu / 2 if r.s1 else r.L) + r.tail, LW - 1.05),
                    box(r.Uu / 2 if r.s0 else -0.01, LW - 0.45, (r.L - r.Uu / 2 if r.s1 else r.L) + r.tail, LW + 0.05)))
    return mots, zone, footing, (r.o, r.ang())


def corner(c):
    return [flower(c, 4.6, 6, rot=0)], circ(c, ROSE_R, 96), None, (tuple(c), 0)


FC = np.array([0.0, y3a + 9.6])


def flap():
    mots = [rose(FC, 6.4)]
    for s in (-1, 1):
        mots.append(leaf(FC + np.array([s * 5.0, -2.8]), 90 - s * 100, 9.4, 4.6, veins=5))
        mots.append(leaf(FC + np.array([s * 3.8, 3.6]), 90 - s * 48, 5.6, 3.0, veins=3))
        pts = [FC + np.array([s * (5.6 + t), -3.7 + 2.3 * math.sin(t / 22 * math.pi)]) for t in np.arange(0, 22.2, 0.4)]
        mots.append(vine(pts))
        mots.append(flower(pts[-1] + np.array([s * 3.7, 0.5]), 3.9, 5, rot=90))
        for t, up in ((8.4, 1), (15.2, -1)):
            q = pts[int(t / 0.4)]
            mots.append(leaf(q, (50 if up > 0 else -50) if s > 0 else (130 if up > 0 else 230), 4.4, 2.5, veins=3))
        mots.append(bud(pts[int(12 / 0.4)], 90 - s * 12, 3.0, 1.9))
    z = P3.intersection(box(-X, y3a + FR, X, y3t))
    for p, d in (((-X, y3a), vL), ((X, y3a), vR)):
        p = np.array(p, float); n0 = np.array([-d[1], d[0]])
        n = n0 if np.dot(n0, np.array([0, y3a + 15]) - p) > 0 else -n0
        a = p + n * LW
        z = z.intersection(Polygon([a - d * 500, a + d * 500, a + d * 500 + n * 500, a - d * 500 + n * 500]))
    return mots, z, None, ((0, 0), 0)


HEAVY = 0.9     # heavy cordonnet for the big front motifs


def wavy_petal(c, ang, L, W, waves=3, amp=0.06, n=48):
    """a broad petal whose outer edge ripples (a peony / rose petal)"""
    c = np.array(c, float); base = round_petal(c, ang, L, W, n)
    pts = []
    for x, y in base.exterior.coords[:-1]:
        v = np.array([x, y]) - c; r = np.linalg.norm(v)
        if r > 0.45 * L:
            th = math.atan2(v[1], v[0]) - math.radians(ang)
            k = (r - 0.45 * L) / (0.55 * L)
            v = v * (1 + amp * k * math.cos(th * waves * 2.6))
        pts.append(tuple(c + v))
    return Polygon(pts).buffer(0)


def cut_lines(pieces, w):
    """one centred cordonnet along every piece's outline (shared edges drawn once)"""
    return U(*[p.boundary.buffer(w / 2, resolution=6) for p in pieces if not p.is_empty])


def big_rose(c, R, rot=90):
    """large Chantilly rose / peony: two layers of wavy, overlapping petals and a
    cupped heart. Every petal is outlined in heavy cordonnet and filled with
    half-stitch net, dense at its base and opening toward the rippled edge."""
    c = np.array(c, float); m = Motif()
    outer = [wavy_petal(c + dirv(rot + k * 72) * R * 0.1, rot + k * 72, R * 0.92, R * 0.62, amp=0.07) for k in range(5)]
    mid = [wavy_petal(c, rot + 36 + k * 72, R * 0.66, R * 0.46, amp=0.06) for k in range(5)]
    cup = U(*[circ(c + dirv(rot + 18 + k * 72) * R * 0.17, R * 0.2, 32) for k in range(5)])
    heart = circ(c, R * 0.12, 32)
    M = U(*mid); C = cup
    vis = []
    for k in range(5):        # each petal tucks under its neighbour, then under the inner layer
        vis.append(('o', rot + k * 72, outer[k].difference(outer[(k + 1) % 5]).difference(M)))
    for k in range(5):
        vis.append(('m', rot + 36 + k * 72, mid[k].difference(mid[(k + 1) % 5]).difference(C)))
    vis.append(('c', rot, C.difference(heart)))
    area = U(*outer, M, C)
    m.area.append(area)
    cord = cut_lines([p for _, _, p in vis] + [heart], HEAVY).intersection(area.buffer(HEAVY / 2))
    m.threads.append(cord); m.cord.append(cord)
    for kind, a, p in vis:
        inner = p.buffer(-HEAVY * 0.55)
        if kind == 'o':
            fill = shaded(inner, c, a, R * 0.62)
        elif kind == 'm':
            fill = shaded(inner, c, a, R * 0.42)
        else:
            fill = halfstitch(inner, rot, HS_DENSE, origin=c)
        m.threads.append(solid_if_narrow(inner, fill))
    m.threads.append(heart.buffer(0.05))                 # toile heart
    for k in range(5):                                   # stamens: short detail threads round the heart
        a = rot + 18 + k * 72
        m.threads.append(stroke([c + dirv(a) * R * 0.13, c + dirv(a) * R * 0.3], DETAIL).intersection(cup))
    return m


def open_flower(c, R, rot=90):
    """a smaller five-petal flower with wavy petals (same net + heavy cordonnet)"""
    c = np.array(c, float); m = Motif()
    pets = [wavy_petal(c + dirv(rot + k * 72) * R * 0.12, rot + k * 72, R * 0.9, R * 0.66, amp=0.06) for k in range(5)]
    heart = circ(c, R * 0.22, 32)
    vis = [pets[k].difference(pets[(k + 1) % 5]).difference(heart) for k in range(5)]
    area = U(*pets, heart); m.area.append(area)
    cord = cut_lines(vis + [heart], HEAVY).intersection(area.buffer(HEAVY / 2))
    m.threads.append(cord); m.cord.append(cord)
    for k, p in enumerate(vis):
        inner = p.buffer(-HEAVY * 0.55)
        m.threads.append(solid_if_narrow(inner, shaded(inner, c, rot + k * 72, R * 0.55)))
    m.threads.append(heart.buffer(-HEAVY * 0.4).buffer(0.02))
    return m


def big_leaf(base, ang, L, W, bend=0.0):
    """a long curved leaf: heavy outline, raised midrib, half-stitch each side
    (darker on one side, as Chantilly shades its leaves), a few vein threads"""
    base = np.array(base, float); m = Motif(); d = dirv(ang); nrm = dirv(ang + 90)
    tip = base + d * L + nrm * bend * L
    n = 30
    left = bez(base, base + d * L * 0.2 + nrm * W * 1.05, tip - d * L * 0.3 + nrm * (W * 0.8 + bend * L * 0.6), tip, n)
    right = bez(tip, tip - d * L * 0.3 + nrm * (-W * 0.8 + bend * L * 0.6), base + d * L * 0.2 - nrm * W * 1.05, base, n)
    poly = Polygon(np.vstack([left, right[1:]])).buffer(0)
    rib = bez(base, base + d * L * 0.3, tip - d * L * 0.3 + nrm * bend * L * 0.5, tip, 24)
    m.area.append(poly)
    ribs = stroke(rib, DETAIL + 0.15).intersection(poly)
    o = U(poly.boundary.buffer(HEAVY / 2, resolution=6), ribs)
    m.threads.append(o); m.cord.append(o)
    inner = poly.buffer(-HEAVY * 0.55)
    # one half-stitch net across the leaf, shaded denser toward the stalk; the midrib lies over it
    m.threads.append(solid_if_narrow(inner, halfstitch(inner, ang, HS_OPEN, origin=base)))
    for t in (0.35, 0.55, 0.75):                        # vein threads
        p = rib[int(t * 23)]
        for sd in (-1, 1):
            m.threads.append(stroke([p, p + dirv(ang + sd * 50) * W * 0.55], DETAIL * 0.9).intersection(poly.buffer(-HEAVY * 0.5)))
    return m


def scroll(pts, w=HEAVY):
    m = Motif(); s_ = stroke(pts, w); m.threads.append(s_); m.cord.append(s_); m.area.append(s_.buffer(0.1))
    return m


def tendril(start, ang, r, sense, turns=1.6):
    """a spiralling tendril, ending in a tight curl"""
    start = np.array(start, float); pts = []
    cen = start + dirv(ang + sense * 90) * r
    a0 = ang - sense * 90
    for t in np.linspace(0, turns, 60):
        pts.append(cen + dirv(a0 + sense * t * 360) * r * (1 - 0.55 * t / turns))
    m = Motif(); s_ = stroke(pts, DETAIL + 0.1); m.threads.append(s_); m.cord.append(s_); m.area.append(s_.buffer(0.1))
    return m


def leaflets(pts, idx, L, W, flip=1):
    """small half-stitch leaves set alternately along a stem (the fine leafy
    sprays that fill out Chantilly bouquets)"""
    out = []
    for j, i in enumerate(idx):
        p, q = pts[i], pts[min(i + 1, len(pts) - 1)]
        t = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        side = flip if j % 2 == 0 else -flip
        out.append(leaf(p, t + side * 48, L, W))
    return out


def layered(mots):
    """stack motifs: each one lies over those after it in the list"""
    out = Motif(); cover = Polygon()
    for mt in mots:
        a = U(*mt.area)
        out.area.append(a)
        out.threads += [t.difference(cover) for t in mt.threads]
        out.cord += [t.difference(cover) for t in mt.cord]
        cover = U(cover, a.buffer(0.15))
    return out


def spray(s):
    """one of the two mirrored sprays (s = +1 right, -1 left), sized for the
    125 mm page: a scrolling stem rising from the lower corner to one big rose,
    buds, broad leaves and a tendril, arcing toward the closure stud.
    Drawn on the old 165 mm layout and scaled by K; thread widths are not scaled."""
    K = 0.758
    S = lambda x, y: K * np.array([s * x, y])
    A = lambda a: a if s > 0 else 180 - a
    mots = []
    mots.append(big_rose(S(41, 44.5), 13.5 * K, rot=A(100)))
    mots.append(bud(S(20.5, 60.5), A(150), 6.0 * K, 4.2 * K))
    mots.append(bud(S(56.5, 63.5), A(70), 5.6 * K, 4.0 * K))
    mots.append(bud(S(23, 26.5), A(200), 5.5 * K, 3.8 * K))
    # leaves
    mots.append(big_leaf(S(51, 29), A(28), 13.0 * K, 7.6 * K, bend=0.10 * s))
    mots.append(big_leaf(S(45, 27.5), A(-158), 11.0 * K, 6.5 * K, bend=-0.10 * s))
    mots.append(big_leaf(S(31, 54), A(150), 9.5 * K, 5.7 * K, bend=-0.08 * s))
    mots.append(big_leaf(S(53, 51), A(60), 9.5 * K, 5.7 * K, bend=0.10 * s))
    # stems
    st1 = bez(S(48, 27.5), S(40, 25), S(32, 24), S(23, 26.5), 24)
    mots += leaflets(st1, [8, 15], 4.6 * K, 3.6 * K)
    st3 = bez(S(56, 22), S(60, 26), S(62, 31), S(61.5, 37), 16)
    mots.append(scroll(st3, 0.6)); mots += leaflets(st3, [8], 4.2 * K, 3.2 * K)
    mots.append(scroll(bez(S(62, 18.5), S(55, 22), S(50, 27), S(46, 34), 30)))
    mots.append(scroll(bez(S(31, 52), S(28, 57), S(24, 60), S(20.5, 60.5), 20), HEAVY * 0.85))
    mots.append(scroll(bez(S(50, 52), S(52, 56), S(54.5, 60), S(56.5, 63.5), 16), 0.7))
    mots.append(scroll(bez(S(48, 27.5), S(40, 25), S(32, 24), S(23, 26.5), 24), 0.7))
    mots.append(tendril(S(25.5, 25.8), A(185), 2.2, -s))
    return mots


def front():
    z = box(-X + LW, LW, X - LW, y1b - FR)
    mots = [layered(spray(1)), layered(spray(-1))]
    return mots, z, None, ((0, 0), 0)


# ======================= assemble =======================
def build():
    threads, cords, lace_zone, nets = [], [], [], []
    for spec in [border(r) for r in runs] + [corner(c) for c in corners] + [flap(), front()]:
        mots, zone, footing, (org, ang) = spec
        zone = zone.intersection(BODY).difference(SOLID)
        area = U(*[g for m in mots for g in m.area]).intersection(zone)
        th = U(*[g for m in mots for g in m.threads]).intersection(zone)
        cd = U(*[g for m in mots for g in m.cord]).intersection(zone)
        net = honeycomb(zone.difference(area.buffer(-0.05)), NET_P, NET_W, org, ang)
        threads += [th, net]; cords.append(cd)
        if footing is not None:
            f = footing.intersection(BODY).difference(SOLID); threads.append(f)   # flat: cordonnet only on motifs
        lace_zone.append(zone); nets.append((zone, org, ang))
    # the scalloped edge thread and picots
    LZ = U(*lace_zone)
    edge = ring(BODY, EDGE).intersection(LZ.buffer(0.5))
    threads += [edge, PICOTS]; cords.append(edge)
    mat = U(*threads, SOLID)
    sheet = printable(mat, nets)
    cord = U(*cords).intersection(sheet.buffer(-0.02)).difference(circ(STUD, SR + 1.0, 64))   # medallion lies flat
    cord = cord.buffer(-CORD_MIN / 2, join_style=1).buffer(CORD_MIN / 2, join_style=1)   # no raised slivers
    cord = U(*[p for p in parts(cord) if p.area > 0.25])                               # no raised specks
    return sheet, cord


# ======================= printability (0.4 mm nozzle, 0.2 mm layers) =======================
MAT_MIN = 0.4     # narrowest thread the nozzle lays cleanly (Arachne drops < ~0.34)
CORD_MIN = 0.4    # narrowest raised cordonnet
SLOT_W, SLOT_L = 1.0, 6.0   # openings narrower than SLOT_W and longer than SLOT_L read as cracks: filled


def parts(g):
    return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if not p.is_empty]


def printable(mat, nets):
    """make the sheet print cleanly with a 0.4 mm nozzle:
    - voids that no net reached (zone seams) get ground net
    - long narrow cracks are closed into a solid footing
    - threads narrower than MAT_MIN: bridges between thicker threads are widened,
      dangling slivers are trimmed
    - openings narrower than 2*MIN_OPEN are filled"""
    sheet = U(mat.intersection(BODY), PICOTS)
    for _ in range(2):
        holes = BODY.difference(sheet)
        fill = []
        for h in parts(holes):
            if not h.buffer(-1.2).is_empty:                       # unfilled void (inscribed > 2.4 mm)
                c = h.representative_point()
                zone, org, ang = next(((z, o, a) for z, o, a in nets if z.contains(c)), (BODY, (0, 0), 0))
                fill.append(honeycomb(h.buffer(NET_W), NET_P, NET_W, org, ang).intersection(h.buffer(NET_W / 2)))
            elif h.buffer(-SLOT_W / 2).is_empty:
                r = h.minimum_rotated_rectangle
                xs, ys = r.exterior.coords.xy
                L = max(math.hypot(xs[1] - xs[0], ys[1] - ys[0]), math.hypot(xs[2] - xs[1], ys[2] - ys[1]))
                if L > SLOT_L:
                    fill.append(h.buffer(0.02))                   # crack -> solid footing
        sheet = U(sheet, *fill).intersection(BODY.buffer(0))
        sheet = U(sheet, PICOTS)
        # thin material
        r = MAT_MIN / 2
        core = sheet.buffer(-r, join_style=1).buffer(r, join_style=1)
        thin = sheet.difference(core)
        add, cut = [], []
        for t in parts(thin):
            if t.area < 1e-4:
                continue
            touch = t.buffer(0.03).intersection(core)
            if len(parts(touch)) >= 2:
                add.append(t.buffer(0.12))                        # bridge: widen
            else:
                cut.append(t.buffer(0.005))                       # dangling sliver: trim
        sheet = U(sheet.difference(U(*cut)), *add).intersection(BODY.buffer(0))
        sheet = U(sheet, PICOTS)
        # openings too small to print
        holes = BODY.difference(sheet)
        holes = holes.buffer(-MIN_OPEN, join_style=2).buffer(MIN_OPEN, join_style=2)
        sheet = U(BODY.difference(holes), PICOTS).buffer(0)
    return sheet


def svg(geom, path):
    d = []
    for pg in (list(geom.geoms) if hasattr(geom, "geoms") else [geom]):
        if pg.is_empty:
            continue
        for rg in [pg.exterior] + list(pg.interiors):
            d.append("M " + " L ".join(f"{x:.3f},{-y:.3f}" for x, y in rg.coords) + " Z")
    open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg"><path d="{" ".join(d)}"/></svg>')


def scad_polys(name, geom):
    out = [f"module {name}() union() {{"]
    for pg in (list(geom.geoms) if hasattr(geom, "geoms") else [geom]):
        if pg.is_empty or pg.area < 1e-3:
            continue
        pts, paths, i = [], [], 0
        for rg in [pg.exterior] + list(pg.interiors):
            cs = list(rg.coords)[:-1]; pts += cs; paths.append(list(range(i, i + len(cs)))); i += len(cs)
        out.append("  polygon(points=[" + ",".join(f"[{x:.4f},{y:.4f}]" for x, y in pts) + "], paths=" + json.dumps(paths).replace(" ", "") + ");")
    out.append("}")
    return "\n".join(out)


if __name__ == "__main__":
    sheet, cord = build()
    b = os.path.join(WIP, "build")
    svg(sheet, os.path.join(b, "preview_sheet.svg")); svg(cord, os.path.join(b, "preview_cord.svg"))
    with open(os.path.join(b, "lace_sheet.scad"), "w") as f:
        f.write("// generated by tools/chantilly3.py\n" + scad_polys("lace_sheet2d", sheet) + "\n" +
                scad_polys("lace_cord2d", cord) + "\n" + scad_polys("lace_outline2d", U(BODY, PICOTS)) + "\n")
    print("sheet %.0f mm2, cord %.0f mm2" % (sheet.area, cord.area))
