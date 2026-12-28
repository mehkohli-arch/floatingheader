"""Scaled-up Chantilly lace for the envelope invitation (experiment).

Real Chantilly, magnified about 4.5x so its threads become printable:
  ground net ("fond") : hexagonal mesh, 0.5 mm threads, ~2.9 mm openings
  cordonnet (gimp)    : 0.9 mm outline around every petal, leaf and stem
  half-stitch filling : parallel 0.45 mm threads with 0.8 mm gaps inside
                        petals and leaves (leaves get vein-like diagonals)
  edge                : shallow scallops outlined in gimp, with picot loops
The ground net runs straight into the gimp outlines, as in real lace.

Usage: python3 chantilly2.py            -> build/preview_*.svg (+ build/chantilly2.scad)
"""
import json, math, os, re, sys
import numpy as np
from shapely.geometry import Point, Polygon, LineString, MultiLineString, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
WIP = os.path.dirname(HERE)
P = json.loads(re.search(r'PARAMS(\{.*\})', open(os.path.join(WIP, "build", "params.echo")).read()).group(1))

X = P["X"]; y1b, y2a, y2b, y3a, y3t = P["y1b"], P["y2a"], P["y2b"], P["y3a"], P["y3t"]
SC = np.array(P["seal_c"]); SR = P["seal_r"]; LW = P["lace_w"]; FR = P["fold_rim"]

# ---- scaled Chantilly proportions (mm) ----
THREAD = 0.50          # ground net thread
MESH = 3.40            # net pitch (cell centre to centre) -> ~2.9 mm openings
GIMP = 0.90            # cordonnet outline
FILL_T, FILL_S = 0.45, 1.25   # half-stitch threads: width, spacing (0.8 mm gaps)
MIN_HOLE = 0.36        # openings thinner than 2x this are closed up (printability)
SCALLOP_U, SCALLOP_D = 16.0, 4.2


def circ(c, r, res=24):
    return Point(c).buffer(r, resolution=res)


def U(*gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return unary_union(gs) if gs else Polygon()


def dirv(a):
    return np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])


def line(pts, w):
    return LineString(pts).buffer(w / 2, resolution=10, cap_style=1, join_style=1)


def parts(g):
    return list(getattr(g, "geoms", [g])) if not g.is_empty else []


# ================= motif elements =================
# Each element is (shape, fill_angle or None). A motif = list of elements plus
# extra solid lines (stems, midribs). Rendering: each shape gets a GIMP outline;
# its inside gets parallel half-stitch threads at fill_angle (None = open).
class Motif:
    def __init__(self):
        self.els = []      # (shape, angle)
        self.solid = []    # solid gimp lines (stems, ribs, hearts)
        self.open = []     # explicit openings (eyelets)

    def add(self, shape, angle=None):
        self.els.append((shape, angle)); return self

    def line(self, pts, w=GIMP):
        self.solid.append(line(pts, w)); return self

    def merge(self, other):
        self.els += other.els; self.solid += other.solid; self.open += other.open; return self


def petal_shape(c, ang, L, W):
    """teardrop petal from c outward along ang"""
    c = np.array(c)
    tip = c + dirv(ang) * L
    return U(circ(c + dirv(ang) * (L - W / 2), W / 2, 24), Polygon([c + dirv(ang + 90) * W * 0.18, c - dirv(ang + 90) * W * 0.18, tip])).convex_hull


def leaf_shape(base, ang, L, W):
    base = np.array(base)
    r = (L * L / 4 + W * W / 4) / W
    mid = base + dirv(ang) * L / 2
    nrm = dirv(ang + 90)
    return circ(mid + nrm * (r - W / 2), r, 64).intersection(circ(mid - nrm * (r - W / 2), r, 64))


def flower(c, r, n=5, a0=90):
    """Chantilly flower: n round petals (half-stitch, threads across each petal)
    around an outlined heart with an eyelet"""
    c = np.array(c); m = Motif()
    for k in range(n):
        a = a0 + k * 360 / n
        m.add(circ(c + dirv(a) * 0.56 * r, 0.44 * r, 32), a + 90)
    heart = circ(c, 0.30 * r, 24)
    m.solid.append(heart.difference(heart.buffer(-GIMP)))
    m.solid.append(heart.buffer(-GIMP).difference(circ(c, 0.45, 16)) if r > 3.2 else heart)
    if r > 3.2:
        m.open.append(circ(c, 0.45, 16))
    return m


def leaf(base, ang, L, W, rib=True):
    """leaf: gimp outline, a midrib, half-stitch veins at 45 degrees on each side"""
    base = np.array(base); m = Motif()
    s = leaf_shape(base, ang, L, W)
    if rib and W >= 3.0:
        half_a = s.intersection(Polygon([base, base + dirv(ang) * L, base + dirv(ang) * L + dirv(ang + 90) * L, base + dirv(ang + 90) * L]))
        half_b = s.difference(half_a)
        m.add(half_a, ang + 45).add(half_b, ang - 45)
        m.line([base + dirv(ang) * 0.3, base + dirv(ang) * (L - 0.6)], 0.6)
    else:
        m.add(s, ang + 35)
    return m


def bud(base, ang, L=4.0, W=2.6):
    base = np.array(base); m = Motif()
    m.add(petal_shape(base, ang, L, W), ang)
    return m


def rose(c, R):
    """open rose: 5 outer petals, 5 inner petals offset, spiral heart"""
    c = np.array(c); m = Motif()
    for k in range(5):
        a = 90 + k * 72
        m.add(circ(c + dirv(a) * 0.56 * R, 0.46 * R, 40), a + 90)
    for k in range(5):
        a = 126 + k * 72
        m.add(circ(c + dirv(a) * 0.28 * R, 0.27 * R, 32), a)
    sp = [c + dirv(t * 57.3 + 90) * (0.05 * R + 0.025 * R * t) for t in np.arange(0, 6.3, 0.15)]
    m.solid.append(U(circ(c, 0.17 * R, 24).difference(circ(c, 0.17 * R - GIMP, 24)), line(sp, 0.6)))
    return m


def stem(pts, w=GIMP):
    m = Motif(); m.line(pts, w); return m


def render(motifs, clip=None):
    """-> (solid, holes): solid = all gimps, threads and lines; holes = openings
    inside the motifs. Every motif area is also returned as `area`."""
    els = [e for m in motifs for e in m.els]
    shapes = [s if clip is None else s.intersection(clip) for s, a in els]
    area = U(*shapes, *[g for m in motifs for g in m.solid])
    gimps = U(*[s.difference(s.buffer(-GIMP)) for s in shapes], *[g for m in motifs for g in m.solid])
    holes = []
    for (s, a), sc in zip(els, shapes):
        inner = sc.buffer(-GIMP)
        if inner.is_empty:
            continue
        inner = inner.difference(gimps)          # other petals' outlines cross it
        if a is not None:
            # parallel threads across the inside
            cx, cy = sc.centroid.x, sc.centroid.y
            d = dirv(a); nrm = dirv(a + 90)
            ext = 40
            ths = [line([np.array([cx, cy]) + nrm * o - d * ext, np.array([cx, cy]) + nrm * o + d * ext], FILL_T)
                   for o in np.arange(-ext, ext, FILL_S)]
            inner = inner.difference(U(*ths))
        holes.append(inner)
    H = U(*holes, *[g for m in motifs for g in m.open])
    H = H.buffer(-MIN_HOLE).buffer(MIN_HOLE)       # no slivers
    return area, H


# ================= ground net =================
def net_holes(region, origin=(0, 0), ang=0):
    """hexagonal mesh openings filling `region` (threads THREAD wide)"""
    if region.is_empty:
        return Polygon()
    x0, y0, x1, y1 = region.buffer(MESH * 2).bounds
    cr = (MESH - THREAD) / math.sqrt(3)        # opening circumradius (flat-to-flat = MESH - THREAD)
    hexes = []
    dy = MESH * math.sqrt(3) / 2
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    span = max(x1 - x0, y1 - y0) * 1.5
    cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
    j = -int(span / dy)
    while j * dy < span:
        i = -int(span / MESH)
        while i * MESH < span:
            lx = i * MESH + (j % 2) * MESH / 2; ly = j * dy
            gx = origin[0] + lx * ca - ly * sa; gy = origin[1] + lx * sa + ly * ca
            if x0 <= gx <= x1 and y0 <= gy <= y1:
                hexes.append(Polygon([(gx + cr * math.cos(math.radians(90 + ang + 60 * k)),
                                       gy + cr * math.sin(math.radians(90 + ang + 60 * k))) for k in range(6)]))
            i += 1
        j += 1
    H = U(*hexes).intersection(region)
    return H.buffer(-MIN_HOLE).buffer(MIN_HOLE)


# ================= page geometry =================
P1 = box(-X, 0, X, y1b); P2 = box(-X, y2a, X, y2b)
P3 = U(box(-X, y3a, X, y3a + 0.01), circ(SC, SR, 64)).convex_hull
vL, vR = np.array(P["vdirL"]), np.array(P["vdirR"]); tL, tR = np.array(P["vtanL"]), np.array(P["vtanR"])
ROSE_R = 8.0
corners = [np.array([-X + ROSE_R, ROSE_R]), np.array([X - ROSE_R, ROSE_R])]
KEEP = U(box(-X - 5, -5, X + 5, y1b - FR - 0.3), box(-X - 5, y2a + FR + 0.3, X + 5, y2b - FR - 0.3),
         box(-X - 5, y3a + FR + 0.3, X + 5, y3t + 5)).difference(circ(SC, SR + 2.6, 64))
GAPS = U(box(-X - 9, y1b, X + 9, y2a), box(-X - 9, y2b, X + 9, y3a))


class Run:
    def __init__(self, p, q, m0, m1, inside, tail=0.0):
        p, q = np.array(p, float), np.array(q, float)
        self.u = (q - p) / np.linalg.norm(q - p)
        n0 = np.array([-self.u[1], self.u[0]])
        self.n = n0 if np.dot(n0, np.array(inside) - p) > 0 else -n0
        self.o = p + self.u * m0
        self.L = np.linalg.norm(q - p) - m0 - m1
        self.tail = tail; self.s0 = m0 == 0; self.s1 = m1 == 0
        self.k = max(1, round(self.L / SCALLOP_U)); self.Uu = self.L / self.k
        self.R = ((self.Uu / 2) ** 2 + SCALLOP_D ** 2) / (2 * SCALLOP_D)   # scallop arc radius

    def g(self, geom):
        u, n, o = self.u, self.n, self.o
        return affinity.affine_transform(geom, [u[0], n[0], u[1], n[1], o[0], o[1]])

    def gp(self, p):
        return self.o + self.u * p[0] + self.n * p[1]

    def ga(self, a):          # local angle -> page angle
        v = self.u * math.cos(math.radians(a)) + self.n * math.sin(math.radians(a))
        return math.degrees(math.atan2(v[1], v[0]))

    def centres(self):
        return [self.Uu * (k + 0.5) for k in range(self.k)]


def med_gap():
    return 20.0


runs = [Run((-X, 0), (X, 0), 2 * ROSE_R, 2 * ROSE_R, (0, 30)),
        Run((-X, 0), (-X, y1b), 2 * ROSE_R, 0, (0, 40)), Run((X, 0), (X, y1b), 2 * ROSE_R, 0, (0, 40)),
        Run((-X, y2a), (-X, y2b), 0, 0, (0, y2a + 40)), Run((X, y2a), (X, y2b), 0, 0, (0, y2a + 40)),
        Run((-X, y3a), tL, 0, med_gap(), (0, y3a + 15), tail=med_gap()),
        Run((X, y3a), tR, 0, med_gap(), (0, y3a + 15), tail=med_gap())]


def outline():
    strips, scal, picots = [], [], []
    for r in runs:
        x0 = 0 if not r.s0 else r.Uu / 2
        x1 = r.L + r.tail if r.tail else (r.L - r.Uu / 2 if r.s1 else r.L)
        strips.append(r.g(box(x0 - 0.01, -3, x1 + 0.01, SCALLOP_D)))
        for xc in r.centres():
            scal.append(r.g(circ((xc, r.R), r.R, 96)))
            # picot loops along the scallop
            for t in np.linspace(-0.42, 0.42, 7):
                a = 270 + math.degrees(math.asin(t * r.Uu / r.R))
                pc = np.array([xc, r.R]) + (r.R + 0.55) * dirv(a)
                picots.append((r.g(circ(pc, 0.9, 16)), r.g(circ(pc, 0.4, 12))))
    for c in corners:
        sx = -1 if c[0] < 0 else 1
        strips.append(box(c[0] - ROSE_R, -1, c[0] + ROSE_R, SCALLOP_D + 0.5))
        strips.append(box(X - SCALLOP_D - 0.5, -1, X + 1, 2 * ROSE_R) if sx > 0 else box(-X - 1, -1, -X + SCALLOP_D + 0.5, 2 * ROSE_R))
        scal.append(circ(c, ROSE_R, 64))
        for a in range(0, 360, 24):
            pc = c + (ROSE_R + 0.55) * dirv(a)
            if (pc[1] < 1.5 or abs(pc[0]) > X - 1.5):
                picots.append((circ(pc, 0.9, 16), circ(pc, 0.4, 12)))
    clip = U(*[p.buffer(2, join_style=2) for p in (P1, P2, P3)]).difference(GAPS)
    base = U(P1, P2, P3).difference(U(*strips))
    out = U(base, U(*scal).intersection(clip), circ(SC, SR, 96))
    loops = U(*[a for a, b in picots]).intersection(clip).difference(out.buffer(-0.2))
    loop_holes = U(*[b for a, b in picots])
    return out, U(out, loops), loop_holes


OUT_BODY, OUT, PICOT_HOLES = outline()


# ================= compositions =================
def border(r):
    """scallop flowers + a trailing stem with leaves and buds, in run frame"""
    mots = []
    a_in = r.ga(90)
    stem_y = 12.6
    for xc in r.centres():
        c = r.gp((xc, 6.6))
        mots.append(flower(c, 5.2, 5, a0=a_in - 90 + 180 + 36))
    xs = np.arange(r.Uu * 0.5, r.L - r.Uu * 0.5 + (r.tail * 0.6 if r.tail else 0) + 1e-6, 0.5)
    if len(xs) > 2:
        pts = [r.gp((x, stem_y + 0.9 * math.sin(2 * math.pi * (x - r.Uu * 0.5) / r.Uu))) for x in xs]
        mots.append(stem(pts, 0.8))
    for k in range(1, r.k if not r.tail else r.k + 1):
        x = r.Uu * k
        if x > xs[-1] if len(xs) else True:
            continue
        p = r.gp((x, stem_y))
        mots.append(leaf(p, r.ga(-90 - 38), 6.4, 2.9, rib=False))
        mots.append(leaf(p, r.ga(-90 + 38), 6.4, 2.9, rib=False))
        mots.append(bud(p, r.ga(90), 2.6, 1.9))
    zone = r.g(box(0, -3, r.L + r.tail, LW - 1.2)).intersection(OUT_BODY.buffer(-GIMP)).intersection(KEEP)
    return mots, zone


def corner(c):
    return [flower(c, 4.6, 6, a0=0)], circ(c, ROSE_R - GIMP, 64)


FC = np.array([0.0, y3a + 12.6])


def flap():
    mots = [rose(FC, 8.0)]
    for s in (-1, 1):
        mots.append(leaf(FC + np.array([s * 6.8, -3.4]), 90 - s * 102, 13.0, 5.0))
        pts = [FC + np.array([s * (7.5 + t), -5.0 + 3.2 * math.sin(t / 30 * math.pi)]) for t in np.arange(0, 30.5, 0.5)]
        mots.append(stem(pts, 0.8))
        mots.append(flower(pts[-1] + np.array([s * 3.8, 0.8]), 4.4, 5, a0=90))
        for t, up in ((11, 1), (20, -1)):
            q = pts[int(t / 0.5)]
            mots.append(leaf(q, (48 if up > 0 else -48) if s > 0 else (132 if up > 0 else 228), 6.0, 2.8, rib=False))
        mots.append(bud(pts[int(15.5 / 0.5)], 90 - s * 15, 3.4, 2.3))
    z = P3.intersection(box(-X, y3a + FR + 0.8, X, y3t))
    for p, d in (((-X, y3a), vL), ((X, y3a), vR)):
        p = np.array(p, float); n0 = np.array([-d[1], d[0]])
        n = n0 if np.dot(n0, np.array([0, y3a + 15]) - p) > 0 else -n0
        a = p + n * (LW - 1.2)
        z = z.intersection(Polygon([a - d * 500, a + d * 500, a + d * 500 + n * 500, a - d * 500 + n * 500]))
    z = z.difference(circ(SC, SR + 2.6, 64))
    return mots, z


SLITS = []
for sx in (-1, 1):
    for sy_ in (-1, 1):
        c = np.array([sx * P["insert_w"] / 2, P["insert_cy"] + sy_ * P["insert_h"] / 2])
        SLITS.append((c + np.array([-sx * (P["slit_d"] + 1.6), 0]), c + np.array([0, -sy_ * (P["slit_d"] + 1.6)]), c))
STUD = np.array(P["stud_c"])


def front():
    z = box(-X + LW - 1.2, LW - 1.2, X - LW + 1.2, y1b - FR - 0.3)
    pads = U(*[line([a, b], 4.0) for a, b, c in SLITS], circ(STUD, 6.0))
    mots = []
    for j, y in enumerate(np.arange(LW + 9, y1b - 9, 19.0)):
        for x in np.arange(-X + 32 + (j % 2) * 12, X - 28, 24.0):
            c = np.array([x, y])
            if pads.distance(Point(c)) < 7:
                continue
            m = flower(c, 3.4, 5, a0=90)
            mots += [m, stem([c - np.array([0, 2.6]), c - np.array([0, 6.0])], 0.7),
                     leaf(c - np.array([0, 5.2]), 205, 5.0, 2.5, rib=False), leaf(c - np.array([0, 5.2]), 335, 5.0, 2.5, rib=False)]
    return mots, z, pads


# ================= assemble =================
def build():
    solid_areas, holes, cords = [], [], []
    def take(mots, zone, net_origin=(0, 0), net_ang=0):
        area, H = render(mots, clip=zone.buffer(GIMP))
        area = area.intersection(zone.buffer(GIMP))
        holes.append(H.intersection(area))
        holes.append(net_holes(zone.difference(area.buffer(0.01)), net_origin, net_ang))
        cords.append(area.difference(area.buffer(-0.55)))
        solid_areas.append(area)
    for r in runs:
        mots, zone = border(r)
        take(mots, zone, r.o, math.degrees(math.atan2(r.u[1], r.u[0])))
    for c in corners:
        mots, zone = corner(c)
        take(mots, zone.intersection(OUT_BODY))
    mots, zone = flap(); take(mots, zone)
    mots, zone, pads = front(); take(mots, zone.difference(pads))
    for a, b, c in SLITS:
        holes.append(line([a, b], 0.9))
    H = U(*holes, PICOT_HOLES)
    sheet = OUT.difference(H).buffer(0)
    edge = OUT_BODY.difference(OUT_BODY.buffer(-0.6)).intersection(KEEP.buffer(2))
    cord = U(*cords, edge).intersection(sheet.buffer(-0.02))
    return sheet, cord


def svg(geom, path):
    polys = parts(geom)
    d = []
    for pg in polys:
        for rg in [pg.exterior] + list(pg.interiors):
            cs = list(rg.coords)
            d.append("M " + " L ".join(f"{x:.3f},{-y:.3f}" for x, y in cs) + " Z")
    open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg"><path d="{" ".join(d)}"/></svg>')


if __name__ == "__main__":
    sheet, cord = build()
    b = os.path.join(WIP, "build"); os.makedirs(b, exist_ok=True)
    svg(sheet, os.path.join(b, "preview_sheet.svg")); svg(cord, os.path.join(b, "preview_cord.svg"))
    print("sheet area %.0f mm2 (of %.0f), cord %.0f mm2" % (sheet.area, OUT.area, cord.area))
