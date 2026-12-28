"""Thread-drawn Chantilly lace for the envelope invitation.

Lace is drawn the way lace is made: everything is THREADS (stroked curves);
the space between them is open.
  ground net   honeycomb of 0.45 mm threads, ~2 mm openings (airy, like tulle)
  half-stitch  a finer honeycomb (0.42 mm threads, ~0.9 mm openings) inside petals
  cordonnet    0.75 mm outline threads drawing every petal, leaf and stem
  details      0.5 mm veins, petal centre lines, curls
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


def flower(c, R, n=5, rot=90, fill=None):
    """outlined petals filled with half-stitch, a centre-line in each petal,
    a ringed heart"""
    c = np.array(c); m = Motif()
    heart_r = R * 0.22
    # slim petals that do not overlap, so each keeps an open centre
    pw = R * (0.56 if n <= 5 else 0.46)   # round_petal's real half-width is ~0.63 x this
    pets = [round_petal(c + dirv(rot + k * 360 / n) * heart_r * 0.85, rot + k * 360 / n, R * 0.88, pw) for k in range(n)]
    heart = circ(c, heart_r)
    area = U(*pets, heart)
    m.area.append(area)
    outl = U(*[ring(p, CORD) for p in pets], ring(heart, CORD))
    m.threads.append(outl); m.cord.append(outl)
    if fill is None:
        fill = R >= 6.0          # only large petals carry half-stitch; small ones are open
    for k, p in enumerate(pets):
        a = rot + k * 360 / n
        if fill:
            m.threads.append(honeycomb(p.buffer(-CORD * 0.6), FINE_P, FINE_W, c, a))
        elif R >= 6.5:           # open petal with a centre vein
            m.threads.append(stroke([c + dirv(a) * heart_r, c + dirv(a) * R * 0.8], DETAIL))
    m.threads.append(circ(c, heart_r * 0.45))
    return m


def leaf(base, ang, L, W, veins=4):
    """outline, midrib and paired side veins; open between them"""
    base = np.array(base); m = Motif(); d = dirv(ang)
    poly = petal_poly(base, ang, L, W * 0.68)   # petal_poly's real width is ~0.74 x 2 x this
    m.area.append(poly)
    o = ring(poly, CORD); m.threads.append(o); m.cord.append(o)
    if W >= 3.6:                 # midrib only where both halves stay open
        m.threads.append(stroke([base + d * L * 0.08, base + d * L * 0.88], DETAIL))
    if W < 4.0:
        veins = 0
    for i in range(veins):
        t = 0.22 + 0.62 * i / max(1, veins - 1)
        p = base + d * L * t
        for s in (-1, 1):
            q = p + dirv(ang + s * 42) * W * 0.9
            m.threads.append(stroke([p, q], DETAIL).intersection(poly))
    return m


def bud(base, ang, L=3.6, W=2.2):
    base = np.array(base); m = Motif()
    poly = round_petal(base + dirv(ang) * L * 0.25, ang, L * 0.75, W * 0.5)
    m.area.append(poly)
    o = ring(poly, CORD); m.threads.append(o); m.cord.append(o)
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
    m.threads.append(honeycomb(outer.difference(inner.buffer(0.2)).buffer(-CORD * 0.6), FINE_P, FINE_W, c, 0))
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
ROSE_R = 8.0
corners = [np.array([-X + ROSE_R, ROSE_R]), np.array([X - ROSE_R, ROSE_R])]
GAPS = U(box(-X - 9, y1b, X + 9, y2a), box(-X - 9, y2b, X + 9, y3a))
SCAL_U, SCAL_D = 13.0, 3.6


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


MG = 21.0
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
          circ(STUD, 5.6)).intersection(BODY)     # no card slits: the front stays all lace


# ======================= compositions =======================
def border(r):
    mots = []
    inward = r.ga(90)
    for i, xc in enumerate(r.cx()):
        c = r.gp((xc, 6.9))
        mots.append(flower(c, 4.7, 5, rot=inward + 180 + 36))
    # vine with leaves and buds along the inner part of the band
    xa, xb = (r.Uu * 0.5, r.L - r.Uu * 0.5 + (r.tail * 0.7 if r.tail else 0))
    if xb > xa + 2:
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
    return [flower(c, 5.4, 6, rot=0)], circ(c, ROSE_R, 96), None, (tuple(c), 0)


FC = np.array([0.0, y3a + 12.4])


def flap():
    mots = [rose(FC, 7.8)]
    for s in (-1, 1):
        mots.append(leaf(FC + np.array([s * 6.3, -3.6]), 90 - s * 100, 12.0, 5.2, veins=5))
        mots.append(leaf(FC + np.array([s * 4.8, 4.6]), 90 - s * 48, 7.0, 3.4, veins=3))
        pts = [FC + np.array([s * (7.0 + t), -4.8 + 3.0 * math.sin(t / 30 * math.pi)]) for t in np.arange(0, 30.2, 0.4)]
        mots.append(vine(pts))
        mots.append(flower(pts[-1] + np.array([s * 4.2, 0.6]), 4.3, 5, rot=90))
        for t, up in ((11, 1), (19.5, -1)):
            q = pts[int(t / 0.4)]
            mots.append(leaf(q, (50 if up > 0 else -50) if s > 0 else (130 if up > 0 else 230), 5.0, 2.6, veins=3))
        mots.append(bud(pts[int(15.5 / 0.4)], 90 - s * 12, 3.4, 2.1))
        mots.append(curl(pts[int(24 / 0.4)] + np.array([0, -1.6]), 1.6, 90, 1.1, -s))
    z = P3.intersection(box(-X, y3a + FR, X, y3t))
    for p, d in (((-X, y3a), vL), ((X, y3a), vR)):
        p = np.array(p, float); n0 = np.array([-d[1], d[0]])
        n = n0 if np.dot(n0, np.array([0, y3a + 15]) - p) > 0 else -n0
        a = p + n * LW
        z = z.intersection(Polygon([a - d * 500, a + d * 500, a + d * 500 + n * 500, a - d * 500 + n * 500]))
    return mots, z, None, ((0, 0), 0)


def front():
    z = box(-X + LW, LW, X - LW, y1b - FR)
    mots = []
    for j, y in enumerate(np.arange(LW + 11, y1b - FR - 8, 19.0)):
        for x in np.arange(-X + LW + 14 + (j % 2) * 13, X - LW - 10, 26.0):
            c = np.array([x, y])
            if SOLID.distance(Point(c)) < 8.5:
                continue
            sp = Motif()
            sp.add(flower(c, 4.4, 5, rot=90)).add(vine([c - np.array([0, 3.4]), c - np.array([0, 7.4])], 0.6))
            sp.add(leaf(c - np.array([0, 6.2]), 208, 5.4, 3.3)).add(leaf(c - np.array([0, 6.2]), 332, 5.4, 3.3))
            mots.append(sp)
    return mots, z, None, ((0, 0), 0)


# ======================= assemble =======================
def build():
    threads, cords, lace_zone = [], [], []
    for spec in [border(r) for r in runs] + [corner(c) for c in corners] + [flap(), front()]:
        mots, zone, footing, (org, ang) = spec
        zone = zone.intersection(BODY).difference(SOLID)
        area = U(*[g for m in mots for g in m.area]).intersection(zone)
        th = U(*[g for m in mots for g in m.threads]).intersection(zone)
        cd = U(*[g for m in mots for g in m.cord]).intersection(zone)
        net = honeycomb(zone.difference(area.buffer(-0.05)), NET_P, NET_W, org, ang)
        threads += [th, net]; cords.append(cd)
        if footing is not None:
            f = footing.intersection(BODY).difference(SOLID); threads.append(f); cords.append(f)
        lace_zone.append(zone)
    # the scalloped edge thread and picots
    LZ = U(*lace_zone)
    edge = ring(BODY, EDGE).intersection(LZ.buffer(0.5))
    threads += [edge, PICOTS]; cords.append(edge)
    mat = U(*threads, SOLID)
    # fill openings too small to print
    openings = BODY.difference(mat)
    openings = openings.buffer(-MIN_OPEN, join_style=2).buffer(MIN_OPEN, join_style=2)
    sheet = U(BODY.difference(openings), PICOTS).buffer(0)
    cord = U(*cords).intersection(sheet.buffer(-0.02))
    return sheet, cord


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
