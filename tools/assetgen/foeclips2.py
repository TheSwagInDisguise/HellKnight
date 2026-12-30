"""Clips for the second half of the bestiary. Timing follows the game code:
hound crouches .45 then flies .38; slagcaster throws at .70 of 1.0; crawler digs in .30, erupts in .35, jabs at .40 of .70;
warden strikes at .65 of 1.0; stalker cuts at .50 of .75."""
import math
from lib import v3
from foeclips import A, S, C, TAU, base, breather, walker
from rigpose import step, strides

# ---------------------------------------------------------------- Hound

ho = dict(off=(0, 0, -.02), hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(-4, 0, 0), head=(8, 0, 0), jaw=(8, 0, 0),
          lh=(.27, .17, .09), rh=(.22, -.17, .09), ld=(1, 0, 0), rd=(1, 0, 0), lp=(-1, .1, .1), rp=(-1, -.1, .1), lf=(-.50, .17, .10, 0, 0), rf=(-.44, -.17, .10, 0, 0),
          **{'b.tail1': (0, 0, 0), 'b.tail2': (0, 0, 0)})


def ho_idle(t):
    a = TAU * t
    p = base(ho)
    p['off'] = A(0, 0, -.03 + .012 * S(2 * a)); p['head'] = A(10 + 3 * S(a), 14 * S(a), 0); p['jaw'] = A(12 + 7 * S(4 * a), 0, 0)
    p['b.tail1'] = A(4 * S(a), 16 * S(2 * a), 0); p['b.tail2'] = A(0, 18 * S(2 * a - .9), 0)
    return p


@strides(.32, .30)
def ho_run(t):
    """A bounding gallop: hind feet together, then front, back bending between."""
    a = TAU * t
    p = base(ho)
    b = S(a)
    def foot(x0, y, ph, reach):
        q = a + ph
        x, up, tip = step(q, .32, .30)
        return x0 + x, y, .10 + .19 * up, tip
    x, y, z, r = foot(.24, .15, 0, .30); p['lh'] = A(x, y, z); p['ld'] = A(C(math.radians(r)), 0, -S(math.radians(r)))
    x, y, z, r = foot(.24, -.15, -.5, .30); p['rh'] = A(x, y, z); p['rd'] = A(C(math.radians(r)), 0, -S(math.radians(r)))
    p['lf'] = A(*foot(-.44, .15, math.pi - .2, .32), 0); p['rf'] = A(*foot(-.44, -.15, math.pi - .7, .32), 0)
    p['off'] = A(0, 0, .02 + .05 * S(a + 1.2)); p['hips'] = A(9 * b, 0, 0); p['spine'] = A(-8 * b, 0, 0); p['chest'] = A(-8 * b, 0, 0)
    p['neck'] = A(4 + 5 * b, 0, 0); p['head'] = A(2 + 6 * b, 0, 0); p['jaw'] = A(18, 0, 0); p['b.tail1'] = A(-10 * b, 0, 0); p['b.tail2'] = A(-14 * S(a - .8), 0, 0)
    return p


CROUCH = dict(ho, off=(-.12, 0, -.17), hips=(8, 0, 0), chest=(2, 0, 0), neck=(16, 0, 0), head=(-16, 0, 0), jaw=(4, 0, 0), lh=(.34, .20, .09), rh=(.30, -.20, .09), **{'b.tail1': (-14, 0, 0), 'b.tail2': (-16, 0, 0)})
HOUND = {
    'idle': (1.6, True, ho_idle), 'run': (.44, True, ho_run),
    'attack': (.83, False, [
        (0, dict(ho)), (.18, dict(CROUCH)), (.40, dict(off=(-.17, 0, -.19), hips=(10, 4, 0))),
        (.50, dict(off=(.10, 0, .04), hips=(-20, 0, 0), spine=(-4, 0, 0), chest=(-4, 0, 0), neck=(0, 0, 0), head=(12, 0, 0), jaw=(38, 0, 0), lh=(.66, .16, .62), rh=(.66, -.16, .58), ld=(1, 0, .4), rd=(1, 0, .4), lf=(-.86, .17, .30, 60, 0), rf=(-.84, -.17, .26, 60, 0), _lin=1)),
        (.70, dict(hips=(10, 0, 0), chest=(6, 0, 0), lh=(.66, .16, .24), rh=(.66, -.16, .22), ld=(1, 0, -.3), rd=(1, 0, -.3), lf=(-.62, .17, .42, 40, 0), rf=(-.60, -.17, .40, 40, 0), jaw=(44, 0, 0))),
        (.83, dict(off=(.04, 0, -.14), hips=(6, 0, 0), chest=(8, 0, 0), head=(14, 0, 0), jaw=(2, 0, 0), lh=(.44, .18, .09), rh=(.42, -.18, .09), ld=(1, 0, 0), rd=(1, 0, 0), lf=(-.34, .18, .10, 0, 0), rf=(-.30, -.18, .10, 0, 0), _lin=1)),
    ]),
    'hurt': (.20, False, [(0, dict(ho, off=(-.08, 0, -.07), hips=(0, 10, 6), chest=(-6, 12, 0), neck=(-14, 16, 0), head=(-6, 22, 14), jaw=(30, 0, 0))), (.20, dict(ho))]),
    'death': (.60, False, [
        (0, dict(ho, chest=(-12, 0, 0), neck=(-24, 0, 0), head=(-10, 0, 0), jaw=(46, 0, 0))),
        (.26, dict(off=(.02, 0, -.26), hips=(6, 0, 16), chest=(12, 0, 6), neck=(22, 0, 0), lh=(.50, .24, .09), rh=(.44, -.10, .09), lf=(-.30, .30, .10, 30, 0), rf=(-.26, -.10, .10, 30, 0))),
        (.52, dict(off=(.02, .10, -.46), hips=(0, 0, 80), spine=(4, 0, 0), chest=(4, 0, 0), neck=(16, 0, 0), head=(10, 0, 0), jaw=(16, 0, 0), lh=(.52, .40, .14), rh=(.46, .46, .07), lf=(-.60, .44, .14, 60, 0), rf=(-.54, .50, .07, 60, 0), _lin=1)),
        (.60, dict(off=(.02, .10, -.47))),
    ]),
}

# ---------------------------------------------------------------- Slagcaster

sl = dict(off=(0, 0, -.03), hips=(4, 0, 0), spine=(3, 0, 0), chest=(4, 0, 0), head=(-6, 0, 0), jaw=(0, 0, 0), **{'b.pot': (0, 0, 0)},
          lh=(.26, .38, .84), rh=(.24, -.34, .92), rd=(.75, 0, .66), ru=(-.66, 0, .75), lf=(.10, .17, .11, 0, 14), rf=(-.12, -.18, .11, 0, -20))


def sl_hands(p, a, w):
    p['lh'] = A(.16 - .18 * w, .40, .82 + .05 * S(a)); p['rh'] = A(.18 + .10 * w, -.36, .92); p['b.pot'] = A(3 * S(2 * a), 0, 5 * S(a)); p['hips'][2] += 4 * S(a)


SLAG = {
    'idle': (2.0, True, breather(sl, 2.4)), 'run': (.78, True, walker(sl, .25, .15, .16, .11, hands=sl_hands, lean=6, twist=10, bob=.04, duty=.56)),
    'attack': (1.0, False, [
        (0, dict(sl)),
        (.26, dict(off=(-.06, 0, -.10), hips=(-6, -24, 0), chest=(-10, -22, 0), head=(4, 40, 0), rh=(-.30, -.34, 1.24), rd=(-.9, 0, .1), ru=(-.1, 0, 1), rp=(-.2, -1, .3), lh=(.38, .34, 1.02), **{'b.pot': (-6, 0, 0)})),
        (.56, dict(off=(-.10, 0, -.12), rh=(-.34, -.32, 1.34), chest=(-14, -26, 0))),
        (.70, dict(off=(.08, 0, -.02), hips=(12, 12, 0), chest=(14, 16, 0), head=(-14, -20, 0), rh=(.42, -.18, 1.50), rd=(.7, .1, .7), ru=(-.7, 0, .7), lh=(-.02, .46, .84), **{'b.pot': (8, 0, 0)}, _lin=1)),
        (.80, dict(rh=(.52, -.10, 1.18), rd=(.95, .2, -.2), ru=(.2, 0, .98))), (1.0, dict(sl)),
    ]),
    'hurt': (.20, False, [(0, dict(sl, off=(-.07, 0, -.06), hips=(-8, 8, 0), chest=(-10, 10, 0), head=(-16, 14, 8), lh=(.10, .52, 1.06))), (.20, dict(sl))]),
    'death': (.80, False, [
        (0, dict(sl, hips=(-12, 0, 0), chest=(-16, 0, 0), head=(-20, 0, 0), lh=(.0, .66, 1.24), rh=(.0, -.66, 1.20))),
        (.32, dict(off=(0, 0, -.38), hips=(14, 0, 0), chest=(16, 0, 0), head=(24, 0, 0), lh=(.40, .36, .34), rh=(.40, -.36, .34), rd=(1, 0, -.1), ru=(0, 0, 1), lf=(-.20, .19, .14, 50, 14), rf=(-.28, -.19, .14, 50, -14))),
        (.70, dict(off=(.14, 0, -.60), hips=(72, 0, 8), spine=(4, 0, 0), chest=(2, 0, 0), head=(-24, 20, 0), lh=(.66, .42, .08), rh=(.70, -.42, .08), lf=(-.46, .20, .12, 84, 14), rf=(-.50, -.19, .12, 84, -14), _lin=1)), (.80, dict(off=(.14, 0, -.61))),
    ]),
}

# ---------------------------------------------------------------- Bonecrawler

cr = dict(off=(0, 0, 0), hips=(0, 0, 0), chest=(0, 0, 0), head=(4, 0, 0), jaw=(6, 0, 0), lh=(.54, .60, .06), rh=(.50, -.62, .06), lp=(-.2, .6, 1), rp=(-.2, -.6, 1), lf=(-.52, .62, .06, 0, 0), rf=(-.56, -.60, .06, 0, 0),
          ld=(1, 0, 0), rd=(1, 0, 0), **{k: (0, 0, 0) for k in ('b.mid.L', 'b.mid.R', 'b.mid2.L', 'b.mid2.R', 'b.tail1')})


def cr_loop(reach, lift, bob, jaw, n=1):
    @strides(reach, .5)
    def f(t):
        a = TAU * t
        p = base(cr)
        def put(x, y, ph):
            fx, up, _ = step(a * n + ph, reach, .5)
            return A(x + fx, y, .06 + lift * up)
        p['lh'] = put(.52, .60, 0); p['rh'] = put(.52, -.60, math.pi)
        p['lf'] = A(*put(-.54, .60, .6), 0, 0); p['rf'] = A(*put(-.54, -.60, math.pi + .6), 0, 0)
        for s, sg, ph in (('L', 1, math.pi), ('R', -1, 0)):
            q = a * n + ph
            p['b.mid.' + s] = A(0, sg * reach * 80 * C(q), -sg * lift * 70 * max(0, -S(q)))
        p['off'] = A(0, 0, bob * S(2 * a * n)); p['chest'] = A(0, 5 * reach * 8 * S(a * n), 0); p['jaw'] = A(jaw + jaw * S(2 * a), 0, 0); p['b.tail1'] = A(6 * S(a), 10 * S(a + 1), 0)
        return p
    return f


def cr_idle(t):
    p = cr_loop(0, 0, .015, 7)(t); p['head'] = A(4, 16 * S(TAU * t), 0); return p


CRAWL = {
    'idle': (1.5, True, cr_idle), 'run': (.50, True, cr_loop(.22, .18, .02, 10)),
    'attack': (.70, False, [
        (0, dict(cr)), (.32, dict(off=(-.18, 0, .10), hips=(-6, 0, 0), chest=(-18, 0, 0), head=(-8, 0, 0), jaw=(34, 0, 0), lh=(.40, .52, .74), rh=(.40, -.52, .74), **{'b.tail1': (-30, 0, 0)})),
        (.40, dict(off=(.24, 0, -.10), hips=(6, 0, 0), chest=(14, 0, 0), head=(6, 0, 0), jaw=(0, 0, 0), lh=(.98, .22, .10), rh=(.98, -.22, .10), _lin=1)), (.50, dict(off=(.22, 0, -.10))), (.70, dict(cr)),
    ]),
    'dig': (.30, False, [(0, dict(cr)), (.10, dict(off=(0, 0, .14), chest=(-10, 0, 0), jaw=(30, 0, 0))), (.30, dict(off=(0, 0, -.95), chest=(30, 0, 0), hips=(20, 60, 0), lh=(.30, .30, .30), rh=(.30, -.30, .30), lf=(-.30, .30, .30, 0, 0), rf=(-.30, -.30, .30, 0, 0), _lin=1))]),
    'burst': (.35, False, [(0, dict(cr, off=(0, 0, -.80), chest=(-50, 0, 0), head=(-20, 0, 0), jaw=(50, 0, 0), lh=(.36, .36, .70), rh=(.36, -.36, .70))),
                           (.12, dict(off=(0, 0, .50), hips=(-26, 0, 0), chest=(-24, 0, 0), lh=(.62, .60, 1.30), rh=(.62, -.60, 1.30), lf=(-.50, .56, .36, 0, 0), rf=(-.50, -.56, .36, 0, 0), _lin=1)), (.35, dict(cr))]),
    'hurt': (.18, False, [(0, dict(cr, off=(-.10, 0, -.06), chest=(-10, 14, 0), head=(-14, 20, 12), jaw=(34, 0, 0), lh=(.46, .66, .30))), (.18, dict(cr))]),
    'death': (.60, False, [
        (0, dict(cr, off=(0, 0, .18), chest=(-20, 0, 0), jaw=(50, 0, 0), lh=(.50, .60, .80), rh=(.50, -.60, .80))),
        (.36, dict(off=(0, 0, .02), hips=(0, 20, 150), chest=(0, 0, 10), head=(-20, 0, 20), lh=(.20, .10, .96), rh=(.26, .30, .92), lf=(-.24, .12, .92, 0, 0), rf=(-.30, .34, .88, 0, 0), **{'b.mid.L': (0, 0, 40), 'b.mid.R': (0, 0, -40)}, _lin=1)),
        (.60, dict(off=(0, 0, -.22), hips=(0, 24, 178), lh=(.14, .06, .56), rh=(.16, .20, .54), lf=(-.20, .10, .54, 0, 0), rf=(-.22, .24, .52, 0, 0), **{'b.mid.L': (0, 0, 80), 'b.mid.R': (0, 0, -80)})),
    ]),
}

# ---------------------------------------------------------------- Grave Warden (the shield hangs off the left hand; ld is its facing)

wa = dict(off=(0, 0, -.07), hips=(4, -24, 0), spine=(3, 0, 0), chest=(4, -4, 0), head=(0, 28, 0), jaw=(4, 0, 0), lh=(.34, .10, 1.00), ld=(1, 0, 0), lu=(0, 0, 1), lp=(-.5, 1, -.2),
          rh=(.02, -.42, 1.02), rd=(.55, -.1, .82), ru=(-.82, 0, .55), lf=(.20, .13, .11, 0, 6), rf=(-.20, -.18, .11, 0, -44))


def wa_hands(p, a, w):
    p['lh'] = A(.34, .10, 1.00 + .02 * S(2 * a)); p['rh'] = A(.02 + .04 * w, -.42, 1.02 + .02 * S(2 * a))


WHIT = [
    (0, dict(wa)),
    (.30, dict(off=(-.08, 0, -.02), hips=(-4, -44, 0), chest=(-8, -26, 0), head=(4, 66, 0), rh=(-.22, -.36, 1.92), rd=(-.6, 0, .8), ru=(-.8, 0, -.6), rp=(-.3, -1, .4), lh=(.40, .30, 1.10), ld=(1, .5, 0), lf=(.28, .13, .11, 0, 6))),
    (.56, dict(off=(-.10, 0, 0), rh=(-.26, -.34, 1.96))),
    (.65, dict(off=(.14, 0, -.24), hips=(26, 6, 0), chest=(20, 14, 0), head=(-26, -12, 0), rh=(.66, -.16, .62), rd=(.8, .1, -.6), ru=(.6, 0, .8), lh=(-.02, .52, .92), ld=(.4, 1, 0), _lin=1)),
    (.80, dict(off=(.14, 0, -.25))), (1.0, dict(wa))]
WARDEN = {
    'idle': (2.2, True, breather(wa, 1.8)), 'run': (.84, True, walker(wa, .26, .14, .14, .11, hands=wa_hands, lean=4, twist=4, bob=.03, duty=.56)),
    'attack': (1.0, False, WHIT),
    'charge': (.46, True, strides(.40, .40)(lambda t: (lambda p: (p.update(lh=A(.46, .02, 1.06), hips=p['hips'] + A(16, 0, 0), rh=A(-.20, -.44, 1.0)), p)[1])(walker(wa, .40, .22, .14, .11, lean=8, twist=4, bob=.05, duty=.40)(t)))),
    'hurt': (.20, False, [(0, dict(wa, off=(-.08, 0, -.09), hips=(-6, -20, 0), chest=(-8, 0, 0), head=(-14, 30, 8), jaw=(24, 0, 0), lh=(.26, .14, 1.06))), (.20, dict(wa))]),
    'death': (.80, False, [
        (0, dict(wa, hips=(-14, 0, 0), chest=(-16, 0, 0), head=(-26, 0, 0), jaw=(40, 0, 0), lh=(.20, .60, 1.20), ld=(.8, .6, .2), rh=(-.10, -.60, 1.30))),
        (.34, dict(off=(0, 0, -.46), hips=(12, 0, 0), chest=(16, 0, 0), head=(26, 0, 10), lh=(.40, .56, .52), ld=(.7, .5, .5), rh=(.44, -.44, .30), rd=(1, 0, -.1), ru=(0, 0, 1), lf=(-.14, .16, .14, 50, 10), rf=(-.28, -.18, .14, 50, -14))),
        (.66, dict(off=(.12, 0, -.83), hips=(72, 0, 10), spine=(6, 0, 0), chest=(4, 0, 0), head=(-20, 30, 0), lh=(.56, .60, .16), ld=(.1, .1, 1), lu=(-1, 0, .1), rh=(.76, -.50, .12), lf=(-.46, .18, .12, 84, 10), rf=(-.50, -.18, .12, 84, -14), _lin=1)), (.80, dict(off=(.12, 0, -.84))),
    ]),
}

# ---------------------------------------------------------------- Void Stalker

st = dict(off=(0, 0, -.13), hips=(10, -16, 0), spine=(5, 0, 0), chest=(8, -6, 0), head=(-16, 22, 0), cape=(12, 4, 4), lh=(.28, .30, .96), ld=(.9, -.2, .4), lu=(-.4, 0, .9), rh=(.12, -.34, .92), rd=(.8, .3, .5), ru=(-.5, 0, .85),
          lf=(.22, .13, .11, 0, 8), rf=(-.24, -.16, .13, 12, -34))


def st_hands(p, a, w):
    p['lh'] = A(-.16 + .06 * w, .38, .96); p['rh'] = A(-.16 - .06 * w, -.38, .96)
    p['ld'], p['rd'] = A(-.9, .3, -.2), A(-.9, -.3, -.2); p['lu'] = p['ru'] = A(-.2, 0, 1); p['cape'] = A(14 + 4 * S(2 * a), 14 + 6 * S(2 * a - 1), 10 + 9 * S(2 * a - 2))


STALK = {
    'idle': (1.8, True, breather(st, 2)), 'run': (.52, True, walker(st, .40, .24, .10, .11, hands=st_hands, lean=20, twist=6, bob=.03, duty=.42)),
    'attack': (.75, False, [
        (0, dict(st)), (.20, dict(off=(-.12, 0, -.20), hips=(6, -10, 0), chest=(4, 0, 0), head=(-6, 10, 0), lh=(-.04, .52, 1.42), rh=(-.04, -.52, 1.42), ld=(-.3, .6, .75), rd=(-.3, -.6, .75), lu=(-.8, 0, -.3), ru=(-.8, 0, -.3))),
        (.44, dict(off=(-.16, 0, -.24), lh=(-.08, .56, 1.46), rh=(-.08, -.56, 1.46))),
        (.52, dict(off=(.24, 0, -.22), hips=(26, 0, 0), chest=(14, 0, 0), head=(-32, 0, 0), lh=(.48, -.20, 1.04), rh=(.48, .20, 1.12), ld=(.5, -.85, -.1), rd=(.5, .85, -.1), lu=(0, 0, 1), ru=(0, 0, 1), cape=(22, 16, 12), lf=(.42, .13, .11, 0, 6), rf=(-.40, -.16, .16, 30, -20), _lin=1)),
        (.62, dict(off=(.24, 0, -.23))), (.75, dict(st)),
    ]),
    'hurt': (.18, False, [(0, dict(st, off=(-.10, 0, -.12), hips=(-10, 0, 0), chest=(-14, 10, 0), head=(-16, 20, 10), lh=(.10, .56, 1.20), rh=(.0, -.56, 1.16))), (.18, dict(st))]),
    'death': (.65, False, [
        (0, dict(st, off=(0, 0, 0), hips=(-20, 0, 0), chest=(-26, 0, 0), head=(-28, 0, 0), lh=(-.06, .68, 1.54), rh=(-.06, -.68, 1.54), cape=(-10, 0, 0))),
        (.30, dict(off=(.02, 0, -.48), hips=(6, 0, 0), chest=(20, 0, 0), head=(34, 0, 10), lh=(.30, .50, .36), rh=(.30, -.50, .36), ld=(1, .2, -.1), rd=(1, -.2, -.1), lu=(0, 0, 1), ru=(0, 0, 1), lf=(-.10, .14, .14, 50, 8), rf=(-.30, -.16, .14, 50, -10))),
        (.56, dict(off=(.14, 0, -.85), hips=(74, 0, 6), spine=(4, 0, 0), chest=(2, 0, 0), head=(-10, 36, 0), lh=(.70, .54, .10), rh=(.74, -.50, .10), lf=(-.48, .14, .12, 84, 8), rf=(-.52, -.14, .12, 84, -10), cape=(-6, 0, 0), _lin=1)), (.65, dict(off=(.14, 0, -.86))),
    ]),
}

# ---------------------------------------------------------------- Gloom Eye

ey = dict(off=(0, 0, 0), hips=(0, 0, 0), head=(6, 0, 0), **{'b.lidt': (0, 0, 0), 'b.lidb': (0, 0, 0), 'b.halo': (0, 0, 0)}, **{f'b.{n}{k}': (0, 0, 0) for n in ('ten', 'tip') for k in range(5)})


def lids(p, o):     # 0 shut-ish, 1 wide
    p['b.lidt'] = A(-34 * o + 8, 0, 0); p['b.lidb'] = A(34 * o - 8, 0, 0)


def ey_loop(wide, sway, trail, shake=0):
    def f(t):
        a = TAU * t
        p = base(ey)
        p['off'] = A(0, 0, .05 * S(a)) + shake * A(0, S(7 * a), S(9 * a))
        blink = max(0, 1 - abs(t - .82) / .05) if wide < .8 else 0
        lids(p, wide * (1 - blink) - .5 * blink)
        p['head'] = A(6, 10 * S(a) * (1 - wide), 0); p['b.halo'] = A(0, 0, 45 * t)
        for k in range(5):
            q = math.radians(72 * k + 36)
            p[f'b.ten{k}'] = A(trail + sway * S(a - q), 0, sway * .8 * C(a - q)); p[f'b.tip{k}'] = A(trail * .8 + sway * 1.5 * S(a - q - 1), 0, sway * 1.2 * C(a - q - 1))
        return p
    return f


def ek(o, **kw):
    p = dict(ey, **kw); lids(p, o); return p


SPREAD = {f'b.ten{k}': (-40 * C(math.radians(72 * k + 36)), 0, 40 * S(math.radians(72 * k + 36))) for k in range(5)}
EYE = {
    'idle': (2.4, True, ey_loop(.45, 8, 0)), 'run': (1.2, True, ey_loop(.45, 9, 16)), 'cast': (.8, True, ey_loop(1.0, 14, 0, .006)),
    'attack': (.90, False, [(0, ek(.45)), (.25, ek(-.35, off=(-.06, 0, -.08), head=(14, 0, 0))), (.80, ek(-.30, off=(-.10, 0, -.10), head=(10, 0, 0))), (.90, ek(1.1, off=(.04, 0, .02), head=(0, 0, 0), _lin=1, **SPREAD))]),
    'hurt': (.20, False, [(0, ek(-.4, off=(-.12, 0, -.02), hips=(-16, 12, 10))), (.20, ek(.45))]),
    'death': (.75, False, [(0, ek(1.2, hips=(-20, 0, 0), **SPREAD)), (.20, ek(1.2, off=(0, 0, .06), hips=(-30, 30, 0), **SPREAD)), (.60, ek(.1, off=(.04, 0, -.80), hips=(50, 90, 30), _lin=1)), (.75, ek(-.1, off=(.04, 0, -.82), hips=(54, 94, 30)))]),
}
# Halo steps an eighth of a turn per loop, and the eight eyes make that seamless.


# ---------------------------------------------------------------- Bone Seal

to = {'off': (0, 0, 0), 'hips': (0, 0, 0), 'head': (0, 0, 0), 'jaw': (6, 0, 0), 'b.mid': (0, 0, 0), 'b.core': (0, 0, 0), 'b.ring': (0, 0, 0)}


def to_idle(t):
    a = TAU * t
    p = base(to)
    p['b.ring'] = A(4 * S(a), 360 * t, 4 * C(a)); p['b.core'] = A(8 * S(a), -360 * t, 8 * C(a))
    p['head'] = A(5 * S(2 * a), 16 * S(a), 0); p['jaw'] = A(10 + 9 * S(3 * a), 0, 0)
    return p


TOTEM = {
    'idle': (6.0, True, to_idle),
    'hurt': (.20, False, [(0, dict(to, **{'b.mid': (-5, 0, 4)}, head=(-14, 10, 0), jaw=(30, 0, 0))), (.20, dict(to))]),
    'death': (.55, False, [(0, dict(to, jaw=(40, 0, 0), head=(-20, 0, 0))), (.22, dict(off=(0, 0, -.10), head=(30, 20, 20), **{'b.mid': (14, 0, 8), 'b.ring': (30, 60, 20)})),
                           (.55, dict(off=(0, 0, -.42), head=(70, 40, 40), _lin=1, **{'b.mid': (58, 0, 26), 'b.ring': (74, 120, 30), 'b.core': (40, 0, 0)}))]),
}
