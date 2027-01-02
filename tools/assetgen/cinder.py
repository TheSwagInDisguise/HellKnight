"""Cinder Halls kit: scorched basalt masonry, iron, lava. Pieces sit on z = 0; walls face -Y with their base on y = 0."""
import math
import numpy as np
from lib import *

H = 3.46          # wall height (150 units, corrected for the 30 degree camera)


def slab_layout(rng, n=2.56):
    """Splits a square into irregular rectangular flagstones."""
    out = []
    def cut(x0, y0, x1, y1, d):
        w, h = x1 - x0, y1 - y0
        if (d > 1 and max(w, h) < .98) or max(w, h) < .7:
            out.append((x0, y0, x1, y1))
            return
        t = rng.uniform(.38, .62)
        if w > h:
            cut(x0, y0, x0 + w * t, y1, d + 1); cut(x0 + w * t, y0, x1, y1, d + 1)
        else:
            cut(x0, y0, x1, y0 + h * t, d + 1); cut(x0, y0 + h * t, x1, y1, d + 1)
    cut(-n / 2, -n / 2, n / 2, n / 2, 0)
    return out


def shatter(rng, rect, cuts=3, gap=.011):
    """Breaks a rectangle along a few crooked lines; returns the pieces, pulled slightly apart."""
    x0, y0, x1, y1 = rect
    polys = [[np.array(p, float) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]]
    for _ in range(cuts):
        k = max(range(len(polys)), key=lambda i: np.ptp([p[0] for p in polys[i]]) * np.ptp([p[1] for p in polys[i]]))
        P = polys.pop(k)
        c = np.mean(P, 0) + np.array([rng.uniform(-.10, .10), rng.uniform(-.10, .10)])
        a = rng.uniform(0, math.pi)
        n = np.array([math.cos(a), math.sin(a)])
        for s in (1, -1):
            out = []
            for p, q in zip(P, P[1:] + P[:1]):
                dp, dq = s * (p - c) @ n, s * (q - c) @ n
                if dp >= 0:
                    out.append(p)
                if dp * dq < 0:
                    out.append(p + (q - p) * dp / (dp - dq))
            if len(out) > 2:
                polys.append(out)
    res = []
    for P in polys:
        c = np.mean(P, 0)
        res.append([tuple(p + (c - p) * min(.4, gap / max(.03, np.linalg.norm(c - p)))) for p in P])
    return res


def floor(seed, n=2.56, kind='plain', grid=0):
    """A paving tile covering 2x2 cells, or a single cell (n=CELL) beside pools and pits.

    kind: plain, crack (broken through), worn (trodden smooth), wet (standing water), trim (a laid border along +Y),
    corner (borders along +Y and +X) or bare (an empty bed for an emblem). grid > 0 lays that many big square slabs a side instead of crazy paving."""
    m = Mesh(seed)
    r, h = m.rng, n / 2
    m.stone((-h, -h, -.30), (h, h, -.040 if kind == 'worn' else -.055), 'mortar', .01, 0, cuts=0)
    top = side = h
    if kind in ('trim', 'corner'):
        top = h - .50
        m.slab([(-h + .008, top + .012), (h - .008, top + .012), (h - .008, top + .060), (-h + .008, top + .060)], .004, 'inlay', round_=.008, chip=0)
        k = 5
        for i in range(k):
            a = -h + n * i / k
            m.slab([(a + .012, top + .074), (a + n / k - .012, top + .074), (a + n / k - .012, h - .012), (a + .012, h - .012)], r.uniform(-.002, .008), 'trimstone')
    if kind == 'corner':
        side = top
        m.slab([(top + .012, -h + .008), (top + .060, -h + .008), (top + .060, top), (top + .012, top)], .004, 'inlay', round_=.008, chip=0)
        k, n2 = 4, n - .50
        for i in range(k):
            a = -h + n2 * i / k
            m.slab([(top + .074, a + .012), (h - .012, a + .012), (h - .012, a + n2 / k - .012), (top + .074, a + n2 / k - .012)], r.uniform(-.002, .008), 'trimstone')
    if kind == 'bare':
        return m
    if grid:
        s = n / grid
        rects = [(-h + s * i, -h + s * j, min(side, -h + s * (i + 1)), min(top, -h + s * (j + 1))) for i in range(grid) for j in range(grid) if -h + s * j < top - .2]
    else:
        rects = [(a, b, min(c, side), min(d, top)) for a, b, c, d in slab_layout(r, n) if b < top - .12 and a < side - .12]
    broken = set(r.sample(range(len(rects)), max(1, len(rects) // 2))) if kind == 'crack' else ()
    for i, (x0, y0, x1, y1) in enumerate(rects):
        g = r.uniform(.010, .020)
        mat = {'worn': 'flagworn', 'wet': 'flagwet'}.get(kind) or r.choice(['flag', 'flag', 'flaglt'])
        z = r.uniform(-.014, .004)
        if i in broken:
            for p in shatter(r, (x0 + g, y0 + g, x1 - g, y1 - g), 4):
                m.slab(p, z - r.uniform(0, .022), mat, round_=.014, chip=.010)
        else:
            m.slab([(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)], -.008 if kind == 'wet' else z, mat, round_=.030 if kind == 'worn' else .022)
    return m


def round_bed(m, R, mat='flag', n=12):
    """Curved slabs round a centre, and plain ones out to the corners of a 2x2 tile."""
    h = 1.28
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n + .012, 2 * math.pi * (k + 1) / n - .012
        arc = [a0 + (a1 - a0) * i / 3 for i in range(4)]
        edge = []
        for a in sorted(arc + [c for c in (math.pi * (q + .5) / 2 for q in range(4)) if arc[0] < c < arc[-1]]):
            f = min(h / max(1e-6, abs(math.cos(a))), h / max(1e-6, abs(math.sin(a)))) - .012
            edge.append((f * math.cos(a), f * math.sin(a)))
        m.slab([(R * math.cos(a), R * math.sin(a)) for a in reversed(arc)] + edge, m.rng.uniform(-.010, .002), mat)


def emblem():
    """An iron sun of furnace tongues, set flush in the paving. One or two to a room at most."""
    m = floor(24, kind='bare')
    round_bed(m, 1.02)
    m.slab([(.96 * math.cos(a), .96 * math.sin(a)) for a in np.linspace(0, 6.2832, 32, endpoint=False)], -.012, 'flagworn')
    for R, w in ((.985, .018), (.34, .014)):
        m.ring_cord([(R * math.cos(a), R * math.sin(a), -.006) for a in np.linspace(0, 6.2832, 44, endpoint=False)], w, 'inlay', seg=5)
    for k in range(12):
        a = k * math.pi / 6
        L = .88 if k % 2 == 0 else .62
        c, t = v3(math.cos(a), math.sin(a), 0), v3(-math.sin(a), math.cos(a), 0)
        p = [c * .38 + t * .07, c * (.38 + (L - .38) * .5) + t * .085, c * L + t * .05, c * (.38 + (L - .38) * .55) - t * .015, c * .38 - t * .07]
        m.slab([(q[0], q[1]) for q in reversed(p)], -.002, 'inlay', drop=.05, round_=.010, chip=0)
    m.slab([(.27 * math.cos(a), .27 * math.sin(a)) for a in np.linspace(0, 6.2832, 20, endpoint=False)], .002, 'inlay', drop=.05, round_=.014, chip=0)
    return m


def courses(m, x0, x1, z0, z1, y0, y1, row=.40, mat=('basalt', 'basalt', 'basaltlt')):
    z, k = z0, 0
    while z < z1 - .02:
        h = min(m.rng.uniform(row * .85, row * 1.15), z1 - z)
        if z1 - z - h < row * .4:
            h = z1 - z
        n = 2 if k % 2 else 3
        cuts = sorted([x0] + [x0 + (x1 - x0) * (i + m.rng.uniform(-.15, .15)) / n for i in range(1, n)] + [x1])
        for a, b in zip(cuts, cuts[1:]):
            m.stone((a + .006, y0 + m.rng.uniform(-.035, .02), z + .006), (b - .006, y1, z + h - .006), m.rng.choice(mat), .026, .008, cuts=1)
        z += h
        k += 1


def clip(poly, inside):
    """Cuts a polygon by half planes given as (nx, ny, d): keeps nx*x + ny*y <= d."""
    for nx, ny, d in inside:
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = nx * p[0] + ny * p[1] - d, nx * q[0] + ny * q[1] - d
            if a <= 0:
                out.append(p)
            if a * b < 0:
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def lancet(m):
    """Leaded glass: dim diamonds in a dark lattice, a bright lozenge up the middle and a round eye under the point."""
    m.stone((-.37, .13, .98), (.37, .24, 2.72), 'mortar', .004, 0, cuts=0)
    edge = [(1, 0, .35), (-1, 0, .35), (0, -1, -1.02), (.80, .60, 1.70), (-.80, .60, 1.70)]      # the last two follow the pointed head
    w, h = .116, .175
    for j in range(-1, 12):
        for i in range(-4, 5):
            x, z = i * w, 1.02 + j * h
            if (i + j) % 2:
                continue
            if math.hypot(x, (z - 2.20)) < .20:
                continue
            g = .88
            p = clip([(x - w * g, z), (x, z - h * g), (x + w * g, z), (x, z + h * g)], edge)
            if not p or max(a for a, _ in p) - min(a for a, _ in p) < .03:
                continue
            mat = 'panehot' if i == 0 and j % 2 == 0 else ('pane' if abs(i) % 2 == 0 else 'panedim')
            n = len(p)
            V = [v3(a, .078, b) for a, b in p] + [v3(a, .12, b) for a, b in p]
            m.add(V, [list(range(n)), [n + k for k in reversed(range(n))]] + [[k, k + n, (k + 1) % n + n, (k + 1) % n] for k in range(n)], mat, smooth=False)
    c = v3(0, .078, 2.20)
    for k in range(6):
        a0, a1 = k * math.pi / 3 + .07, (k + 1) * math.pi / 3 - .07
        ring = [c + v3(r * math.cos(a), 0, r * math.sin(a)) for r, aa in ((.062, (a0, a1)), (.150, (a1, (a0 + a1) / 2, a0))) for a in aa]
        m.add(ring + [v + v3(0, .03, 0) for v in ring], [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]] + [[q, q + 5, (q + 1) % 5 + 5, (q + 1) % 5] for q in range(5)], 'pane', smooth=False)
    m.ball(c, (.045, .02, .045), 'panehot', seg=10, rows=5)
    m.ring_cord([c + v3(.172 * math.cos(a), -.01, .172 * math.sin(a)) for a in np.linspace(0, 6.2832, 22, endpoint=False)], .014, 'iron', seg=5)


def wall(seed, kind='plain'):
    m = Mesh(seed)
    L = CELL / 2
    m.stone((-L, .10, 0), (L, .5, H - .1), 'mortar', .005, 0, cuts=0)
    m.stone((-L, -.10, 0), (L, .3, .30), 'basaltlt', .04, .006)
    m.stone((-L, -.06, .30), (L, .3, .40), 'basalt', .03, .005)
    if kind == 'arch':
        courses(m, -L, L, .40, 1.0, .06, .32)
        lancet(m)
        for s in (-1, 1):
            m.stone((min(s * .36, s * L), .02, 1.0), (max(s * .36, s * L), .32, 1.52), 'basalt', .025, .007)
            m.stone((min(s * .38, s * L), .03, 1.53), (max(s * .38, s * L), .32, 2.08), 'basaltlt', .025, .007)
            for i in range(5):      # voussoirs of the pointed arch
                a0, a1 = math.radians(i * 12.5), math.radians((i + 1) * 12.5)
                c = v3(-s * .36, 0, 2.08)
                R = .74
                p = c + v3(s * R * math.cos((a0 + a1) / 2), .02, R * math.sin((a0 + a1) / 2))
                q = v3(s * math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2))
                t = v3(-q[2], 0, q[0])
                V = [p + q * u * .085 + t * w * .076 + v3(0, y, 0) for y in (-.10, .2) for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                m.add(V, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], 'basaltlt', smooth=False)
        for s in (-1, 1):       # spandrels: solid stone from the arch line out to the edge
            for i in range(6):
                a0, a1 = math.radians(i * 10), math.radians((i + 1) * 10)
                x0, x1 = -.36 + .74 * math.cos(a0), max(0, -.36 + .74 * math.cos(a1))
                z0, z1 = 2.08 + .74 * math.sin(a0), 2.08 + .74 * math.sin(a1)
                V = [v3(s * x, y, z) for y in (.05, .3) for x, z in ((x0, z0), (L, z0), (L, z1), (x1, z1))]
                m.add(V, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], 'basalt', smooth=False)
        for z0, z1, x in ((2.08, 2.45, .46), (2.45, 2.80, .30)):
            for s in (-1, 1):
                m.stone((min(s * x, s * L), .08, z0), (max(s * x, s * L), .32, z1), 'basalt', .025, .007)
        m.stone((-.10, -.12, 2.66), (.10, .25, 2.90), 'basaltlt', .025, .004)      # keystone
        for x in (-.20, .20):
            m.tube([(x, .05, 1.0), (x, .05, 2.08 + math.sqrt(.74 ** 2 - (abs(x) + .36) ** 2))], .020, 'iron', seg=6)
        m.tube([(-.36, .04, 1.5), (.36, .04, 1.5)], .018, 'iron', seg=6)
        courses(m, -L, L, 2.80, H - .34, .04, .32, .3)
    elif kind == 'pilaster':
        courses(m, -L, L, .40, H - .34, .08, .32)
        for z0, z1, r, p in ((0, .42, .27, .24), (.42, .52, .235, .20), (.52, 2.70, .19, .15), (2.70, 2.80, .235, .20), (2.80, 3.0, .27, .24), (3.0, H - .3, .30, .28)):
            if z1 - z0 > 1:
                k = 3
                for i in range(k):
                    m.stone((-r, -p, z0 + (z1 - z0) * i / k + .004), (r, .3, z0 + (z1 - z0) * (i + 1) / k - .004), 'basaltlt', .03, .006)
            else:
                m.stone((-r, -p, z0), (r, .3, z1), 'basaltlt', .03, .005)
        # horned skull boss
        m.ball((0, -.22, 2.36), (.105, .10, .125), 'bone', seg=14, rows=9)
        m.ball((0, -.27, 2.24), (.062, .06, .06), 'bone', seg=12, rows=6)
        for s in (-1, 1):
            m.ball((s * .042, -.312, 2.365), (.028, .018, .030), 'mortar', seg=8, rows=5)
            m.tube([(s * .08, -.22, 2.44), (s * .17, -.24, 2.50), (s * .22, -.25, 2.62)], [.03, .022, .004], 'horn', seg=8)
    else:
        courses(m, -L, L, .40, H - .34, .02, .32)
    # Cornice
    m.stone((-L, -.10, H - .34), (L, .36, H - .22), 'basaltlt', .03, .005)
    for x in (-.32, .32):
        m.stone((x - .31, -.16, H - .22), (x + .31, .40, H - .02), 'basalt', .035, .007)
    return m


def sconce():
    m = Mesh(4)
    m.stone((-.09, -.03, 1.70), (.09, .05, 2.05), 'iron', .02, .002, cuts=0)
    m.tube([(0, 0, 1.78), (0, -.14, 1.76), (0, -.24, 1.86)], [.022, .022, .022], 'iron', seg=8)
    m.loft([((0, -.24, z), (1, 0, 0), (0, 1, 0), r, r) for z, r in ((1.86, .05), (1.92, .10), (2.02, .125), (2.03, .11), (1.98, .09))], 'iron', seg=12)
    for k in range(6):
        a = k * math.pi / 3
        m.tube([(.12 * math.cos(a), -.24 + .12 * math.sin(a), 2.0), (.145 * math.cos(a), -.24 + .145 * math.sin(a), 2.12)], [.014, .003], 'iron', seg=6)
    m.ball((0, -.24, 2.0), (.09, .09, .04), 'coal', seg=10, rows=5)
    return m


def flame(h=.36, r=.085, seed=8):
    """Overlapping licks that curl off-axis, so the fire has a ragged silhouette from any side."""
    m = Mesh(seed)
    for k in range(7):
        a = k * 2.4
        o = 0 if k == 0 else r * m.rng.uniform(.35, .75)
        s = 1 if k == 0 else m.rng.uniform(.45, .82)
        d, t = v3(math.cos(a), math.sin(a), 0), v3(-math.sin(a), math.cos(a), 0)
        w = r * (.62 if k == 0 else .42)
        p = [d * o, d * o * 1.25 + v3(0, 0, h * .16 * s), d * o * .9 + t * r * .22 + v3(0, 0, h * .42 * s),
             d * o * .8 - t * r * .20 + v3(0, 0, h * .70 * s), d * o * 1.1 + t * r * .16 + v3(0, 0, h * s)]
        m.tube(p, [w * .6, w, w * .72, w * .34, .003], 'flame', seg=8)
    return m


def pillar():
    m = Mesh(11)
    X, Y = v3(1, 0, 0), v3(0, 1, 0)
    m.stone((-.52, -.52, 0), (.52, .52, .20), 'basalt', .04, .008)
    m.stone((-.45, -.45, .20), (.45, .45, .34), 'basaltlt', .04, .006)
    z = .34
    for i in range(4):
        h = .43
        r = .335 - .006 * i
        rings = []
        for t, k in ((0, .93), (.05, 1), (.95, 1), (1, .93)):
            rings.append((v3(0, 0, z + h * t), X, Y, r * k, r * k, 3.2))
        m.loft(rings, ['basalt', 'basaltlt'][i % 2], seg=24)
        z += h
    for z0, z1, r in ((z, z + .10, .40), (z + .10, z + .26, .46), (z + .26, z + .40, .40)):
        m.stone((-r, -r, z0), (r, r, z1), 'basaltlt', .035, .007)
    m.loft([(v3(0, 0, .78 + dz), X, Y, r, r, 3.2) for dz, r in ((0, .335), (.01, .362), (.09, .362), (.10, .335))], 'iron', seg=24)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        m.ball((.35 * math.cos(a) * 1.0, .35 * math.sin(a) * 1.0, .83), .035, 'iron', seg=8, rows=5)
    return m


def block():
    m = Mesh(12)
    L, T = CELL / 2, 1.76
    m.stone((-L, -L, 0), (L, L, .22), 'basalt', .04, .007)
    k = 0
    for z0, z1 in ((.22, .67), (.67, 1.12), (1.12, 1.54)):
        o = .10 if k % 2 else -.12
        for sx in (0, 1):
            for sy in (0, 1):
                x = (-L + .04, o - .005) if sx == 0 else (o + .005, L - .04)
                y = (-L + .04, -o - .005) if sy == 0 else (-o + .005, L - .04)
                m.stone((x[0], y[0], z0 + .005), (x[1], y[1], z1 - .005), m.rng.choice(['basalt', 'basaltlt']), .032, .009)
        k += 1
    m.stone((-L, -L, 1.54), (L, L, T), 'basaltlt', .045, .008, cuts=3)
    return m


def lava(cells):
    """cells: set of (cx, cy). A sunken molten pool with a broken stone kerb."""
    m = Mesh(13)
    for cx, cy in cells:
        n = 6
        base = len(m.V)
        V = [v3(cx - CELL / 2 + CELL * i / n, cy - CELL / 2 + CELL * j / n, -.07 + .02 * math.sin(3 * (cx + CELL * i / n)) * math.cos(2.3 * (cy + CELL * j / n))) for j in range(n + 1) for i in range(n + 1)]
        F = [[j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i] for j in range(n) for i in range(n)]
        m.add(V, F, 'lava')
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if any(abs(cx + dx * CELL - a) < .01 and abs(cy + dy * CELL - b) < .01 for a, b in cells):
                continue
            t = -CELL / 2
            while t < CELL / 2 - .05:
                w = min(m.rng.uniform(.26, .46), CELL / 2 - t)
                a = v3(cx, cy, 0) + v3(dx, dy, 0) * (CELL / 2 - .02) + v3(-dy, dx, 0) * t
                b = a + v3(-dy, dx, 0) * w
                e = v3(abs(dx), abs(dy), 0) * m.rng.uniform(.07, .11)
                lo, hi = np.minimum(a, b) - e, np.maximum(a, b) + e
                lo[2], hi[2] = -.2, m.rng.uniform(.03, .075)
                m.stone(lo + .006, hi - .006, m.rng.choice(['basalt', 'basaltlt']), .028, .012)
                t += w
    return m


def brazier():
    m = Mesh(14)
    for k in range(3):
        a = k * 2 * math.pi / 3 + .3
        c, s = math.cos(a), math.sin(a)
        m.tube([(.36 * c, .36 * s, .0), (.22 * c, .22 * s, .35), (.17 * c, .17 * s, .7), (.30 * c, .30 * s, 1.02)], [.030, .026, .026, .030], 'iron', seg=8)
        m.ball((.37 * c, .37 * s, .03), .05, 'iron', seg=8, rows=5)
    m.ring_cord([(.20 * math.cos(a), .20 * math.sin(a), .55) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .018, 'iron')
    m.loft([((0, 0, z), (1, 0, 0), (0, 1, 0), r, r) for z, r in ((.88, .10), (.93, .25), (1.05, .37), (1.18, .42), (1.21, .42), (1.21, .37), (1.10, .32))], 'iron', seg=20)
    m.ball((0, 0, 1.12), (.35, .35, .10), 'coal', seg=16, rows=6)
    return m


def urn(seed=15):
    m = Mesh(seed)
    m.loft([((0, 0, z), (1, 0, 0), (0, 1, 0), r, r) for z, r in ((0, .13), (.03, .16), (.10, .15), (.22, .235), (.42, .30), (.58, .275), (.70, .17), (.78, .135), (.84, .175), (.88, .18), (.88, .13), (.78, .10))], 'clay', seg=20)
    for z, r in ((.33, .287), (.55, .287)):
        m.ring_cord([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], .014, 'gold')
    for s in (1, -1):
        m.tube([(0, s * .14, .80), (0, s * .27, .78), (0, s * .30, .66), (0, s * .24, .60)], [.02, .022, .022, .02], 'clay', seg=7)
    return m


def candles():
    m = Mesh(16)
    for x, y, h, r in ((0, 0, .42, .055), (.13, .05, .28, .05), (-.10, .10, .20, .06), (.03, -.13, .15, .05), (-.13, -.06, .32, .045)):
        m.tube([(x, y, 0), (x, y, h * .5), (x, y, h)], [r * 1.5, r * 1.02, r], 'wax', seg=9)
        m.tube([(x, y, h + .02), (x, y, h + .07), (x, y, h + .13)], [.010, .020, .003], 'flame', seg=6)
    return m


def skull(m, c, s=1, yaw=0):
    ca, sa = math.cos(yaw), math.sin(yaw)
    R = lambda p: v3(c[0] + s * (p[0] * ca - p[1] * sa), c[1] + s * (p[0] * sa + p[1] * ca), c[2] + s * p[2])
    m.ball(R((0, 0, .11)), (.115 * s, .105 * s, .105 * s), 'bone', seg=12, rows=7)
    m.ball(R((.085, 0, .045)), (.055 * s, .058 * s, .045 * s), 'bone', seg=10, rows=5)
    for y in (-.042, .042):
        m.ball(R((.100, y, .108)), .027 * s, 'mortar', seg=7, rows=5)


def bones():
    m = Mesh(17)
    skull(m, (0, .02, 0), 1.25, -2.0)
    skull(m, (.28, -.14, -.02), 1.1, -.9)
    for k in range(7):
        a = m.rng.uniform(0, 3.1)
        p = v3(m.rng.uniform(-.35, .35), m.rng.uniform(-.3, .3), .035)
        d = v3(math.cos(a), math.sin(a), m.rng.uniform(-.05, .15)) * m.rng.uniform(.13, .2)
        m.tube([p - d, p - d * .8, p, p + d * .8, p + d], [.036, .024, .019, .024, .036], 'bone', seg=7)
    return m


def rubble(seed=18):
    m = Mesh(seed)
    for k in range(11):
        s = m.rng.uniform(.05, .16)
        c = v3(m.rng.gauss(0, .24), m.rng.gauss(0, .22), 0)
        m.stone(c - v3(s, s * .8, .02), c + v3(s, s * .8, s * 1.1), m.rng.choice(['basalt', 'basaltlt']), s * .3, s * .12, cuts=0)
    return m


def carpet(n=1):
    """A woven runner: dark ground, two border bands, and a chain of lozenges with a cross in each. Repeats every cell."""
    m = Mesh(19)
    L = CELL / 2
    g = [[v3(-.96 + 1.92 * j / 14, -L + CELL * i / 8, .018 + .002 * math.sin(j * 1.7 + i * 1.1)) for j in range(15)] for i in range(9)]
    m.shell(g, .012, 'rug')
    def weave(poly, mat, lift=.0):
        m.slab(list(poly), .036 + lift, mat, drop=.016, round_=.002, chip=0)
    for s in (-1, 1):
        a, b = sorted((s * .74, s * .81))
        weave([(a, -L), (b, -L), (b, L), (a, L)], 'rugpale')
        for k in range(6):          # a toothed inner border
            y0, y1 = -L + CELL * k / 6, -L + CELL * (k + 1) / 6
            t = [(s * .70, y0 + .02), (s * .59, (y0 + y1) / 2), (s * .70, y1 - .02)]
            weave(t if s < 0 else t[::-1], 'rugbright')
    d = lambda y, w, h: [(0, y - h), (w, y), (0, y + h), (-w, y)]
    weave(d(0, .50, L * .94), 'rugbright')
    weave(d(0, .41, L * .77), 'rug', .003)
    weave(d(0, .15, .19), 'rugpale', .005)
    for s in (-1, 1):               # quarter lozenges meet the next length of carpet
        for q in (-1, 1):
            p = [(s * .50, q * L), (s * .14, q * L), (s * .50, q * (L - .46))]
            area = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])
            weave(p if area > 0 else p[::-1], 'rugbright')
    for x in (-.90, .90):
        m.tube([(x, -L, .034), (x, L, .034)], .024, 'gold', seg=6, flat=.35, ends=False)
    return m


def door():
    """A two-cell gothic gateway. Bars are a separate piece so they can rise."""
    m = Mesh(41)
    W = CELL
    for s in (-1, 1):
        a, b = sorted((s * .62, s * W))
        m.stone((a, .10, 0), (b, .5, H - .1), 'mortar', .005, 0, cuts=0)
        m.stone((a, -.10, 0), (b, .3, .30), 'basaltlt', .04, .006)
        courses(m, a, b, .30, H - .34, .02, .32)
        p, q = sorted((s * .56, s * .84))
        for i in range(4):
            m.stone((p, -.16, .30 + i * .46), (q, .36, .755 + i * .46), 'basaltlt', .035, .007)
        m.stone((p - .03, -.22, 0), (q + .03, .36, .30), 'basaltlt', .04, .006)
        c = v3(-s * .56, 0, 2.14)
        for i in range(6):
            a0, a1 = math.radians(i * 10), math.radians((i + 1) * 10 - .8)
            R0, R1 = 1.12, 1.42
            V = [c + v3(s * R * math.cos(t), y, R * math.sin(t)) for y in (-.16, .36) for R, t in ((R0, a0), (R1, a0), (R1, a1), (R0, a1))]
            m.add(V, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], 'basaltlt', smooth=False)
        g = [[v3(s * max(0, -.56 + 1.40 * math.cos(math.radians(k * 11))), .10, 2.14 + 1.40 * math.sin(math.radians(k * 11))), v3(s * W, .10, 2.14 + 1.40 * math.sin(math.radians(k * 11)))] for k in range(6)]
        m.shell(g, .2, 'basalt')
    m.stone((-W, -.10, H - .34), (W, .36, H - .22), 'basaltlt', .03, .005, cuts=3)
    for x in (-.96, -.32, .32, .96):
        m.stone((x - .31, -.16, H - .22), (x + .31, .40, H - .02), 'basalt', .035, .007)
    m.ball((0, -.24, 3.08), (.15, .13, .17), 'bone', seg=14, rows=9)
    m.ball((0, -.31, 2.93), (.09, .08, .08), 'bone', seg=12, rows=6)
    for s in (-1, 1):
        m.ball((s * .06, -.355, 3.09), (.040, .022, .042), 'mortar', seg=8, rows=5)
        m.tube([(s * .11, -.24, 3.18), (s * .26, -.28, 3.24), (s * .34, -.30, 3.42)], [.045, .032, .005], 'horn', seg=9)
    return m


def bars():
    m = Mesh(42)
    for i in range(6):
        x = -.45 + .18 * i
        m.tube([(x, .10, .02), (x, .10, 2.35 + .45 * (1 - (abs(x) / .5) ** 1.6))], .030, 'iron', seg=7)
        m.tube([(x, .10, .10), (x, .10, -.02)], [.045, .004], 'iron', seg=7)
    for z in (.5, 1.2, 1.9):
        m.stone((-.55, .06, z - .035), (.55, .14, z + .035), 'iron', .012, .002, cuts=0)
    return m


def lava_cell(seed=43):
    m = Mesh(seed)      # a slab, not a lone plane: open sheets have no reliable outside, so half get culled
    m.stone((-CELL / 2, -CELL / 2, -.30), (CELL / 2, CELL / 2, -.07), 'lava', .004, 0, cuts=0)
    return m


def banner():
    """A torn war banner on an iron rod; hangs on the front of a plain wall."""
    m = Mesh(49)
    W, top, bot = .30, 2.72, 1.05
    g = []
    for i in range(13):
        t = i / 12
        row = []
        for j in range(9):
            u = -1 + j / 4
            z = top + (bot - top) * t
            if i == 12:
                z += .26 * (1 - abs(u)) - .05 * (j % 2)      # swallow-tail hem, frayed
            row.append(v3(u * W * (1 - .05 * t), -.13 - .022 * math.sin(u * 5 + t * 2) * t - .02 * t, z))
        g.append(row)
    m.shell(g, .010, 'redcloth')
    m.tube([(-.40, -.13, top + .01), (.40, -.13, top + .01)], .022, 'iron', seg=8)
    for s in (-1, 1):
        m.ball((s * .41, -.13, top + .01), (.036, .036, .036), 'gold', seg=10, rows=6)
        m.tube([(s * .36, .04, top + .01), (s * .36, -.13, top + .01)], .016, 'iron', seg=6)
    m.ball((0, -.165, 2.12), (.115, .035, .135), 'bone', seg=14, rows=9)
    m.ball((0, -.172, 1.985), (.066, .028, .06), 'bone', seg=12, rows=6)
    for s in (-1, 1):
        m.ball((s * .046, -.198, 2.12), (.030, .012, .034), 'mortar', seg=8, rows=5)
        m.tube([(s * .09, -.165, 2.20), (s * .19, -.17, 2.27), (s * .22, -.17, 2.42)], [.028, .020, .004], 'horn', seg=7)
    return m


def kerb(seed=44):
    """Broken edging along one cell side: runs along X on y = 0."""
    m = Mesh(seed)
    t = -CELL / 2
    while t < CELL / 2 - .05:
        w = min(m.rng.uniform(.26, .46), CELL / 2 - t)
        if CELL / 2 - t - w < .1:
            w = CELL / 2 - t
        m.stone((t + .006, -.09, -.25), (t + w - .006, m.rng.uniform(.05, .10), m.rng.uniform(.02, .06)), m.rng.choice(['basalt', 'basaltlt']), .028, .010)
        t += w
    return m


def pit_wall():
    """The far inside face of a chasm, dropping away below y = 0 and facing -Y."""
    m = Mesh(45)
    L = CELL / 2
    m.stone((-L, -.02, -2.6), (L, .3, -.02), 'mortar', .005, 0, cuts=0)
    z = 0
    for k in range(5):
        n = 2 + k % 2
        for i in range(n):
            a = -L + CELL * i / n
            m.stone((a + .006, -.05 + m.rng.uniform(-.03, .03), z - .44), (a + CELL / n - .006, .2, z - .012), 'basalt' if k else 'basaltlt', .035, .012)
        z -= .45
    return m


def ledge():
    """The outer face of the floor where it ends in the void; faces -Y."""
    m = Mesh(46)
    L = CELL / 2
    for i in range(2):
        m.stone((-L + i * L + .006, -.05, -.30), (i * L - .006, .25, .01), 'basaltlt', .035, .009)
    for i in range(3):
        a = -L + CELL * i / 3
        m.stone((a + .006, -.01, -.78 - m.rng.uniform(0, .22)), (a + CELL / 3 - .006, .25, -.31), 'basalt', .035, .014)
    return m


def spike_plate():
    m = Mesh(47)
    L = CELL / 2
    m.stone((-L + .02, -L + .02, -.14), (L - .02, L - .02, .012), 'iron', .02, .003, cuts=3)
    for i in range(3):
        for j in range(3):
            m.loft([((-.4 + .4 * i, -.4 + .4 * j, z), (1, 0, 0), (0, 1, 0), r, r) for z, r in ((.0, .09), (.022, .085), (.022, .055), (.013, .05))], 'mortar', seg=10)
    return m


def spikes():
    m = Mesh(48)
    for i in range(3):
        for j in range(3):
            p = v3(-.4 + .4 * i, -.4 + .4 * j, -.05)
            h = m.rng.uniform(.62, .80)
            m.tube([p, p + v3(0, 0, h * .55), p + v3(0, 0, h)], [.050, .036, .003], 'steel', seg=6, smooth=False)
    return m


KIT = {
    'floor0': lambda: floor(21), 'floor1': lambda: floor(22), 'crack': lambda: floor(23, kind='crack'), 'worn': lambda: floor(25, kind='worn'),
    'wet': lambda: floor(26, kind='wet'), 'trim': lambda: floor(29, kind='trim'), 'corner': lambda: floor(30, kind='corner'), 'emblem': emblem,
    'cell0': lambda: floor(27, CELL), 'cell1': lambda: floor(28, CELL, 'crack'),
    'wall0': lambda: wall(36), 'wall1': lambda: wall(37), 'wall2': lambda: wall(35, 'arch'), 'wall3': lambda: wall(39, 'pilaster'),
    'door': door, 'block': block, 'pillar': pillar, 'kerb': kerb, 'pitwall': pit_wall, 'ledge': ledge, 'lava': lava_cell,
}
PROPS = {
    'bars': bars, 'banner': banner, 'sconce': sconce, 'flame': flame, 'brazier': brazier, 'urn': urn, 'candles': candles, 'bones': bones,
    'rubble': rubble, 'carpet': carpet, 'spikeplate': spike_plate, 'spikes': spikes,
}
