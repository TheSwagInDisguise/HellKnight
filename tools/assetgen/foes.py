"""The rest of the bestiary, built in the knight's units (hips near 0.95) and scaled in the game."""
import math
import numpy as np
from lib import *

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)


def biped(hips=(0, 0, .98), spine=(0, 0, 1.12), chest=(0, 0, 1.30), neck=(0, 0, 1.56), head=(.01, 0, 1.63), sh=(0, .275, 1.47), el=(0, .325, 1.17),
          ha=(0, .345, .89), th=(0, .125, .93), kn=(.015, .145, .52), an=(-.01, .155, .11), legs=True, extra=None):
    B = {'hips': (None, hips), 'spine': ('hips', spine), 'chest': ('spine', chest), 'neck': ('chest', neck), 'head': ('neck', head)}
    for s, y in (('.L', 1), ('.R', -1)):
        f = lambda p: (p[0], p[1] * y, p[2])
        B.update({'uparm' + s: ('chest', f(sh)), 'forearm' + s: ('uparm' + s, f(el)), 'hand' + s: ('forearm' + s, f(ha))})
        if legs:
            B.update({'thigh' + s: ('hips', f(th)), 'shin' + s: ('thigh' + s, f(kn)), 'foot' + s: ('shin' + s, f(an))})
    B.update(extra or {})
    return B


class Foe:
    """Bones plus the small vocabulary every creature is built from."""

    def __init__(self, bones, seed):
        self.B = bones
        self.P = {k: np.array(v[1], float) for k, v in bones.items()}
        self.m = Mesh(seed)

    def near(self, *segs, power=5):
        S = [(n, self.P[a] if isinstance(a, str) else np.asarray(a, float), self.P[b] if isinstance(b, str) else np.asarray(b, float)) for n, a, b in segs]
        def f(v):
            out = {}
            for n, a, b in S:
                ab = b - a
                t = min(1, max(0, np.dot(v - a, ab) / max(1e-9, np.dot(ab, ab))))
                out[n] = out.get(n, 0) + 1 / (np.linalg.norm(v - a - ab * t) + .02) ** power
            t = sum(out.values())
            r = {k: x / t for k, x in out.items() if x / t > .04}
            t = sum(r.values())
            return {k: x / t for k, x in r.items()}
        return f

    def core(self):
        return self.near(('hips', 'hips', 'spine'), ('spine', 'spine', 'chest'), ('chest', 'chest', 'neck'), ('neck', 'neck', 'head'))

    def armw(self, s='.L'):
        p = self.P
        return self.near(('chest', 'chest', 'uparm' + s), ('uparm' + s, 'uparm' + s, 'forearm' + s), ('forearm' + s, 'forearm' + s, 'hand' + s), ('hand' + s, 'hand' + s, p['hand' + s] + v3(.03, 0, -.12)))

    def legw(self, s='.L'):
        p = self.P
        return self.near(('hips', 'hips', 'thigh' + s), ('thigh' + s, 'thigh' + s, 'shin' + s), ('shin' + s, 'shin' + s, 'foot' + s), ('foot' + s, 'foot' + s, p['foot' + s] + v3(.12, 0, -.06)))

    def bone(self, a, b, r, w, mat='oldbone', knob=1.7, seg=10):
        """A long bone with swollen ends."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = b - a
        self.m.tube([a, a + L * .08, a + L * .22, a + L * .5, a + L * .78, a + L * .92, b], [r * knob, r * knob * .92, r * 1.02, r * .86, r * 1.02, r * knob * .92, r * knob], mat, w, seg=seg)

    def skull(self, c, r, w, eye, jaw=None, mat='oldbone', teeth=True):
        """A forward-facing skull of radius r centred on c."""
        m, c = self.m, np.asarray(c, float)
        m.ball(c + v3(-.10 * r, 0, .18 * r), (1.02 * r, .86 * r, .92 * r), mat, w, seg=20, rows=12)
        m.ball(c + v3(.50 * r, 0, -.30 * r), (.48 * r, .56 * r, .46 * r), mat, w, seg=16, rows=8)
        for s in (1, -1):
            m.ball(c + v3(.60 * r, s * .56 * r, -.16 * r), (.26 * r, .20 * r, .20 * r), mat, w, seg=10, rows=6)
            m.tube([c + v3(.80 * r, s * .12 * r, .26 * r), c + v3(.82 * r, s * .38 * r, .34 * r), c + v3(.60 * r, s * .66 * r, .18 * r)], [.10 * r, .13 * r, .09 * r], mat, w, seg=8)
            m.ball(c + v3(.78 * r, s * .34 * r, .06 * r), (.17 * r, .22 * r, .20 * r), 'mortar', w, seg=10, rows=6)
            if eye:
                m.ball(c + v3(.88 * r, s * .34 * r, .06 * r), (.10 * r, .13 * r, .115 * r), eye, w, seg=10, rows=6)
        m.ball(c + v3(.96 * r, 0, -.22 * r), (.06 * r, .09 * r, .12 * r), 'mortar', w, seg=8, rows=5)
        j = jaw or w
        m.tube([c + v3(.02 * r, .60 * r, -.42 * r), c + v3(.50 * r, .48 * r, -.78 * r), c + v3(.84 * r, 0, -.86 * r), c + v3(.50 * r, -.48 * r, -.78 * r), c + v3(.02 * r, -.60 * r, -.42 * r)], [.13 * r, .15 * r, .16 * r, .15 * r, .13 * r], mat, j, seg=8)
        if teeth:
            for i in range(7):
                a = math.radians(-54 + 18 * i)
                q = c + v3((.42 + .54 * math.cos(a)) * r, .50 * r * math.sin(a), -.60 * r)
                m.tube([q + v3(0, 0, .06 * r), q + v3(0, 0, -.09 * r)], [.062 * r, .05 * r], 'bone', w, seg=6)

    def cloth(self, rows, mat, w, thick=.012, closed=False):
        self.m.shell(rows, thick, mat, w, closed=closed)

    def robe(self, prof, mat, w, seg=28, folds=.05, tear=.06, a0=0, a1=360, freq=7):
        """prof: (z, rx, ry, dx). A hanging cone of cloth with folds growing toward a torn hem."""
        closed = a1 - a0 >= 360
        g, n = [], len(prof)
        for i, (z, rx, ry, dx) in enumerate(prof):
            t = i / (n - 1)
            row = []
            for j in range(seg):
                a = math.radians(a0 + (a1 - a0) * j / (seg if closed else seg - 1))
                k = 1 + folds * t * math.sin(a * freq + .8) + folds * .4 * t * math.sin(a * freq * 2 + 2)
                zz = z
                if i == n - 1:
                    zz += tear * (((j * 7919) % 5) / 4 - .5) + (tear * .5 if j % 2 else -tear * .5)
                row.append(v3(dx + rx * k * math.cos(a), ry * k * math.sin(a), zz))
            g.append(row)
        self.m.shell(g, .012, mat, w, closed=closed)

    def chain(self, pts, r, mat='iron', w=None, step=1.5):
        """Interlocking links along a polyline."""
        pts = [np.asarray(p, float) for p in pts]
        L = [0]
        for a, b in zip(pts, pts[1:]):
            L.append(L[-1] + np.linalg.norm(b - a))
        n = max(2, int(L[-1] / (r * step * 2)))
        for i in range(n):
            d = L[-1] * (i + .5) / n
            k = max(0, min(len(pts) - 2, int(np.searchsorted(L, d)) - 1))
            t = unit(pts[k + 1] - pts[k])
            c = pts[k] + t * (d - L[k])
            u = unit(np.cross(t, Z if abs(t[2]) < .9 else X))
            if i % 2:
                u = np.cross(t, u)
            loop = [c + t * math.cos(a) * r * 1.35 + u * math.sin(a) * r for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
            self.m.ring_cord(loop, r * .34, mat, w, seg=5)

    def claw(self, h, w, mat, tip, s=1.0, spread=1.0, side=1):
        """A clawed hand hanging from a wrist at h, fingers down and slightly forward."""
        m, h = self.m, np.asarray(h, float)
        m.ball(h + v3(.01, 0, -.05) * s, np.array((.052, .040, .062)) * s, mat, w, seg=12, rows=7)
        for k in range(4):
            q = h + v3(.045 - .030 * k, .012 * side, -.090) * s
            d = unit(v3(.42 - .24 * k * spread, .10 * side, -1))
            e = q + d * .075 * s
            f = e + unit(d + v3(.25, -.25 * side, 0)) * .055 * s
            m.tube([q, e, f], np.array([.020, .017, .013]) * s, mat, w, seg=7)
            m.tube([f, f + unit(d + v3(.45, -.4 * side, .1)) * .07 * s], [.012 * s, .002], tip, w, seg=6)
        q = h + v3(.045, -.030 * side, -.045) * s
        m.tube([q, q + v3(.055, -.02 * side, -.03) * s, q + v3(.085, -.015 * side, -.075) * s], np.array([.020, .016, .004]) * s, mat, w, seg=7)


# ---------------------------------------------------------------- Bone Archer

ARCHER = biped(extra={
    'jaw': ('head', (.03, 0, 1.68)), 'cape1': ('chest', (-.12, 0, 1.50)), 'cape2': ('cape1', (-.20, 0, 1.12)), 'cape3': ('cape2', (-.25, 0, .74)),
    'nock': ('hand.R', (.05, -.345, .81))})


def archer():
    f = Foe(ARCHER, 31); m, P = f.m, f.P
    core = f.core()
    # Spine and pelvis
    for i in range(9):
        z = 1.00 + .062 * i
        m.ball((-.035, 0, z), (.036, .042, .026), 'oldbone', core, seg=9, rows=5)
        m.tube([(-.06, 0, z), (-.105, 0, z - .02)], [.016, .005], 'oldbone', core, seg=6)
    m.ball((0, 0, .965), (.085, .13, .070), 'oldbone', 'hips', seg=16, rows=8)
    for s in (1, -1):
        m.tube([(-.05, s * .04, .96), (-.02, s * .13, 1.03), (.06, s * .14, 1.02), (.075, s * .07, .92)], [.030, .038, .034, .026], 'oldbone', 'hips', seg=9)
    # Ribs
    for i in range(6):
        z = 1.215 + .050 * i
        r = (.115, .138, .152, .155, .146, .120)[i]
        for s in (1, -1):
            pts = [v3(-.04 + r * 1.02 * (1 - math.cos(a)) - .02, s * r * math.sin(a) * 1.08, z + .035 * math.cos(a) - .012 * i * 0) for a in np.linspace(.12, 2.55, 9)]
            m.tube(pts, [.017, .018, .018, .018, .018, .017, .016, .015, .013], 'oldbone', 'chest', seg=7)
    m.tube([(.185, 0, 1.24), (.205, 0, 1.34), (.180, 0, 1.47)], [.018, .026, .030], 'oldbone', 'chest', seg=8, flat=.5)
    m.ball((.07, 0, 1.36), (.055, .06, .075), 'greenglow', 'chest', seg=12, rows=7)      # a trapped soul
    for s in (1, -1):
        m.tube([(.165, s * .03, 1.485), (.10, s * .14, 1.515), (0, s * .25, 1.50)], [.018, .016, .020], 'oldbone', 'chest', seg=7)
    f.skull((.055, 0, 1.755), .125, 'head', 'greenglow', 'jaw')
    # Hood and cloak
    g = []
    for i, (z, rx, ry, dx) in enumerate(((1.555, .150, .185, -.02), (1.62, .165, .178, -.005), (1.70, .182, .180, 0), (1.79, .190, .180, 0), (1.87, .182, .164, -.01), (1.935, .155, .130, -.03), (1.985, .110, .085, -.055), (2.015, .055, .040, -.085), (2.03, .008, .006, -.11))):
        o = 50 * (1 - smoothstep(1.84, 1.97, z)) * (1 if z > 1.6 else .8)
        g.append([v3(.012 + dx + rx * 1.1 * math.cos(q), ry * math.sin(q), z) for q in np.radians(np.linspace(o, 360 - o, 19))])
    m.shell(g, .014, 'greencloth', lambda v: {'head': 1} if v[2] > 1.66 else {'head': .5, 'chest': .5})
    m.tube([(.09 * math.cos(a) * 1.5 - .02, .19 * math.sin(a), 1.555 + .02 * math.cos(a * 3)) for a in np.linspace(.75, 5.53, 13)], [.030, .040, .046, .050, .050, .048, .048, .050, .050, .048, .044, .040, .030], 'greencloth', 'chest', seg=9)
    def cw(v):
        a, b = smoothstep(1.0, 1.25, v[2]), smoothstep(.62, .86, v[2])
        r = {'cape1': a, 'cape2': (1 - a) * b, 'cape3': (1 - a) * (1 - b)}
        k = smoothstep(1.38, 1.52, v[2]) * .85
        return {**{q: x * (1 - k) for q, x in r.items()}, 'chest': k}
    g = []
    for i in range(14):
        t = i / 13
        row = []
        for j in range(17):
            u = j / 8 - 1
            half = .215 + .13 * t
            z = 1.55 - 1.12 * t + (0 if i < 13 else .09 * (((j * 7919) % 5) / 4 - .5) + (.04 if j % 2 else -.04))
            row.append(v3(-.13 - .13 * t + .15 * u * u * (1 - .4 * t) + .030 * t * math.cos(u * 10), u * half, z))
        g.append(row)
    m.shell(g, .010, 'greencloth', cw)
    # Belt and torn loincloth
    m.loft([((0, 0, z), X, Y, .105, .150, 2.3) for z in (1.035, 1.085)], 'leather', 'hips', seg=18)
    m.ball((.108, 0, 1.06), (.016, .032, .032), 'iron', 'hips', seg=10, rows=6)
    for x0, sg in ((.10, 1), (-.095, -1)):
        g = [[v3(x0 + sg * (.03 * t + .010 * math.sin(u * 8)), u * (.085 - .02 * t), 1.05 - .36 * t + (.03 * (-1) ** j if t == 1 else 0)) for j, u in enumerate(np.linspace(-1, 1, 7))] for t in np.linspace(0, 1, 7)]
        m.shell(g, .008, 'redcloth', 'hips')
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    m.ball(U, .042, 'oldbone', 'uparm.L', seg=10, rows=6)
    f.bone(U, E, .022, 'uparm.L'); f.bone(E + v3(0, .012, 0), H + v3(0, .010, 0), .014, 'forearm.L'); f.bone(E + v3(0, -.014, 0), H + v3(0, -.012, 0), .013, 'forearm.L')
    m.tube([E + v3(0, 0, -.10), H + v3(0, 0, .03)], [.036, .034], 'leather', 'forearm.L', seg=10)
    m.ball(H + v3(.01, 0, -.03), (.034, .028, .036), 'oldbone', 'hand.L', seg=9, rows=5)
    for k in range(4):
        q = H + v3(.045 - .024 * k, .022, -.05)
        m.tube([q, q + v3(.004, .012, -.030), q + v3(.002, -.020, -.048), q + v3(0, -.038, -.026)], [.0115, .011, .010, .008], 'oldbone', 'hand.L', seg=6)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    f.bone(T, K, .029, 'thigh.L'); f.bone(K + v3(.012, 0, -.02), A + v3(.01, 0, .02), .022, 'shin.L'); f.bone(K + v3(-.018, .02, -.05), A + v3(-.014, .016, .04), .010, 'shin.L')
    m.ball(K + v3(.035, 0, .005), (.028, .034, .036), 'oldbone', 'shin.L', seg=9, rows=6)
    for k in (-1, 0, 1):
        m.tube([A + v3(-.03, .012 * k, -.05), A + v3(.07, .022 * k, -.055), A + v3(.16, .034 * k, -.088)], [.022, .018, .012], 'oldbone', 'foot.L', seg=7)
    m.ball(A + v3(-.03, 0, -.06), (.040, .032, .034), 'oldbone', 'foot.L', seg=9, rows=5)
    m.mirror(*a0)
    # One rusted pauldron keeps the outline uneven
    g = [[P['uparm.L'] + v3(.105 * math.cos(e) * math.sin(a), .02 + .10 * math.cos(e) * math.cos(a), -.02 + .10 * math.sin(e)) for a in np.linspace(-1.9, 1.9, 11)] for e in np.linspace(-.5, 1.4, 6)]
    m.shell(g, .013, 'iron', {'uparm.L': .6, 'chest': .4}, 'gold', .007)
    # Bow in the left hand (limbs in the hand's own forward/up plane), string and arrow drawn by the right
    c = P['hand.L'] + v3(.05, 0, -.055)
    limb = lambda s: [c, c + v3(.035, 0, s * .12), c + v3(.055, 0, s * .28), c + v3(-.01, 0, s * .46), c + v3(-.12, 0, s * .60), c + v3(-.125, 0, s * .68)]
    for s in (1, -1):
        m.tube(limb(s), [.022, .021, .020, .017, .012, .008], 'wood', 'hand.L', seg=8, flat=1.3)
        m.tube([c + v3(-.12, 0, s * .60), P['nock']], [.0045, .0045], 'string', lambda v: {'hand.L': 1} if v[1] > 0 else {'nock': 1}, seg=5, ends=False)
        m.ball(c + v3(.03, 0, s * .14), .026, 'gold', 'hand.L', seg=9, rows=5)
    m.tube([c + v3(0, 0, -.06), c + v3(0, 0, .06)], [.026, .026], 'leather', 'hand.L', seg=9)
    n = P['nock']
    m.tube([n + v3(-.01, 0, 0), n + v3(.74, 0, 0)], [.0085, .0085], 'wood', 'nock', seg=6)
    m.loft([(n + v3(x, 0, 0), Y, Z, r, r * .35) for x, r in ((.72, .010), (.75, .040), (.88, .002))], 'greenglow', 'nock', seg=6, smooth=False)
    for k in range(3):
        a = k * 2.094
        d = v3(0, math.cos(a), math.sin(a))
        m.shell([[n + v3(.02, 0, 0) + d * .006, n + v3(.14, 0, 0) + d * .006], [n + v3(-.01, 0, 0) + d * .038, n + v3(.10, 0, 0) + d * .034]], .003, 'redcloth', 'nock')
    # Quiver
    q0, q1 = v3(-.19, .10, 1.10), v3(-.20, -.13, 1.52)
    m.tube([q0, (q0 + q1) / 2, q1], [.050, .056, .062], 'leather', 'chest', seg=12, cap=(True, True))
    d = unit(q1 - q0)
    for k in range(5):
        o = v3(.028 * math.cos(k * 1.3), .028 * math.sin(k * 1.3), 0)
        m.tube([q1 + o, q1 + o + d * (.13 + .02 * (k % 2))], [.007, .007], 'wood', 'chest', seg=5)
        m.tube([q1 + o + d * .08, q1 + o + d * (.15 + .02 * (k % 2))], [.020, .012], 'redcloth', 'chest', seg=5, flat=.35)
    return m


# ---------------------------------------------------------------- Brute

BRUTE = biped(hips=(-.12, 0, .86), spine=(-.09, 0, 1.02), chest=(.04, 0, 1.26), neck=(.26, 0, 1.46), head=(.34, 0, 1.47), sh=(.06, .43, 1.45), el=(.02, .60, 1.05), ha=(.14, .62, .64),
              th=(-.10, .20, .84), kn=(.06, .25, .48), an=(-.06, .26, .14), extra={'jaw': ('head', (.38, 0, 1.42))})


def brute():
    f = Foe(BRUTE, 32); m, P = f.m, f.P
    core = f.core()
    m.tube([(-.16, 0, .78), (-.12, 0, .90), (-.06, 0, 1.06), (.0, 0, 1.24), (.08, 0, 1.40), (.20, 0, 1.47), (.30, 0, 1.49)], [.20, .27, .32, .37, .36, .25, .17], 'hide', core, seg=22, flat=.80)
    # Shaggy mantle over the hump
    for i in range(5):
        for j in range(9 - (i % 2)):
            a = math.radians(-100 + (200 / (8 - (i % 2))) * j)
            t = i / 4
            c = v3(.15 - .30 * t, 0, 1.42 - .22 * t)
            r = .36 + .04 * math.sin(t * 3.1)
            q = c + v3(-.20 * math.cos(a) * (.4 + .6 * t), r * math.sin(a), .33 * math.cos(a) * (1 - .55 * t))
            d = unit(v3(-.75, .25 * math.sin(a), -.45))
            m.tube([q, q + d * .10, q + d * (.20 + .03 * (j % 2))], [.070, .052, .004], 'fur', core, seg=6, flat=.55)
    # Pale chest plate and belly
    for i, (x, z, r) in enumerate(((.17, .95, .17), (.225, 1.06, .20), (.285, 1.18, .215), (.345, 1.30, .20))):
        m.ball((x, 0, z), (.09, r, .085), 'palecloth' if i < 0 else 'oldbone', core, seg=16, rows=7)
    # Head: low, heavy-browed, tusked
    h = P['head']
    m.ball(h + v3(.10, 0, .03), (.17, .145, .135), 'oldbone', 'head', seg=18, rows=10)
    m.ball(h + v3(.21, 0, -.035), (.115, .110, .075), 'oldbone', 'head', seg=14, rows=8)
    m.tube([h + v3(.13, .13, .07), h + v3(.235, .07, .075), h + v3(.255, 0, .045), h + v3(.235, -.07, .075), h + v3(.13, -.13, .07)], [.030, .042, .034, .042, .030], 'oldbone', 'head', seg=9)
    m.tube([h + v3(.06, .10, -.085), h + v3(.22, .085, -.115), h + v3(.295, 0, -.115), h + v3(.22, -.085, -.115), h + v3(.06, -.10, -.085)], [.038, .040, .042, .040, .038], 'oldbone', 'jaw', seg=9)
    m.ball(h + v3(.20, 0, -.080), (.085, .085, .030), 'mortar', 'head', seg=12, rows=5)
    for s in (1, -1):
        m.ball(h + v3(.232, s * .070, .022), (.034, .034, .028), 'mortar', 'head', seg=9, rows=5)
        m.ball(h + v3(.250, s * .068, .022), (.024, .025, .020), 'redglow', 'head', seg=9, rows=5)
        m.tube([h + v3(.265, s * .062, -.10), h + v3(.305, s * .085, -.05), h + v3(.30, s * .095, .03)], [.024, .018, .003], 'bone', 'jaw', seg=8)
        m.tube([h + v3(.04, s * .11, .08), h + v3(.02, s * .20, .14), h + v3(.04, s * .27, .25), h + v3(.12, s * .27, .38), h + v3(.20, s * .235, .47)], [.056, .052, .042, .026, .004], 'horn', 'head', seg=12)
        m.tube([h + v3(.035, s * .115, .085), h + v3(.025, s * .165, .115)], [.070, .064], 'iron', 'head', seg=12)
        m.tube([h + v3(.02, s * .13, .0), h + v3(-.03, s * .23, .02), h + v3(-.07, s * .27, -.03)], [.036, .030, .004], 'hide', 'head', seg=8, flat=.5)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    aw = f.armw()
    m.tube([U + v3(.02, -.16, .0), U + v3(0, .02, -.01), (U + E) / 2 + v3(.01, .02, .02), E, (E + H) / 2 + v3(0, .02, .03), H], [.17, .185, .150, .115, .145, .095], 'hide', aw, seg=16)
    m.tube([E + v3(-.09, .03, .0), E + v3(-.19, .06, .03)], [.045, .005], 'horn', {'uparm.L': .5, 'forearm.L': .5}, seg=8)
    # Iron bracer and huge claws
    m.tube([E * .62 + H * .38 + v3(0, .012, 0), E * .2 + H * .8 + v3(0, .008, 0), H + v3(0, 0, .01)], [.168, .150, .122], 'iron', 'forearm.L', seg=16, ends=False)
    for k in range(3):
        a = -.9 + .9 * k
        q = E * .4 + H * .6 + v3(.150 * math.sin(a), .150 * math.cos(a), 0)
        m.tube([q, q + v3(.10 * math.sin(a), .10 * math.cos(a), .02)], [.032, .003], 'steel', 'forearm.L', seg=7)
    f.claw(H + v3(.01, 0, -.02), 'hand.L', 'hide', 'bone', 1.75)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    m.tube([T + v3(-.01, -.03, .06), T + v3(.03, .01, -.08), K, (K + A) / 2 + v3(-.02, 0, .02), A], [.175, .175, .118, .108, .080], 'hide', f.legw(), seg=14)
    m.ball(K + v3(.075, .0, .01), (.075, .100, .095), 'oldbone', {'thigh.L': .4, 'shin.L': .6}, seg=12, rows=7)
    m.ball(A + v3(.06, 0, -.070), (.150, .105, .072), 'iron', 'foot.L', seg=14, rows=7)
    for k in (-1, 0, 1):
        m.tube([A + v3(.16, .055 * k, -.085), A + v3(.24, .066 * k, -.115)], [.034, .004], 'horn', 'foot.L', seg=7)
    m.mirror(*a0)
    # Bone shoulder plate on the right, broken chains across the body
    U = P['uparm.R']
    g = [[U + v3(.215 * math.cos(e) * math.sin(a), -.02 - .205 * math.cos(e) * math.cos(a), .0 + .215 * math.sin(e)) for a in np.linspace(-1.9, 1.9, 13)] for e in np.linspace(-.35, 1.42, 7)]
    m.shell(g, .024, 'oldbone', {'uparm.R': .6, 'chest': .4}, 'iron', .013)
    for a, e in ((0, .75), (-.9, .5), (.9, .5)):
        d = v3(math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))
        m.tube([U + d * .205, U + d * .33], [.040, .003], 'horn', {'uparm.R': .6, 'chest': .4}, seg=8)
    f.chain([(-.02 + .40 * math.cos(a) * 1.0, .40 * math.sin(a), 1.0 + .05 * math.sin(a)) for a in np.linspace(-2.2, 2.2, 22)], .036, 'iron', core)
    f.chain([(.30, .16, .97), (.34, .19, .82), (.33, .20, .66)], .034, 'iron', 'hips')
    m.loft([((-.11, 0, z), X, Y, .245 + d, .285 + d, 2.3) for z, d in ((.80, 0), (.81, .012), (.89, .012), (.90, 0))], 'leather', 'hips', seg=22)
    f.robe([(.88, .27, .30, -.10), (.74, .29, .33, -.09), (.58, .30, .35, -.08)], 'fur', 'hips', seg=26, folds=.10, tear=.14)
    return m


# ---------------------------------------------------------------- Wisp

WISP = {'hips': (None, (0, 0, .62)), 'head': ('hips', (0, 0, .62)), 'jaw': ('head', (.05, 0, .53)), 'tail1': ('head', (-.06, 0, .86)), 'tail2': ('tail1', (-.14, 0, 1.10)), 'tail3': ('tail2', (-.24, 0, 1.32))}


def wisp():
    """A screaming skull wrapped in soul-fire. The fire is baked white so the game can tint it per depth."""
    f = Foe(WISP, 33); m, P = f.m, f.P
    f.skull((.045, 0, .66), .225, 'head', 'soulhot', 'jaw', mat='bone')
    w = f.near(('head', (0, 0, .62), (-.05, 0, .82)), ('tail1', 'tail1', 'tail2'), ('tail2', 'tail2', 'tail3'), ('tail3', 'tail3', v3(-.34, 0, 1.5)), power=4)
    r = m.rng
    for k in range(15):         # licks grow out of the crown and back, leaving the face clear
        a = math.radians(66 + 228 * ((k * .618) % 1))
        e = -.70 + 1.75 * ((k * .381) % 1)
        d = v3(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        q = v3(-.02, 0, .68) + d * v3(.215, .180, .190)
        L = r.uniform(.34, .62) * (1 + .5 * max(0, d[2]))
        up = v3(-.34, 0, 1)
        side = v3(d[0] * .35, d[1], 0)
        m.tube([q - d * .05, q + d * .09 + up * L * .18, q + side * .20 + up * L * .48, q + side * .10 + up * L * .76, q + side * .24 + up * L], [.045, .058, .040, .024, .003], 'soulfire', w, seg=7)
    m.tube([(-.05, 0, .80), (-.08, .03, .94), (-.15, -.03, 1.12), (-.25, .03, 1.30), (-.34, -.02, 1.46)], [.12, .095, .070, .038, .004], 'soulfire', w, seg=9)
    for k in range(5):
        a = -1.1 + .55 * k
        q = v3(.02, .15 * math.sin(a), .47)
        m.tube([q + v3(0, 0, .06), q + v3(-.03, 0, -.05), q + v3(-.10, 0, -.16 - .05 * (k % 2))], [.038, .032, .003], 'soulfire', 'jaw', seg=7)
    return m


# ---------------------------------------------------------------- Hex Priest

PRIEST = biped(ha=(0, .355, .87), legs=False, extra={'robe1': ('hips', (0, 0, .92)), 'robe2': ('robe1', (-.03, 0, .52)), 'orb': ('hand.R', (.03, -.36, .74))})


def priest():
    f = Foe(PRIEST, 34); m, P = f.m, f.P
    core = f.core()
    def rw(v):
        z = v[2]
        a, b = smoothstep(.84, 1.02, z), smoothstep(.40, .66, z)
        if z > 1.02:
            return core(v)
        return {'hips': a, 'robe1': (1 - a) * b, 'robe2': (1 - a) * (1 - b)}
    f.robe([(1.56, .10, .13, 0), (1.50, .15, .25, 0), (1.36, .185, .235, 0), (1.18, .165, .195, 0), (1.02, .185, .215, 0), (.82, .235, .265, -.01), (.60, .285, .315, -.03), (.38, .335, .36, -.05), (.14, .385, .40, -.07)], 'purplecloth', rw, seg=32, folds=.09, tear=.13, freq=8)
    m.ball((0, 0, 1.30), (.12, .17, .24), 'mortar', core, seg=14, rows=8)
    # Pale stole with iron seals, down the front
    g = [[v3(x + .012, y, z) for y in (-w, -w * .4, w * .4, w)] for x, z, w in ((.115, 1.52, .040), (.200, 1.38, .050), (.185, 1.20, .052), (.200, 1.02, .056), (.262, .82, .062), (.305, .60, .068), (.335, .34, .074))]
    m.shell(g, .010, 'palecloth', rw)
    for x, z in ((.218, 1.30), (.205, 1.06), (.272, .80), (.318, .54)):
        m.ball((x + .012, 0, z), (.014, .034, .034), 'iron', rw, seg=10, rows=6)
        m.ball((x + .024, 0, z), (.008, .015, .015), 'pinkglow', rw, seg=8, rows=5)
    m.loft([((0, 0, z), X, Y, .182 + d, .212 + d, 2.2) for z, d in ((1.00, 0), (1.01, .012), (1.07, .012), (1.08, 0))], 'gold', 'hips', seg=22)
    # Tall pointed hood with a void and one burning eye
    g = []
    prof = [(1.52, .205, .235), (1.60, .175, .195), (1.68, .172, .180), (1.78, .170, .175), (1.88, .145, .150), (1.99, .100, .105), (2.10, .055, .058), (2.20, .008, .008)]
    for i, (z, rx, ry) in enumerate(prof):
        row = []
        open_ = 44 * max(0, 1 - max(0, (z - 1.80) / .14)) if z > 1.55 else 16
        for j in range(21):
            a = math.radians(open_ + (360 - 2 * open_) * j / 20)
            row.append(v3(.01 + rx * 1.12 * math.cos(a) - .16 * max(0, (z - 1.86)) ** 1.0, ry * math.sin(a), z))
        g.append(row)
    m.shell(g, .014, 'purplecloth', lambda v: {'head': 1} if v[2] > 1.66 else ({'head': .5, 'chest': .5} if v[2] > 1.57 else {'chest': 1}), 'gold', .009)
    m.ball((.015, 0, 1.755), (.135, .125, .140), 'mortar', 'head', seg=16, rows=9)
    m.ball((.140, 0, 1.765), (.030, .044, .040), 'pinkglow', 'head', seg=14, rows=8)
    m.ball((.168, 0, 1.765), (.012, .016, .018), 'soulhot', 'head', seg=8, rows=5)
    # Mantle
    f.robe([(1.575, .115, .145, 0), (1.52, .19, .285, 0), (1.42, .235, .345, 0), (1.31, .262, .372, 0)], 'purplecloth', lambda v: {'chest': 1} if abs(v[1]) < .22 else {'chest': .6, ('uparm.L' if v[1] > 0 else 'uparm.R'): .4}, seg=30, folds=.07, tear=.05, a0=22, a1=338)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    m.tube([U + v3(0, -.06, .02), U, (U + E) / 2, E, E * .45 + H * .55, H + v3(-.01, 0, .02)], [.09, .092, .088, .092, .115, .135], 'purplecloth', f.armw(), seg=14, flat=1.0, ends=False)
    m.ring_cord([H + v3(-.01 + .136 * math.cos(a), .136 * math.sin(a), .02) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .011, 'gold', 'forearm.L')
    f.claw(H + v3(0, 0, .02), 'hand.L', 'oldbone', 'horn', 1.25)
    m.mirror(*a0)
    # Hex orb cupped in the right hand
    o = P['orb']
    m.ball(o, .052, 'pinkglow', 'orb', seg=14, rows=8)
    for k in range(3):
        a = k * 1.047
        m.ring_cord([o + .085 * (v3(math.cos(a), math.sin(a), 0) * math.cos(t) + Z * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .006, 'gold', 'orb', seg=5)
    return m


MODELS = {'archer': (ARCHER, archer), 'brute': (BRUTE, brute), 'wisp': (WISP, wisp), 'priest': (PRIEST, priest)}


if __name__ == '__main__':
    import sys
    import bosses, foes2
    ALL = {**MODELS, **bosses.MODELS, **foes2.MODELS}
    out = sys.argv[1]
    for name in sys.argv[2:]:
        reset()
        ob = ALL[name][1]().object(name)
        print('TRIS', name, tris(ob))
        world(0x4a4450, .8)
        for loc, c, e, s in (((3, -3, 4), 0xffe0c0, 260, 2), ((-3, 2, 3), 0xff7a30, 200, 1.5), ((-2, -4, 3), 0xb0c0ff, 160, 2)):
            light('AREA', loc, c, e, size=s)
        for i, (loc, tgt) in enumerate((((3.4, 2.2, 1.9), (0, 0, 1.1)), ((-2.9, -2.9, 3.2), (0, 0, 1.05)))):
            cam = game_camera((0, 0, 1), res=(560, 700))
            cam.location = loc
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            cam.data.angle = math.radians(40)
            render(f'{out}/{name}_{i}.png', 12)
