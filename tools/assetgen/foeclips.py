"""Clips for the bestiary, the bosses and the knight's other weapons. Same key-pose format as clips.py.

Positions are in the knight's units; hands and feet are IK targets in front of a creature facing +X.
Attack timing follows the game code: archer looses at 0.75 of 0.95 s, brute charges at 0.8, priest
casts at 0.65 of 0.85, bosses land their blow at the very end of a 1.0 s attack."""
import math
import numpy as np
from lib import v3
from mathutils import Vector
from rigpose import euler, rot, frame_quat, step, strides

S, C, TAU = math.sin, math.cos, 2 * math.pi
A = lambda *x: np.array(x, float)
CORE = ('hips', 'spine', 'chest', 'neck', 'head', 'jaw')


def pose(s, p):
    """Generic pose: core eulers, any other bone as 'b.<name>', IK hands (rh/lh + direction/up) and feet."""
    loc = {b: euler(*p[b]) for b in CORE if b in p and b in s.par}
    for k, v in p.items():
        if k.startswith('b.') and k[2:] in s.par:
            loc[k[2:]] = euler(*v)
    if 'cape' in p:
        for i, b in enumerate(('cape1', 'cape2', 'cape3')):
            loc[b] = euler(p['cape'][i])
    if 'robe' in p:
        for i, b in enumerate(('robe1', 'robe2')):
            loc[b] = euler(p['robe'][i], 0, p['robe'][2])
    X, Z = v3(1, 0, 0), v3(0, 0, 1)
    arms, legs = {}, {}
    for side, k, sg in (('L', 'l', 1), ('R', 'r', -1)):
        if k + 'h' in p:
            q = frame_quat(X, Z, p[k + 'd'], p.get(k + 'u', Z)) if k + 'd' in p else None
            arms[side] = dict(hand=tuple(p[k + 'h']), pole=tuple(p.get(k + 'p', A(-.7, .8 * sg, -.6))), q=q)
        if k + 'f' in p and 'thigh.' + side in s.par:
            f = p[k + 'f']
            legs[side] = dict(foot=tuple(f[:3]), pole=(1, .3 * sg, 0), q=rot('z', f[4]) @ rot('y', f[3]))
    return s.solve(loc, tuple(p['off']), arms, legs), tuple(p['off'])


def base(G):
    return {k: np.array(v, float) for k, v in G.items()}


def walker(G, stride, lift, width, ankle, back=0, bob=.03, lean=10, twist=8, hands=None, extra=None, x0=0, duty=.5):
    """A run/walk cycle over a guard pose. `duty` is the share of the cycle each foot spends on the ground."""
    @strides(stride, duty)
    def f(t):
        a = TAU * t
        p = base(G)
        def foot(q, y):
            x, up, tip = step(q, stride, duty)
            return A(x0 + x, y, ankle + lift * up + .0014 * max(0, tip) * (up < .3), tip, 5 if y > 0 else -5)
        p['lf'], p['rf'] = foot(a, width), foot(a + math.pi, -width)
        p['off'] = p['off'] + A(0, 0, -bob + bob * C(2 * a + .6))
        w = C(a)
        p['hips'] = p['hips'] + A(lean, twist * w, 3 * S(a)); p['chest'] = p['chest'] + A(3, -twist * 1.6 * w, 0); p['head'] = p['head'] + A(-lean * .8, twist * .8 * w, 0)
        if hands:
            hands(p, a, w)
        if extra:
            extra(p, a, w)
        return p
    return f


def breather(G, amp=1.6, extra=None, sink=.010):
    def f(t):
        a = TAU * t
        p = base(G)
        w, w2 = S(a), S(a - .9)
        p['off'] = p['off'] + A(0, 0, -sink + sink * w)
        p['chest'] = p['chest'] + A(amp * w, 0, 0)
        p['head'] = p['head'] + A(0, 3 * S(a + .5), 0)
        for k in ('lh', 'rh'):
            p[k] = p[k] + A(0, 0, .014 * w2)
        if 'cape' in p:
            p['cape'] = p['cape'] + A(1.2 * w2, 2 * w2, 3 * S(a - 1.6))
        if 'robe' in p:
            p['robe'] = p['robe'] + A(1.5 * w2, 3 * S(a - 1.5), 2 * S(a))
        if extra:
            extra(p, a)
        return p
    return f


# ---------------------------------------------------------------- Bone Archer

ar = dict(off=(0, 0, -.05), hips=(3, -34, 0), spine=(2, -8, 0), chest=(2, -10, 0), head=(4, 50, 0), jaw=(4, 0, 0), cape=(6, 4, 3),
          lh=(.40, .12, 1.10), ld=(.86, .05, -.45), lu=(.45, 0, .86), rh=(.22, -.10, 1.18), rd=(.86, .05, -.45), ru=(.45, 0, .86), rp=(-.8, -.9, .1),
          lf=(.17, .10, .11, 0, 10), rf=(-.17, -.17, .12, 5, -40))


def ar_hands(p, a, w):
    p['lh'] = A(.38 + .03 * w, .14, 1.12 + .03 * S(2 * a)); p['rh'] = A(.20 + .03 * w, -.08, 1.20 + .03 * S(2 * a))
    p['cape'] = A(16 + 4 * S(2 * a), 12 + 7 * S(2 * a - 1), 8 + 9 * S(2 * a - 2))


AIM = dict(off=(-.02, 0, -.09), hips=(0, -62, 0), spine=(0, -10, 0), chest=(0, -10, 0), head=(-2, 78, 0), lh=(.56, .02, 1.47), ld=(1, 0, 0), lu=(0, 0, 1),
           rd=(1, 0, 0), ru=(0, 0, 1), rp=(-.7, -.9, .35), lf=(.27, .08, .11, 0, 4), rf=(-.24, -.10, .11, 0, -70))
ARCHER = {
    'idle': (1.8, True, breather(ar)),
    'run': (.60, True, walker(ar, .34, .22, .10, .115, hands=ar_hands, x0=-.04, duty=.48)),
    'attack': (.95, False, [
        (0, dict(ar)),
        (.16, dict(AIM, rh=(.34, -.02, 1.47), cape=(10, 8, 4))),
        (.52, dict(rh=(-.06, -.06, 1.50), chest=(-3, -16, 0), jaw=(10, 0, 0))),
        (.745, dict(rh=(-.09, -.06, 1.50), off=(-.04, 0, -.10))),
        (.78, dict(rh=(-.24, -.24, 1.52), lh=(.58, .06, 1.45), chest=(2, -24, 0), cape=(16, 12, 8), _lin=1)),
        (.95, dict(ar)),
    ]),
    'hurt': (.20, False, [(0, dict(ar, off=(-.07, 0, -.07), hips=(-14, -24, 4), chest=(-14, 4, 0), head=(-20, 40, 12), jaw=(26, 0, 0), lh=(.36, .34, 1.20), rh=(.10, -.36, 1.24))), (.20, dict(ar))]),
    'death': (.55, False, [
        (0, dict(ar, hips=(-16, -20, 0), chest=(-16, 0, 0), head=(-30, 30, 10), jaw=(34, 0, 0), off=(-.05, 0, -.05), lh=(.34, .40, 1.30), rh=(.06, -.44, 1.30))),
        (.24, dict(off=(-.08, 0, -.52), hips=(10, -10, 0), spine=(24, 0, 0), chest=(26, 0, 6), head=(40, 10, 20), lh=(.36, .40, .50), rh=(.20, -.46, .46), lf=(-.02, .22, .14, 40, 20), rf=(-.26, -.24, .14, 50, -20), cape=(-20, 0, 6))),
        (.44, dict(off=(.12, 0, -.84), hips=(70, 8, 14), spine=(12, 0, 0), chest=(10, 0, 10), head=(-20, 40, 30), lh=(.70, .42, .12), rh=(.58, -.50, .12), lf=(-.40, .24, .12, 84, 30), rf=(-.46, -.22, .12, 84, -30), cape=(-10, -6, 0), _lin=1)),
        (.55, dict(off=(.12, 0, -.86))),
    ]),
}

# ---------------------------------------------------------------- Brute

br = dict(off=(0, 0, -.03), hips=(2, 0, 0), spine=(2, 0, 0), chest=(2, 0, 0), head=(-4, 0, 0), jaw=(4, 0, 0),
          lh=(.30, .58, .66), rh=(.30, -.58, .66), lp=(-.8, .9, .1), rp=(-.8, -.9, .1), lf=(.10, .26, .14, 0, 14), rf=(-.16, -.27, .14, 0, -20))


def br_hands(p, a, w):
    p['lh'] = A(.24 - .22 * w, .58, .72 + .06 * S(a)); p['rh'] = A(.24 + .22 * w, -.58, .72 - .06 * S(a))
    p['hips'][2] += 5 * S(a)


@strides(.44, .38)
def br_charge(t):
    a = TAU * t
    p = walker(br, .44, .30, .22, .15, lean=30, twist=6, bob=.05, x0=-.12, duty=.38)(t)
    p['head'] = A(4, 0, 0); p['jaw'] = A(26, 0, 0); p['spine'] = A(8, 0, 0)
    p['lh'] = A(-.10 + .10 * C(a), .74, .86); p['rh'] = A(-.10 - .10 * C(a), -.74, .86)
    return p


BRUTE = {
    'idle': (2.0, True, breather(br, 3, sink=.018)),
    'run': (.86, True, walker(br, .30, .17, .24, .14, hands=br_hands, lean=6, twist=9, bob=.04, x0=-.02, duty=.58)),
    'attack': (.80, False, [
        (0, dict(br)),
        (.22, dict(off=(-.14, 0, -.06), hips=(-10, 0, 0), spine=(-6, 0, 0), chest=(-10, 0, 0), head=(-16, 0, 0), jaw=(30, 0, 0), lh=(.10, .84, 1.30), rh=(.10, -.84, 1.30), lf=(.20, .28, .14, 0, 14))),
        (.40, dict(off=(-.02, 0, -.20), hips=(24, 0, 0), spine=(8, 0, 0), chest=(6, 0, 0), head=(-12, 0, 0), lh=(.52, .44, .30), rh=(.52, -.44, .30), rf=(-.34, -.28, .16, 20, -20), _lin=1)),
        (.56, dict(rf=(-.22, -.28, .22, 26, -20), head=(-4, 8, 0))),
        (.66, dict(rf=(-.44, -.28, .16, 26, -20), off=(-.12, 0, -.22), head=(0, -6, 0))),
        (.80, dict(off=(-.16, 0, -.24), hips=(30, 0, 0), head=(2, 0, 0), lh=(.40, .56, .34), rh=(.40, -.56, .34))),
    ]),
    'charge': (.42, True, br_charge),
    'hurt': (.20, False, [(0, dict(br, off=(-.05, 0, -.05), hips=(-6, 6, 0), chest=(-6, 8, 0), head=(-14, 16, 8), jaw=(22, 0, 0), lh=(.26, .70, .80))), (.20, dict(br))]),
    'death': (.80, False, [
        (0, dict(br, hips=(-12, 0, 0), chest=(-12, 0, 0), head=(-26, 0, 0), jaw=(34, 0, 0), lh=(.10, .86, 1.10), rh=(.10, -.86, 1.10))),
        (.28, dict(off=(.02, 0, -.40), hips=(18, 0, 4), chest=(12, 0, 0), head=(10, 0, 0), lh=(.50, .56, .20), rh=(.50, -.56, .20), lf=(-.16, .30, .18, 50, 14), rf=(-.30, -.30, .18, 50, -14))),
        (.44, dict(off=(.04, 0, -.42), hips=(22, 0, 8))),
        (.70, dict(off=(.16, 0, -.58), hips=(64, 0, 16), spine=(4, 0, 0), chest=(2, 0, 4), head=(-28, 20, 10), jaw=(10, 0, 0), lh=(.86, .62, .12), rh=(.80, -.66, .12), lf=(-.40, .32, .16, 84, 20), rf=(-.46, -.30, .16, 84, -20), _lin=1)),
        (.80, dict(off=(.16, 0, -.60))),
    ]),
}

# ---------------------------------------------------------------- Wisp

wi = {'off': (0, 0, 0), 'hips': (0, 0, 0), 'head': (0, 0, 0), 'jaw': (8, 0, 0), 'b.tail1': (0, 0, 0), 'b.tail2': (0, 0, 0), 'b.tail3': (0, 0, 0)}


def wi_loop(lean, jaw, fl, shake=0, n=1):
    def f(t):
        a = TAU * t
        p = base(wi)
        p['off'] = A(0, 0, .03 * S(a)) + shake * A(S(5 * a), S(7 * a), S(6 * a))
        p['head'] = A(lean + 3 * S(a), 5 * S(a + 1), 5 * S(a))
        p['jaw'] = A(jaw + 5 * S(2 * a), 0, 0)
        for i, b in enumerate(('b.tail1', 'b.tail2', 'b.tail3')):
            p[b] = A(-lean * .5 + fl * S(2 * a - i * 1.1), 0, fl * 1.3 * S(a - i * .9))
        return p
    return f


WISP = {
    'idle': (1.0, True, wi_loop(0, 8, 9)), 'run': (.70, True, wi_loop(16, 14, 12)), 'attack': (.40, True, wi_loop(-10, 38, 16, .022)),
    'hurt': (.18, False, [(0, dict(wi, head=(-26, 14, 10), jaw=(30, 0, 0), off=(-.08, 0, 0))), (.18, dict(wi))]),
    'death': (.55, False, [(0, dict(wi, head=(-30, 0, 0), jaw=(44, 0, 0))), (.30, dict(off=(-.05, 0, -.22), head=(30, 50, 30), **{'b.tail1': (30, 0, 20), 'b.tail2': (30, 0, 20), 'b.tail3': (30, 0, 0)})), (.55, dict(off=(0, 0, -.44), head=(60, 90, 40), jaw=(30, 0, 0), _lin=1))]),
}

# ---------------------------------------------------------------- Hex Priest

pr = dict(off=(0, 0, .05), hips=(0, 0, 0), spine=(2, 0, 0), chest=(4, 0, 0), head=(6, 0, 0), robe=(2, 3, 0),
          lh=(.26, .36, 1.06), rh=(.34, -.26, 1.18), rd=(1, 0, .1), ru=(-.3, 0, 1), lp=(-.8, .8, -.3), rp=(-.8, -.8, -.3))


def pr_run(t):
    a = TAU * t
    p = base(pr)
    p['off'] = A(0, 0, .07 + .025 * S(a)); p['hips'] = A(12, 0, 3 * S(a)); p['chest'] = A(6, 0, 0); p['head'] = A(-4, 0, 0)
    p['robe'] = A(10 + 3 * S(2 * a), 14 + 6 * S(2 * a - 1.2), 4 * S(a)); p['lh'] = A(.02, .44, 1.02 + .03 * S(a))
    return p


PRIEST = {
    'idle': (2.2, True, breather(pr, 2, lambda p, a: p['off'].__iadd__(A(0, 0, .03 * S(a))))),
    'run': (1.0, True, pr_run),
    'attack': (.85, False, [
        (0, dict(pr)),
        (.20, dict(off=(-.06, 0, .02), hips=(-4, 0, 0), chest=(6, 0, 0), head=(14, 0, 0), lh=(.34, .10, 1.24), rh=(.34, -.10, 1.24), robe=(-4, -4, 0))),
        (.56, dict(off=(-.04, 0, .16), hips=(-6, 0, 0), spine=(-6, 0, 0), chest=(-12, 0, 0), head=(-12, 0, 0), lh=(.20, .40, 1.92), rh=(.20, -.40, 1.92), robe=(-8, 12, 0))),
        (.66, dict(off=(.08, 0, .12), hips=(10, 0, 0), chest=(8, 0, 0), head=(-10, 0, 0), lh=(.52, .46, 1.36), rh=(.52, -.46, 1.36), robe=(18, 16, 0), _lin=1)),
        (.85, dict(pr)),
    ]),
    'hurt': (.20, False, [(0, dict(pr, off=(-.09, 0, .02), hips=(-12, 8, 0), chest=(-14, 8, 0), head=(-18, 10, 8), lh=(.20, .52, 1.30), rh=(.16, -.52, 1.30), robe=(16, 10, 6))), (.20, dict(pr))]),
    'death': (.80, False, [
        (0, dict(pr, hips=(-16, 0, 0), chest=(-18, 0, 0), head=(-26, 0, 0), lh=(.10, .60, 1.60), rh=(.10, -.60, 1.60), off=(0, 0, .14))),
        (.36, dict(off=(.02, 0, -.42), hips=(14, 0, 0), spine=(18, 0, 0), chest=(22, 0, 0), head=(36, 0, 8), lh=(.44, .34, .60), rh=(.44, -.34, .60), robe=(-34, 40, 0))),
        (.70, dict(off=(.12, 0, -.84), hips=(66, 0, 12), spine=(12, 0, 0), chest=(10, 0, 0), head=(-14, 30, 10), lh=(.84, .34, .12), rh=(.78, -.40, .12), robe=(8, -6, 0), _lin=1)),
        (.80, dict(off=(.12, 0, -.86))),
    ]),
}

# ---------------------------------------------------------------- Gorrath

go = dict(off=(0, 0, -.03), hips=(2, -6, 0), spine=(2, 0, 0), chest=(3, 0, 0), head=(2, 6, 0), jaw=(4, 0, 0),
          lh=(.30, .62, .80), rh=(.26, -.66, .76), lp=(-.8, .9, 0), rp=(-.8, -.9, 0), lf=(.12, .27, .14, 0, 14), rf=(-.18, -.28, .14, 0, -22))


def go_hands(p, a, w):
    p['lh'] = A(.22 - .22 * w, .64, .84 + .05 * S(a)); p['rh'] = A(.20 + .16 * w, -.68, .80 - .04 * S(a)); p['hips'][2] += 5 * S(a)


def go_cast(t):
    a = TAU * t
    p = base(go)
    p.update(base(dict(off=(-.04, 0, -.08 + .02 * S(2 * a)), hips=(-6, 0, 0), chest=(-12 + 2 * S(2 * a), 0, 0), head=(-14, 6 * S(a), 0), jaw=(30 + 6 * S(3 * a), 0, 0),
                       lh=(.26, .86, 1.36 + .05 * S(2 * a)), rh=(.26, -.88, 1.32 + .05 * S(2 * a + 1)), lf=(.20, .32, .14, 0, 20), rf=(-.22, -.32, .14, 0, -26))))
    return p


GORRATH = {
    'idle': (2.2, True, breather(go, 2.6, sink=.016)),
    'run': (.84, True, walker(go, .32, .18, .24, .14, hands=go_hands, lean=9, twist=9, bob=.045, duty=.58)),
    'attack': (1.0, False, [
        (0, dict(go)),
        (.42, dict(off=(-.10, 0, -.02), hips=(-8, -20, 0), spine=(-6, -8, 0), chest=(-10, -14, 0), head=(4, 34, 0), jaw=(22, 0, 0), rh=(-.10, -.52, 2.05), rp=(-.4, -1, .4), lh=(.44, .52, 1.10), lf=(.24, .28, .14, 0, 14))),
        (.80, dict(off=(-.14, 0, 0), rh=(-.20, -.48, 2.10), chest=(-14, -18, 0))),
        (.93, dict(off=(.16, 0, -.24), hips=(30, 6, 0), spine=(12, 4, 0), chest=(12, 8, 0), head=(-26, -8, 0), rh=(.70, -.30, .30), lh=(.10, .80, .96), _lin=1)),
        (1.0, dict(off=(.16, 0, -.26))),
    ]),
    'cast': (1.0, True, go_cast),
    'roar': (1.1, False, [
        (0, dict(go)),
        (.22, dict(off=(-.02, 0, -.14), hips=(16, 0, 0), chest=(12, 0, 0), head=(16, 0, 0), lh=(.40, .36, .90), rh=(.40, -.38, .90))),
        (.42, dict(off=(.02, 0, -.02), hips=(-8, 0, 0), spine=(-6, 0, 0), chest=(-16, 0, 0), head=(-20, 0, 0), jaw=(42, 0, 0), lh=(-.02, .98, 1.24), rh=(-.02, -1.0, 1.20), lf=(.20, .34, .14, 0, 20), rf=(-.22, -.34, .14, 0, -26), _lin=1)),
        (.64, dict(head=(-20, 12, 4), chest=(-17, 4, 0))), (.86, dict(head=(-20, -12, -4), chest=(-17, -4, 0))),
        (1.1, dict(go)),
    ]),
    'hurt': (.20, False, [(0, dict(go, off=(-.04, 0, -.05), hips=(-4, 0, 0), chest=(-6, 8, 0), head=(-12, 18, 6), jaw=(20, 0, 0))), (.20, dict(go))]),
    'death': (1.2, False, [
        (0, dict(go, hips=(-10, 0, 0), chest=(-14, 0, 0), head=(-26, 0, 0), jaw=(44, 0, 0), lh=(.0, .96, 1.30), rh=(.0, -.98, 1.26))),
        (.40, dict(off=(.0, 0, -.38), hips=(12, 0, 6), chest=(12, 0, 0), head=(14, 0, 0), jaw=(20, 0, 0), lh=(.42, .62, .30), rh=(.44, -.60, .28), lf=(-.12, .30, .18, 50, 14), rf=(-.28, -.30, .18, 50, -14))),
        (.74, dict(off=(.02, 0, -.41), hips=(18, 0, 10), head=(4, 14, 0))),
        (1.06, dict(off=(.18, 0, -.56), hips=(66, 0, 14), spine=(4, 0, 0), chest=(2, 0, 0), head=(-26, 20, 10), lh=(.90, .62, .14), rh=(.86, -.62, .18), lf=(-.38, .32, .16, 84, 20), rf=(-.44, -.30, .16, 84, -20), _lin=1)),
        (1.2, dict(off=(.18, 0, -.58))),
    ]),
}

# ---------------------------------------------------------------- Vexis

ve = {'off': (0, 0, .03), 'hips': (0, 0, 0), 'spine': (2, 0, 0), 'chest': (2, 0, 0), 'head': (4, 0, 0), 'jaw': (3, 0, 0), 'robe': (1, 2, 0),
      'lh': (.34, .36, 1.18), 'rh': (.34, -.36, 1.18), 'lp': (-.8, .9, -.2), 'rp': (-.8, -.9, -.2), 'b.veil1': (2, 0, 0), 'b.veil2': (2, 0, 0),
      'b.rib1.L': (0, 0, 0), 'b.rib1.R': (0, 0, 0), 'b.rib2.L': (0, 0, 0), 'b.rib2.R': (0, 0, 0)}


def ribs(p, a, amp, pitch=0, spread=0):
    for i, (b, sg) in enumerate((('b.rib1.L', 1), ('b.rib1.R', -1), ('b.rib2.L', 1), ('b.rib2.R', -1))):
        p[b] = A(pitch + amp * S(a + i * 1.4), sg * (spread + amp * .7 * S(a + i)), -sg * amp * .6 * C(a + i))


def ve_idle(t):
    a = TAU * t
    p = base(ve)
    p['off'] = A(0, 0, .04 + .03 * S(a)); p['chest'][0] += 2 * S(a); p['head'] += A(2 * S(a), 5 * S(a + 1), 4 * S(a))
    p['robe'] = A(2 * S(a - .8), 4 * S(a - 1.6), 2 * S(a)); p['b.veil1'] = A(3 + 2 * S(a - 1), 0, 0); p['b.veil2'] = A(3 + 4 * S(a - 2), 0, 0)
    p['lh'] += A(0, 0, .03 * S(a + 1)); p['rh'] += A(0, 0, .03 * S(a)); ribs(p, a, 4)
    return p


def ve_run(t):
    a = TAU * t
    p = ve_idle(t)
    p['off'] = A(0, 0, .07 + .03 * S(a)); p['hips'] = A(14, 0, 3 * S(a)); p['chest'] = A(6, 0, 0); p['head'] = A(-12, 0, 0)
    p['robe'] = A(12 + 3 * S(2 * a), 14 + 6 * S(2 * a - 1.2), 4 * S(a)); p['b.veil1'] = A(22 + 4 * S(2 * a), 0, 0); p['b.veil2'] = A(14 + 8 * S(2 * a - 1), 0, 0)
    p['lh'] = A(.44, .40, 1.34); p['rh'] = A(.44, -.40, 1.34); ribs(p, 2 * a, 8, 6)
    return p


def ve_cast(t):
    a = TAU * t
    p = ve_idle(t)
    p['off'] = A(0, 0, .18 + .03 * S(2 * a)); p['chest'] = A(-12, 0, 0); p['head'] = A(-10, 6 * S(a), 0); p['jaw'] = A(30 + 6 * S(3 * a), 0, 0)
    p['lh'] = A(.16, .62, 1.96 + .05 * S(2 * a)); p['rh'] = A(.16, -.62, 1.96 + .05 * S(2 * a + 1)); p['robe'] = A(-4, 10 + 5 * S(2 * a), 5 * S(a)); ribs(p, 2 * a, 9, -14, 16)
    return p


RB = lambda pitch, spread: {'b.rib1.L': (pitch, spread, 0), 'b.rib1.R': (pitch, -spread, 0), 'b.rib2.L': (pitch * .8, spread * .8, 0), 'b.rib2.R': (pitch * .8, -spread * .8, 0)}
VEXIS = {
    'idle': (2.4, True, ve_idle), 'run': (1.0, True, ve_run),
    'attack': (1.0, False, [
        (0, dict(ve)),
        (.45, dict(off=(-.08, 0, .20), hips=(-8, 0, 0), chest=(-14, 0, 0), head=(4, 0, 0), jaw=(24, 0, 0), lh=(.0, .56, 2.05), rh=(.0, -.56, 2.05), robe=(-6, 10, 0), **RB(-26, 22))),
        (.80, dict(off=(-.10, 0, .24), **RB(-34, 28))),
        (.93, dict(off=(.12, 0, -.02), hips=(24, 0, 0), chest=(16, 0, 0), head=(-22, 0, 0), jaw=(36, 0, 0), lh=(.66, .24, .80), rh=(.66, -.24, .80), robe=(26, 16, 0), **{'b.veil1': (30, 0, 0)}, **RB(38, -16), _lin=1)),
        (1.0, dict(off=(.12, 0, -.03))),
    ]),
    'cast': (1.2, True, ve_cast),
    'roar': (1.1, False, [
        (0, dict(ve)),
        (.22, dict(off=(0, 0, -.04), hips=(14, 0, 0), chest=(16, 0, 0), head=(18, 0, 0), lh=(.30, .10, 1.36), rh=(.30, -.10, 1.36), **RB(20, -20))),
        (.42, dict(off=(0, 0, .16), hips=(-6, 0, 0), chest=(-20, 0, 0), head=(-18, 0, 0), jaw=(46, 0, 0), lh=(-.02, .84, 1.60), rh=(-.02, -.84, 1.60), robe=(-4, 14, 0), **{'b.veil1': (20, 0, 0), 'b.veil2': (20, 0, 0)}, **RB(-20, 34), _lin=1)),
        (.64, dict(head=(-20, 14, 6))), (.86, dict(head=(-20, -14, -6))),
        (1.1, dict(ve)),
    ]),
    'hurt': (.20, False, [(0, dict(ve, off=(-.06, 0, .02), chest=(-10, 8, 0), head=(-14, 16, 8), jaw=(26, 0, 0), **RB(-10, 10))), (.20, dict(ve))]),
    'death': (1.2, False, [
        (0, dict(ve, off=(0, 0, .16), chest=(-22, 0, 0), head=(-28, 0, 0), jaw=(46, 0, 0), lh=(.0, .80, 1.90), rh=(.0, -.80, 1.90), **RB(-24, 34))),
        (.50, dict(off=(0, 0, -.50), hips=(10, 0, 0), spine=(14, 0, 0), chest=(20, 0, 0), head=(34, 0, 10), lh=(.46, .36, .60), rh=(.46, -.36, .60), robe=(-40, 48, 0), **RB(40, -14))),
        (1.05, dict(off=(.12, 0, -1.02), hips=(58, 0, 10), spine=(14, 0, 0), chest=(10, 0, 0), head=(-10, 30, 14), lh=(.92, .36, .12), rh=(.86, -.44, .12), robe=(8, 6, 0), **RB(30, 20), _lin=1)),
        (1.2, dict(off=(.12, 0, -1.04))),
    ]),
}

# ---------------------------------------------------------------- Malphor

ma = {'off': (0, 0, -.05), 'hips': (2, -12, 0), 'spine': (1, -4, 0), 'chest': (-2, -4, 0), 'head': (4, 18, 0), 'jaw': (3, 0, 0), 'cape': (6, 4, 3), 'b.tabard': (-3, 0, 0),
      'lh': (.26, .46, 1.10), 'rh': (.12, -.50, 1.02), 'lp': (-.7, .9, -.4), 'rp': (-.7, -.9, -.4), 'lf': (.16, .17, .11, 0, 12), 'rf': (-.18, -.20, .12, 5, -28), 'b.halo': (0, 0, 0)}


def ma_hands(p, a, w):
    p['lh'] = A(.12 - .20 * w, .50, 1.06); p['rh'] = A(.12 + .20 * w, -.52, 1.06)
    p['cape'] = A(14 + 3 * S(2 * a), 11 + 6 * S(2 * a - 1.1), 8 + 9 * S(2 * a - 2.2)); p['b.tabard'] = A(-10 + 8 * S(2 * a), 0, 0); p['b.halo'] = A(0, 0, 6 * S(a))


def ma_cast(t):
    a = TAU * t
    p = base(ma)
    p.update(base({'off': (0, 0, .10 + .03 * S(2 * a)), 'hips': (-4, 0, 0), 'chest': (-12, 0, 0), 'head': (-8, 6 * S(a), 0), 'jaw': (26 + 5 * S(3 * a), 0, 0), 'lh': (.30, .66, 1.72 + .04 * S(2 * a)), 'rh': (.30, -.66, 1.72 + .04 * S(2 * a + 1)),
                   'lf': (.06, .15, .16, 30, 8), 'rf': (-.12, -.15, .20, 40, -10), 'cape': (12 + 4 * S(2 * a), 14 + 6 * S(2 * a - 1), 10 + 8 * S(2 * a - 2)), 'b.halo': (0, 0, 14 * S(a))}))
    return p


MALPHOR = {
    'idle': (2.4, True, breather(ma, 1.8, lambda p, a: p.__setitem__('b.halo', A(0, 0, 7 * S(a))))),
    'run': (.76, True, walker(ma, .36, .20, .11, .115, hands=ma_hands, lean=10, twist=8, duty=.52)),
    'attack': (1.0, False, [
        (0, dict(ma)),
        (.42, dict(off=(-.06, 0, -.04), hips=(-6, -26, 0), spine=(-6, -10, 0), chest=(-10, -16, 0), head=(4, 46, 0), jaw=(16, 0, 0), rh=(.0, -.42, 2.02), rp=(-.3, -1, .3), lh=(.50, .30, 1.36), cape=(4, 6, 6), lf=(.30, .18, .11, 0, 8), rf=(-.28, -.20, .13, 10, -34))),
        (.80, dict(off=(-.09, 0, -.03), rh=(-.10, -.40, 2.06), chest=(-14, -20, 0), **{'b.halo': (0, 0, 24)})),
        (.93, dict(off=(.18, 0, -.26), hips=(26, 10, 0), spine=(12, 6, 0), chest=(12, 10, 0), head=(-24, -14, 0), jaw=(30, 0, 0), rh=(.62, -.08, .56), lh=(-.10, .54, 1.12), cape=(26, 18, 10), lf=(.46, .18, .11, 0, 6), **{'b.halo': (0, 0, -20)}, _lin=1)),
        (1.0, dict(off=(.18, 0, -.28), cape=(20, 20, 16))),
    ]),
    'cast': (1.2, True, ma_cast),
    'roar': (1.1, False, [
        (0, dict(ma)),
        (.24, dict(off=(0, 0, -.16), hips=(16, 0, 0), chest=(14, 0, 0), head=(18, 0, 0), lh=(.30, .20, 1.10), rh=(.30, -.20, 1.10), cape=(0, 0, 0))),
        (.42, dict(off=(.02, 0, -.05), hips=(-8, 0, 0), spine=(-6, 0, 0), chest=(-14, 0, 0), head=(-20, 0, 0), jaw=(40, 0, 0), lh=(.0, .82, 1.34), rh=(.0, -.82, 1.34), cape=(26, 20, 16), lf=(.20, .24, .11, 0, 16), rf=(-.22, -.26, .12, 5, -30), **{'b.halo': (0, 0, 24)}, _lin=1)),
        (.64, dict(head=(-20, 12, 4))), (.86, dict(head=(-20, -12, -4))),
        (1.1, dict(ma)),
    ]),
    'hurt': (.20, False, [(0, dict(ma, off=(-.05, 0, -.08), chest=(-8, 8, 0), head=(-12, 20, 6), jaw=(20, 0, 0))), (.20, dict(ma))]),
    'death': (1.2, False, [
        (0, dict(ma, hips=(-8, 0, 0), chest=(-16, 0, 0), head=(-26, 0, 0), jaw=(42, 0, 0), lh=(.0, .78, 1.50), rh=(.0, -.78, 1.50), cape=(20, 16, 10))),
        (.42, dict(off=(.02, 0, -.46), hips=(6, 0, 4), spine=(12, 0, 0), chest=(12, 0, 0), head=(26, 0, 0), jaw=(10, 0, 0), rh=(.34, -.42, .44), lh=(.28, .42, .62), lf=(-.10, .18, .16, 40, 10), rf=(-.36, -.20, .16, 50, -10), cape=(-14, 6, 12), **{'b.halo': (30, 0, 40)})),
        (.76, dict(off=(.03, 0, -.49), rh=(.38, -.44, .36), head=(34, 0, 0))),
        (1.08, dict(off=(.30, .05, -.78), hips=(80, 6, 10), spine=(4, 0, 0), chest=(2, 0, 4), head=(-14, 24, 0), rh=(.80, -.54, .16), lh=(.80, .48, .16), lf=(-.36, .20, .14, 80, 14), rf=(-.52, -.20, .14, 84, -14), cape=(-14, -4, 0), **{'b.halo': (10, 40, 90)}, _lin=1)),
        (1.2, dict(off=(.30, .05, -.80))),
    ]),
}


# ---------------------------------------------------------------- the knight's other weapons: only what differs from the sword set

def knight_sets(K):
    G, ST, sword = K.GUARD, K.STANCE, K.KNIGHT
    # Hellpike: two hands on the shaft (left leads), thrusts along +X
    PG = dict(G, rh=(-.10, -.36, 1.04), rd=(.93, .18, .16), ru=(-.2, 0, 1), lh=(.36, -.13, 1.22), ld=(.93, .18, .16), hips=(3, -34, 0), chest=(2, -12, 0), head=(3, 48, 0))
    def two(p, back=.46):
        d = np.asarray(p['rd'], float); d = d / np.linalg.norm(d)
        p['lh'] = tuple(np.asarray(p['rh'], float) + d * back + A(-.02, .02, .03)); p['ld'] = tuple(d)
        return p
    def th(start, reach, z, dur, tilt=0, low=-.16):
        back = two(dict(PG, off=(-.10, 0, -.10), hips=(0, -48, 0), chest=(0, -20, 0), head=(2, 70, 0), rh=start, rd=(1, .04, tilt), ru=(0, 0, 1), cape=(6, 6, 4), **ST), .42)
        hit = two(dict(PG, off=(.20, 0, low), hips=(12, -18, 0), spine=(6, 0, 0), chest=(8, 6, 0), head=(-10, 14, 0), rh=(reach, -.14, z), rd=(1, .03, tilt * .4), ru=(0, 0, 1), cape=(26, 18, 12), lf=(.50, .15, .11, 0, 4), rf=(-.46, -.20, .16, 26, -34)), .30)
        return [(0, back), (.045, dict(hit, _lin=1)), (.14, dict(hit, cape=(18, 20, 16))), (dur, dict(PG))]
    def p_idle(t):
        p = K.k_idle(t); w = S(TAU * t - .9)
        q = base(two(dict(PG)))
        for k in ('rh', 'rd', 'ru', 'lh', 'ld', 'hips', 'chest', 'head'):
            p[k] = q[k]
        p['rh'] = p['rh'] + A(0, 0, .012 * w); p['lh'] = p['lh'] + A(0, 0, .012 * w)
        return p
    @strides(.45, .35)
    def p_run(t):
        p = K.k_run(t); a = TAU * t
        q = base(two(dict(PG, rh=(-.16 + .05 * C(a), -.42, 1.02), rd=(.90, .30, .10), ru=(0, 0, 1))))
        for k in ('rh', 'rd', 'ru', 'lh', 'ld'):
            p[k] = q[k]
        return p
    PSPIN = [(t, dict(k, **({'rh': (.10, -.50, 1.16), 'rd': (.60, -.80, .02), 'ru': (0, 0, 1), 'lh': (.30, -.30, 1.18), 'ld': (.6, -.8, 0)} if i < 2 else PG))) for i, (t, k) in enumerate(K.SPIN)]
    HURL = [(0, dict(PG, off=(-.10, 0, -.08), hips=(-6, -40, 0), chest=(-10, -20, 0), head=(6, 60, 0), rh=(-.26, -.40, 1.66), rd=(1, .05, .06), ru=(0, 0, 1), lh=(.46, .20, 1.44), ld=(.8, 0, .5), **ST)),
            (.05, dict(off=(.18, 0, -.16), hips=(18, 10, 0), chest=(12, 14, 0), head=(-18, -20, 0), rh=(.58, -.14, 1.44), rd=(1, .02, -.08), lh=(-.04, .48, 1.08), cape=(24, 18, 12), _lin=1)),
            (.18, dict(rh=(.54, -.10, 1.30))), (.50, dict(PG))]
    # The shaft is twice the sword's length: hold it level wherever the sword would point at the floor.
    def level(keys):
        out = []
        for t, k in keys:
            k = dict(k)
            if 'rd' in k and k['rd'][2] < 0:
                k['rd'] = (max(.5, k['rd'][0]), k['rd'][1] * .6, .10)
                k['ru'] = (-.1, 0, 1)
            out.append((t, k))
        return out
    pike = {n: c if callable(c[2]) else (c[0], c[1], level(c[2])) for n, c in sword.items()}
    pike.update({'idle': (2.0, True, p_idle), 'run': (.62, True, p_run), 'attack1': (.42, False, th((-.34, -.34, 1.14), .34, 1.20, .42)), 'attack2': (.42, False, th((-.36, -.36, .96), .36, 1.32, .42, .18)),
                 'attack3': (.50, False, th((-.42, -.34, 1.26), .46, 1.12, .50, -.05, -.26)), 'spin': (.40, False, PSPIN), 'hurl': (.42, False, HURL)})
    # Doomfists: boxing guard, straight, hook, two-fisted hammer
    FG = dict(G, off=(0, 0, -.12), hips=(8, -26, 0), chest=(6, -8, 0), head=(-2, 34, 0), rh=(.26, -.22, 1.24), rd=(.35, .1, 1), ru=(-1, 0, .3), lh=(.40, .22, 1.30), ld=(.35, -.1, 1), lu=(-1, 0, .3), lf=(.24, .17, .11, 0, 8), rf=(-.24, -.20, .13, 12, -34))
    def f_idle(t):
        p = K.k_idle(t); q = base(FG); w = S(2 * TAU * t)
        for k in FG:
            if k not in ('cape', 'tab', 'turn'):
                p[k] = q[k]
        p['off'] = p['off'] + A(0, 0, .012 * w); p['rh'] = p['rh'] + A(0, 0, .02 * w); p['lh'] = p['lh'] + A(0, 0, -.02 * w)
        return p
    @strides(.45, .35)
    def f_run(t):
        p = K.k_run(t); w = C(TAU * t)
        p['rh'] = A(.10 + .26 * w, -.34, 1.12 + .08 * w); p['rd'] = A(.5, 0, .9); p['ru'] = A(-.9, 0, .5); p['lh'] = A(.10 - .26 * w, .34, 1.12 - .08 * w); p['ld'] = A(.5, 0, .9)
        return p
    J1 = [(0, dict(FG, rh=(-.10, -.40, 1.22), hips=(4, -44, 0), chest=(2, -22, 0), head=(0, 64, 0), **ST)),
          (.04, dict(off=(.12, 0, -.15), hips=(14, 14, 0), chest=(8, 18, 0), head=(-8, -20, 0), rh=(.68, -.06, 1.36), rd=(.2, 0, 1), lh=(.18, .30, 1.30), cape=(20, 12, 8), _lin=1)), (.11, dict(rh=(.68, -.05, 1.36))), (.34, dict(FG))]
    J2 = [(0, dict(FG, lh=(.02, .60, 1.26), hips=(4, 24, 0), chest=(2, 22, 0), head=(0, -40, 0), **ST)),
          (.045, dict(off=(.10, 0, -.15), hips=(12, -26, 0), chest=(8, -22, 0), head=(-6, 50, 0), lh=(.60, .02, 1.38), ld=(.1, -.3, 1), rh=(.10, -.32, 1.28), cape=(20, 12, 8), _lin=1)), (.12, dict(lh=(.56, -.10, 1.38))), (.34, dict(FG))]
    J3 = [(0, dict(FG, off=(-.02, 0, .02), hips=(-10, 0, 0), spine=(-8, 0, 0), chest=(-10, 0, 0), head=(6, 0, 0), rh=(.04, -.14, 1.96), lh=(.04, .14, 1.96), rd=(-.6, 0, 1), ld=(-.6, 0, 1), lf=(.34, .18, .13, -8, 4), rf=(-.30, -.20, .14, 16, -30))),
          (.05, dict(off=(.12, 0, -.24), hips=(24, 0, 0), spine=(14, 0, 0), chest=(12, 0, 0), head=(-30, 0, 0), rh=(.60, -.15, .78), lh=(.60, .15, .78), rd=(1, 0, .3), ld=(1, 0, .3), ru=(-.3, 0, 1), cape=(16, 16, 10), _lin=1)),
          (.10, dict(off=(.12, 0, -.32), rh=(.60, -.16, .42), lh=(.60, .16, .42), _lin=1)), (.26, dict(off=(.12, 0, -.32))), (.50, dict(FG))]
    fists = dict(sword)
    fists.update({'idle': (1.6, True, f_idle), 'run': (.62, True, f_run), 'attack1': (.34, False, J1), 'attack2': (.34, False, J2), 'attack3': (.50, False, J3)})
    return pike, fists
