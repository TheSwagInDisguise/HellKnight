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
        if r < .09:
            return self.trophy(np.asarray(c, float), r, w, eye, mat)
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

    def trophy(self, c, r, w, eye, mat):
        """A small skull worn as an ornament: same look, a fraction of the triangles."""
        m = self.m
        m.ball(c + v3(-.10 * r, 0, .18 * r), (1.02 * r, .86 * r, .92 * r), mat, w, seg=10, rows=6)
        m.ball(c + v3(.45 * r, 0, -.45 * r), (.46 * r, .50 * r, .50 * r), mat, w, seg=8, rows=5)
        for s in (1, -1):
            m.ball(c + v3(.80 * r, s * .34 * r, .06 * r), (.17 * r, .22 * r, .20 * r), eye or 'mortar', w, seg=6, rows=4)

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
    hide = 'ashhide'
    m.tube([(-.16, 0, .78), (-.12, 0, .90), (-.07, 0, 1.06), (-.01, 0, 1.24), (.06, 0, 1.40), (.18, 0, 1.46), (.30, 0, 1.49)], [.19, .235, .265, .34, .36, .25, .17], hide, core, seg=22, flat=.80)
    for s in (1, -1):       # slabs of muscle: chest, belly, back, neck
        m.ball((.225, s * .155, 1.270), (.115, .175, .120), hide, core)
        for i, z in enumerate((1.115, 1.015, .920)):
            m.ball((.150 - .035 * i, s * .068, z), (.075, .066, .056), hide, core, seg=12, rows=7)
        m.ball((.02, s * .235, 1.02), (.12, .075, .13), hide, core)
        m.ball((-.17, s * .19, 1.33), (.16, .19, .20), hide, core)
        m.tube([(.24, s * .10, 1.50), (.10, s * .22, 1.56), (.04, s * .36, 1.52)], [.10, .125, .10], hide, core, seg=12)
    # Black mane down the hump, in ragged locks
    for i in range(5):
        n = 7 - (i % 2)
        for j in range(n):
            a = math.radians(-74 + 148 / (n - 1) * j)
            t = i / 4
            q = v3(.10 - .40 * t, 0, 1.50 - .30 * t) + v3(-.10 * math.cos(a) * t, .30 * math.sin(a), .17 * math.cos(a) * (1 - .5 * t))
            d = unit(v3(-.8, .22 * math.sin(a), -.30 - .35 * t))
            L = .22 + .05 * ((i * 3 + j * 5) % 4)
            m.tube([q - d * .03, q + d * L * .45 + Z * .02, q + d * L], [.056, .040, .003], 'mane', core, seg=5, flat=.5, ends=False)
    # Head: low, horned, a skull grown over the face
    h = P['head']
    m.ball(h + v3(.03, 0, .01), (.17, .150, .130), hide, 'head', seg=16, rows=9)
    m.ball(h + v3(.115, 0, .035), (.155, .132, .118), 'oldbone', 'head', seg=18, rows=10)
    m.ball(h + v3(.225, 0, -.030), (.095, .080, .062), 'oldbone', 'head', seg=14, rows=8)
    m.tube([h + v3(.12, .125, .070), h + v3(.230, .072, .090), h + v3(.262, 0, .056), h + v3(.230, -.072, .090), h + v3(.12, -.125, .070)], [.026, .038, .026, .038, .026], 'oldbone', 'head', seg=9)
    m.ball(h + v3(.312, 0, -.012), (.018, .026, .026), 'mortar', 'head', seg=9, rows=5)
    m.tube([h + v3(.04, .105, -.085), h + v3(.20, .092, -.125), h + v3(.285, 0, -.130), h + v3(.20, -.092, -.125), h + v3(.04, -.105, -.085)], [.044, .042, .040, .042, .044], 'oldbone', 'jaw', seg=9)
    m.ball(h + v3(.18, 0, -.085), (.095, .080, .026), 'mortar', 'head', seg=12, rows=5)
    for i in range(7):
        a = math.radians(-60 + 20 * i)
        q = h + v3(.195 + .095 * math.cos(a), .078 * math.sin(a), -.066)
        m.tube([q, q + v3(.004, 0, -.040)], [.013, .003], 'bone', 'head', seg=6)
    for s in (1, -1):
        m.ball(h + v3(.235, s * .068, .030), (.034, .036, .024), 'mortar', 'head', seg=9, rows=5)
        m.ball(h + v3(.254, s * .066, .028), (.018, .022, .013), 'redglow', 'head', seg=9, rows=5)
        m.tube([h + v3(.250, s * .070, -.115), h + v3(.305, s * .100, -.06), h + v3(.310, s * .112, .035)], [.026, .020, .003], 'bone', 'jaw', seg=8)
        m.tube([h + v3(.03, s * .10, .07), h + v3(.0, s * .20, .12), h + v3(.02, s * .285, .20), h + v3(.11, s * .310, .32), h + v3(.21, s * .275, .42)], [.060, .058, .048, .032, .004], 'horn', 'head', seg=12)
        for k in range(3):
            q = h + v3(.0 + .012 * k, s * (.185 + .038 * k), .108 + .040 * k)
            m.ring_cord([q + .056 * (1 - .10 * k) * (unit(v3(.9, 0, -.2)) * math.cos(t) + unit(v3(-.1, -s * .5, .8)) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .010, 'horn', 'head', seg=5)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    aw = f.armw()
    m.tube([U + v3(.02, -.16, .0), U + v3(0, .02, .0), (U + E) / 2 + v3(.01, .02, .02), E, (E + H) / 2 + v3(0, .02, .03), H], [.16, .165, .120, .092, .118, .078], hide, aw, seg=16)
    m.ball(U + v3(.01, .075, .02), (.145, .115, .165), hide, aw)                        # shoulder
    m.ball((U + E) / 2 + v3(.085, .02, .03), (.070, .080, .135), hide, aw)             # biceps
    m.ball((U + E) / 2 + v3(-.085, .02, .0), (.070, .080, .150), hide, aw)             # triceps
    m.ball(E * .72 + H * .28 + v3(.02, .06, 0), (.095, .070, .120), hide, aw)
    m.tube([E + v3(-.07, .03, .0), E + v3(-.17, .06, .05)], [.040, .004], 'horn', {'uparm.L': .5, 'forearm.L': .5}, seg=8)
    # Riveted iron cuff with a torn link of chain
    lo, hi = E * .18 + H * .82 + v3(0, .008, 0), E * .56 + H * .44 + v3(0, .012, 0)
    ax = unit(lo - hi); e1 = unit(np.cross(ax, Y)); e2 = np.cross(ax, e1)
    g = [[c + (e1 * math.cos(a) + e2 * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)] for c, r in ((hi, .142), (hi * .7 + lo * .3, .128), (hi * .3 + lo * .7, .120), (lo, .128))]
    m.shell(g, .018, 'iron', 'forearm.L', 'darksteel', .012, closed=True)
    for k in range(6):
        a = k * math.pi / 3
        q = (hi + lo) / 2 + (e1 * math.cos(a) + e2 * math.sin(a)) * .124
        m.tube([q, q + unit(q - (hi + lo) / 2) * (.085 if k % 2 else .02)], [.022, .003 if k % 2 else .014], 'steel', 'forearm.L', seg=7)
    f.chain([lo + v3(.0, .13, .03), lo + v3(.02, .15, -.07), lo + v3(.03, .13, -.17)], .030, 'iron', 'forearm.L')
    # Broad hand: fingers and claws, all part of the same skin
    w = 'hand.L'
    m.ball(H + v3(.015, 0, -.075), (.092, .062, .100), hide, w)
    for k in range(4):
        q = H + v3(.085 - .055 * k, .010, -.145)
        d = unit(v3(.34 - .20 * k, .06, -1))
        e = q + d * .095; g2 = e + unit(d + v3(.30, -.42, .05)) * .075
        m.tube([q - d * .03, q + d * .04, e, g2], [.034, .033, .030, .024], hide, w, seg=9)
        m.tube([g2 - d * .01, g2 + unit(d + v3(.55, -.75, .1)) * .055, g2 + unit(d + v3(.8, -1.2, .2)) * .110], [.023, .015, .002], 'horn', w, seg=7)
    q = H + v3(.075, -.050, -.070)
    m.tube([q - v3(.03, -.02, 0), q, q + v3(.060, -.030, -.055), q + v3(.085, -.030, -.110)], [.036, .034, .030, .022], hide, w, seg=9)
    m.tube([q + v3(.082, -.030, -.105), q + v3(.100, -.020, -.180)], [.021, .002], 'horn', w, seg=7)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    lw = f.legw()
    m.tube([T + v3(-.01, -.03, .06), T + v3(.03, .01, -.08), K, (K + A) / 2 + v3(-.02, 0, .02), A], [.165, .155, .095, .090, .066], hide, lw, seg=14)
    m.ball(T + v3(.085, .02, -.13), (.090, .100, .165), hide, lw)
    m.ball((K + A) / 2 + v3(-.065, .0, .06), (.070, .075, .110), hide, lw)
    m.ball(A + v3(.05, 0, -.075), (.135, .092, .062), hide, 'foot.L')
    for k in (-1, 0, 1):
        q = A + v3(.13, .058 * k, -.095)
        m.tube([q - v3(.05, 0, 0), q + v3(.045, .008 * k, .0)], [.040, .034], hide, 'foot.L', seg=8)
        m.tube([q + v3(.055, .010 * k, .008), q + v3(.115, .016 * k, -.012), q + v3(.150, .018 * k, -.040)], [.026, .018, .003], 'horn', 'foot.L', seg=7)
    # Greave: a bent iron plate over the shin, with a spiked knee
    g = []
    for i, (t, r) in enumerate(((-.22, .118), (0, .128), (.25, .118), (.55, .106), (.82, .098))):
        c = K + (A - K) * t
        g.append([c + v3(math.cos(a) * r + .018, math.sin(a) * r, 0) for a in np.linspace(-1.35, 1.35, 9)])
    m.shell(g, .016, 'iron', lambda v: {'shin.L': 1} if v[2] < K[2] else {'shin.L': .65, 'thigh.L': .35}, 'darksteel', .010)
    m.tube([K + v3(.12, 0, .02), K + v3(.215, 0, .055)], [.046, .003], 'steel', {'shin.L': .65, 'thigh.L': .35}, seg=8)
    for t in (.12, .66):
        c = K + (A - K) * t
        m.ring_cord([c + v3(math.cos(a) * .112 - .004, math.sin(a) * .108, 0) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .014, 'leather', 'shin.L', seg=6)
    m.mirror(*a0)
    m.fuse(hide, 5800, voxel=.017, soften=5, relief=.016, scale=7)
    # Harness: two straps crossing at an iron ring, following the chest
    from mathutils.bvhtree import BVHTree
    sk = [i for i, k in enumerate(m.M) if m.mats[k] == hide]
    tree = BVHTree.FromPolygons([tuple(v) for v in m.V], [m.F[i] for i in sk])
    def on(y, z, back=False, off=.014):
        o = v3(-1.5 if back else 1.5, y, z)
        hit = tree.ray_cast(Vector(o), Vector((1 if back else -1, 0, 0)))[0]
        return np.array(hit) + v3(-off if back else off, 0, 0) if hit else None
    for s in (1, -1):
        pts = [on(s * y, z) for y, z in ((.30, 1.43), (.23, 1.35), (.15, 1.27), (.07, 1.18), (0, 1.115), (-.08, 1.04), (-.17, .97), (-.24, .92))]
        pts = [p for p in pts if p is not None]
        m.tube(pts, .040, 'leather', core, seg=8, flat=.32, up=(1, 0, 0), ends=False)
        for q in pts[1:-1:2]:
            m.ball(q + v3(.016, 0, 0), (.012, .015, .015), 'gold', core, seg=8, rows=5)
    c = on(0, 1.115, off=.030)
    m.ring_cord([c + v3(0, .062 * math.cos(a), .062 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .016, 'iron', core, seg=8)
    f.skull(c + v3(-.015, 0, 0), .048, core, 'redglow', teeth=False)
    # Bone shoulder plate on the right: overlapping bands
    U = P['uparm.R']; sw = {'uparm.R': .6, 'chest': .4}
    for b, (e0, e1_, r) in enumerate(((-.62, .10, .190), (-.10, .68, .205), (.45, 1.45, .205))):
        g = [[U + v3(.01 + r * math.cos(e) * math.sin(a), -.045 - r * math.cos(e) * math.cos(a), .02 + r * math.sin(e)) for a in np.linspace(-1.7, 1.7, 13)] for e in np.linspace(e0, e1_, 4)]
        m.shell(g, .020, 'oldbone', sw, 'iron', .010)
    for a, e in ((0, .85), (-.95, .6), (.95, .6), (0, .30)):
        d = v3(math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))
        q = U + v3(.01, -.045, .02) + d * .200
        m.tube([q, q + d * .07 + Z * .015, q + d * .15 + Z * .05], [.040, .028, .003], 'horn', sw, seg=8)
    # Belt, chain and a ragged kilt of pelts
    m.loft([((-.11, 0, z), X, Y, .222 + d, .262 + d, 2.3) for z, d in ((.80, 0), (.81, .014), (.89, .014), (.90, 0))], 'leather', 'hips', seg=22)
    f.skull((.130, 0, .85), .062, 'hips', None)
    f.chain([(-.11 + .26 * math.cos(a), .295 * math.sin(a), .80 - .05 * math.cos(a * 2)) for a in np.linspace(.25, 2.4, 12)], .028, 'iron', 'hips')
    f.robe([(.88, .245, .275, -.10), (.74, .28, .315, -.09), (.56, .30, .345, -.08)], 'mane', 'hips', seg=26, folds=.12, tear=.16)
    g = [[v3(.155 + .05 * t + .010 * math.sin(u * 6), u * (.095 - .02 * t), .84 - .42 * t + (.035 * (-1) ** j if t == 1 else 0)) for j, u in enumerate(np.linspace(-1, 1, 7))] for t in np.linspace(0, 1, 6)]
    m.shell(g, .010, 'redcloth', 'hips')
    def soot(v):
        arm = 1 - smoothstep(.62, .98, v[2]) if abs(v[1]) > .42 else 0
        leg = 1 - smoothstep(.12, .42, v[2])
        return max(arm * .9, leg * .8)
    m.soot = soot
    m.thin(('horn', 'iron', 'darksteel', 'steel', 'leather', 'gold', 'bone'), .45)
    return m


# ---------------------------------------------------------------- Wisp

WISP = {'hips': (None, (0, 0, .62)), 'head': ('hips', (0, 0, .62)), 'jaw': ('head', (.05, 0, .53)), 'tail1': ('head', (-.06, 0, .86)), 'tail2': ('tail1', (-.14, 0, 1.10)), 'tail3': ('tail2', (-.24, 0, 1.32))}


def wisp():
    """A screaming skull trailing soul-fire. The fire is painted in greys so the game can tint it per depth."""
    f = Foe(WISP, 33); m, P = f.m, f.P
    f.skull((.055, 0, .66), .225, 'head', 'soulhot', 'jaw', mat='bone')
    for s in (1, -1):       # broken horns, a cracked iron band
        m.tube([(.02, s * .15, .80), (-.03, s * .25, .86), (-.05, s * .30, .97), (-.01, s * .29, 1.06 if s > 0 else .99)], [.050, .042, .026, .004 if s > 0 else .018], 'horn', 'head', seg=9)
    m.ring_cord([v3(.03 + .245 * math.cos(a), .205 * math.sin(a), .765 + .045 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], .017, 'iron', 'head', seg=7)
    w = f.near(('head', (0, 0, .62), (-.05, 0, .82)), ('tail1', 'tail1', 'tail2'), ('tail2', 'tail2', 'tail3'), ('tail3', 'tail3', v3(-.34, 0, 1.5)), power=4)
    # One body of flame that splits into licks, sweeping up and back
    m.ball((-.10, 0, .74), (.17, .185, .20), 'soulfire', w)
    m.tube([(-.10, 0, .78), (-.13, .02, .94), (-.19, -.03, 1.10), (-.27, .02, 1.28), (-.37, -.01, 1.50)], [.185, .150, .105, .058, .006], 'soulfire', w, seg=12)
    for k in range(11):
        a = math.radians(74 + 212 * k / 10)
        d = v3(math.cos(a), math.sin(a), 0)
        L = (.40, .58, .34, .66, .46, .72, .46, .66, .34, .58, .40)[k]
        q = v3(-.03, 0, .70 + .06 * (k % 2)) + d * v3(.17, .165, 0)
        up = v3(-.42, 0, 1)
        m.tube([q - d * .03, q + d * .035 + up * L * .22, q + d * .075 + up * L * .48, q + d * .030 + up * L * .76, q + d * .085 + up * L], [.070, .068, .048, .026, .004], 'soulfire', w, seg=9)
    m.fuse('soulfire', 5200, voxel=.013, soften=4, relief=.012, scale=6)
    m.soot = lambda v: smoothstep(.72, 1.36, v[2] - .28 * v[0]) if v[2] > .60 else 0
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
    # Under-robe of stained violet, then a black outer robe open down the front
    f.robe([(1.10, .150, .180, 0), (.95, .185, .215, 0), (.72, .235, .260, -.01), (.46, .285, .300, -.03), (.12, .335, .345, -.06)], 'hexlining', rw, seg=26, folds=.10, tear=.08, freq=9)
    f.robe([(1.56, .10, .13, 0), (1.50, .15, .25, 0), (1.36, .185, .235, 0), (1.18, .155, .185, 0), (1.03, .175, .205, 0), (.82, .245, .275, -.015), (.58, .310, .340, -.04), (.34, .375, .400, -.075), (.08, .450, .455, -.12)], 'hexcloth', rw, seg=30, folds=.10, tear=.17, freq=8, a0=24, a1=336)
    m.ball((0, 0, 1.30), (.12, .17, .24), 'mortar', core, seg=14, rows=8)
    # Loose strips of cloth over the skirt
    for k in range(9):
        a = math.radians(48 + 33 * k)
        L = (.60, .78, .50, .84, .66, .82, .52, .76, .62)[k]
        d = v3(math.cos(a), math.sin(a), 0); t2 = v3(-math.sin(a), math.cos(a), 0)
        g = []
        for i in range(7):
            t = i / 6
            c = d * v3(.196 + .235 * t * L / .8, .222 + .215 * t * L / .8, 0) + v3(-.09 * t * t, 0, 1.05 - L * t)
            wd = .052 - .014 * t
            g.append([c + t2 * wd * u + d * (.012 * math.cos(u * 2) + .010 * math.sin(t * 9 + k)) + (Z * (.03 if abs(u) < .4 else -.02) if i == 6 else 0) for u in (-1, -.33, .33, 1)])
        m.shell(g, .008, 'hexlining' if k % 3 == 1 else 'hexcloth', rw)
    # Bone-pale stole hung with iron seals
    g = [[v3(x + .012, y, z) for y in (-w, -w * .4, w * .4, w)] for x, z, w in ((.115, 1.52, .040), (.200, 1.38, .050), (.180, 1.20, .052), (.190, 1.02, .056), (.262, .82, .062), (.310, .60, .068), (.345, .36, .074), (.355, .27, .045))]
    m.shell(g, .010, 'palecloth', rw)
    for x, z in ((.218, 1.30), (.272, .80), (.325, .54)):
        m.ball((x + .012, 0, z), (.014, .038, .038), 'iron', rw, seg=10, rows=6)
        m.ball((x + .024, 0, z), (.008, .016, .016), 'pinkglow', rw, seg=8, rows=5)
    m.loft([((0, 0, z), X, Y, .176 + d, .206 + d, 2.2) for z, d in ((1.00, 0), (1.01, .012), (1.07, .012), (1.08, 0))], 'leather', 'hips', seg=22)
    f.skull((.185, 0, 1.045), .058, 'hips', 'pinkglow')
    for s in (1, -1):       # finger bones and a small book chained to the belt
        for k in range(3):
            q = v3(.165 - .035 * k, s * (.105 + .030 * k), 1.00)
            m.tube([q, q + v3(.008, s * .008, -.07), q + v3(.012, s * .012, -.15 - .03 * (k % 2))], [.012, .009, .012], 'oldbone', 'robe1', seg=6)
    m.stone((-.02, .225, .80), (.10, .275, .95), 'leather', .012, .003, 'robe1', cuts=0)
    m.stone((-.012, .230, .808), (.108, .270, .942), 'palecloth', .006, .002, 'robe1', cuts=0)
    # Hood: close to the head, the point fallen back
    g = []
    prof = [(1.52, .200, .230, 0), (1.60, .172, .190, 0), (1.68, .172, .178, 0), (1.78, .172, .172, 0), (1.86, .162, .156, -.012), (1.93, .138, .128, -.045), (1.985, .102, .094, -.100), (2.02, .066, .060, -.170), (2.025, .034, .032, -.245), (1.995, .006, .006, -.320)]
    for i, (z, rx, ry, dx) in enumerate(prof):
        open_ = 46 * max(0, 1 - max(0, (z - 1.80) / .13)) if z > 1.55 else 16
        g.append([v3(.01 + dx + rx * 1.12 * math.cos(a), ry * math.sin(a), z + .035 * max(0, math.cos(a)) * (1.72 < z < 1.95)) for a in np.radians(np.linspace(open_, 360 - open_, 21))])
    hw = lambda v: {'head': 1} if v[2] > 1.66 else ({'head': .5, 'chest': .5} if v[2] > 1.57 else {'chest': 1})
    m.shell(g, .016, 'hexcloth', hw, 'hexlining', .012)
    m.ball((.015, 0, 1.755), (.135, .125, .140), 'mortar', 'head', seg=16, rows=9)
    # A bone half-mask with one burning eye above it
    g = [[v3(.045 + .118 * math.cos(a) * (1 - .10 * i), .112 * math.sin(a) * (1 - .13 * i), 1.735 - .042 * i) for a in np.linspace(-1.15, 1.15, 9)] for i in range(4)]
    m.shell(g, .010, 'oldbone', 'head')
    for k in range(5):
        y = -.050 + .025 * k
        m.tube([(.166 - abs(y) * .35, y, 1.690), (.160 - abs(y) * .35, y, 1.628)], [.0045, .0045], 'mortar', 'head', seg=5)
    m.ball((.140, 0, 1.788), (.026, .052, .028), 'pinkglow', 'head', seg=14, rows=8)
    m.ball((.164, 0, 1.788), (.008, .010, .022), 'soulhot', 'head', seg=8, rows=5)
    # Antlers
    for s in (1, -1):
        A = [v3(.02, s * .125, 1.895), v3(-.02, s * .205, 1.985), v3(-.01, s * .285, 2.095), v3(.04, s * .310, 2.225), v3(.09, s * .275, 2.340)]
        m.tube(A, [.030, .026, .022, .016, .003], 'oldbone', 'head', seg=8)
        for q, d, L in ((A[1], (.75, s * .25, .55), .13), (A[2], (.65, s * .60, .35), .16), (A[2], (-.6, s * .55, .55), .12), (A[3], (-.45, s * .75, .45), .12)):
            d = unit(v3(*d))
            m.tube([q, q + d * L * .55, q + d * L + Z * L * .25], [.019, .014, .002], 'oldbone', 'head', seg=7)
        m.tube([A[2], A[2] + v3(.0, 0, -.09)], [.003, .003], 'gold', 'head', seg=5)
        m.ball(A[2] + v3(0, 0, -.105), (.014, .014, .020), 'pinkglow', 'head', seg=8, rows=6)
    # Collar of ribs standing round the shoulders, over a ragged mantle
    mw = lambda v: {'chest': 1} if abs(v[1]) < .22 else {'chest': .6, ('uparm.L' if v[1] > 0 else 'uparm.R'): .4}
    f.robe([(1.575, .125, .150, 0), (1.53, .195, .290, 0), (1.42, .245, .360, 0), (1.28, .275, .395, -.01)], 'hexcloth', mw, seg=30, folds=.09, tear=.09, a0=24, a1=336)
    for k in range(9):
        a = math.radians(64 + 29 * k)
        d = v3(math.cos(a), math.sin(a), 0)
        q = v3(-.01, 0, 1.52) + d * v3(.165, .250, 0)
        L = .17 + .05 * (k % 2)
        m.tube([q, q + d * .055 + Z * L * .5, q + d * .035 + Z * L], [.022, .018, .003], 'oldbone', 'chest', seg=7)
    m.tube([v3(-.01, 0, 1.525) + v3(.175 * math.cos(a), .262 * math.sin(a), 0) for a in np.radians(np.linspace(38, 322, 17))], .022, 'leather', 'chest', seg=8)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    aw = f.armw()
    m.tube([U + v3(0, -.06, .02), U, (U + E) / 2, E, E * .5 + H * .5], [.085, .086, .072, .066, .060], 'hexlining', aw, seg=12, ends=False)
    # Wide sleeve, torn at the cuff
    g = []
    for i, (t, r) in enumerate(((.0, .092), (.3, .094), (.6, .098), (1.0, .112), (1.35, .138), (1.72, .172))):
        c = U + (E - U) * min(t, 1) + (H - E) * max(0, t - 1) + v3(-.035 * max(0, t - 1), 0, 0)
        g.append([c + v3(r * math.cos(a), r * math.sin(a), 0) + Z * ((.05 * math.sin(a * 5) - .055 * (1 - math.cos(a))) if i == 5 else 0) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)])
    m.shell(g, .010, 'hexcloth', aw, 'hexlining', .008, closed=True)
    f.bone(E * .6 + H * .4, H + v3(0, 0, -.01), .018, 'forearm.L')
    f.claw(H + v3(0, 0, .0), 'hand.L', 'oldbone', 'horn', 1.35)
    m.mirror(*a0)
    # Hex orb cupped in the right hand
    o = P['orb']
    m.ball(o, .056, 'pinkglow', 'orb', seg=14, rows=8)
    for k in range(3):
        a = k * 1.047
        m.ring_cord([o + .090 * (v3(math.cos(a), math.sin(a), 0) * math.cos(t) + Z * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .007, 'gold', 'orb', seg=5)
    m.soot = lambda v: .9 * (1 - smoothstep(.10, .62, v[2]))
    return m


MODELS = {'archer': (ARCHER, archer), 'brute': (BRUTE, brute), 'wisp': (WISP, wisp), 'priest': (PRIEST, priest)}


if __name__ == '__main__':
    import sys
    import bosses, foes2
    import imp
    ALL = {**MODELS, **bosses.MODELS, **foes2.MODELS, 'imp': (imp.BONES, imp.build)}
    out = sys.argv[1]
    for name in sys.argv[2:]:
        reset()
        ob = ALL[name][1]().object(name)
        print('TRIS', name, tris(ob))
        world(0x4a4450, .8)
        for loc, c, e, s in (((3.5, .5, 4.5), 0xffe6cc, 420, 2), ((-3, 2, 3), 0xff7a30, 200, 1.5), ((-2, -4, 3), 0xb0c0ff, 160, 2)):
            light('AREA', loc, c, e, size=s)
        for i, (loc, tgt) in enumerate((((3.4, 2.2, 1.9), (0, 0, 1.1)), ((-2.9, -2.9, 3.2), (0, 0, 1.05)))):
            cam = game_camera((0, 0, 1), res=(560, 700))
            cam.location = loc
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            cam.data.angle = math.radians(40)
            render(f'{out}/{name}_{i}.png', 12)
