"""The three lords of the pit. Same units as the knight; the game scales them up."""
import math
import numpy as np
from lib import *
import knight
from foes import Foe, biped, X, Y, Z

# ---------------------------------------------------------------- Gorrath, the Cinder Warden: a gaoler fused with his own furnace

GORRATH = biped(hips=(-.06, 0, .84), spine=(-.05, 0, 1.0), chest=(0, 0, 1.26), neck=(.13, 0, 1.58), head=(.17, 0, 1.62), sh=(.01, .47, 1.50), el=(-.02, .62, 1.10), ha=(.08, .64, .72),
                th=(-.05, .21, .82), kn=(.05, .25, .47), an=(-.05, .26, .14), extra={'jaw': ('head', (.22, 0, 1.60))})


def gorrath():
    f = Foe(GORRATH, 41); m, P = f.m, f.P
    core = f.core()
    X_, Y_ = X, Y
    # Cauldron torso of riveted black iron with a barred furnace door in the belly
    prof = [(.80, .24, .29), (.88, .30, .35), (1.0, .345, .40), (1.14, .36, .42), (1.28, .35, .425), (1.42, .31, .40), (1.54, .23, .31), (1.60, .15, .20)]
    m.loft([((-.03 + .02 * i / 7, 0, z), X_, Y_, rx, ry, 2.3) for i, (z, rx, ry) in enumerate(prof)], 'blackiron', core, seg=26)
    for z, rx, ry in ((.90, .325, .375), (1.215, .375, .435), (1.46, .305, .39)):
        m.loft([((-.02, 0, z + dz), X_, Y_, rx + d, ry + d, 2.3) for dz, d in ((-.032, -.01), (-.026, .010), (.026, .010), (.032, -.01))], 'iron', core, seg=26)
        for k in range(14):
            a = k * 2 * math.pi / 14 + .2
            ca, sa = math.cos(a), math.sin(a)
            q = v3(-.02 + (rx + .012) * math.copysign(abs(ca) ** .87, ca), (ry + .012) * math.copysign(abs(sa) ** .87, sa), z)
            m.ball(q, .016, 'steel', core, seg=6, rows=4)
    m.stone((.24, -.20, .955), (.342, .20, 1.185), 'emberglow', .03, .002, core, cuts=1)
    for i in range(6):
        y = -.17 + .068 * i
        m.tube([(.352, y, .93), (.372, y, 1.07), (.352, y, 1.20)], [.018, .018, .018], 'iron', core, seg=7)
    for z in (.94, 1.20):
        m.stone((.27, -.23, z - .028), (.385, .23, z + .028), 'iron', .012, .003, core, cuts=1)
    for y in (-.225, .225):
        m.stone((.25, y - .025, .92), (.375, y + .025, 1.22), 'iron', .012, .003, core, cuts=0)
    # Molten cracks run from the furnace up to the heart
    m.ball((.315, 0, 1.345), (.045, .062, .078), 'emberglow', 'chest', seg=12, rows=7)
    m.ring_cord([(.325, .080 * math.cos(a), 1.345 + .098 * math.sin(a)) for a in np.linspace(0, 6.283, 16, endpoint=False)], .017, 'gold', 'chest')
    # Smoke stacks on the back
    for y, h in ((-.20, .42), (.0, .52), (.20, .36)):
        b = v3(-.26, y, 1.34)
        d = unit(v3(-.42, y * .4, 1))
        m.tube([b, b + d * h], [.068, .058], 'blackiron', 'chest', seg=12, ends=False)
        m.loft([(b + d * (h + dz), unit(np.cross(d, Y)), unit(np.cross(d, np.cross(d, Y))), r, r) for dz, r in ((-.05, .058), (-.045, .078), (.01, .080), (.012, .055), (-.02, .050))], 'iron', 'chest', seg=12)
        m.ball(b + d * (h - .012), .050, 'emberglow', 'chest', seg=10, rows=5)
    # Head: iron gaoler's mask over a charred skull, spiked iron crown
    h = P['head'] + v3(.05, 0, .10)
    f.skull(h, .150, 'head', 'emberglow', 'jaw', mat='bone')
    g = [[h + v3(.02 + .172 * math.cos(a), .158 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)] for z in (.055, .085, .125)]
    m.shell(g, .022, 'blackiron', 'head', 'gold', .009, closed=True)
    for k in range(9):
        a = k * 2 * math.pi / 9
        q = h + v3(.02 + .170 * math.cos(a), .156 * math.sin(a), .10)
        d = v3(math.cos(a) * .32, math.sin(a) * .32, 1)
        L = .24 if k == 0 else (.19 if k % 2 else .14)
        m.tube([q, q + d * L * .5, q + d * L], [.030, .022, .003], 'iron', 'head', seg=6, smooth=False)
    # Gorget
    m.loft([((.06, 0, z), X_, Y_, rx, ry, 2.2) for z, rx, ry in ((1.52, .25, .32), (1.60, .20, .24), (1.66, .19, .215), (1.66, .16, .18), (1.58, .15, .18))], 'iron', {'chest': .8, 'neck': .2}, seg=20)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    m.tube([U + v3(0, -.17, -.02), U, (U + E) / 2 + v3(0, .02, .02), E, (E + H) / 2, H], [.16, .165, .135, .105, .125, .085], 'charskin', f.armw(), seg=14)
    for r, dz, e0, e1 in ((.255, -.10, -.55, .55), (.235, .0, -.30, 1.45)):
        g = [[U + v3(r * math.cos(e) * math.sin(a), .02 + r * .95 * math.cos(e) * math.cos(a), dz + r * math.sin(e)) for a in np.linspace(-1.95, 1.95, 13)] for e in np.linspace(e0, e1, 6)]
        m.shell(g, .026, 'blackiron', {'uparm.L': .6, 'chest': .4}, 'gold', .012)
    for a, e, L in ((0, .85, .20), (-.8, .55, .15), (.8, .55, .15), (0, .15, .13)):
        d = v3(math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e))
        m.tube([U + d * .225, U + d * (.23 + L)], [.044, .003], 'iron', {'uparm.L': .6, 'chest': .4}, seg=6, smooth=False)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    m.tube([T + v3(0, -.02, .05), T + v3(.02, 0, -.10), K, (K + A) / 2, A], [.165, .165, .115, .110, .085], 'charskin', f.legw(), seg=14)
    m.tube([K + v3(0, 0, -.06), A + v3(0, 0, .05)], [.150, .130], 'blackiron', 'shin.L', seg=14, ends=False)
    m.ball(K + v3(.075, 0, .015), (.080, .110, .105), 'iron', {'thigh.L': .4, 'shin.L': .6}, seg=12, rows=7)
    m.tube([K + v3(.12, 0, .03), K + v3(.20, 0, .07)], [.034, .003], 'gold', {'thigh.L': .4, 'shin.L': .6}, seg=6)
    m.stone(A + v3(-.15, -.125, -.135), A + v3(.25, .125, .03), 'blackiron', .055, .004, 'foot.L', cuts=1)
    m.mirror(*a0)
    # Left hand claws; the right arm ends in a furnace maul
    f.claw(P['hand.L'] + v3(0, 0, -.02), 'hand.L', 'charskin', 'iron', 1.75)
    H, E = P['hand.R'], P['forearm.R']
    m.tube([E + v3(0, 0, -.06), H + v3(0, 0, .02)], [.150, .165], 'blackiron', 'forearm.R', seg=14, ends=False)
    c = H + v3(.02, 0, -.13)
    m.stone(c + v3(-.17, -.185, -.155), c + v3(.19, .185, .15), 'blackiron', .06, .006, 'hand.R', cuts=2)
    for z in (-.075, .07):
        m.stone(c + v3(-.185, -.20, z - .024), c + v3(.205, .20, z + .024), 'iron', .014, .003, 'hand.R', cuts=1)
    m.stone(c + v3(.165, -.11, -.045), c + v3(.205, .11, .042), 'emberglow', .012, .002, 'hand.R', cuts=0)
    m.stone(c + v3(-.10, -.12, -.185), c + v3(.12, .12, -.145), 'emberglow', .02, .002, 'hand.R', cuts=0)
    for y in (-.13, 0, .13):
        for x in (-.10, .12):
            m.tube([c + v3(x, y, -.15), c + v3(x, y, -.225)], [.036, .003], 'iron', 'hand.R', seg=6, smooth=False)
    f.chain([H + v3(-.05, -.14, .10), H + v3(-.16, -.20, .22), E + v3(-.18, -.12, .05), P['uparm.R'] + v3(-.20, -.08, -.10)], .034, 'iron', f.armw('.R'))
    # Belt of keys and leather tassets
    m.loft([((-.05, 0, z), X_, Y_, .285 + d, .335 + d, 2.4) for z, d in ((.77, 0), (.785, .014), (.865, .014), (.88, 0))], 'leather', core, seg=24)
    for k in range(9):
        a = math.radians(-160 + 40 * k)
        q = v3(-.05 + .30 * math.cos(a), .345 * math.sin(a), .80)
        t = v3(-math.sin(a), math.cos(a), 0)
        o = v3(math.cos(a), math.sin(a), 0)
        side = 'thigh.L' if q[1] > .1 else ('thigh.R' if q[1] < -.1 else 'hips')
        m.shell([[q + t * u * (.105 - .02 * s) + o * (.02 + .05 * s) - Z * (.33 * s + (.07 * (1 - abs(u)) if s == 1 else 0)) for u in (-1, -.5, 0, .5, 1)] for s in (0, .33, .66, 1)], .016, 'leather' if k % 2 else 'redcloth', {'hips': .6, side: .4}, 'iron' if k % 2 else None, .008)
    f.chain([(.22, .20, .80), (.27, .24, .66), (.26, .25, .54)], .028, 'gold', 'hips')
    for k in range(3):
        q = v3(.27, .20 + .05 * k, .52)
        m.ring_cord([q + v3(0, .026 * math.cos(a), .026 * math.sin(a)) for a in np.linspace(0, 6.283, 10, endpoint=False)], .007, 'gold', 'hips', seg=5)
        m.stone(q + v3(-.007, -.007, -.14), q + v3(.007, .007, -.025), 'gold', .002, 0, 'hips', cuts=0)
        m.stone(q + v3(-.006, 0, -.14), q + v3(.006, .036, -.11), 'gold', .002, 0, 'hips', cuts=0)
    return m


# ---------------------------------------------------------------- Vexis, Matron of Bones: a gaunt widow in a skirt of the dead

V_EXTRA = {'jaw': ('head', (.04, 0, 1.93)), 'robe1': ('hips', (0, 0, 1.10)), 'robe2': ('robe1', (-.05, 0, .60)), 'veil1': ('head', (-.10, 0, 2.02)), 'veil2': ('veil1', (-.22, 0, 1.55))}
for _s, _y in (('.L', 1), ('.R', -1)):
    V_EXTRA['rib1' + _s] = ('chest', (-.10, .07 * _y, 1.62)); V_EXTRA['rib2' + _s] = ('chest', (-.10, .06 * _y, 1.46))
VEXIS = biped(hips=(0, 0, 1.18), spine=(0, 0, 1.30), chest=(0, 0, 1.46), neck=(.02, 0, 1.76), head=(.04, 0, 1.88), sh=(0, .215, 1.68), el=(-.02, .30, 1.30), ha=(.04, .34, .93), legs=False, extra=V_EXTRA)


def vexis():
    f = Foe(VEXIS, 42); m, P = f.m, f.P
    core = f.core()
    def rw(v):
        z = v[2]
        if z > 1.20:
            return core(v)
        a, b = smoothstep(.98, 1.16, z), smoothstep(.46, .74, z)
        return {'hips': a, 'robe1': (1 - a) * b, 'robe2': (1 - a) * (1 - b)}
    f.robe([(1.20, .125, .155, 0), (1.08, .19, .22, -.01), (.90, .27, .31, -.03), (.66, .35, .41, -.06), (.40, .44, .50, -.10), (.10, .56, .60, -.15)], 'greencloth', rw, seg=36, folds=.12, tear=.16, freq=9)
    # The skirt is hung with ribs, long bones and skulls
    for k in range(18):
        a = math.radians(-150 + 300 * k / 17)
        def at(z):
            t = (1.12 - z) / 1.0
            return v3(-.01 - .13 * t + (.17 + .36 * t) * math.cos(a), (.20 + .37 * t) * math.sin(a), z)
        z0 = 1.10 - .03 * (k % 3)
        z1 = z0 - (.62, .48, .74)[k % 3]
        o = v3(math.cos(a), math.sin(a), 0) * .035
        f.bone(at(z0) + o, at(z1) + o, .020, rw, seg=8)
        if k % 3 == 1:
            m.ball(at(z1 - .10) + o * 1.4, (.070, .066, .068), 'oldbone', rw, seg=12, rows=7)
            q = at(z1 - .14) + o * 2.2
            m.ball(q, (.040, .040, .032), 'oldbone', rw, seg=9, rows=5)
            t = v3(-math.sin(a), math.cos(a), 0)
            for s in (1, -1):
                m.ball(at(z1 - .095) + o * 3.1 + t * .026 * s, .018, 'greenglow', rw, seg=7, rows=5)
    # Pelvic girdle and ribbed corset
    m.ring_cord([(.145 * math.cos(a), .180 * math.sin(a), 1.165 + .02 * math.cos(2 * a)) for a in np.linspace(0, 6.283, 26, endpoint=False)], .030, 'oldbone', 'hips', seg=8)
    m.tube([(0, 0, 1.16), (.0, 0, 1.30), (0, 0, 1.46), (-.01, 0, 1.62), (0, 0, 1.74), (.02, 0, 1.86)], [.115, .090, .120, .145, .075, .050], 'nightcloth', core, seg=16, flat=.85)
    m.ball((.115, 0, 1.52), (.045, .050, .060), 'greenglow', 'chest', seg=12, rows=7)
    for i in range(7):
        z = 1.26 + .058 * i
        r = (.112, .108, .120, .136, .148, .148, .130)[i]
        for s in (1, -1):
            m.tube([v3(.012 - r * 1.05 * math.cos(a), s * r * 1.18 * math.sin(a), z + .040 * math.cos(a)) for a in np.linspace(.15, 2.75, 9)], [.013, .016, .017, .017, .016, .015, .014, .012, .007], 'oldbone', core, seg=7)
    for i in range(9):
        z = 1.20 + .062 * i
        m.tube([(-.10, 0, z), (-.165, 0, z + .01), (-.215, 0, z - .025)], [.026, .018, .003], 'oldbone', core, seg=6)
    # Skull face, bone sunburst crown, long veil
    h = P['head'] + v3(.03, 0, .10)
    f.skull(h, .118, 'head', 'greenglow', 'jaw', mat='bone')
    for k in range(11):
        a = math.radians(-100 + 20 * k)
        L = .40 if k == 5 else (.30 if k % 2 else .22)
        q = h + v3(-.05, .095 * math.sin(a), .045 + .085 * math.cos(a))
        d = unit(v3(-.22, math.sin(a) * .95, math.cos(a) + .12))
        m.tube([q, q + d * L * .5, q + d * L], [.020, .015, .003], 'bone', 'head', seg=7)
        if k % 2:
            m.ball(q + d * L * .52, .024, 'oldbone', 'head', seg=8, rows=5)
    m.tube([h + v3(-.02 + .02 * math.cos(a), .118 * math.sin(a), .03 + .10 * math.cos(a)) for a in np.linspace(-1.75, 1.75, 11)], .020, 'gold', 'head', seg=7)
    def vw(v):
        a, b = smoothstep(1.86, 2.02, v[2]), smoothstep(1.38, 1.66, v[2])
        return {'head': a, 'veil1': (1 - a) * b, 'veil2': (1 - a) * (1 - b)}
    g = []
    for i in range(13):
        t = i / 12
        z = 2.09 - 1.18 * t + 0
        g.append([v3(-.075 - .16 * t + .11 * u * u * (1 - .5 * t) + .022 * t * math.cos(u * 11), u * (.115 + .20 * t), z + (.06 * (-1) ** j if i == 12 else 0)) for j, u in enumerate(np.linspace(-1, 1, 17))])
    m.shell(g, .009, 'nightcloth', vw)
    # High collar of ribs
    for k in range(7):
        a = math.radians(105 + 25 * k)
        q = v3(.07 * math.cos(a), .15 * math.sin(a), 1.70)
        d = v3(math.cos(a) * .45, math.sin(a) * .8, 1)
        m.tube([q, q + d * .10, q + d * .19 + v3(.02, 0, 0)], [.018, .015, .003], 'oldbone', 'chest', seg=7)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    aw = f.armw()
    m.ball(U + v3(0, .01, 0), (.062, .066, .060), 'oldbone', 'uparm.L', seg=12, rows=7)
    for a in (-.8, 0, .8):
        m.tube([U + v3(.03 * math.sin(a), .03, .02), U + v3(.08 * math.sin(a), .10, .10), U + v3(.10 * math.sin(a), .13, .20)], [.024, .018, .003], 'bone', 'uparm.L', seg=7)
    m.tube([U, (U + E) / 2, E, (E + H) / 2, H], [.042, .036, .030, .030, .024], 'nightcloth', aw, seg=10)
    f.bone(E, H, .022, 'forearm.L')
    g = [[E * (1 - t) + H * t + v3(r * math.cos(a) - (.12 * t if math.cos(a) < 0 else 0), r * math.sin(a), -(.20 * t * max(0, -math.cos(a)))) for a in np.linspace(0, 6.283, 14, endpoint=False)] for t, r in ((.25, .040), (.5, .056), (.75, .080), (.95, .105))]
    m.shell(g, .008, 'greencloth', aw, closed=True)
    f.claw(H, 'hand.L', 'bone', 'horn', 1.5, 1.2)
    # Four great rib-arms arching out of her back
    for bn, z0, reach, top in (('rib1.L', 1.62, 1.0, .62), ('rib2.L', 1.46, .86, .22)):
        b = P[bn]
        pts = [b, b + v3(-.16, .22, .20 + top * .3), b + v3(-.16, .52 * reach, .16 + top * .85), b + v3(.02, .78 * reach, .0 + top * .75), b + v3(.26, .88 * reach, -.26 + top * .5), b + v3(.46, .84 * reach, -.52 + top * .4)]
        m.tube(pts, [.040, .036, .036, .030, .022, .003], 'oldbone', bn, seg=9)
        for q in (pts[1], pts[2], pts[3]):
            m.ball(q, .046, 'oldbone', bn, seg=9, rows=6)
            m.tube([q, q + v3(-.05, .06, .10)], [.022, .003], 'oldbone', bn, seg=6)
    m.mirror(*a0)
    return m


# ---------------------------------------------------------------- Malphor, the Abyssal King: what the knight could become

MALPHOR = dict(knight.BONES)
MALPHOR.pop('weapon')
MALPHOR['jaw'] = ('head', (.05, 0, 1.70))
MALPHOR['halo'] = ('chest', (-.12, 0, 1.95))


def malphor():
    f = Foe(MALPHOR, 43); m, P = f.m, f.P
    knight.body(m)
    # Broader chest: a second, keeled breastplate with the abyssal heart
    knight.ring_plate(m, [(1.24, .20, .23), (1.32, .245, .285), (1.42, .255, .30), (1.50, .215, .27)], -78, 78, 13, 'enamel', 'chest', trim_r=.012, thick=.02)
    m.ball((.262, 0, 1.385), (.036, .056, .070), 'violetglow', 'chest', seg=12, rows=7)
    m.ring_cord([(.268, .070 * math.cos(a), 1.385 + .086 * math.sin(a)) for a in np.linspace(0, 6.283, 14, endpoint=False)], .014, 'gold', 'chest')
    for s in (1, -1):
        for k in range(3):
            m.tube([(.262 - .012 * k, s * (.08 + .05 * k), 1.36 - .02 * k), (.262 - .02 * k, s * (.12 + .05 * k), 1.43)], [.010, .003], 'violetglow', 'chest', seg=6)
    # Armoured skirt to the shins
    for k in range(11):
        a = math.radians(-125 + 25 * k)
        q = v3(.19 * math.cos(a), .225 * math.sin(a), .97)
        t, o = v3(-math.sin(a), math.cos(a), 0), v3(math.cos(a), math.sin(a), 0)
        side = 'thigh.L' if q[1] > .08 else ('thigh.R' if q[1] < -.08 else 'tabard')
        def sw(v, side=side):
            u = smoothstep(.55, .95, v[2])
            return {'hips': .35 + .65 * u, side: .65 - .65 * u}
        m.shell([[q + t * u * (.062 + .035 * s) + o * (.025 + .13 * s) - Z * (.62 * s + (.10 * (1 - abs(u)) if s == 1 else 0)) for u in (-1, -.5, 0, .5, 1)] for s in (0, .25, .5, .75, 1)], .012, 'enamel' if k % 2 else 'cloth', sw, 'gold' if k % 2 else None, .007)
    # Head: gaunt crowned skull-helm
    h = P['head'] + v3(.035, 0, .125)
    f.skull(h, .138, 'head', 'violetglow', 'jaw', mat='bone')
    for z0, z1, r in ((.045, .115, .150),):
        g = [[h + v3(-.012 + r * 1.06 * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 6.283, 22, endpoint=False)] for z in (z0, (z0 + z1) / 2, z1)]
        m.shell(g, .018, 'enamel', 'head', 'gold', .009, closed=True)
    for k in range(11):
        a = k * 2 * math.pi / 11
        q = h + v3(-.012 + .150 * math.cos(a), .142 * math.sin(a), .105)
        d = v3(math.cos(a) * .22, math.sin(a) * .22, 1)
        L = .28 if k == 0 else (.12 if k % 2 else .21)
        m.tube([q, q + d * L * .55, q + d * L], [.022, .018, .003], 'gold', 'head', seg=6, smooth=False)
        if k % 2 == 0:
            m.ball(h + v3(-.012 + .168 * math.cos(a), .158 * math.sin(a), .080), (.018, .018, .022), 'violetglow', 'head', seg=8, rows=5)
    for s in (1, -1):       # great swept horns
        r = h + v3(-.01, s * .12, .06)
        m.tube([r, r + v3(-.02, s * .13, .03), r + v3(-.03, s * .27, .12), r + v3(.01, s * .35, .27), r + v3(.09, s * .34, .42), r + v3(.17, s * .27, .54)], [.058, .054, .046, .036, .022, .003], 'horn', 'head', seg=12)
        for t in (.25, .5):
            q = r + v3(-.025, s * (.10 + .30 * t), .02 + .16 * t)
            m.ball(q, (.056 - .014 * t, .030, .056 - .014 * t), 'gold', 'head', seg=10, rows=6)
    # Tall fanned collar
    g = [[v3(-.03 - (.115 + .05 * t) * math.sin(a) * 1.15 - .05 * t, (.20 + .12 * t) * math.cos(a), 1.50 + (.40 * t) * (.55 + .45 * math.sin(a)) + (.05 * (j % 2) if t == 1 else 0)) for j, a in enumerate(np.linspace(-.25, math.pi + .25, 19))] for t in (0, .33, .66, 1)]
    m.shell(g, .014, 'nightcloth', 'chest', 'gold', .009)
    # Cloak: the knight's own, longer and trailing
    n0 = len(m.V)
    knight.cape(m)
    for i in range(n0, len(m.V)):
        v = m.V[i]
        if v[2] < 1.5:
            t = (1.5 - v[2]) / 1.25
            m.V[i] = v3(v[0] - .16 * t * t, v[1] * (1 + .30 * t), 1.5 - (1.5 - v[2]) * 1.11)
    a0 = m.mark()
    knight.arm(m); knight.leg(m)
    U, H = P['uparm.L'], P['hand.L']
    for r, dz, e0, e1 in ((.215, -.08, -.45, .5), (.205, .02, -.2, 1.4)):
        g = [[U + v3(r * math.cos(e) * math.sin(a), .03 + r * math.cos(e) * math.cos(a), dz + r * .9 * math.sin(e)) for a in np.linspace(-1.9, 1.9, 13)] for e in np.linspace(e0, e1, 6)]
        m.shell(g, .018, 'enamel', {'uparm.L': .6, 'chest': .4}, 'gold', .010)
    for k in range(3):
        q = U + v3(-.10 + .10 * k, .10, .15 - .03 * abs(k - 1))
        m.tube([q, q + v3(-.02, .09, .12), q + v3(0, .12, .27 - .06 * abs(k - 1))], [.034, .024, .003], 'horn', {'uparm.L': .6, 'chest': .4}, seg=8)
    for k in range(4):      # talons over the gauntlet
        q = H + v3(-.030 + .028 * k, .030, -.115)
        m.tube([q, q + v3(.010, .012, -.07), q + v3(.020, -.012, -.135)], [.015, .012, .002], 'gold', 'hand.L', seg=6)
    m.mirror(*a0)
    # Broken halo of abyssal shards behind the crown
    c = P['halo']
    for k in range(9):
        a = math.radians(-84 + 21 * k)
        q = c + v3(-.10, .60 * math.sin(a), .60 * math.cos(a))
        d = v3(0, math.sin(a), math.cos(a))
        t = v3(0, math.cos(a), -math.sin(a))
        s = 1.25 if k == 4 else (1 if k % 2 == 0 else .7)
        V = [q + d * .15 * s, q + t * .040 * s, q - t * .040 * s, q + X * .03 * s, q - X * .03 * s, q - d * .09 * s]
        m.add(V, [[0, 1, 3], [0, 3, 2], [0, 2, 4], [0, 4, 1], [5, 3, 1], [5, 2, 3], [5, 4, 2], [5, 1, 4]], 'violetglow' if k % 2 == 0 else 'steel', 'halo', smooth=False)
    # Dress the whole armoury in the king's colours
    swap = {'enamel': 'kingsteel', 'gold': 'silver', 'steel': 'darksteel', 'redcloth': 'nightcloth', 'redglow': 'violetglow', 'cloth': 'nightcloth', 'leather': 'darksteel'}
    m.mats = [swap.get(x, x) for x in m.mats]
    return m


MODELS = {'gorrath': (GORRATH, gorrath), 'vexis': (VEXIS, vexis), 'malphor': (MALPHOR, malphor),
          'knight_pike': (knight.BONES, lambda: knight.build(knight.pike)), 'knight_fists': (knight.BONES, lambda: knight.build(knight.fists))}
