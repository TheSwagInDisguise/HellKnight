"""Room sets for the Ossuary Wastes and the Abyssal Throne, and the shrine pieces every realm shares.

The bones of each set come from the Cinder Halls builders, re-dressed in the realm's own materials;
walls, pillars, banners and special floors are built new so each realm has its own silhouette."""
import math
import numpy as np
from lib import *
import cinder
from cinder import H, courses, skull, floor

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
L = CELL / 2


def dress(make, swap):
    def f():
        m = make()
        m.mats = [swap.get(x, x) for x in m.mats]
        return m
    return f


# ---------------------------------------------------------------- shrine pieces and small things (all realms)

def fountain():
    """Blood fountain: a skull-crowned column weeping into a wide basin."""
    m = Mesh(61)
    m.loft([((0, 0, z), X, Y, r, r, 2.6) for z, r in ((0, .98), (.10, 1.0), (.16, .94), (.42, .90), (.50, .98), (.60, 1.0), (.62, .97), (.62, .84), (.48, .80))], 'basaltlt', seg=28)
    m.loft([((0, 0, z), X, Y, r, r, 2.6) for z, r in ((.44, .82), (.545, .82))], 'bloodpool', seg=28)
    for k in range(8):
        a = k * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        m.tube([(.94 * c, .94 * s, .02), (.955 * c, .955 * s, .30), (.99 * c, .99 * s, .56)], [.085, .060, .075], 'basalt', seg=8)
    z = .44
    for r0, r1, h, mat in ((.34, .30, .16, 'basaltlt'), (.22, .20, .52, 'basalt'), (.21, .19, .42, 'basaltlt'), (.28, .34, .12, 'basaltlt')):
        m.loft([((0, 0, z + h * t), X, Y, r0 + (r1 - r0) * t, r0 + (r1 - r0) * t, 3) for t in (0, .06, .94, 1)], mat, seg=20)
        z += h
    m.loft([((0, 0, z + dz), X, Y, r, r) for dz, r in ((0, .30), (.10, .46), (.15, .47), (.15, .40), (.08, .34))], 'gold', seg=22)
    m.loft([((0, 0, z + dz), X, Y, .40, .40) for dz in (.06, .125)], 'bloodpool', seg=20)
    skull(m, (-.03, -.03, z + .10), 1.7, -3 * math.pi / 4)
    for s in (1, -1):
        m.tube([v3(-.03, -.03, z + .36) + v3(s * .10, -s * .10, 0), v3(-.05, -.05, z + .46) + v3(s * .24, -s * .24, 0), v3(0, 0, z + .72) + v3(s * .28, -s * .28, 0)], [.050, .038, .004], 'horn', seg=9)
    for k in range(5):
        a = -3 * math.pi / 4 + (k - 2) * .62
        c, s = math.cos(a), math.sin(a)
        m.tube([(.42 * c, .42 * s, z + .13), (.49 * c, .49 * s, z + .06), (.52 * c, .52 * s, z - .35), (.55 * c, .55 * s, .54)], [.034, .032, .024, .040], 'bloodpool', seg=7)
    return m


def altar():
    """Sacrificial slab with a burning sigil on its face."""
    m = Mesh(62)
    m.stone((-.52, -.98, 0), (.52, .98, .18), 'basalt', .04, .007)
    m.stone((-.42, -.84, .18), (.42, .84, .82), 'basaltlt', .045, .008)
    for y in (-.80, .80):
        m.stone((-.47, y - .11, .16), (.47, y + .11, .86), 'basalt', .035, .006)
    m.stone((-.54, -1.0, .84), (.54, 1.0, 1.02), 'basaltlt', .045, .008, cuts=3)
    m.shell([[v3(x, y, z) for y in np.linspace(-.26, .26, 7)] for x, z in ((.50, 1.034), (0, 1.038), (-.50, 1.034), (-.562, 1.0), (-.572, .74), (-.576, .52))], .010, 'rug', None, 'gold', .010)
    for f in (lambda a, r: v3(-.592, r * math.cos(a), .72 + r * math.sin(a)),):
        m.ring_cord([f(a, .155) for a in np.linspace(0, 6.283, 20, endpoint=False)], .012, 'hexglow')
        for k in range(3):
            a = math.pi / 2 + k * 2.094
            m.tube([f(a, .15), f(a + 2.094, .15)], [.010, .010], 'hexglow', seg=5)
        m.ball(f(0, 0), (.02, .035, .035), 'hexglow', seg=9, rows=5)
    for y, h in ((-.72, .30), (-.56, .20), (.74, .34), (.60, .17), (0.44, .24)):
        x = .18 if h > .22 else -.10
        m.tube([(x, y, 1.02), (x, y, 1.02 + h * .5), (x, y, 1.02 + h)], [.065, .052, .046], 'wax', seg=9)
        m.tube([(x, y, 1.04 + h), (x, y, 1.09 + h), (x, y, 1.16 + h)], [.012, .024, .003], 'flame', seg=6)
    skull(m, (.10, .02, 1.02), .95, math.pi)
    m.tube([(-.20, -.24, 1.06), (-.20, .10, 1.06)], [.012, .012], 'leather', seg=7)
    m.loft([((-.20, y, 1.062), X, Z, w, .008) for y, w in ((.10, .032), (.20, .036), (.34, .028), (.44, .002))], 'steel', seg=8, smooth=False)
    m.tube([(-.28, .10, 1.062), (-.12, .10, 1.062)], [.016, .016], 'gold', seg=7)
    return m


def pedestal():
    m = Mesh(63)
    m.stone((-.42, -.42, 0), (.42, .42, .16), 'basalt', .04, .007)
    m.stone((-.34, -.34, .16), (.34, .34, .28), 'basaltlt', .035, .006)
    m.loft([((0, 0, z), X, Y, r, r, 3.2) for z, r in ((.28, .24), (.34, .22), (.74, .21), (.80, .24))], 'basaltlt', seg=20)
    m.loft([((0, 0, z), X, Y, r, r, 3.2) for z, r in ((.50, .215), (.51, .242), (.57, .242), (.58, .215))], 'gold', seg=20)
    m.stone((-.37, -.37, .80), (.37, .37, .94), 'basalt', .035, .006)
    m.ring_cord([(.25 * math.cos(a), .25 * math.sin(a), .944) for a in np.linspace(0, 6.283, 22, endpoint=False)], .012, 'hexglow')
    return m


def shards():
    """What is left of an urn."""
    m = Mesh(64)
    for k in range(9):
        a = k * 2.4
        r = .08 + .045 * k
        c = v3(r * math.cos(a), r * math.sin(a), .02)
        s, t = m.rng.uniform(.07, .13), m.rng.uniform(0, 6.28)
        g = []
        for i in range(4):
            row = []
            for j in range(4):
                u, v = (i / 3 - .5) * 2 * s, (j / 3 - .5) * 2 * s * m.rng.uniform(.75, 1.1)
                row.append(c + v3(u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t), .05 - (u * u + v * v) * 3.2))
            g.append(row)
        m.shell(g, .022, 'clay')
    m.loft([((0, 0, z), X, Y, r, r) for z, r in ((0, .13), (.03, .16), (.10, .15), (.13, .17), (.13, .13), (.05, .11))], 'clay', seg=16)
    return m


def arrow():
    """Flies along +X, centred on the origin."""
    m = Mesh(65)
    m.tube([(-.36, 0, 0), (.34, 0, 0)], [.016, .016], 'wood', seg=7)
    m.loft([((x, 0, 0), Y, Z, r, r * .5) for x, r in ((.30, .018), (.34, .062), (.56, .002))], 'hexglow', seg=6, smooth=False)
    for k in range(3):
        a = k * 2.094 + .5
        d = v3(0, math.cos(a), math.sin(a))
        m.shell([[v3(-.36, 0, 0) + d * .012, v3(-.12, 0, 0) + d * .012], [v3(-.42, 0, 0) + d * .072, v3(-.20, 0, 0) + d * .064]], .006, 'redcloth')
    return m


def thrown_pike():
    m = Mesh(66)
    import knight
    knight.pike(m)
    P = np.array(m.V)
    c = P.mean(0)
    d = P[P[:, 0].argmax()] - P[P[:, 0].argmin()]
    d /= np.linalg.norm(d)
    s = np.cross(v3(0, 0, 1), d)
    s /= np.linalg.norm(s)
    m.V = list((P - c) @ np.stack([d, s, np.cross(d, s)], 1) * .8)
    m.W = [{} for _ in m.W]
    return m


COMMON = {'fountain': fountain, 'altar': altar, 'pedestal': pedestal, 'shards': shards, 'arrow': arrow, 'pike': thrown_pike}

# ---------------------------------------------------------------- Ossuary Wastes: a drowned catacomb stacked with the dead


def bone_row(m, x0, x1, z, y, r=.030, mat='oldbone'):
    """Femurs stacked end-on, as in a charnel wall."""
    n = int((x1 - x0) / (r * 2.5))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        for s in (-1, 1):
            m.ball((x + s * r * .55, y + m.rng.uniform(-.012, .012), z + m.rng.uniform(-.004, .004)), (r * .72, r * .95, r * .95), mat, seg=5, rows=4)


def os_wall(seed, kind):
    m = Mesh(seed)
    m.stone((-L, .14, 0), (L, .5, H - .1), 'mortar', .005, 0, cuts=0)
    m.stone((-L, -.10, 0), (L, .3, .30), 'basaltlt', .045, .010)
    if kind == 'charnel':       # skulls and long bones packed between two courses
        courses(m, -L, L, .30, .78, .02, .32, .44)
        m.stone((-L, -.04, .78), (L, .3, .88), 'basaltlt', .03, .007)
        z = .94
        for k in range(4):
            if k % 2 == 0:
                for i in range(4):
                    x = -L + CELL * (i + .5) / 4 + m.rng.uniform(-.012, .012)
                    skull(m, (x, .10, z - .015), 1.18 + m.rng.uniform(-.08, .08), -math.pi / 2 + m.rng.uniform(-.35, .35))
                z += .255
            else:
                for j in range(3):
                    bone_row(m, -L, L, z + .03 + j * .066, .06, .034)
                z += .225
        m.stone((-L, -.04, z), (L, .3, z + .11), 'basaltlt', .03, .007)
        courses(m, -L, L, z + .11, H - .34, .02, .32, .34)
    elif kind == 'niche':       # a body in a pointed niche, lit by grave-light
        m2 = cinder.wall(35, 'arch')
        m.V, m.F, m.M, m.W, m.S, m.mats = m2.V, m2.F, m2.M, m2.W, m2.S, m2.mats
        skull(m, (0, -.02, 2.02), 1.2, -math.pi / 2)
        for i in range(5):
            for s in (-1, 1):
                m.tube([v3(0, .06, 1.94 - .10 * i), v3(s * .13, .0, 1.95 - .10 * i), v3(s * .12, -.05, 1.88 - .10 * i), v3(s * .03, -.07, 1.86 - .10 * i)], [.018, .018, .016, .010], 'oldbone', seg=6)
        return m
    elif kind == 'pilaster':    # a column of ribs and vertebrae under a great skull
        courses(m, -L, L, .30, H - .34, .06, .32)
        for i in range(17):
            z = .42 + .135 * i
            m.ball((0, -.06, z), (.085, .085, .058), 'oldbone', seg=11, rows=6)
            for s in (-1, 1):
                m.tube([(s * .04, -.06, z), (s * .17, -.05, z + .05), (s * .24, .06, z + .02)], [.028, .024, .012], 'oldbone', seg=7)
        skull(m, (0, -.13, 2.66), 2.0, -math.pi / 2)
        for s in (-1, 1):
            m.tube([(s * .16, -.10, 2.96), (s * .32, -.13, 3.02), (s * .40, -.16, 3.24)], [.055, .040, .005], 'horn', seg=9)
    else:
        courses(m, -L, L, .30, H - .34, .0, .32)
        for k in range(3):      # hanging roots and moss
            x = m.rng.uniform(-.5, .5)
            z = H - .36
            p = [v3(x, -.04, z)]
            for i in range(4):
                p.append(p[-1] + v3(m.rng.uniform(-.09, .09), m.rng.uniform(-.02, .01), -m.rng.uniform(.18, .34)))
            m.tube(p, [.030, .026, .020, .014, .004], 'root', seg=6)
    m.stone((-L, -.10, H - .34), (L, .36, H - .22), 'basaltlt', .035, .008)
    for i in range(3):          # crumbled crown instead of neat merlons
        a = -L + CELL * i / 3
        m.stone((a + .008, -.14, H - .22), (a + CELL / 3 - .008, .38, H - m.rng.uniform(.0, .12)), 'basalt', .045, .014)
    return m


def os_pillar():
    m = Mesh(71)
    m.stone((-.52, -.52, 0), (.52, .52, .20), 'basalt', .05, .012)
    m.stone((-.43, -.43, .20), (.43, .43, .34), 'basaltlt', .045, .010)
    z = .34
    for i in range(4):
        r = .30 - .006 * i
        m.loft([((m.rng.uniform(-.012, .012), m.rng.uniform(-.012, .012), z + .43 * t), X, Y, r * k, r * k, 2.6) for t, k in ((0, .92), (.05, 1), (.95, 1), (1, .92))], ['basalt', 'basaltlt'][i % 2], seg=20)
        z += .43
    for ring in (.98, 1.38):    # skulls lashed round the shaft
        for k in range(6):
            a = k * math.pi / 3 + (.5 if ring > 1 else 0)
            skull(m, (.29 * math.cos(a), .29 * math.sin(a), ring - .1), 1.05, a)
        m.ring_cord([(.33 * math.cos(a), .33 * math.sin(a), ring - .13) for a in np.linspace(0, 6.283, 20, endpoint=False)], .024, 'wood')
    p = [v3(.34 * math.cos(a), .34 * math.sin(a), .34 + .26 * a / 2) for a in np.linspace(0, 12, 22)]
    m.tube(p, [.030 - .001 * i for i in range(22)], 'root', seg=6)
    for z0, z1, r in ((z, z + .12, .40), (z + .12, z + .30, .47)):
        m.stone((-r, -r, z0), (r, r, z1), 'basaltlt', .045, .012)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        m.tube([(.40 * math.cos(a), .40 * math.sin(a), z + .26), (.55 * math.cos(a), .55 * math.sin(a), z + .40), (.52 * math.cos(a), .52 * math.sin(a), z + .66)], [.055, .042, .004], 'bone', seg=8)
    return m


def os_floor(seed, n=2.56, kind='plain'):
    """Sunken flagstones with bones trodden into the dirt between them."""
    m = floor(seed, n, kind)
    r = m.rng
    for k in range({'crack': 5, 'plain': 2, 'worn': 0}.get(kind, 1) if n > 2 else 1):
        a, x, y = r.uniform(0, 6.28), r.uniform(-n * .4, n * .4), r.uniform(-n * .4, n * .25)
        d = v3(math.cos(a), math.sin(a), 0) * r.uniform(.10, .16)
        p = v3(x, y, -.002)
        m.tube([p - d, p - d * .75, p + d * .75, p + d], [.026, .015, .015, .026], 'oldbone', seg=6)
    if kind == 'crack' and n > 2:
        skull(m, (r.uniform(-n * .3, n * .3), r.uniform(-n * .3, n * .3), -.10), 1.0, r.uniform(0, 6))
    return m


def os_emblem():
    """A wheel of long bones round a great skull, worn level with the floor."""
    m = floor(24, kind='bare')
    cinder.round_bed(m, 1.02)
    m.slab([(.96 * math.cos(a), .96 * math.sin(a)) for a in np.linspace(0, 6.2832, 32, endpoint=False)], -.016, 'flagworn')
    m.ring_cord([(.985 * math.cos(a), .985 * math.sin(a), -.006) for a in np.linspace(0, 6.2832, 44, endpoint=False)], .020, 'inlay', seg=5)
    for k in range(14):
        a = k * 2 * math.pi / 14
        d = v3(math.cos(a), math.sin(a), 0)
        m.tube([d * .40, d * .46, d * .80, d * .86], [.034, .019, .019, .036], 'oldbone', seg=7)
        b = a + math.pi / 14
        m.ball((.88 * math.cos(b), .88 * math.sin(b), -.004), (.034, .034, .024), 'oldbone', seg=7, rows=4)
    skull(m, (0, 0, -.17), 2.3, -3 * math.pi / 4)
    return m


def os_banner():
    """A shroud hung from a yoke of bone."""
    m = Mesh(72)
    g = [[v3(u * (.30 - .05 * t + .02 * math.sin(6 * t)), -.12 - .03 * math.cos(u * 6) * t - .02 * t, 2.72 - 1.75 * t + (.09 * (-1) ** j if t == 1 else 0) - .10 * (1 - u * u) * (1 - t)) for j, u in enumerate(np.linspace(-1, 1, 11))] for t in np.linspace(0, 1, 13)]
    m.shell(g, .010, 'redcloth')
    m.tube([(-.42, -.13, 2.74), (-.36, -.13, 2.72), (.36, -.13, 2.72), (.42, -.13, 2.74)], [.050, .026, .026, .050], 'oldbone', seg=8)
    skull(m, (0, -.14, 2.62), 1.35, -math.pi / 2)
    for k in range(4):
        x = -.24 + .16 * k
        m.tube([(x, -.16, 1.30), (x + .01, -.17, 1.05), (x, -.16, .80 - .06 * (k % 2))], [.022, .013, .020], 'oldbone', seg=6)
    return m


OS = {'basalt': 'mossstone', 'basaltlt': 'mossstonelt', 'mortar': 'gravedirt', 'coal': 'gravelight', 'lava': 'soulpool', 'flame': 'soulflame', 'redcloth': 'greencloth', 'rug': 'mossrug', 'gold': 'oldbrass',
      'iron': 'rustiron', 'clay': 'bonepot', 'hexglow': 'greenglow', 'flag': 'mossflag', 'flaglt': 'mossflaglt', 'flagworn': 'mossflagworn', 'flagwet': 'mossflagwet', 'trimstone': 'mosstrim', 'inlay': 'rustiron', 'pane': 'mosspane', 'panedim': 'mosspanedim', 'panehot': 'mosspanehot', 'rugbright': 'mossrugbright', 'rugpale': 'mossrugpale'}
OSSUARY_KIT = {**cinder.KIT, 'floor0': lambda: os_floor(21), 'floor1': lambda: os_floor(22), 'crack': lambda: os_floor(23, kind='crack'), 'worn': lambda: os_floor(25, kind='worn'),
               'wet': lambda: os_floor(26, kind='wet'), 'trim': lambda: os_floor(29, kind='trim'), 'corner': lambda: os_floor(30, kind='corner'), 'emblem': os_emblem, 'cell0': lambda: os_floor(27, CELL), 'cell1': lambda: os_floor(28, CELL, 'crack'),
               'wall0': lambda: os_wall(73, 'plain'), 'wall1': lambda: os_wall(74, 'charnel'), 'wall2': lambda: os_wall(75, 'niche'), 'wall3': lambda: os_wall(76, 'pilaster'), 'pillar': os_pillar}
OSSUARY_PROPS = {**cinder.PROPS, **COMMON, 'banner': os_banner}

# ---------------------------------------------------------------- Abyssal Throne: polished night, silver seams and captive starlight


def ab_floor(seed, n=2.56, kind='plain'):
    """Great blue-black slabs, close-jointed. Metal only in the borders and the emblem."""
    return floor(seed, n, kind, grid=2 if n > 2 else 1)


def ab_emblem():
    """The King's star: cold silver in a ring of old gold."""
    m = floor(24, kind='bare')
    cinder.round_bed(m, 1.02)
    m.slab([(.96 * math.cos(a), .96 * math.sin(a)) for a in np.linspace(0, 6.2832, 32, endpoint=False)], -.012, 'flagworn')
    for R, w, mat in ((.985, .018, 'oldgold'), (.80, .009, 'inlay')):
        m.ring_cord([(R * math.cos(a), R * math.sin(a), -.006) for a in np.linspace(0, 6.2832, 48, endpoint=False)], w, mat, seg=5)
    for i in range(8):
        a = i * math.pi / 4
        c, t = v3(math.cos(a), math.sin(a), 0), v3(-math.sin(a), math.cos(a), 0)
        R = .78 if i % 2 == 0 else .50
        m.add([c * .12 + t * .07 + Z * .006, c * R + Z * .004, c * .12 - t * .07 + Z * .006, c * .12 - Z * .03], [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]], 'inlay', smooth=False)
    return m


def ab_wall(seed, kind):
    m = Mesh(seed)
    m.stone((-L, .16, 0), (L, .5, H - .1), 'mortar', .005, 0, cuts=0)
    m.stone((-L, -.10, 0), (L, .3, .22), 'basalt', .025, .002)
    m.stone((-L, -.05, .22), (L, .3, .34), 'basaltlt', .025, .002)
    m.stone((-L, -.065, .335), (L, .2, .365), 'gold', .006, 0, cuts=0)
    if kind == 'arch':          # tall window onto the abyss
        m2 = cinder.wall(35, 'arch')
        m.V, m.F, m.M, m.W, m.S, m.mats = m2.V, m2.F, m2.M, m2.W, m2.S, m2.mats
        for s in (-1, 1):
            m.tube([(s * .37, -.05, 1.0), (s * .37, -.05, 2.08), (s * .28, -.05, 2.42), (0, -.06, 2.74)], [.020, .020, .020, .020], 'gold', seg=6)
        return m
    if kind == 'pilaster':      # engaged column with a captive crystal
        for s in (-1, 1):
            m.stone((min(s * .30, s * L), .04, .36), (max(s * .30, s * L), .32, H - .34), 'basalt', .02, .002, cuts=2)
        prof = ((.36, .29), (.46, .29), (.50, .22), (.58, .20), (1.4, .19), (2.42, .19), (2.50, .22), (2.56, .29), (2.74, .33), (3.10, .33))
        m.loft([((0, .08, z), X, Y, r, r, 2.4) for z, r in prof], 'basaltlt', seg=18)
        for k in range(5):
            a = -math.pi / 2 + (k - 2) * .55
            m.tube([(.20 * math.cos(a), .08 + .20 * math.sin(a), .62), (.198 * math.cos(a), .08 + .198 * math.sin(a), 2.38)], [.014, .014], 'gold', seg=5)
        c = v3(0, -.20, 1.62)
        V = [c + Z * .30, c + X * .085, c - Y * .085, c - X * .085, c + Y * .085, c - Z * .30]
        m.add(V, [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [5, 1, 2], [5, 2, 3], [5, 3, 4], [5, 4, 1]], 'violetglow', smooth=False)
        for z in (1.36, 1.88):
            m.ring_cord([(.115 * math.cos(a), -.18 + .115 * math.sin(a), z) for a in np.linspace(0, 6.283, 14, endpoint=False)], .016, 'gold')
    else:                       # sheer panels between silver ribs
        n = 1 if seed % 2 else 2
        w = CELL / n
        for i in range(n):
            a = -L + w * i
            m.stone((a + .03, .02, .38), (a + w - .03, .30, 1.70), 'basalt', .03, .002, cuts=2)
            m.stone((a + .03, .02, 1.74), (a + w - .03, .30, H - .36), 'basaltlt' if n == 1 else 'basalt', .03, .002, cuts=2)
            m.stone((a + .10, .004, .50), (a + w - .10, .06, 1.58), 'basaltlt', .02, .001, cuts=1)
        for i in range(n + 1):
            x = -L + w * i
            m.tube([(x, .0, .36), (x, .0, H - .34)], [.026, .026], 'gold', seg=6, ends=False)
        m.stone((-L, -.005, 1.70), (L, .2, 1.74), 'gold', .008, 0, cuts=1)
    m.stone((-L, -.10, H - .34), (L, .36, H - .20), 'basaltlt', .025, .002)
    m.stone((-L, -.115, H - .285), (L, .2, H - .255), 'gold', .006, 0, cuts=0)
    for x in (-.427, 0, .427):  # blades instead of battlements
        m.loft([((x, .06, z), X, Y, r, r * .75, 1.6) for z, r in ((H - .20, .13), (H - .12, .12), (H + .06, .07), (H + .24, .004))], 'basalt', seg=8, smooth=False)
    return m


def ab_pillar():
    m = Mesh(81)
    m.stone((-.52, -.52, 0), (.52, .52, .16), 'basalt', .03, .002)
    m.stone((-.43, -.43, .16), (.43, .43, .27), 'basaltlt', .03, .002)
    m.ring_cord([(.375 * math.cos(a), .375 * math.sin(a), .29) for a in np.linspace(0, 6.283, 26, endpoint=False)], .035, 'gold')
    P, F, seg, rows = [], [], 32, 9
    for i in range(rows):       # fluted shaft with a slow twist
        t = i / (rows - 1)
        z = .30 + 1.78 * t
        r = .315 - .035 * math.sin(math.pi * t)
        for k in range(seg):
            a = 2 * math.pi * k / seg + t * 1.1
            q = r * (1 - .10 * (k % 4 == 0) - .035 * (k % 4 in (1, 3)))
            P.append(v3(q * math.cos(a), q * math.sin(a), z))
    for i in range(rows - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            F.append([a, b, b + seg, a + seg])
    F += [list(reversed(range(seg))), [(rows - 1) * seg + k for k in range(seg)]]
    m.add(P, F, 'basaltlt')
    m.loft([((0, 0, z), X, Y, r, r) for z, r in ((1.12, .30), (1.13, .345), (1.25, .345), (1.26, .30))], 'gold', seg=26)
    for k in range(6):
        a = k * math.pi / 3
        m.ball((.345 * math.cos(a), .345 * math.sin(a), 1.19), (.045, .045, .055), 'violetglow', seg=8, rows=5)
    m.ring_cord([(.345 * math.cos(a), .345 * math.sin(a), 2.09) for a in np.linspace(0, 6.283, 26, endpoint=False)], .035, 'gold')
    m.loft([((0, 0, z), X, Y, r, r, 3) for z, r in ((2.10, .33), (2.22, .42), (2.34, .46))], 'basalt', seg=24)
    m.stone((-.47, -.47, 2.34), (.47, .47, 2.48), 'basaltlt', .03, .002)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        m.loft([((.50 * math.cos(a), .50 * math.sin(a), z), X, Y, r, r, 1.6) for z, r in ((2.44, .085), (2.56, .07), (2.78, .003))], 'gold', seg=6, smooth=False)
    return m


def ab_banner():
    """The King's standard: a long night-blue tongue with a silver eclipse."""
    m = Mesh(82)
    g = [[v3(u * (.31 - .03 * t), -.13 - .02 * math.sin(u * 5) * t, 2.86 - 2.05 * t - (.26 * (1 - abs(u)) if t == 1 else .10 * (1 - abs(u)) * t)) for u in np.linspace(-1, 1, 11)] for t in np.linspace(0, 1, 13)]
    m.shell(g, .010, 'redcloth', None, 'gold', .012)
    m.tube([(-.42, -.13, 2.88), (.42, -.13, 2.88)], [.026, .026], 'gold', seg=8)
    for s in (-1, 1):
        m.tube([(s * .42, -.13, 2.88), (s * .52, -.13, 2.96)], [.036, .003], 'gold', seg=7)
        m.tube([(s * .36, .04, 2.88), (s * .36, -.13, 2.88)], [.016, .016], 'gold', seg=6)
    c = v3(0, -.165, 2.02)
    m.ring_cord([c + v3(.155 * math.cos(a), 0, .155 * math.sin(a)) for a in np.linspace(0, 6.283, 22, endpoint=False)], .016, 'gold')
    m.ball(c, (.090, .022, .090), 'violetglow', seg=14, rows=8)
    for k in range(8):
        a = k * math.pi / 4
        d = v3(math.cos(a), 0, math.sin(a))
        m.tube([c + d * .17, c + d * (.27 if k % 2 == 0 else .22)], [.014, .002], 'gold', seg=5)
    return m


AB = {'basalt': 'nightstone', 'basaltlt': 'nightstonelt', 'mortar': 'voidmortar', 'coal': 'starlight', 'lava': 'voidpool', 'flame': 'voidflame', 'redcloth': 'nightcloth', 'rug': 'nightrug', 'gold': 'coldsilver',
      'iron': 'kingiron', 'clay': 'oldgold', 'hexglow': 'violetglow', 'flag': 'nightflag', 'flaglt': 'nightflaglt', 'flagworn': 'nightflagworn', 'flagwet': 'nightflagwet', 'trimstone': 'nighttrim', 'inlay': 'coldsilver', 'pane': 'nightpane', 'panedim': 'nightpanedim', 'panehot': 'nightpanehot', 'rugbright': 'nightrugbright', 'rugpale': 'nightrugpale'}
ABYSS_KIT = {**cinder.KIT, 'floor0': lambda: ab_floor(91), 'floor1': lambda: ab_floor(92), 'crack': lambda: ab_floor(93, kind='crack'), 'worn': lambda: ab_floor(90, kind='worn'),
             'wet': lambda: ab_floor(89, kind='wet'), 'trim': lambda: ab_floor(88, kind='trim'), 'corner': lambda: ab_floor(87, kind='corner'), 'emblem': ab_emblem, 'cell0': lambda: ab_floor(94, CELL), 'cell1': lambda: ab_floor(95, CELL, 'crack'),
             'wall0': lambda: ab_wall(96, 'plain'), 'wall1': lambda: ab_wall(97, 'plain'), 'wall2': lambda: ab_wall(98, 'arch'), 'wall3': lambda: ab_wall(99, 'pilaster'), 'pillar': ab_pillar}
ABYSS_PROPS = {**cinder.PROPS, **COMMON, 'banner': ab_banner, 'carpet': dress(cinder.carpet, {'gold': 'oldgold'})}



# ---------------------------------------------------------------- what stands in the dark beyond the rooms

def far_pillar(broken=False):
    m = Mesh(101 + broken)
    top = 7.2 if broken else 12
    m.stone((-.9, -.9, -.6), (.9, .9, .5), 'ruin', .08, .03)
    z = .5
    while z < top:
        h = min(1.5, top - z)
        r = .62 - .012 * z
        m.loft([((0, 0, z + h * t), X, Y, r * k, r * k, 3) for t, k in ((0, .94), (.04, 1), (.96, 1), (1, .94))], 'ruin', seg=12)
        z += h
    if broken:
        m.stone((-.45, -.5, z - .1), (.15, .4, z + .7), 'ruin', .1, .06)
    else:
        m.stone((-1.0, -1.0, z), (1.0, 1.0, z + .7), 'ruin', .08, .03)
    return m


def far_arch(broken=False):
    """Two piers and a pointed arch, or what is left of one."""
    m = Mesh(103 + broken)
    for s in (-1, 1):
        for i in range(5):
            m.stone((s * 2.2 - .5, -.5, i * 1.3 - .01), (s * 2.2 + .5, .5, i * 1.3 + 1.28), 'ruin', .07, .03)
        n = 7
        for i in range(n if not broken or s < 0 else 3):
            a0, a1 = math.radians(i * 60 / n), math.radians((i + 1) * 60 / n - .6)
            c = v3(-s * 2.2, 0, 6.5)
            V = [c + v3(s * R * math.cos(t), y, R * math.sin(t)) for y in (-.45, .45) for R, t in ((3.95, a0), (4.85, a0), (4.85, a1), (3.95, a1))]
            m.add(V, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], 'ruin', smooth=False)
    return m


def far_chain():
    m = Mesh(105)
    for i in range(16):
        c = v3(0, 0, i * .62)
        u, w = (X, Z) if i % 2 else (Y, Z)
        m.ring_cord([c + u * .20 * math.cos(a) + w * .40 * math.sin(a) for a in np.linspace(0, 6.2832, 10, endpoint=False)], .075, 'ruin', seg=5)
    return m


def far_rock():
    m = Mesh(106)
    for i in range(5):
        a = i * 2.3
        h = m.rng.uniform(1.2, 3.4)
        m.loft([((math.cos(a) * .9 + m.rng.uniform(-.1, .1), math.sin(a) * .9, z), X, Y, r, r * .8, 2.4) for z, r in ((-.5, .9), (h * .4, .7), (h * .8, .4), (h, .05))], 'ruin', seg=7, smooth=False)
    return m


SCENERY = {'farpillar': far_pillar, 'farstump': lambda: far_pillar(True), 'fararch': far_arch, 'farbroken': lambda: far_arch(True), 'farchain': far_chain, 'farrock': far_rock}

CINDER_PROPS = {**cinder.PROPS, **COMMON}
D = lambda kit, swap: {k: dress(f, swap) for k, f in kit.items()}
KITS = {'scenery': (SCENERY, 512), 'cinder_props': (D(CINDER_PROPS, {'hexglow': 'emberglow'}), 1024),
        'ossuary_kit': (D(OSSUARY_KIT, OS), 2048), 'ossuary_props': (D(OSSUARY_PROPS, OS), 1024),
        'abyss_kit': (D(ABYSS_KIT, AB), 2048), 'abyss_props': (D(ABYSS_PROPS, AB), 1024)}
