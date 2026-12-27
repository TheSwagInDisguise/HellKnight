"""The player: a horned hell-knight in bone-white enamel plate over charcoal mail, with a ragged cape."""
import math
import numpy as np
from lib import *

BONES = {
    'hips': (None, (0, 0, .98)),
    'spine': ('hips', (0, 0, 1.12)),
    'chest': ('spine', (0, 0, 1.30)),
    'neck': ('chest', (0, 0, 1.56)),
    'head': ('neck', (.01, 0, 1.63)),
    'cape1': ('chest', (-.17, 0, 1.52)),
    'cape2': ('cape1', (-.27, 0, 1.14)),
    'cape3': ('cape2', (-.33, 0, .74)),
    'tabard': ('hips', (.17, 0, .96)),
}
for s, y in (('.L', 1), ('.R', -1)):
    BONES.update({
        'uparm' + s: ('chest', (0, .275 * y, 1.47)),
        'forearm' + s: ('uparm' + s, (0, .325 * y, 1.17)),
        'hand' + s: ('forearm' + s, (0, .345 * y, .89)),
        'thigh' + s: ('hips', (0, .125 * y, .93)),
        'shin' + s: ('thigh' + s, (.015, .145 * y, .52)),
        'foot' + s: ('shin' + s, (-.01, .155 * y, .11)),
    })
BONES['weapon'] = ('hand.R', (.02, -.35, .80))
P = {k: np.array(v[1]) for k, v in BONES.items()}


def limb(a, b, za, zb, soft=.05):
    """Weights that hand over from bone a (above) to bone b (below) around a joint height."""
    mid = (za + zb) / 2
    def f(v):
        t = 1 - smoothstep(mid - soft, mid + soft, v[2])
        return {a: 1 - t, b: t}
    return f


def ring_plate(m, zs, a0, a1, n, mat, w, thick=.018, cx=0, cy=0, trim='gold', trim_r=.009, lip=.008, power=2.4):
    """A plate wrapped round a vertical axis. zs: (z, rx, ry[, dx])."""
    g = []
    for row in zs:
        z, rx, ry = row[:3]
        dx = row[3] if len(row) > 3 else 0
        line = []
        for j in range(n):
            a = math.radians(a0 + (a1 - a0) * j / (n - 1))
            ca, sa = math.cos(a), math.sin(a)
            x = math.copysign(abs(ca) ** (2 / power), ca)
            y = math.copysign(abs(sa) ** (2 / power), sa)
            line.append((cx + dx + rx * x, cy + ry * y, z))
        g.append(line)
    return m.shell(g, thick, mat, w, trim, trim_r, lip)


def body(m):
    X, Y = (1, 0, 0), (0, 1, 0)
    def torso(v):
        z = v[2]
        if z > 1.21:
            t = smoothstep(1.21, 1.33, z)
            return {'spine': 1 - t, 'chest': t}
        t = smoothstep(1.02, 1.14, z)
        return {'hips': 1 - t, 'spine': t}
    m.loft([((0, 0, z), X, Y, rx, ry, 2.3) for z, rx, ry in
            [(.86, .10, .13), (.92, .145, .185), (1.0, .15, .19), (1.1, .135, .165), (1.2, .145, .18), (1.32, .17, .225), (1.44, .165, .235), (1.52, .12, .17), (1.6, .075, .085), (1.68, .07, .075)]],
           'cloth', torso, seg=20)
    # Breastplate: keeled front, split abdomen lames, backplate.
    ring_plate(m, [(1.20, .175, .195), (1.27, .205, .225), (1.36, .232, .25), (1.45, .222, .25), (1.515, .175, .215)], -84, 84, 15, 'enamel', 'chest', trim_r=.010, thick=.022)
    ring_plate(m, [(1.18, .165, .19), (1.30, .19, .235), (1.42, .195, .245), (1.51, .155, .21)], 98, 262, 13, 'steel', 'chest')
    # Central keel and collar
    m.tube([(.200, 0, 1.21), (.236, 0, 1.33), (.232, 0, 1.44), (.185, 0, 1.515)], [.012, .018, .016, .01], 'gold', 'chest', seg=8)
    for z, r in ((1.165, .172), (1.115, .168), (1.065, .172)):
        ring_plate(m, [(z - .032, r + .006, r + .034), (z + .03, r - .004, r + .02)], -88, 88, 13, 'steel', {'spine': .7, 'hips': .3} if z < 1.1 else 'spine', trim=None, lip=.004, thick=.014)
    ring_plate(m, [(1.50, .150, .175), (1.565, .125, .135), (1.61, .13, .135)], 0, 340, 22, 'enamel', {'chest': .7, 'neck': .3}, trim_r=.008)
    # Belt, buckle, pouches
    m.loft([((0, 0, z), X, Y, .165 + d, .205 + d, 2.4) for z, d in ((.965, 0), (.975, .012), (1.015, .012), (1.025, 0))], 'leather', 'hips', seg=22)
    m.ball((.185, 0, .995), (.02, .04, .04), 'gold', 'hips', seg=12, rows=6)
    m.ball((.200, 0, .995), (.014, .018, .018), 'redglow', 'hips', seg=8, rows=5)
    for y in (-.13, .13):
        m.stone((.10, y - .035, .90), (.17, y + .035, .985), 'leather', bevel=.018, jitter=.002, w='hips', cuts=0)
    # Faulds: hip plates hanging over the thighs
    def fauld(b):
        return lambda v: {'hips': .45 + .55 * smoothstep(.82, .97, v[2]), b: .55 - .55 * smoothstep(.82, .97, v[2])}
    for s, y in (('.L', 1), ('.R', -1)):
        a = (32, 122) if y > 0 else (-122, -32)
        ring_plate(m, [(.76, .20, .265), (.86, .195, .25), (.965, .165, .215)], a[0], a[1], 9, 'enamel', fauld('thigh' + s), trim_r=.008)
    # Tabard: torn red cloth front and back
    def strip(x0, half, zt, zb, bone, sgn, n=9, rows=9):
        g = []
        for i in range(rows):
            t = i / (rows - 1)
            line = []
            for j in range(n):
                u = j / (n - 1) * 2 - 1
                z = zt + (zb - zt) * t
                if i == rows - 1:
                    z += (.05 if j % 2 else -.03) + .02 * math.sin(j * 2.3)
                fold = .014 * math.sin(u * 7 + .6) * t
                line.append((x0 + sgn * (.02 * t + fold), u * half * (1 - .12 * t), z))
            g.append(line)
        return m.shell(g, .008, 'redcloth', bone)
    strip(.185, .085, .965, .50, 'tabard', 1)
    strip(-.175, .10, .965, .56, 'hips', -1)


def helm(m):
    X, Y = (1, 0, 0), (0, 1, 0)
    c = v3(.015, 0, 1.79)
    # Skull: smooth great-helm with a pointed face, dark behind the visor.
    prof = [(-.150, .092, .088), (-.115, .122, .110), (-.05, .140, .126), (.02, .146, .130), (.08, .138, .124), (.13, .110, .100), (.165, .06, .056), (.18, .018, .018)]
    m.loft([(c + v3(0, 0, z), X, Y, rx * .88, ry * .88, 2.2) for z, rx, ry in prof[:-1]], 'darksteel', 'head', seg=20)
    def face(z, a):
        # radius of the outer shell with a prow at the front
        rx = np.interp(z, [p[0] for p in prof], [p[1] for p in prof])
        ry = np.interp(z, [p[0] for p in prof], [p[2] for p in prof])
        prow = .036 * math.exp(-(a / .42) ** 2) * (1 - smoothstep(-.02, .14, z))
        return c + v3((rx + prow) * math.cos(a), ry * math.sin(a), z)
    def plate(zs, a0, a1, n, mat='enamel', trim='gold', r=.0065):
        g = [[face(z, math.radians(a0 + (a1 - a0) * j / (n - 1))) for j in range(n)] for z in zs]
        m.shell(g, .016, mat, 'head', trim, r, .005)
    plate([.034, .07, .11, .145, .168], -178, 178, 27)                 # crown
    plate([-.148, -.11, -.07, -.03, -.012], 5, 100, 11)                # cheeks
    plate([-.148, -.11, -.07, -.03, -.012], -100, -5, 11)
    plate([-.14, -.08, -.02, .038], 104, 256, 13, 'steel', None)       # nape
    # Brow ridge, nasal and crest
    m.tube([face(.034, math.radians(a)) + v3(.004, 0, .004) for a in range(-70, 71, 14)], [.008, .012, .014, .016, .018, .020, .018, .016, .014, .012, .008], 'gold', 'head', seg=8)
    m.tube([face(.05, 0) + v3(.006, 0, 0), face(-.02, 0) + v3(.012, 0, 0), face(-.10, 0) + v3(.008, 0, 0)], [.014, .012, .006], 'enamel', 'head', seg=8)
    m.tube([c + v3(.13, 0, .085), c + v3(.06, 0, .172), c + v3(-.03, 0, .185), c + v3(-.11, 0, .13), c + v3(-.135, 0, .04)], [.009, .014, .015, .013, .008], 'gold', 'head', seg=8)
    # Burning eyes behind the slit
    for s in (1, -1):
        m.tube([face(.006, s * math.radians(a)) - v3(.010, 0, 0) for a in (12, 24, 36, 48)], [.010, .015, .014, .007], 'redglow', 'head', seg=8, flat=.8)
        for k in range(3):   # breaths
            q = face(-.075 - .022 * k, s * .46)
            m.tube([q + v3(.006, -s * .014, 0), q + v3(-.004, s * .018, .004)], [.0045, .0045], 'darksteel', 'head', seg=6)
        # Horns: sweep up and back out of a gold socket
        root = c + v3(.02, s * .108, .10)
        pts = [root, root + v3(.02, s * .055, .05), root + v3(.035, s * .085, .125), root + v3(.02, s * .085, .21), root + v3(-.02, s * .055, .29), root + v3(-.055, s * .02, .345)]
        m.tube(pts, [.036, .034, .028, .021, .012, .003], 'bone', 'head', seg=12)
        m.tube([root - v3(0, s * .015, .012), root + v3(.006, s * .016, .014)], [.046, .042], 'gold', 'head', seg=12)


def arm(m):
    s = '.L'
    U, FA, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    w1 = limb('uparm' + s, 'forearm' + s, FA[2], FA[2])
    m.tube([U + v3(0, -.02, .02), U + v3(0, .02, -.1), FA, H + v3(0, 0, .02)], [.075, .066, .056, .044], 'cloth', w1, seg=14)
    m.tube([U + v3(0, -.10, -.02), U], [.07, .075], 'cloth', {'chest': .6, 'uparm.L': .4}, seg=12)
    # Pauldron: big layered shell, the knight's strongest shape
    def cap(scale, dz, dy, mat, trim=True, a0=-28, a1=88):
        g = []
        for i in range(7):
            e = math.radians(a0 + (a1 - a0) * i / 6)
            line = []
            for j in range(13):
                a = math.radians(-105 + 210 * j / 12)
                r = scale * math.cos(e)
                line.append(U + v3(r * math.sin(a) * 1.05, dy + r * math.cos(a) * .92, dz + scale * .92 * math.sin(e)))
            g.append(line)
        m.shell(g, .018, mat, {'uparm.L': .62, 'chest': .38}, 'gold' if trim else None, .009, .006)
    cap(.128, -.075, .015, 'steel', False, -30, 40)
    cap(.150, .0, .005, 'enamel', True, -18, 84)
    # spike studs
    for a, e in ((0, 40), (-50, 32), (50, 32)):
        a, e = math.radians(a), math.radians(e)
        d = v3(math.cos(e) * math.sin(a) * 1.05, math.cos(e) * math.cos(a) * .92, .92 * math.sin(e))
        q = U + v3(0, .005, 0) + d * .150
        m.tube([q - d * .01, q + d * .028, q + d * .062], [.022, .015, .003], 'gold', {'uparm.L': .62, 'chest': .38}, seg=8)
    def sleeve(top, bot, rows, a0, a1, n, mat, w, trim='gold'):
        g = []
        for t, r in rows:
            c = top + (bot - top) * t
            g.append([c + v3(r * math.sin(math.radians(a0 + (a1 - a0) * j / (n - 1))), r * math.cos(math.radians(a0 + (a1 - a0) * j / (n - 1))), 0) for j in range(n)])
        m.shell(g, .014, mat, w, trim, .007, .005)
    sleeve(U + v3(0, .02, -.13), FA + v3(0, 0, .06), [(0, .083), (1, .076)], -130, 130, 13, 'steel', 'uparm' + s, None)
    m.ball(FA + v3(-.012, .02, 0), (.066, .062, .06), 'enamel', {'uparm.L': .5, 'forearm.L': .5}, seg=12, rows=7)
    m.tube([FA + v3(-.05, .03, 0), FA + v3(-.10, .055, .012)], [.022, .004], 'gold', {'uparm.L': .5, 'forearm.L': .5}, seg=8)
    sleeve(FA + v3(0, 0, -.06), H + v3(0, 0, .015), [(0, .080), (.35, .078), (.75, .066), (1, .086)], -170, 170, 17, 'enamel', 'forearm' + s)
    # Gauntlet: chunky fist wrapped round a grip that runs along X
    w = 'hand' + s
    c = H + v3(.015, .002, -.085)
    m.stone(c + v3(-.052, -.034, -.015), c + v3(.052, .040, .075), 'darksteel', .024, .002, w, cuts=0)
    for k in range(4):
        x = -.040 + k * .027
        m.tube([c + v3(x, .040, .038), c + v3(x, .052, .0), c + v3(x, .030, -.034), c + v3(x, -.012, -.036), c + v3(x, -.032, -.012)], [.0165, .0170, .0165, .0155, .013], 'steel', w, seg=8)
        m.ball(c + v3(x, .050, .024), .0155, 'enamel', w, seg=8, rows=5)
    m.tube([c + v3(.045, -.02, .045), c + v3(.066, -.034, .012), c + v3(.050, -.038, -.022)], [.018, .017, .013], 'steel', w, seg=8)


def leg(m):
    s = '.L'
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    m.tube([T + v3(0, -.01, .03), (T + K) / 2, K, (K + A) / 2 + v3(-.015, 0, .03), A], [.108, .096, .072, .070, .05], 'cloth', limb('thigh' + s, 'shin' + s, K[2], K[2], .06), seg=14)
    m.ball(T, (.112, .10, .10), 'cloth', {'hips': .5, 'thigh.L': .5}, seg=14, rows=8)
    def wrap(top, bot, rows, a0, a1, n, mat, w, trim='gold', off=(0, 0)):
        g = []
        for t, r in rows:
            c = top + (bot - top) * t
            g.append([c + v3(off[0] + r * math.cos(math.radians(a0 + (a1 - a0) * j / (n - 1))), off[1] + r * math.sin(math.radians(a0 + (a1 - a0) * j / (n - 1))), 0) for j in range(n)])
        m.shell(g, .015, mat, w, trim, .0075, .005)
    wrap(T + v3(0, .005, -.10), K + v3(0, 0, .07), [(0, .118), (.5, .114), (1, .100)], -100, 120, 13, 'steel', 'thigh' + s, None)
    wj = {'thigh.L': .4, 'shin.L': .6}
    m.ball(K + v3(.045, 0, .005), (.062, .074, .078), 'enamel', wj, seg=14, rows=8)
    m.tube([K + v3(.085, 0, .02), K + v3(.135, 0, .045)], [.026, .004], 'gold', wj, seg=8)
    wrap(K + v3(0, 0, -.055), A + v3(0, 0, .045), [(0, .096), (.25, .101), (.6, .088), (1, .082)], -178, 178, 19, 'enamel', 'shin' + s)
    m.tube([K + v3(.100, 0, -.07), (K + A) / 2 + v3(.110, 0, 0), A + v3(.083, 0, .05)], [.007, .011, .006], 'gold', 'shin' + s, seg=6)
    # Sabaton
    w = 'foot' + s
    F = lambda x, z, ry, rz: (v3(A[0] + x, A[1] + x * .10, z), (0, 1, 0), (0, 0, 1), ry, rz, 2.8)
    m.loft([F(-.085, .055, .03, .035), F(-.07, .058, .058, .055), F(-.01, .072, .066, .070), F(.07, .058, .070, .056), F(.15, .042, .066, .040), F(.205, .030, .046, .028), F(.235, .022, .018, .016)], 'darksteel', w, seg=14)
    for x, top, half in ((-.005, .150, .080), (.055, .126, .084), (.115, .104, .082), (.172, .080, .066)):
        g = [[v3(A[0] + x + dx, A[1] + (x + dx) * .10 + half * d * math.sin(a), .016 + (top - .016) * d * math.cos(a) ** .7) for a in np.linspace(-1.5, 1.5, 11)] for dx, d in ((-.036, 1.03), (0, 1.0), (.034, .93))]
        m.shell(g, .010, 'enamel', w, None)
    m.ball(A + v3(0, .02, .015), (.07, .075, .06), 'steel', {'shin.L': .5, 'foot.L': .5}, seg=12, rows=6)


def cape(m):
    rows, n = 17, 19
    g = []
    for i in range(rows):
        t = i / (rows - 1)
        z = 1.545 - 1.30 * t
        half = .20 + .23 * t ** .8
        x = -.185 - .175 * t ** .85 + .02 * math.sin(t * 5)
        line = []
        for j in range(n):
            u = j / (n - 1) * 2 - 1
            fold = .040 * t ** .7 * math.cos(u * 11 + .5) + .012 * t * math.cos(u * 23)
            wrap = .10 * u * u * (1 - .35 * t)
            zz = z + .02 * (1 - abs(u))* (1 - t)
            if i >= rows - 2:
                k = (i - rows + 3) / 2
                zz += k * (.085 * ((j * 7919) % 5 / 4 - .55) + (.035 if j % 2 else -.045))
            line.append((x + fold + wrap, u * half, zz))
        g.append(line)
    def w(v):
        z = v[2]
        a = smoothstep(1.02, 1.28, z)
        b = smoothstep(.62, .88, z)
        r = {'cape1': a, 'cape2': (1 - a) * b, 'cape3': (1 - a) * (1 - b)}
        if z > 1.44:
            k = smoothstep(1.42, 1.54, z) * .8
            r = {q: x * (1 - k) for q, x in r.items()}
            r['chest'] = k
        return r
    # split: charcoal body, blood-red torn hem
    cut = rows - 3
    m.shell(g[:cut + 1], .010, 'cloth', w)
    m.shell(g[cut:], .011, 'redcloth', w)
    m.tube([(-.10, -.215, 1.535), (-.185, -.12, 1.56), (-.205, 0, 1.565), (-.185, .12, 1.56), (-.10, .215, 1.535)], [.024, .034, .036, .034, .024], 'cloth', 'chest', seg=10)
    for y in (-.17, .17):
        m.ball((.155, y, 1.485), (.018, .032, .032), 'gold', 'chest', seg=10, rows=6)
        m.tube([(.150, y, 1.49), (.06, y * 1.35, 1.56), (-.08, y * 1.25, 1.55)], [.012, .014, .018], 'cloth', 'chest', seg=8)


def blade(m):
    """Cinderblade: a broad fullered sword whose core burns. Grip along +X from the right fist."""
    c = v3(.035, -.347, .805)
    w = 'weapon'
    X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
    m.tube([c + X * -.13, c + X * .085], [.0175, .0175], 'leather', w, seg=10)
    m.ball(c + X * -.155, .032, 'gold', w, seg=12, rows=7)
    m.ball(c + X * -.182, .014, 'redglow', w, seg=8, rows=5)
    g = c + X * .105
    m.tube([g + Z * -.165 + X * .045, g + Z * -.10 + X * .005, g, g + Z * .10 + X * .005, g + Z * .165 + X * .045], [.010, .019, .028, .019, .010], 'gold', w, seg=10, flat=.8)
    m.ball(g + X * .008, (.032, .036, .038), 'gold', w, seg=12, rows=7)
    L = 1.02
    st = [(0, .050), (.05, .062), (.12, .055), (.35, .056), (.65, .060), (.82, .052), (.93, .030), (1, .003)]
    for side in (1,):
        V, F = [], []
        for t, h in st:
            q = g + X * (.03 + L * t)
            th = .015 * (1 - .55 * t)
            core = h * .30
            for z, y in ((h, 0), (core, th), (core * .8, th * .45), (-core * .8, th * .45), (-core, th), (-h, 0), (-core, -th), (-core * .8, -th * .45), (core * .8, -th * .45), (core, -th)):
                V.append(q + Z * z + Y * y)
        steel, hot = [], []
        for i in range(len(st) - 1):
            for k in range(10):
                f = [i * 10 + k, i * 10 + (k + 1) % 10, (i + 1) * 10 + (k + 1) % 10, (i + 1) * 10 + k]
                (hot if k in (2, 7) else steel).append(f)
        m.add(V, steel, 'steel', w, smooth=False)
        m.add(V, hot, 'redglow', w, smooth=False)


def pike(m):
    """Hellpike: a long black-iron shaft with a barbed, burning head. Grip along +X from the right fist."""
    c, w = v3(.035, -.347, .805), 'weapon'
    X, Z = v3(1, 0, 0), v3(0, 0, 1)
    m.tube([c + X * -.92, c + X * -.2, c + X * .5, c + X * 1.02], [.0185, .0195, .0195, .0185], 'darksteel', w, seg=10)
    for x in (-.16, .0, .16, .52, .66):
        m.tube([c + X * (x - .055), c + X * (x + .055)], [.0245, .0245], 'leather', w, seg=9)
    m.tube([c + X * -.90, c + X * -1.0, c + X * -1.12], [.030, .024, .003], 'gold', w, seg=8)
    g = c + X * 1.04
    m.loft([(g + X * x, v3(0, 1, 0), Z, r, r) for x, r in ((-.06, .024), (-.03, .042), (.03, .042), (.06, .028))], 'gold', w, seg=12)
    for s in (1, -1):
        m.tube([g + Z * s * .02, g + Z * s * .11 + X * .0, g + Z * s * .155 + X * .09, g + Z * s * .12 + X * .22], [.020, .026, .020, .003], 'steel', w, seg=8, flat=.5)
        m.tube([g + v3(0, s * .02, 0), g + v3(.02, s * .085, 0), g + v3(.12, s * .10, 0)], [.016, .017, .003], 'steel', w, seg=7)
    st = [(.04, .030), (.10, .070), (.18, .078), (.32, .050), (.46, .002)]
    V, F, H = [], [], []
    for x, h in st:
        th = .020 * (h / .078 + .15)
        core = h * .34
        for z, y in ((h, 0), (core, th), (core * .8, th * .4), (-core * .8, th * .4), (-core, th), (-h, 0), (-core, -th), (-core * .8, -th * .4), (core * .8, -th * .4), (core, -th)):
            V.append(g + X * x + v3(0, y, z))
    for i in range(len(st) - 1):
        for k in range(10):
            (H if k in (2, 7) else F).append([i * 10 + k, i * 10 + (k + 1) % 10, (i + 1) * 10 + (k + 1) % 10, (i + 1) * 10 + k])
    m.add(V, F, 'steel', w, smooth=False)
    m.add(V, H, 'redglow', w, smooth=False)
    m.shell([[g + X * -.10 + v3(0, .02 * math.sin(j), 0) + Z * (-.03 - .24 * t) + X * (-.10 * t + (j - 2) * .035) for j in range(5)] for t in (0, .3, .6, .85, 1)], .006, 'redcloth', w)


def fists(m):
    """Doomfists: oversized iron gauntlets with molten knuckles, one on each hand."""
    for side, y in (('.L', 1), ('.R', -1)):
        w = 'hand' + side
        c = P[w] + v3(.015, 0, -.095)
        m.stone(c + v3(-.105, -.090, -.085), c + v3(.105, .090, .105), 'darksteel', .036, .003, w, cuts=1)
        for k in range(4):
            x = -.076 + k * .051
            m.stone(c + v3(x - .023, y * .085 - .032, -.085), c + v3(x + .023, y * .085 + .032, .035), 'steel', .012, .002, w, cuts=0)
            m.tube([c + v3(x, y * .055, -.080), c + v3(x, y * .062, -.135)], [.021, .003], 'gold', w, seg=6)
        m.stone(c + v3(-.080, y * .118 - .010, -.030), c + v3(.080, y * .118 + .010, .010), 'emberglow', .006, .001, w, cuts=0)
        m.ball(c + v3(0, y * .10, .065), (.040, .026, .036), 'emberglow', w, seg=12, rows=7)
        m.ring_cord([c + v3(.048 * math.cos(a), y * .108, .065 + .044 * math.sin(a)) for a in np.linspace(0, 6.283, 14, endpoint=False)], .010, 'gold', w)
        f = 'forearm' + side
        top, bot = P[f] * .42 + P[w] * .58, P[w] + v3(0, 0, .02)
        g = [[(top + (bot - top) * t) + v3(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)] for t, r in ((0, .092), (.4, .100), (.8, .112), (1, .125))]
        m.shell(g, .014, 'darksteel', f, 'gold', .010, closed=True)
        for k in range(3):
            a = (.6 + .97 * k) * y
            q = (top + bot) / 2 + .108 * v3(math.cos(a), math.sin(a), 0)
            d = unit(v3(math.cos(a), math.sin(a), .6))
            m.tube([q, q + d * .075], [.020, .003], 'gold', f, seg=6)


def build(weapon=blade):
    m = Mesh(3)
    body(m)
    h0 = len(m.V)
    helm(m)
    piv = v3(0, 0, 1.62)           # heroic proportions: a slightly oversized helm reads better from above
    for i in range(h0, len(m.V)):
        m.V[i] = piv + (m.V[i] - piv) * 1.13
    cape(m)
    a, f = m.mark()
    arm(m); leg(m)
    m.mirror(a, f)
    weapon(m)
    return m


if __name__ == '__main__':
    import sys, time
    out = sys.argv[1]
    reset()
    m = build()
    ob = m.object('knight')
    print('TRIS', tris(ob))
    for i, (loc, tgt) in enumerate((((3.2, 2.2, 1.9), (0, 0, 1.1)), ((-2.7, -2.7, 3.1), (0, 0, 1.0)))):
        for l in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
            bpy.data.objects.remove(l)
        world(0x4a4450, .8)
        light('AREA', (3, -3, 4), 0xffe0c0, 260, size=2)
        light('AREA', (-3, 2, 3), 0xff7a30, 200, size=1.5)
        light('AREA', (-2, -4, 3), 0xb0c0ff, 160, size=2)
        cam = game_camera((0, 0, 1), res=(620, 760))
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.angle = math.radians(38)
        t = time.time()
        render(f'{out}/knight_{i}.png', 20)
        print('render', time.time() - t)
