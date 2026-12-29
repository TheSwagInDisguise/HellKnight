"""Animation clips, authored as key poses and solved with IK into per-joint rotations.

    python clips.py <out dir>            writes knight.anim.json, imp.anim.json
Rotations are stored in model axes (Y up, +X forward) relative to the parent's motion, so the game
can apply them to any skeleton with the same joint names, whatever its rest orientation.
"""
import json, math, os, sys
import numpy as np
from lib import v3, unit          # loads bpy, which provides mathutils
from mathutils import Quaternion, Vector
from rigpose import Solver, euler, rot, frame_quat
import knight, imp, foes, foes2, foeclips2, bosses, foeclips

FPS = 30


def ease(t):
    return t * t * (3 - 2 * t)


def sample(keys, t):
    """keys: [(time, {param: tuple})]; every key inherits what it does not set."""
    full, cur = [], {}
    for tt, k in keys:
        cur = {**cur, **k}
        if len(cur.get('cape', ())) == 3:
            cur['cape'] = tuple(cur['cape']) + (0,)
        full.append((tt, cur))
    if t <= full[0][0]:
        return {k: np.array(v, float) for k, v in full[0][1].items()}
    for (a, A), (b, B) in zip(full, full[1:]):
        if t <= b:
            u = (t - a) / max(1e-6, b - a)
            u = u if B.get('_lin') else ease(u)
            return {k: np.array(A.get(k, B[k]), float) * (1 - u) + np.array(B[k], float) * u for k in B if k != '_lin'}
    return {k: np.array(v, float) for k, v in full[-1][1].items() if k != '_lin'}


# ---------------------------------------------------------------- knight

GUARD = dict(off=(0, 0, -.06), hips=(3, -14, 0), spine=(3, -4, 0), chest=(2, -4, 0), head=(3, 20, 0),
             cape=(7, 5, 4), tab=(-3, 0, 0), turn=(0,),
             rh=(.24, -.40, 1.00), rd=(.80, -.12, -.52), ru=(.5, 0, .85),
             lh=(.14, .40, 1.00), ld=(.9, -.2, .2), lf=(.17, .17, .11, 0, 12), rf=(-.19, -.20, .12, 6, -26))


def knight_pose(s, p):
    T = rot('z', p['turn'][0])
    R = lambda v: tuple(T @ Vector(tuple(float(x) for x in v[:3])))
    loc = {b: euler(*p[b]) for b in ('spine', 'chest', 'head')}
    loc['hips'] = T @ euler(*p['hips'])
    for i, b in enumerate(('cape1', 'cape2', 'cape3')):
        loc[b] = euler(p['cape'][i], p['cape'][3] if len(p['cape']) > 3 else 0)
    loc['tabard'] = euler(*p['tab'])
    X, Z = v3(1, 0, 0), v3(0, 0, 1)
    hq = lambda d, u: frame_quat(X, Z, np.array(R(d)), np.array(R(u)))
    foot = lambda f: T @ rot('z', f[4]) @ rot('y', f[3])
    return s.solve(loc, R(p['off']),
                   {'R': dict(hand=R(p['rh']), pole=R((-.7, -.8, -.6)), q=hq(p['rd'], p['ru'])), 'L': dict(hand=R(p['lh']), pole=R((-.7, .8, -.6)), q=hq(p['ld'], (0, 0, 1)))},
                   {'L': dict(foot=R(p['lf']), pole=R((1, .25, 0)), q=foot(p['lf'])), 'R': dict(foot=R(p['rf']), pole=R((1, -.35, 0)), q=foot(p['rf']))}), R(p['off'])


def k_idle(t):
    w = math.sin(2 * math.pi * t)
    w2 = math.sin(2 * math.pi * t - .9)
    p = {k: np.array(v, float) for k, v in GUARD.items()}
    p['off'][2] += -.008 + .008 * w
    p['chest'][0] += 1.6 * w
    p['rh'][2] += .012 * w2
    p['lh'][2] += .012 * w2
    p['rd'][2] += .025 * w2
    p['cape'] += np.array([1.2 * w2, 2.0 * w2, 2.6 * math.sin(2 * math.pi * t - 1.6)])
    return p


def k_run(t):
    ph = 2 * math.pi * t
    p = {k: np.array(v, float) for k, v in GUARD.items()}
    def foot(a, y, yaw):
        c, s = math.cos(a), math.sin(a)
        x = -.06 + .43 * c
        lift = max(0, -s)
        return np.array([x, y, .115 + .30 * lift ** 1.2 + (.05 if c < -.5 else 0) * (1 - lift), (38 * max(0, -c) + 34 * lift - 14 * max(0, c)), yaw])
    p['lf'], p['rf'] = foot(ph, .10, 4), foot(ph + math.pi, -.10, -4)
    p['off'] = np.array([.03, 0, -.085 + .035 * math.cos(2 * ph + .6)])
    tw = math.cos(ph)
    p['hips'] = np.array([13, 9 * tw, 3 * math.sin(ph)])
    p['spine'] = np.array([6, -8 * tw, 0]); p['chest'] = np.array([5, -11 * tw, 0]); p['head'] = np.array([-14, 10 * tw, 0])
    p['rh'] = np.array([-.16 + .09 * tw, -.46, .98 + .03 * tw]); p['rd'] = np.array([-.72, -.30, -.42 + .06 * math.sin(2 * ph)]); p['ru'] = np.array([-.4, 0, .9])
    p['lh'] = np.array([.16 - .30 * tw, .36, 1.10 - .10 * tw]); p['ld'] = np.array([.8, -.3, .5])
    p['cape'] = np.array([13 + 4 * math.sin(2 * ph), 11 + 8 * math.sin(2 * ph - 1.1), 7 + 11 * math.sin(2 * ph - 2.2)])
    p['tab'] = np.array([-14 + 14 * math.sin(2 * ph), 0, 0])
    return p


STANCE = dict(lf=(.36, .17, .11, 0, 6), rf=(-.34, -.20, .14, 16, -30))
ATTACK1 = [
    (0, dict(GUARD, off=(.04, 0, -.13), hips=(6, -24, 0), spine=(4, -14, 0), chest=(4, -20, 0), head=(2, 50, 0), rh=(.10, -.62, 1.28), rd=(.25, -.95, .20), ru=(0, .2, 1),
             lh=(.28, .30, 1.22), ld=(.6, -.7, .2), cape=(10, 8, 6, 12), **STANCE)),
    (.045, dict(hips=(9, 4, 0), spine=(5, 4, 0), chest=(5, 8, 0), head=(2, -8, 0), rh=(.52, -.10, 1.22), rd=(1, .05, .02), lh=(.10, .44, 1.12), cape=(18, 10, 6, -6), _lin=1)),
    (.10, dict(hips=(9, 24, 0), spine=(5, 14, 0), chest=(4, 20, 0), head=(2, -44, 0), rh=(.36, .28, 1.08), rd=(.10, .98, -.20), lh=(-.12, .46, 1.02), cape=(20, 14, 10, -16), _lin=1)),
    (.20, dict(hips=(8, 26, 0), chest=(4, 24, 0), head=(2, -48, 0), rh=(.30, .32, 1.02), rd=(-.10, .97, -.26), cape=(14, 14, 14, -10))),
    (.42, dict(GUARD)),
]
ATTACK2 = [
    (0, dict(GUARD, off=(.05, 0, -.13), hips=(6, 24, 0), spine=(4, 14, 0), chest=(4, 20, 0), head=(2, -46, 0), rh=(.24, .30, 1.06), rd=(.05, .98, -.15), ru=(0, 0, 1),
             lh=(-.10, .46, 1.02), ld=(.8, -.4, .2), cape=(12, 10, 6, -12), **STANCE)),
    (.045, dict(hips=(9, -2, 0), spine=(5, -4, 0), chest=(5, -8, 0), head=(2, 14, 0), rh=(.52, -.14, 1.22), rd=(1, -.05, .06), cape=(18, 10, 6, 6), _lin=1)),
    (.10, dict(hips=(8, -24, 0), spine=(4, -14, 0), chest=(3, -22, 0), head=(2, 52, 0), rh=(.14, -.60, 1.34), rd=(.05, -.95, .38), lh=(.26, .34, 1.16), cape=(20, 14, 10, 16), _lin=1)),
    (.20, dict(rh=(.08, -.62, 1.36), rd=(-.10, -.92, .42), cape=(14, 14, 14, 10))),
    (.42, dict(GUARD)),
]
ATTACK3 = [
    (0, dict(GUARD, off=(-.02, 0, -.04), hips=(-6, -8, 0), spine=(-6, -4, 0), chest=(-8, -4, 0), head=(8, 14, 0), rh=(.16, -.20, 1.78), rd=(.10, .05, 1), ru=(-1, 0, .1),
             lh=(.14, .08, 1.70), ld=(.2, -.6, .8), cape=(4, 4, 4), lf=(.40, .17, .13, -8, 4), rf=(-.32, -.20, .14, 16, -30))),
    (.05, dict(off=(.10, 0, -.18), hips=(14, 0, 0), spine=(10, 0, 0), chest=(8, 0, 0), head=(-14, 4, 0), rh=(.56, -.10, 1.26), rd=(.94, 0, .34), ru=(-.3, 0, .95), lh=(.46, .10, 1.20), cape=(12, 8, 0), _lin=1)),
    (.095, dict(off=(.14, 0, -.27), hips=(22, 2, 0), spine=(12, 0, 0), chest=(10, 0, 0), head=(-26, 4, 0), rh=(.52, -.10, .86), rd=(.92, 0, -.38), ru=(.4, 0, .9), lh=(.42, .10, .84), lf=(.46, .17, .11, 0, 4), cape=(14, 14, 6), _lin=1)),
    (.24, dict(off=(.14, 0, -.28), cape=(4, 12, 14))),
    (.50, dict(GUARD)),
]
SPIN = [
    (0, dict(GUARD, off=(0, 0, -.16), hips=(6, 0, 0), chest=(4, 0, 0), head=(2, 20, 0), rh=(.20, -.60, 1.18), rd=(.30, -.95, .02), ru=(0, 0, 1), lh=(.05, .55, 1.15), cape=(34, 18, 10, 20), lf=(.22, .24, .11, 0, 12), rf=(-.22, -.24, .12, 6, -20), turn=(0,))),
    (.28, dict(turn=(360,), cape=(44, 26, 18, 26), _lin=1)),
    (.40, dict(GUARD, turn=(360,))),
]
CAST = [
    (0, dict(GUARD, off=(.03, 0, -.10), hips=(5, -30, 0), spine=(3, -10, 0), chest=(3, -14, 0), head=(2, 50, 0), lh=(.50, .16, 1.34), ld=(.3, -.5, .85), rh=(-.10, -.52, 1.02), rd=(-.2, -.7, -.5), cape=(16, 10, 8), **STANCE)),
    (.06, dict(off=(.07, 0, -.12), lh=(.56, .10, 1.40), cape=(22, 14, 10), _lin=1)),
    (.20, dict(lh=(.54, .11, 1.38))),
    (.38, dict(GUARD)),
]
HURT = [
    (0, dict(GUARD, off=(-.06, 0, -.10), hips=(-10, -10, 4), spine=(-8, 0, 0), chest=(-10, 10, 0), head=(-16, 6, 8), rh=(.20, -.54, 1.02), lh=(.26, .44, 1.20), cape=(-4, -6, -4))),
    (.22, dict(GUARD)),
]
DEATH = [
    (0, dict(GUARD, hips=(-8, -8, 0), chest=(-10, 0, 0), head=(-18, 0, 6), off=(-.05, 0, -.10))),
    (.26, dict(off=(.02, 0, -.46), hips=(6, 0, 4), spine=(14, 0, 0), chest=(12, 0, 0), head=(26, 0, 0), rh=(.30, -.40, .50), rd=(.8, -.5, -.12), lh=(.24, .34, .56), lf=(-.10, .18, .16, 40, 10), rf=(-.36, -.20, .16, 50, -10), cape=(-14, 6, 12))),
    (.44, dict(off=(.04, 0, -.50), rh=(.36, -.44, .42))),
    (.78, dict(off=(.30, .05, -.80), hips=(80, 6, 10), spine=(4, 0, 0), chest=(2, 0, 4), head=(-14, 24, 0), rh=(.78, -.50, .16), rd=(.75, -.66, 0), ru=(.6, .7, .1), lh=(.80, .40, .14), ld=(1, 0, 0),
                lf=(-.36, .20, .14, 80, 14), rf=(-.52, -.20, .14, 84, -14), cape=(-14, -4, 0), tab=(0, 0, 0))),
    (.90, dict(off=(.30, .05, -.81))),
]


def k_dash(t):
    w = math.sin(2 * math.pi * t)
    p = {k: np.array(v, float) for k, v in GUARD.items()}
    p.update({k: np.array(v, float) for k, v in dict(off=(.10, 0, -.28), hips=(30, -10, 0), spine=(12, 0, 0), chest=(8, 0, 0), head=(-34, 10, 0),
             rh=(-.18, -.46, .92), rd=(-.95, -.20, .08), ru=(0, 0, 1), lh=(-.06, .46, .94), ld=(-.4, 0, 1), lf=(.42, .13, .16, -6, 0), rf=(-.52, -.14, .30, 62, 0),
             cape=(4 + 4 * w, 7 + 7 * w, 5 - 9 * w), tab=(-10, 0, 0)).items()})
    return p


KNIGHT = {
    'idle': (2.0, True, k_idle), 'run': (.62, True, k_run), 'dash': (.16, True, k_dash),
    'attack1': (.42, False, ATTACK1), 'attack2': (.42, False, ATTACK2), 'attack3': (.50, False, ATTACK3), 'spin': (.40, False, SPIN),
    'cast': (.38, False, CAST), 'hurt': (.22, False, HURT), 'death': (.90, False, DEATH),
}

# ---------------------------------------------------------------- imp

IG = dict(off=(0, 0, -.03), hips=(0, 0, 0), spine=(4, 0, 0), chest=(4, 0, 0), neck=(-4, 0, 0), head=(-4, 0, 0), jaw=(5, 0, 0),
          la=(-24, 6, -14), ra=(-24, -6, 14), lfa=(-16, 0, 0), rfa=(-16, 0, 0), lhd=(8, 0, 0), rhd=(8, 0, 0),
          w1=(-8, 14), w2=(20, 0), tail=(0, 0), lf=(-.02, .19, .20, 0), rf=(-.20, -.19, .20, 0))


def imp_pose(s, p):
    loc = {b: euler(*p[b]) for b in ('hips', 'spine', 'chest', 'neck', 'head', 'jaw')}
    loc['uparm.L'], loc['uparm.R'] = euler(*p['la']), euler(*p['ra'])
    loc['forearm.L'], loc['forearm.R'] = euler(*p['lfa']), euler(*p['rfa'])
    loc['hand.L'], loc['hand.R'] = euler(*p['lhd']), euler(*p['rhd'])
    a, b = p['w1']; c, d = p['w2']
    loc['wing1.L'], loc['wing1.R'] = rot('z', a) @ rot('x', b), rot('z', -a) @ rot('x', -b)
    loc['wing2.L'], loc['wing2.R'] = rot('z', c) @ rot('x', d), rot('z', -c) @ rot('x', -d)
    lift, sway = p['tail']
    for i, b in enumerate(('tail1', 'tail2', 'tail3', 'tail4')):
        loc[b] = rot('z', sway * (.5 + .3 * i)) @ rot('y', lift * (1 + .2 * i))
    legs = {}
    for side, k in (('L', 'lf'), ('R', 'rf')):
        f = p[k]
        legs[side] = dict(foot=f[:3], pole=(1, .2 if side == 'L' else -.2, 0), q=rot('y', f[3]))
    return s.solve(loc, p['off'], {}, legs), p['off']


def i_idle(t):
    a = 2 * math.pi * t
    p = {k: np.array(v, float) for k, v in IG.items()}
    p['off'][2] += .015 * math.sin(2 * a)
    p['chest'][0] += 2.5 * math.sin(a)
    p['head'] += np.array([2 * math.sin(a), 6 * math.sin(a), 4 * math.sin(a + 1)])
    p['la'][0] += 6 * math.sin(a); p['ra'][0] += 6 * math.sin(a + 1)
    p['w1'] += np.array([0, 9 * math.sin(2 * a)]); p['w2'] += np.array([8 * math.sin(2 * a - .8), 0])
    p['tail'] = np.array([-5 + 4 * math.sin(a), 16 * math.sin(a)])
    return p


def i_run(t):
    a = 2 * math.pi * t
    p = {k: np.array(v, float) for k, v in IG.items()}
    def foot(q, y):
        c, s = math.cos(q), math.sin(q)
        return np.array([-.08 + .24 * c, y, .20 + .17 * max(0, -s), 24 * max(0, -s) + 10 * max(0, -c)])
    p['lf'], p['rf'] = foot(a, .15), foot(a + math.pi, -.15)
    p['off'] = np.array([0, 0, -.02 + .035 * math.cos(2 * a + .5)])
    p['hips'] = np.array([12, 6 * math.cos(a), 0]); p['chest'] = np.array([8, -9 * math.cos(a), 0]); p['head'] = np.array([-16, 5 * math.cos(a), 0])
    p['jaw'] = np.array([12, 0, 0])
    p['la'] = np.array([-52 + 26 * math.cos(a), 8, -12]); p['ra'] = np.array([-52 - 26 * math.cos(a), -8, 12])
    p['w1'] = np.array([-14, 20 + 20 * math.sin(2 * a)]); p['w2'] = np.array([26 + 12 * math.sin(2 * a - .9), 0])
    p['tail'] = np.array([14 + 5 * math.sin(2 * a), 14 * math.sin(a)])
    return p


# Windup is 0.42 s in game code, then a 0.22 s lunge. The clip runs 0.70 s from the start of the windup.
IMP_ATTACK = [
    (0, dict(IG)),
    (.16, dict(off=(-.12, 0, -.16), hips=(-6, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), head=(-14, 0, 0), jaw=(18, 0, 0), la=(30, 20, -40), ra=(30, -20, 40), lfa=(-50, 0, 0), rfa=(-50, 0, 0), w1=(-20, 46), w2=(-6, 0), tail=(-12, 0), lf=(.04, .20, .20, 0), rf=(-.22, -.20, .20, 0))),
    (.40, dict(off=(-.17, 0, -.21), la=(40, 24, -46), ra=(40, -24, 46), w1=(-24, 54))),
    (.46, dict(off=(.14, 0, .02), hips=(32, 0, 0), spine=(10, 0, 0), chest=(4, 0, 0), head=(-38, 0, 0), jaw=(30, 0, 0), la=(-92, 4, -6), ra=(-92, -4, 6), lfa=(-4, 0, 0), rfa=(-4, 0, 0), w1=(18, -14), w2=(40, 0), tail=(26, 0), lf=(-.24, .16, .28, 40), rf=(-.38, -.16, .26, 46), _lin=1)),
    (.62, dict(off=(.16, 0, 0), la=(-70, -6, 4), ra=(-70, 6, -4), w1=(24, -6))),
    (.70, dict(IG)),
]
IMP_HURT = [(0, dict(IG, off=(-.10, 0, -.06), hips=(-14, 8, 0), chest=(-12, 10, 0), head=(-22, 14, 10), jaw=(24, 0, 0), la=(-60, 30, -40), ra=(-40, -30, 40), w1=(-10, 40), tail=(18, 10))), (.20, dict(IG))]
IMP_DEATH = [
    (0, dict(IG, off=(-.06, 0, .04), hips=(-20, 0, 0), chest=(-14, 0, 0), head=(-24, 0, 0), jaw=(30, 0, 0), la=(-90, 30, -50), ra=(-90, -30, 50), w1=(-10, 50))),
    (.22, dict(off=(-.24, 0, -.10), hips=(-52, 6, 0), lf=(.14, .20, .30, -40), rf=(.02, -.20, .26, -30), w1=(0, 30))),
    (.46, dict(off=(-.36, 0, -.50), hips=(-88, 10, 0), spine=(-2, 0, 0), chest=(-2, 0, 0), neck=(6, 0, 0), head=(10, 20, 0), jaw=(16, 0, 0), la=(-60, 50, -60), ra=(-70, -40, 60), lf=(.20, .24, .30, -60), rf=(.12, -.22, .20, -50), w1=(30, -10), w2=(30, 0), tail=(-24, 10))),
    (.55, dict(off=(-.36, 0, -.52))),
]
IMP = {'idle': (1.3, True, i_idle), 'run': (.56, True, i_run), 'attack': (.70, False, IMP_ATTACK), 'hurt': (.20, False, IMP_HURT), 'death': (.55, False, IMP_DEATH)}

PIKE, FISTS = foeclips.knight_sets(sys.modules[__name__])
SETS = {'knight': (knight.BONES, KNIGHT, knight_pose), 'imp': (imp.BONES, IMP, imp_pose), 'knight_pike': (knight.BONES, PIKE, knight_pose), 'knight_fists': (knight.BONES, FISTS, knight_pose)}
for _n, (_b, _f) in {**foes.MODELS, **bosses.MODELS}.items():
    if _n not in SETS:
        SETS[_n] = (_b, getattr(foeclips, _n.upper()), foeclips.pose)

for _n, _c in (('hound', 'HOUND'), ('ashmaw', 'HOUND'), ('slagcaster', 'SLAG'), ('crawler', 'CRAWL'), ('warden', 'WARDEN'), ('morrow', 'WARDEN'), ('stalker', 'STALK'), ('gloomeye', 'EYE'), ('nhal', 'EYE')):
    SETS[_n] = (foes2.MODELS[_n][0], getattr(foeclips2, _c), foeclips.pose)


def poses(name, clip):
    bones, clips, fn = SETS[name]
    s = Solver(bones)
    dur, loop, src = clips[clip]
    n = max(2, round(dur * FPS) + (0 if loop else 1))
    if dur < .3 and loop:
        n = 6
    for i in range(n):
        u = i / n if loop else i / (n - 1)
        p = src(u) if callable(src) else sample(src, u * dur)
        yield fn(s, p)


def export(name, outdir):
    bones, clips, _ = SETS[name]
    joints = list(bones)
    out = {'joints': joints, 'root': 'hips', 'clips': {}}
    for c, (dur, loop, _s) in clips.items():
        R, O, prev = [], [], {}
        n = 0
        for pose, off in poses(name, c):
            n += 1
            for j in joints:
                q = pose[j].normalized()
                if j in prev and prev[j].dot(q) < 0:
                    q = -q
                prev[j] = q
                R += [round(x, 4) for x in (q.x, q.z, -q.y, q.w)]
            O += [round(float(x), 4) for x in (off[0], off[2], -off[1])]
        out['clips'][c] = dict(frames=n, duration=dur, loop=loop, rot=R, off=O)
    p = os.path.join(outdir, name + '.anim.json')
    json.dump(out, open(p, 'w'), separators=(',', ':'))
    print(p, os.path.getsize(p) // 1024, 'KB')


if __name__ == '__main__':
    for n in sys.argv[2:] or SETS:
        export(n, sys.argv[1])
