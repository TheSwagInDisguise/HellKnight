"""Two more creatures for each realm, and the champion that leads them. Champions share their realm-mate's bones and clips."""
import math
import numpy as np
from lib import *
from foes import Foe, biped, X, Y, Z


def spikes(m, pts, dirs, r, L, mat, w):
    for q, d, k in zip(pts, dirs, range(99)):
        d = unit(np.asarray(d, float)); q = np.asarray(q, float)
        m.tube([q - d * r * .5, q + d * L * .45, q + d * L], [r, r * .7, .003], mat, w, seg=7)


# ---------------------------------------------------------------- Cinder Hound: front legs are the "arms"

HOUND = biped(hips=(-.40, 0, .66), spine=(-.16, 0, .72), chest=(.14, 0, .74), neck=(.36, 0, .84), head=(.56, 0, .98), sh=(.24, .15, .66), el=(.17, .17, .38), ha=(.24, .17, .09),
              th=(-.42, .14, .62), kn=(-.33, .17, .37), an=(-.50, .17, .10),
              extra={'jaw': ('head', (.62, 0, .92)), 'tail1': ('hips', (-.58, 0, .72)), 'tail2': ('tail1', (-.84, 0, .80))})


def hound(big=False):
    f = Foe(HOUND, 41); m, P = f.m, f.P
    core = f.core()
    m.tube([(-.60, 0, .66), (-.46, 0, .67), (-.22, 0, .69), (.06, 0, .68), (.26, 0, .72), (.42, 0, .85), (.54, 0, .95)], [.07, .150, .135, .205, .200, .140, .105], 'cinderhide', core, seg=18, flat=.92)
    # Ribs of cooled iron over the furnace inside
    for i in range(5):
        x = .22 - .095 * i
        r = .215 - .014 * abs(i - 1)
        for s in (1, -1):
            m.tube([v3(x, 0, .70) + v3(-.03 * math.sin(a), s * r * .98 * math.sin(a), r * 1.06 * math.cos(a)) for a in np.linspace(.15, 2.5, 8)], [.024, .023, .021, .020, .019, .017, .013, .006], 'blackiron', core, seg=7)
    # Back plates running into a mane of embers
    for i in range(8):
        t = i / 7
        q = v3(.46 - .92 * t, 0, .995 - .19 * min(1, t * 2.2) + .02 * math.sin(t * 6))
        m.tube([q - Z * .05, q + v3(-.05, 0, .07), q + v3(-.13, 0, .15 - .07 * t)], [.050, .036, .003], 'blackiron', core, seg=7, flat=.5)
    for k in range(14):
        a = -1.25 + 2.5 * ((k * .618) % 1)
        t = (k * .381) % 1
        q = v3(.46 - .24 * t, .15 * math.sin(a), .88 - .08 * t + .14 * math.cos(a))
        d = unit(v3(-1, .5 * math.sin(a), .55 + .3 * math.cos(a)))
        m.tube([q, q + d * .09, q + d * (.19 + .05 * (k % 3))], [.034, .024, .003], 'emberglow' if k % 3 == 0 else 'cinderhide', core, seg=6)
    # Skull: long muzzle, iron-banded, open jaw full of fire
    h = P['head']
    m.ball(h + v3(.02, 0, .02), (.135, .112, .105), 'cinderhide', 'head', seg=16, rows=9)
    m.tube([h + v3(.06, 0, .02), h + v3(.18, 0, -.005), h + v3(.30, 0, -.03), h + v3(.345, 0, -.045)], [.090, .070, .055, .034], 'oldbone', 'head', seg=12, flat=.85)
    m.tube([h + v3(.02, 0, -.055), h + v3(.14, 0, -.095), h + v3(.26, 0, -.105), h + v3(.31, 0, -.095)], [.070, .052, .040, .022], 'oldbone', 'jaw', seg=10, flat=.6)
    m.ball(h + v3(.13, 0, -.055), (.13, .045, .024), 'emberglow', 'head', seg=10, rows=5)
    for s in (1, -1):
        m.ball(h + v3(.105, s * .070, .052), (.030, .022, .021), 'emberglow', 'head', seg=9, rows=5)
        m.tube([h + v3(.03, s * .06, .095), h + v3(.10, s * .080, .088), h + v3(.16, s * .060, .055)], [.022, .026, .012], 'blackiron', 'head', seg=7)
        m.tube([h + v3(-.03, s * .075, .06), h + v3(-.11, s * .135, .13), h + v3(-.21, s * .150, .17)], [.040, .030, .003], 'cinderhide', 'head', seg=8, flat=.5)
        for i in range(4):
            q = h + v3(.16 + .045 * i, s * (.058 - .009 * i), -.045 - .006 * i)
            m.tube([q, q + v3(.006, 0, -.045 - (.03 if i == 2 else 0))], [.012, .002], 'bone', 'head', seg=6)
            q = h + v3(.15 + .042 * i, s * (.044 - .006 * i), -.088)
            m.tube([q, q + v3(.006, 0, .040)], [.010, .002], 'bone', 'jaw', seg=6)
    m.ring_cord([v3(.42, 0, .87) + v3(.075 * math.sin(a) * .4, .155 * math.cos(a), .160 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .026, 'iron', {'neck': .6, 'chest': .4}, seg=8)
    f.chain([(.44, .06, .72), (.45, .08, .62), (.43, .09, .52)], .026, 'iron', 'chest')
    # Tail: a whip of vertebrae with a burning tip
    m.tube([(-.55, 0, .69), P['tail1'], (-.72, 0, .77), P['tail2'], (-1.02, 0, .90), (-1.12, 0, 1.0)], [.062, .046, .036, .030, .022, .012], 'cinderhide', f.near(('hips', 'hips', 'tail1'), ('tail1', 'tail1', 'tail2'), ('tail2', 'tail2', v3(-1.1, 0, 1))), seg=9)
    m.ball((-1.13, 0, 1.02), (.050, .040, .060), 'emberglow', 'tail2', seg=8, rows=6)
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    m.tube([U + v3(.0, -.05, .08), U, (U + E) / 2, E, (E + H) / 2, H + v3(0, 0, .01)], [.100, .098, .072, .052, .042, .040], 'cinderhide', f.armw(), seg=12)
    m.tube([E * .8 + H * .2, E * .2 + H * .8], [.060, .056], 'blackiron', 'forearm.L', seg=12)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    m.tube([T + v3(0, -.04, .06), T, (T + K) / 2, K, (K + A) / 2, A], [.112, .118, .088, .056, .040, .038], 'cinderhide', f.legw(), seg=12)
    for c, b in ((H, 'hand.L'), (A, 'foot.L')):
        m.ball(c + v3(.045, 0, -.045), (.080, .056, .042), 'cinderhide', b, seg=10, rows=6)
        for k in (-1, 0, 1):
            m.tube([c + v3(.085, .034 * k, -.045), c + v3(.135, .040 * k, -.055), c + v3(.170, .042 * k, -.088)], [.022, .015, .002], 'horn', b, seg=6)
    m.mirror(*a0)
    if big:         # Ashmaw: an iron-faced furnace beast
        g = [[h + v3(.02 + .33 * t, (.125 - .062 * t) * math.sin(a), .035 - .05 * t + (.105 - .035 * t) * math.cos(a)) for a in np.linspace(-1.45, 1.45, 11)] for t in np.linspace(0, 1, 7)]
        m.shell(g, .016, 'blackiron', 'head', 'gold', .009)
        for s in (1, -1):
            m.tube([h + v3(-.02, s * .08, .08), h + v3(-.08, s * .22, .16), h + v3(.02, s * .32, .27), h + v3(.18, s * .30, .36)], [.055, .050, .034, .003], 'horn', 'head', seg=10)
            m.tube([h + v3(.20, s * .055, -.09), h + v3(.27, s * .10, -.03), h + v3(.29, s * .115, .07)], [.022, .018, .002], 'bone', 'jaw', seg=7)
            g = [[v3(.22, 0, .70) + v3(.16 * math.sin(b), s * (.20 + .05 * math.cos(b)) , 0) + v3(0, s * .05 * math.sin(e), .20 * math.cos(e) - .02) for b in np.linspace(-1.2, 1.2, 8)] for e in np.linspace(0.1, 1.9, 6)]
            m.shell(g, .018, 'blackiron', {'chest': 1}, 'gold', .010)
            for k in range(3):
                q = v3(.26 - .10 * k, s * .235, .84)
                spikes(m, [q], [v3(-.3, s * 1.0, .9)], .034, .17 - .03 * k, 'horn', 'chest')
        for k in range(3):                      # chimneys along the spine
            q = v3(-.02 - .19 * k, .07 * (-1) ** k, .86 - .02 * k)
            m.tube([q, q + v3(-.05, 0, .15), q + v3(-.09, 0, .26 - .03 * k)], [.052, .046, .054], 'blackiron', core, seg=10, ends=False)
            m.ball(q + v3(-.088, 0, .25 - .03 * k), (.044, .044, .020), 'emberglow', core, seg=8, rows=5)
    return m


# ---------------------------------------------------------------- Slagcaster

SLAG = biped(hips=(-.06, 0, .80), spine=(-.05, 0, .94), chest=(.02, 0, 1.12), neck=(.15, 0, 1.32), head=(.21, 0, 1.36), sh=(.02, .27, 1.28), el=(-.02, .36, 1.00), ha=(.08, .37, .74),
             th=(-.06, .13, .76), kn=(.02, .15, .43), an=(-.04, .16, .11), extra={'jaw': ('head', (.24, 0, 1.31)), 'pot': ('chest', (-.24, 0, 1.24)), 'ladle': ('hand.R', (.08, -.37, .66))})


def slagcaster():
    f = Foe(SLAG, 42); m, P = f.m, f.P
    core = f.core()
    m.tube([(-.08, 0, .74), (-.06, 0, .86), (-.03, 0, 1.0), (.01, 0, 1.15), (.06, 0, 1.28), (.16, 0, 1.36)], [.155, .175, .200, .235, .195, .10], 'cinderhide', core, seg=18, flat=.82)
    # Smith's apron, scorched
    g = [[v3(.215 + .05 * math.sin((1.22 - z) * 3) - .55 * y * y, y, z) for y in np.linspace(-w, w, 9)] for z, w in ((1.26, .10), (1.15, .16), (1.0, .19), (.86, .20), (.70, .21), (.54, .20), (.42 , .19))]
    m.shell(g, .014, 'leather', lambda v: {'hips': 1} if v[2] < .88 else core(v), 'iron', .008)
    for s in (1, -1):
        m.tube([(.215, s * .10, 1.25), (.10, s * .16, 1.36), (-.10, s * .14, 1.33)], [.018, .020, .018], 'leather', 'chest', seg=7, flat=.5)
    # Welder's mask with a glowing slot, hood behind
    h = P['head']
    m.ball(h + v3(.03, 0, .08), (.150, .135, .150), 'leather', 'head', seg=16, rows=9)
    g = [[h + v3(.055 + .125 * math.cos(a) * (1 - .22 * abs(t - .5)), .145 * math.sin(a) * (1 - .25 * max(0, .45 - t)), -.10 + .30 * t) for a in np.linspace(-1.35, 1.35, 11)] for t in np.linspace(0, 1, 7)]
    m.shell(g, .017, 'blackiron', 'head', 'iron', .010)
    m.tube([h + v3(.165, .085, .085), h + v3(.197, 0, .090), h + v3(.165, -.085, .085)], [.018, .022, .018], 'emberglow', 'head', seg=8)
    for k in range(4):
        for s in (1, -1):
            m.ball(h + v3(.180 - .008 * k, s * (.026 + .020 * (k % 2)), -.005 - .024 * k), (.012, .010, .008), 'mortar', 'head', seg=7, rows=4)
    for s in (1, -1):
        m.tube([h + v3(.0, s * .12, .16), h + v3(-.04, s * .20, .24), h + v3(-.02, s * .22, .34)], [.036, .026, .003], 'horn', 'head', seg=8)
    # Crucible strapped to the back, full of slag
    c = P['pot'] + v3(-.10, 0, .02)
    prof = ((-.24, .10), (-.21, .175), (-.10, .235), (.04, .245), (.14, .215), (.18, .235))
    m.loft([(c + v3(0, 0, z), X, Y, r, r, 2.0) for z, r in prof], 'blackiron', 'pot', seg=20, cap=(True, False))
    m.ring_cord([c + v3(.235 * math.cos(a), .235 * math.sin(a), .18) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], .024, 'iron', 'pot', seg=8)
    m.ball(c + v3(0, 0, .14), (.215, .215, .050), 'emberglow', 'pot', seg=18, rows=6)
    for k in range(5):
        a = k * 1.9
        m.ball(c + v3(.13 * math.cos(a), .13 * math.sin(a), .165), (.050, .046, .030), 'coal', 'pot', seg=8, rows=5)
    for a in (.7, -.7, 2.6):
        q = c + v3(.24 * math.cos(a + 2), .24 * math.sin(a + 2), .16)
        m.tube([q, q + v3(.01, 0, -.10), q + v3(0, 0, -.24)], [.026, .030, .012], 'emberglow', 'pot', seg=7, flat=.5)
    f.chain([(-.02, .22, 1.34), (-.18, .28, 1.36), (-.34, .26, 1.34)], .030, 'iron', 'chest'); f.chain([(-.02, -.22, 1.34), (-.18, -.28, 1.36), (-.34, -.26, 1.34)], .030, 'iron', 'chest')
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    m.tube([U + v3(.0, -.09, .01), U + v3(0, .01, 0), (U + E) / 2, E, (E + H) / 2, H], [.105, .110, .084, .066, .066, .050], 'cinderhide', f.armw(), seg=13)
    m.tube([E * .7 + H * .3, E * .1 + H * .9 , H + v3(0, 0, -.02)], [.088, .096, .074], 'leather', 'forearm.L', seg=13)
    m.ball(H + v3(.01, 0, -.06), (.062, .052, .070), 'leather', 'hand.L', seg=11, rows=7)
    m.tube([H + v3(.05, -.02, -.02), H + v3(.09, -.04, -.07)], [.026, .020], 'leather', 'hand.L', seg=8)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    m.tube([T + v3(0, -.03, .04), T + v3(.01, 0, -.08), K, (K + A) / 2, A], [.115, .115, .078, .068, .056], 'cinderhide', f.legw(), seg=12)
    m.tube([K + v3(0, 0, -.10), A + v3(0, 0, .02)], [.084, .080], 'leather', 'shin.L', seg=12)
    m.ball(A + v3(.05, 0, -.055), (.125, .070, .055), 'blackiron', 'foot.L', seg=12, rows=6)
    m.mirror(*a0)
    m.loft([((-.06, 0, z), X, Y, .175 + d, .195 + d, 2.3) for z, d in ((.78, 0), (.79, .012), (.86, .012), (.87, 0))], 'leather', 'hips', seg=18)
    # Long ladle, brimming
    q = P['ladle']
    m.tube([q + v3(-.34, 0, 0), q + v3(.42, 0, 0)], [.017, .015], 'iron', 'ladle', seg=8)
    m.ball(q + v3(.50, 0, 0), (.110, .110, .080), 'blackiron', 'ladle', seg=14, rows=7)
    m.ball(q + v3(.50, 0, .040), (.092, .092, .055), 'emberglow', 'ladle', seg=12, rows=6)
    return m


# ---------------------------------------------------------------- Bonecrawler

CRAWL = biped(hips=(-.18, 0, .42), spine=(-.05, 0, .46), chest=(.10, 0, .48), neck=(.24, 0, .48), head=(.32, 0, .48), sh=(.16, .14, .48), el=(.34, .46, .72), ha=(.52, .62, .06),
              th=(-.16, .14, .46), kn=(-.36, .48, .70), an=(-.56, .62, .06), extra={
    'jaw': ('head', (.36, 0, .42)), 'mid.L': ('spine', (0, .15, .46)), 'mid2.L': ('mid.L', (0, .55, .74)), 'mid.R': ('spine', (0, -.15, .46)), 'mid2.R': ('mid.R', (0, -.55, .74)), 'tail1': ('hips', (-.32, 0, .50))})


def crawler():
    f = Foe(CRAWL, 43); m, P = f.m, f.P
    core = f.core()
    # A ribcage walking on its back, with a soul burning inside
    for i in range(9):
        x = -.30 + .07 * i
        m.ball((x, 0, .61 + .05 * math.sin((i + 1) * .32)), (.040, .042, .034), 'oldbone', core, seg=9, rows=5)
        q = v3(x, 0, .64 + .05 * math.sin((i + 1) * .32))
        m.tube([q, q + v3(-.05, 0, .09)], [.020, .003], 'oldbone', core, seg=6)
    for i in range(6):
        x = -.24 + .095 * i
        r = (.15, .185, .205, .205, .185, .155)[i]
        for s in (1, -1):
            m.tube([v3(x + .04 * math.sin(a), s * r * 1.12 * math.sin(a), .44 + r * .95 * math.cos(a)) for a in np.linspace(.2, 2.75, 9)], [.022, .024, .024, .023, .022, .020, .017, .012, .004], 'oldbone', core, seg=7)
    m.ball((.0, 0, .45), (.15, .105, .095), 'greenglow', core, seg=14, rows=8)
    f.skull((.40, 0, .50), .145, 'head', 'greenglow', 'jaw')
    for s in (1, -1):       # mandibles
        m.tube([(.46, s * .10, .40), (.60, s * .17, .36), (.72, s * .10, .34), (.78, s * .02, .35)], [.030, .028, .020, .003], 'horn', 'jaw', seg=8)
    m.tube([(-.30, 0, .58), (-.42, 0, .62), (-.52, 0, .74), (-.52, 0, .90), (-.42, 0, 1.0)], [.040, .036, .030, .024, .003], 'oldbone', 'tail1', seg=8)
    a0 = m.mark()
    def leg(a, b, c, wa, wb, wc=None):
        f.bone(a, b, .024, wa, seg=9); f.bone(b, c, .019, wb, knob=1.5, seg=9)
        m.ball(b, (.040, .040, .040), 'oldbone', wb, seg=9, rows=6)
        d = unit(b - a)
        m.tube([b, b + d * .10 + v3(0, 0, .05)], [.026, .002], 'oldbone', wa, seg=6)
        m.tube([c + v3(0, 0, .02), c + v3(0, 0, -.055)], [.024, .002], 'horn', wc or wb, seg=7)
    leg(P['uparm.L'], P['forearm.L'], P['hand.L'], 'uparm.L', 'forearm.L', 'hand.L')
    leg(P['thigh.L'], P['shin.L'], P['foot.L'], 'thigh.L', 'shin.L', 'foot.L')
    leg(P['mid.L'], P['mid2.L'], v3(0, .76, .06), 'mid.L', 'mid2.L')
    m.mirror(*a0)
    for k in range(4):      # grave moss and rags
        q = v3(-.20 + .12 * k, .10 * (-1) ** k, .63)
        m.tube([q, q + v3(-.05, .09 * (-1) ** k, -.02), q + v3(-.07, .15 * (-1) ** k, -.13)], [.034, .040, .004], 'greencloth', core, seg=6, flat=.4)
    return m


# ---------------------------------------------------------------- Grave Warden

WARDEN = biped(sh=(0, .29, 1.47), el=(0, .345, 1.17), ha=(0, .36, .89), extra={'jaw': ('head', (.03, 0, 1.66)), 'shield': ('hand.L', (.10, .40, .92)), 'mace': ('hand.R', (.06, -.36, .82))})


def warden(big=False):
    f = Foe(WARDEN, 44); m, P = f.m, f.P
    core = f.core()
    m.tube([(0, 0, .92), (0, 0, 1.05), (.01, 0, 1.2), (.02, 0, 1.36), (0, 0, 1.5), (0, 0, 1.58)], [.145, .140, .175, .205, .165, .085], 'mortar', core, seg=16, flat=.8)
    # Cuirass, split and showing ribs
    g = [[v3(.015 + (.165 + b) * math.cos(a), (.215 + b) * math.sin(a), z) for a in np.linspace(-2.7, 2.7, 19)] for z, b in ((1.10, -.02), (1.19, .005), (1.30, .022), (1.41, .018), (1.50, -.03))]
    m.shell(g, .016, 'gravesteel', core, 'oldbrass', .010)
    m.tube([(.21, 0, 1.12), (.232, 0, 1.28), (.20, 0, 1.47)], [.018, .026, .018], 'oldbrass', 'chest', seg=8)
    for z in (1.20, 1.30):
        for s in (1, -1):
            m.ball((.205, s * .085, z), (.018, .018, .018), 'oldbrass', 'chest', seg=8, rows=5)
    f.skull((.05, 0, 1.745), .120, 'head', 'greenglow', 'jaw')
    for i in range(3):
        m.ball((-.005, 0, 1.56 + .045 * i), (.042, .044, .030), 'oldbone', core, seg=9, rows=5)
    # Kettle helm with a nasal
    c = v3(.03, 0, 1.80)
    g = [[c + v3(r * 1.08 * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 21)[:-1]] for z, r in ((-.035, .235), (-.015, .165), (.03, .150), (.09, .128), (.14, .080), (.165, .010))]
    m.shell(g, .014, 'gravesteel', 'head', closed=True)
    m.tube([(.195, 0, 1.80), (.205, 0, 1.70)], [.022, .014], 'gravesteel', 'head', seg=7, flat=.5)
    m.ring_cord([c + v3(.168 * math.cos(a), .155 * math.sin(a), -.008) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .012, 'oldbrass', 'head')
    # Tabard, mail skirt, shroud
    f.robe([(1.06, .165, .195, 0), (.92, .195, .225, 0), (.74, .215, .25, 0)], 'gravesteel', 'hips', seg=26, folds=.05, tear=.05)
    m.loft([((0, 0, z), X, Y, .165 + d, .19 + d, 2.3) for z, d in ((1.03, 0), (1.04, .014), (1.10, .014), (1.11, 0))], 'leather', 'hips', seg=18)
    for x0, sg in ((.20, 1), (-.20, -1)):
        g = [[v3(x0 + sg * (.05 * t + .012 * math.sin(u * 8)), u * (.10 - .015 * t), 1.05 - .55 * t + (.04 * (-1) ** j if t == 1 else 0)) for j, u in enumerate(np.linspace(-1, 1, 7))] for t in np.linspace(0, 1, 8)]
        m.shell(g, .009, 'greencloth', 'hips')
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    f.bone(U, E, .026, 'uparm.L'); f.bone(E + v3(0, .012, 0), H, .017, 'forearm.L')
    m.tube([E + v3(0, 0, -.05), H + v3(0, 0, .02)], [.058, .052], 'gravesteel', 'forearm.L', seg=12)
    for r, dz in ((.128, -.02), (.112, -.09)):
        g = [[U + v3(r * math.cos(e) * math.sin(a), .015 + r * math.cos(e) * math.cos(a), dz + r * .95 * math.sin(e)) for a in np.linspace(-1.9, 1.9, 11)] for e in np.linspace(-.35, 1.3, 5)]
        m.shell(g, .014, 'gravesteel', {'uparm.L': .7, 'chest': .3}, 'oldbrass', .008)
    m.ball(H + v3(.01, 0, -.04), (.048, .042, .052), 'gravesteel', 'hand.L', seg=10, rows=6)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    f.bone(T, K, .032, 'thigh.L'); f.bone(K, A, .024, 'shin.L')
    m.tube([K + v3(.01, 0, .02), (K + A) / 2 + v3(.008, 0, 0), A + v3(0, 0, .03)], [.076, .070, .056], 'gravesteel', 'shin.L', seg=12)
    m.ball(K + v3(.045, 0, .01), (.050, .058, .060), 'oldbrass', 'shin.L', seg=10, rows=6)
    m.ball(A + v3(.055, 0, -.055), (.125, .062, .052), 'gravesteel', 'foot.L', seg=12, rows=6)
    m.mirror(*a0)
    # Coffin-lid shield, held before the left hand and facing forward
    c = P['shield'] + v3(.05, -.02, .02)
    out = [(0, .60), (.22, .52), (.29, .26), (.24, -.30), (.17, -.62), (-.17, -.62), (-.24, -.30), (-.29, .26), (-.22, .52)]
    def slab(k, x): return [c + v3(x - .10 * (y * k / .29) ** 2, y * k, z * k) for y, z in out]
    n = len(out)
    V = slab(1, -.02) + slab(1, .025) + slab(.80, .045) + [c + v3(.07, 0, 0), c + v3(-.02, 0, 0)]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [[i, j, n + j, n + i], [n + i, n + j, 2 * n + j, 2 * n + i], [2 * n + i, 2 * n + j, 3 * n], [j, i, 3 * n + 1]]
    m.add(V, F, 'wood', 'shield', smooth=False)
    m.ring_cord([q + v3(.012, 0, 0) for q in slab(1, .010)], .026, 'gravesteel', 'shield', seg=7)
    for z in (.36, -.12, -.44):
        w = .27 if z > 0 else (.255 if z > -.2 else .20)
        m.tube([c + v3(.03 - .10 * (y / .29) ** 2, y, z) for y in np.linspace(-w, w, 7)], [.024] * 7, 'gravesteel', 'shield', seg=7, flat=.5)
    f.skull(c + v3(.075, 0, .14), .115, 'shield', 'greenglow', mat='oldbone')
    m.tube([c + v3(.075, 0, -.02), c + v3(.075, 0, -.50)], [.026, .018], 'oldbrass', 'shield', seg=7, flat=.6)
    m.tube([c + v3(.065, -.12, -.12), c + v3(.075, 0, -.12), c + v3(.065, .12, -.12)], [.018, .022, .018], 'oldbrass', 'shield', seg=7, flat=.6)
    # Femur mace, up along the hand's own forward
    q = P['mace']
    m.tube([q + v3(-.20, 0, 0), q + v3(.52, 0, 0)], [.022, .024], 'oldbone', 'mace', seg=9)
    m.tube([q + v3(-.05, 0, 0), q + v3(.07, 0, 0)], [.030, .030], 'leather', 'mace', seg=9)
    m.ball(q + v3(.60, 0, 0), (.115, .095, .095), 'gravesteel', 'mace', seg=12, rows=8)
    for k in range(6):
        a = k * math.pi / 3
        d = v3(.12 * (-1) ** k, math.cos(a), math.sin(a))
        spikes(m, [q + v3(.60, 0, 0) + d * .07], [d], .026, .13, 'steel', 'mace')
    if big:     # Ser Morrow, who still keeps the gate: antlers, cloak, a burning lantern on his belt
        for s in (1, -1):
            b0 = v3(.02, s * .11, 1.90)
            main = [b0, b0 + v3(-.04, s * .14, .16), b0 + v3(0, s * .26, .36), b0 + v3(.10, s * .30, .58)]
            m.tube(main, [.040, .034, .026, .003], 'oldbone', 'head', seg=9)
            for at, d in ((main[1], v3(.16, s * .02, .17)), (main[2], v3(-.14, s * .16, .14)), (main[2] * .5 + main[3] * .5, v3(.18, s * .04, .10))):
                m.tube([at, at + d * .5, at + d], [.024, .018, .002], 'oldbone', 'head', seg=7)
            spikes(m, [P['uparm.L' if s > 0 else 'uparm.R'] + v3(-.08 + .08 * k, s * .07, .10) for k in range(3)], [v3(-.2 + .2 * k, s * .6, 1) for k in range(3)], .034, .24, 'oldbone', {'chest': .4, 'uparm.L' if s > 0 else 'uparm.R': .6})
        g = []
        for i in range(13):
            t = i / 12
            g.append([v3(-.16 - .26 * t + .16 * u * u * (1 - .4 * t) + .035 * t * math.cos(u * 11), u * (.27 + .20 * t), 1.54 - 1.40 * t + (0 if i < 12 else .05 * (-1) ** j)) for j, u in enumerate(np.linspace(-1, 1, 17))])
        m.shell(g, .012, 'greencloth', lambda v: {'chest': smoothstep(.75, 1.35, v[2]), 'hips': 1 - smoothstep(.75, 1.35, v[2])}, 'oldbrass', .010)
        m.ball((.08, -.24, .90), (.055, .055, .075), 'greenglow', 'hips', seg=10, rows=7)
        for z in (.82, .985):
            m.ring_cord([v3(.08 + .058 * math.cos(a), -.24 + .058 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)], .012, 'oldbrass', 'hips', seg=6)
        f.chain([(.20, .20, 1.45), (.24, 0, 1.36), (.20, -.20, 1.45)], .032, 'oldbrass', 'chest')
    return m


# ---------------------------------------------------------------- Void Stalker

STALK = biped(sh=(0, .235, 1.47), el=(0, .29, 1.13), ha=(0, .31, .82), th=(0, .105, .95), kn=(.02, .12, .54), an=(-.02, .13, .11), extra={
    'cape1': ('chest', (-.12, 0, 1.50)), 'cape2': ('cape1', (-.20, 0, 1.12)), 'cape3': ('cape2', (-.25, 0, .74))})


def stalker():
    f = Foe(STALK, 46); m, P = f.m, f.P
    core = f.core()
    m.tube([(0, 0, .93), (0, 0, 1.05), (.01, 0, 1.18), (.025, 0, 1.34), (.01, 0, 1.48), (.01, 0, 1.60)], [.115, .092, .115, .150, .120, .060], 'nightcloth', core, seg=16, flat=.78)
    for i in range(4):      # laced plates down the front
        z = 1.44 - .085 * i
        w = .115 - .014 * i
        g = [[v3(.030 + (.128 - .010 * i + .012 * t) * math.cos(a), (.150 - .012 * i) * math.sin(a), z - .085 * t - .03 * math.cos(a) ** 4 * t) for a in np.linspace(-1.2, 1.2, 9)] for t in np.linspace(0, 1, 4)]
        m.shell(g, .010, 'kingsteel', core, 'silver', .005)
    m.ball((.165, 0, 1.37), (.022, .030, .040), 'violetglow', 'chest', seg=9, rows=6)
    # Blank silver mask, one vertical slit of light
    h = P['head']
    m.ball(h + v3(.005, 0, .085), (.105, .098, .135), 'mortar', 'head', seg=14, rows=9)
    g = [[h + v3(.028 + .100 * math.cos(a) * (1 - .55 * abs(t - .55) ** 2), .088 * math.sin(a) * (1 - .9 * max(0, .4 - t)), -.075 + .285 * t) for a in np.linspace(-1.25, 1.25, 11)] for t in np.linspace(0, 1, 9)]
    m.shell(g, .011, 'silver', 'head')
    m.tube([h + v3(.115, 0, -.035), h + v3(.139, 0, .07), h + v3(.124, 0, .185)], [.006, .013, .005], 'violetglow', 'head', seg=7)
    for s in (1, -1):
        m.tube([h + v3(.10, s * .035, .115), h + v3(.112, s * .058, .100)], [.010, .004], 'violetglow', 'head', seg=6)
    g = []
    for i, (z, rx, ry, dx) in enumerate(((1.54, .150, .180, -.02), (1.62, .150, .158, -.01), (1.72, .160, .152, 0), (1.82, .158, .142, -.01), (1.90, .125, .110, -.04), (1.96, .080, .070, -.09), (2.0, .010, .008, -.15))):
        o = 58 * (1 - smoothstep(1.82, 1.95, z)) * (1 if z > 1.58 else .7)
        g.append([v3(.012 + dx + rx * 1.1 * math.cos(q), ry * math.sin(q), z) for q in np.radians(np.linspace(o, 360 - o, 19))])
    m.shell(g, .013, 'mistcloth', lambda v: {'head': 1} if v[2] > 1.64 else {'head': .5, 'chest': .5}, 'silver', .006)
    def cw(v):
        a, b = smoothstep(1.0, 1.25, v[2]), smoothstep(.62, .86, v[2])
        k = smoothstep(1.38, 1.52, v[2]) * .85
        return {'cape1': a * (1 - k), 'cape2': (1 - a) * b * (1 - k), 'cape3': (1 - a) * (1 - b) * (1 - k), 'chest': k}
    for s in (1, -1):       # a cloak in two long tails
        g = []
        for i in range(13):
            t = i / 12
            g.append([v3(-.13 - .15 * t + .02 * t * math.cos(u * 9), s * (.015 + .22 * u + .10 * t * u), 1.54 - 1.12 * t - .16 * t * u + (0 if i < 12 else .04 * (-1) ** j)) for j, u in enumerate(np.linspace(0, 1, 9))])
        m.shell(g, .010, 'mistcloth', cw)
    m.loft([((0, 0, z), X, Y, .115 + d, .135 + d, 2.3) for z, d in ((1.0, 0), (1.01, .012), (1.05, .012), (1.06, 0))], 'silver', 'hips', seg=16)
    for x0, sg in ((.105, 1), (-.10, -1)):
        g = [[v3(x0 + sg * .05 * t, u * (.075 - .045 * t), 1.03 - .52 * t) for u in np.linspace(-1, 1, 5)] for t in np.linspace(0, 1, 8)]
        m.shell(g, .008, 'purplecloth', 'hips')
    a0 = m.mark()
    U, E, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    m.tube([U + v3(0, -.05, .01), U, (U + E) / 2, E, (E + H) / 2, H], [.066, .070, .052, .042, .044, .034], 'nightcloth', f.armw(), seg=11)
    g = [[U + v3(.10 * math.cos(e) * math.sin(a), .01 + .10 * math.cos(e) * math.cos(a), -.01 + .10 * math.sin(e)) for a in np.linspace(-1.9, 1.9, 11)] for e in np.linspace(-.6, 1.4, 6)]
    m.shell(g, .012, 'kingsteel', {'uparm.L': .6, 'chest': .4}, 'silver', .006)
    m.tube([E + v3(0, 0, -.06), H + v3(0, 0, .03)], [.054, .048], 'kingsteel', 'forearm.L', seg=11)
    m.ball(H + v3(.01, 0, -.035), (.036, .032, .045), 'mortar', 'hand.L', seg=9, rows=6)
    # Curved blade fixed to each wrist, along the hand's forward
    c = H + v3(.02, 0, -.055)
    pts = [c + v3(-.10, 0, .01), c + v3(.12, 0, .015), c + v3(.34, 0, .0), c + v3(.54, 0, -.05), c + v3(.70, 0, -.14)]
    m.loft([(q, Y, Z, .010 * k, .052 * k, 1.4) for q, k in zip(pts, (.5, .9, 1.0, .8, .06))], 'silver', 'hand.L', seg=8, smooth=False)
    m.tube([q + v3(0, 0, -.050 * k) for q, k in zip(pts[1:], (.9, 1.0, .8, .06))], [.008, .010, .009, .003], 'violetglow', 'hand.L', seg=6)
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    m.tube([T + v3(0, -.02, .04), T + v3(.01, 0, -.08), K, (K + A) / 2 + v3(-.02, 0, .04), A], [.088, .086, .056, .056, .040], 'nightcloth', f.legw(), seg=12)
    m.tube([K + v3(.012, 0, -.03), A + v3(.012, 0, .06)], [.058, .046], 'kingsteel', 'shin.L', seg=11)
    m.tube([K + v3(.035, 0, -.05), K + v3(.075, 0, .02), K + v3(.07, 0, .11)], [.034, .032, .003], 'kingsteel', 'shin.L', seg=8)
    m.tube([A + v3(-.05, 0, -.06), A + v3(.06, 0, -.06), A + v3(.17, 0, -.085)], [.038, .040, .006], 'kingsteel', 'foot.L', seg=9)
    m.mirror(*a0)
    return m


# ---------------------------------------------------------------- Gloom Eye

EYE = {'hips': (None, (0, 0, 1.12)), 'head': ('hips', (0, 0, 1.12)), 'lidt': ('head', (0, 0, 1.12)), 'lidb': ('head', (0, 0, 1.12)), 'halo': ('hips', (0, 0, 1.12))}
for _k in range(5):
    _a = math.radians(72 * _k + 36)
    EYE[f'ten{_k}'] = ('hips', (.15 * math.cos(_a), .15 * math.sin(_a), .82))
    EYE[f'tip{_k}'] = (f'ten{_k}', (.24 * math.cos(_a), .24 * math.sin(_a), .46))


def eye(big=False):
    f = Foe(EYE, 47); m, P = f.m, f.P
    c = P['head']
    m.ball(c, (.285, .285, .285), 'palecloth', 'head', seg=26, rows=16)
    m.ball(c + v3(.115, 0, 0), (.198, .198, .198), 'violetglow', 'head', seg=22, rows=12)
    m.ball(c + v3(.205, 0, 0), (.128, .060, .125), 'mortar', 'head', seg=14, rows=9)
    m.ball(c + v3(.318, 0, 0), (.022, .012, .070), 'soulhot', 'head', seg=9, rows=7)
    for k in range(9):      # veins
        a = k * .698
        d = lambda q, t: c + .288 * unit(v3(math.cos(t), math.sin(t) * math.cos(q), math.sin(t) * math.sin(q)))
        m.tube([d(a, .82), d(a + .10, 1.05), d(a - .05, 1.30), d(a + .08, 1.55)], [.004, .010, .012, .008], 'pinkglow', 'head', seg=5)
    # Armoured lids: two half shells hinged across the eye
    for s, b in ((1, 'lidt'), (-1, 'lidb')):
        for r, th0, mat, trim in ((.322, .52, 'kingsteel', 'silver'), (.345, 1.05, 'kingiron', 'silver')):
            g = []
            for i in range(7):
                e = th0 + (2.75 - th0) * i / 6
                g.append([c + r * v3(math.cos(e), math.sin(e) * math.sin(a), s * math.sin(e) * math.cos(a)) for a in np.linspace(-1.50, 1.50, 15)])
            m.shell(g, .016, mat, b, trim, .010)
        for k in range(7):  # lashes of iron
            a = -1.2 + .4 * k
            q = c + .335 * v3(math.cos(.55), math.sin(.55) * math.sin(a), s * math.sin(.55) * math.cos(a))
            spikes(m, [q], [v3(.75, math.sin(a) * .7, s * (.5 + .5 * math.cos(a)))], .022, .15, 'silver', b)
    # Crown of thorns
    for k in range(7):
        a = math.radians(-90 + 30 * k)
        q = c + v3(-.10, .30 * math.sin(a), .30 * math.cos(a))
        spikes(m, [q], [v3(-.55, math.sin(a), math.cos(a))], .045, .30 if k % 2 else .20, 'horn', 'head')
    # Trailing tendrils
    for k in range(5):
        a = math.radians(72 * k + 36); d = v3(math.cos(a), math.sin(a), 0)
        w = f.near(('hips', c, f'ten{k}'), (f'ten{k}', f'ten{k}', f'tip{k}'), (f'tip{k}', f'tip{k}', c + d * .30 + v3(0, 0, -1.0)))
        m.tube([c + d * .13 + v3(0, 0, -.22), c + d * .16 + v3(0, 0, -.36), c + d * .22 + v3(0, 0, -.52), c + d * .24 + v3(0, 0, -.68), c + d * .20 + v3(0, 0, -.82), c + d * .28 + v3(0, 0, -.96)], [.060, .052, .042, .032, .022, .003], 'purplecloth', w, seg=9)
        for z, r in ((-.40, .056), (-.58, .046)):
            m.ring_cord([c + d * (.17 + (-.40 - z) * .3) + v3(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], .009, 'silver', f'ten{k}', seg=5)
        m.ball(c + d * .27 + v3(0, 0, -.94), (.020, .020, .030), 'violetglow', f'tip{k}', seg=7, rows=5)
    if big:     # Nhal: a wheel of lesser eyes about the great one
        for r, mt in ((.58, 'silver'), (.64, 'kingiron')):
            m.ring_cord([c + v3(-.10, r * math.sin(a), r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], .020, mt, 'halo', seg=7)
        for k in range(8):
            a = k * math.pi / 4 + .39
            q = c + v3(-.08, .61 * math.sin(a), .61 * math.cos(a))
            m.ball(q, (.085, .085, .085), 'palecloth', 'halo', seg=14, rows=8)
            m.ball(q + v3(.040, 0, 0), (.056, .058, .058), 'violetglow', 'halo', seg=12, rows=7)
            m.ball(q + v3(.080, 0, 0), (.022, .014, .034), 'mortar', 'halo', seg=8, rows=5)
            m.ring_cord([q + v3(.02, .088 * math.cos(t), .088 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .015, 'silver', 'halo', seg=6)
            spikes(m, [q + v3(0, .08 * math.sin(a), .08 * math.cos(a))], [v3(0, math.sin(a), math.cos(a))], .040, .24, 'kingsteel', 'halo')
    return m


# ---------------------------------------------------------------- Bone Seal: a cairn of the dead that keeps calling more

TOTEM = {'hips': (None, (0, 0, .30)), 'mid': ('hips', (0, 0, .62)), 'core': ('mid', (0, 0, 1.12)), 'ring': ('mid', (0, 0, 1.12)), 'head': ('mid', (0, 0, 1.52)), 'jaw': ('head', (.06, 0, 1.56))}


def totem():
    f = Foe(TOTEM, 61); m = f.m; r = m.rng
    # Footing of broken slabs, stakes and skulls
    for k in range(9):
        a = k * math.tau / 9 + .2
        c = v3(math.cos(a), math.sin(a), 0) * r.uniform(.30, .44)
        h = r.uniform(.10, .26)
        m.stone(c - v3(.13, .11, 0), c + v3(.13, .11, h), 'basalt', .025, .014, 'hips', cuts=0)
    m.stone((-.27, -.27, .0), (.27, .27, .34), 'basaltlt', .05, .018, 'hips')
    for k in range(5):
        a = k * math.tau / 5 + .5
        d = v3(math.cos(a), math.sin(a), 0)
        m.tube([d * .30 + Z * .05, d * .42 + Z * .40, d * .40 + Z * r.uniform(.62, .86)], [.036, .028, .003], 'blackiron', 'hips', seg=7)
    for a in (.25, 1.9, 3.6, 5.0):
        f.skull(v3(math.cos(a), math.sin(a), 0) * .31 + Z * .39, .085, 'hips', 'soulhot')
    # A trunk of long bones bound with iron
    for k in range(10):
        a = k * math.tau / 10
        d = v3(math.cos(a), math.sin(a), 0); t = v3(-math.sin(a), math.cos(a), 0)
        f.bone(d * .17 + Z * .30, d * .135 + t * .06 + Z * .96, .026, 'mid', seg=7, knob=1.6)
    for z, q in ((.46, .185), (.84, .172)):
        m.ring_cord([v3(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, math.tau, 18, endpoint=False)], .024, 'blackiron', 'mid', seg=7)
    # Ribs closing over the captive soul
    for k in range(8):
        a = k * math.tau / 8 + .2
        d = v3(math.cos(a), math.sin(a), 0)
        m.tube([d * .12 + Z * .90, d * .25 + Z * 1.00, d * .29 + Z * 1.14, d * .22 + Z * 1.32, d * .09 + Z * 1.47], [.030, .030, .027, .022, .014], 'oldbone', 'mid', seg=8)
    m.ball((0, 0, 1.13), (.135, .135, .165), 'soulfire', 'core', seg=14, rows=9)
    for k in range(5):
        a = k * math.tau / 5
        q = v3(.08 * math.cos(a), .08 * math.sin(a), 1.20)
        m.tube([q, q + v3(.03 * math.cos(a), .03 * math.sin(a), .10), q + v3(0, 0, .22)], [.045, .030, .003], 'soulfire', 'core', seg=7)
    # The horned head that does the calling
    f.skull((.03, 0, 1.63), .175, 'head', 'soulhot', 'jaw')
    for s in (1, -1):
        m.tube([(.0, s * .10, 1.73), (-.02, s * .24, 1.80), (.01, s * .36, 1.93), (.10, s * .38, 2.09), (.18, s * .33, 2.20)], [.058, .052, .040, .025, .003], 'horn', 'head', seg=10)
    for k in range(7):
        a = math.radians(70 + 220 * k / 6)
        q = v3(-.01 + .12 * math.cos(a), .12 * math.sin(a), 1.74)
        m.tube([q, q + v3(.05 * math.cos(a), .05 * math.sin(a), .14 + .05 * (k % 2))], [.022, .003], 'blackiron', 'head', seg=6)
    # Chains and charms circling it
    f.chain([v3(.42 * math.cos(a), .42 * math.sin(a), 1.10 + .05 * math.sin(3 * a)) for a in np.linspace(0, math.tau * .97, 34)], .034, 'iron', 'ring')
    for a in (.6, 2.7, 4.8):
        f.skull(v3(.42 * math.cos(a), .42 * math.sin(a), .98), .055, 'ring', 'soulhot')
    g = [[v3(.20 + .03 * t, u * (.075 - .02 * t), .82 - .42 * t + (.03 * (-1) ** j if t == 1 else 0)) for j, u in enumerate(np.linspace(-1, 1, 7))] for t in np.linspace(0, 1, 6)]
    m.shell(g, .010, 'redcloth', 'mid')
    m.soot = lambda v: .8 * (1 - smoothstep(0, .5, v[2])) if v[2] < .9 else 0
    m.thin(('iron', 'basalt', 'blackiron'), .5)
    return m


MODELS = {'totem': (TOTEM, totem), 'hound': (HOUND, hound), 'slagcaster': (SLAG, slagcaster), 'crawler': (CRAWL, crawler), 'warden': (WARDEN, warden), 'stalker': (STALK, stalker), 'gloomeye': (EYE, eye),
          'ashmaw': (HOUND, lambda: hound(True)), 'morrow': (WARDEN, lambda: warden(True)), 'nhal': (EYE, lambda: eye(True))}
