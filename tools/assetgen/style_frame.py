"""Style check: knight, imps and a corner of the Cinder Halls, seen through the in-game camera."""
import sys, math, random
from lib import *
import knight, imp, cinder
from rigpose import *

out = sys.argv[1]
q = sys.argv[2] if len(sys.argv) > 2 else 'low'
sc = reset()
rng = random.Random(4)
cache = {}


def put(key, make, loc=(0, 0, 0), yaw=0, scale=1):
    if key not in cache:
        cache[key] = make().object(key)
        o = cache[key]
    else:
        o = cache[key].copy()
        bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(yaw))
    o.scale = (scale,) * 3
    return o


C, R = 14, 12                       # room cells, back walls at +x and +y
x1, y1 = 5.12, 5.12
x0, y0 = x1 - C * CELL, y1 - R * CELL
ctr = lambda c, r: (x0 + (c + .5) * CELL, y0 + (r + .5) * CELL)
pool = [(8, 3), (9, 3), (9, 4), (8, 4), (10, 4)]
pool_xy = {ctr(*p) for p in pool}
for i in range(C // 2):
    for j in range(R // 2):
        cells = [(2 * i + a, 2 * j + b) for a in (0, 1) for b in (0, 1)]
        if any(c in pool for c in cells):
            for c in cells:
                if c not in pool:
                    v = rng.randrange(2)
                    put(f'cell{v}', lambda v=v: cinder.floor(27 + v, CELL), (*ctr(*c), 0), rng.choice((0, 90, 180, 270)))
            continue
        v = rng.randrange(4)
        put(f'floor{v}', lambda v=v: cinder.floor(21 + v), (x0 + (i + .5) * 2.56, y0 + (j + .5) * 2.56, 0), rng.choice((0, 90, 180, 270)))
# the lava pool cuts through the slabs
lava_ob = cinder.lava(pool_xy).object('lava')
def wall_kind(k):
    return 'pilaster' if k % 4 == 3 else ('arch' if k % 4 == 1 else 'plain')
torches = []
for side, n in (('y', C), ('x', R)):
    for k in range(n):
        kd = wall_kind(k)
        v = k % 2 if kd == 'plain' else 0
        loc, yaw = ((ctr(k, 0)[0], y1, 0), 0) if side == 'y' else ((x1, ctr(0, k)[1], 0), -90)
        put(f'wall_{kd}{v}', lambda kd=kd, v=v: cinder.wall(31 + v + len(kd), kd), loc, yaw)
        if k % 4 == 0 or k % 4 == 2 and side == 'x' and k > 8:
            put('sconce', cinder.sconce, loc, yaw)
            f = v3(loc[0], loc[1], 2.02) + (v3(0, -.24, 0) if side == 'y' else v3(-.24, 0, 0))
            put('flame', cinder.flame, f, 40 * k)
            torches.append(f)
for c, r in ((9, 8), (4, 9), (3, 4)):
    put('pillar', cinder.pillar, (*ctr(c, r), 0))
put('block', cinder.block, (*ctr(11, 6), 0)); put('block', cinder.block, (*ctr(12, 6), 0), 90)
bz = ctr(6, 9)
put('brazier', cinder.brazier, (*bz, 0))
put('bigflame', lambda: cinder.flame(.72, .20), (*bz, 1.14))
put('urn', cinder.urn, (*ctr(11, 9), 0)); put('urn', cinder.urn, (ctr(11, 9)[0] + .5, ctr(11, 9)[1] - .45, 0), 70, .85)
put('candles', cinder.candles, (*ctr(13, 11), 0))
put('bones', cinder.bones, (*ctr(12, 3), 0)); put('rubble', cinder.rubble, (*ctr(7, 10), 0))
put('rubble', cinder.rubble, (*ctr(12, 8), 0), 120, .8)


def character(mod, name, loc, ang, local, arms={}, legs={}, offset=(0, 0, 0)):
    ob = mod.build().object(name) if name not in cache else cache[name].copy()
    if name not in cache:
        cache[name] = ob
    else:
        ob.modifiers.clear()
        bpy.context.collection.objects.link(ob)
    rig = make_rig(mod.BONES, name + '_rig')
    ob.parent = None
    bind(ob, rig)
    s = Solver(mod.BONES)
    if mod is knight:
        s.restpole = {'uparm': v3(-1, 0, 0), 'thigh': v3(1, 0, 0)}
    pose = s.solve(local, offset, arms, legs)
    apply_pose(rig, pose, offset)
    rig.location = (*loc, 0)
    rig.rotation_euler = (0, 0, math.radians(ang))
    return rig

kpos = ctr(6, 6)
blade_q = lambda d, up: frame_quat((1, 0, 0), (0, 0, 1), d, up)
character(knight, 'knight', kpos, 8,
          {'hips': euler(6, -14), 'spine': euler(5, -8), 'chest': euler(3, -10), 'head': euler(4, 26), 'cape1': euler(16), 'cape2': euler(14), 'cape3': euler(10), 'tabard': euler(-12, 0, 6)},
          arms={'R': dict(hand=(.28, -.52, 1.22), pole=(-.6, -1, -.5), q=blade_q((.72, -.35, .60), (-.5, 0, .8))),
                'L': dict(hand=(.36, .30, 1.10), pole=(-.6, 1, -.5), q=blade_q((.2, -1, .15), (.2, 0, 1)))},
          legs={'L': dict(foot=(.34, .20, .11), q=rot('z', 10)), 'R': dict(foot=(-.36, -.20, .13), q=rot('z', -28) @ rot('y', 8))}, offset=(-.02, 0, -.13))
for (c, r), ang, k in (((9.0, 6.6), 200, 0), ((5.4, 3.0), 100, 1), ((3.6, 6.9), -20, 2)):
    character(imp, 'imp', (x0 + (c + .5) * CELL, y0 + (r + .5) * CELL), ang,
              {'spine': euler(8), 'chest': euler(6, 8 * (k - 1)), 'neck': euler(-6), 'head': euler(-10, -8 * (k - 1)), 'jaw': euler(16 if k != 2 else 4),
               'uparm.L': euler(-50, 10, -14), 'uparm.R': euler(-38 if k else -80, -10, 14), 'forearm.L': euler(-20), 'forearm.R': euler(-25),
               'thigh.L': euler(-16), 'thigh.R': euler(14), 'shin.L': euler(8), 'shin.R': euler(-8), 'foot.L': euler(8), 'foot.R': euler(-6),
               'wing1.L': rot('z', -10) @ rot('x', 10 + 12 * k), 'wing1.R': rot('z', 10) @ rot('x', -10 - 12 * k), 'wing2.L': rot('z', 24), 'wing2.R': rot('z', -24),
               'tail1': euler(-10, 14), 'tail2': euler(-8, 16), 'tail3': euler(12, 12), 'tail4': euler(14)})

# Lighting: one cool key with shadows, warm local lights, dim violet-brown ambient.
world(0x5a4a50, .5)
key = light('SUN', (0, 0, 9), 0xd0d4ff, 2.6, angle=math.radians(3))
key.rotation_euler = Vector((.35, .75, -1)).to_track_quat('-Z', 'Y').to_euler()
key.rotation_euler = Vector((.9, .15, -1.05)).to_track_quat('-Z', 'Y').to_euler()
for t in torches:
    light('POINT', t + v3(-.15 if t[0] > 4.6 else 0, -.15 if t[1] > 4.6 else 0, .3), 0xff7a2c, 95, shadow_soft_size=.15)
light('POINT', (*bz, 1.9), 0xff8a3a, 260, shadow_soft_size=.25)
for p in list(pool_xy)[::2]:
    light('POINT', (*p, .5), 0xff5a14, 45, shadow_soft_size=.5)
light('POINT', (kpos[0] - 1.2, kpos[1] - 2.2, 3.4), 0xffe0bc, 170, shadow_soft_size=.8)

for o in [o for o in bpy.data.objects if o.name.endswith('_rig') or '_rig.' in o.name]:
    light('SPOT', o.location + Vector((.9, .9, 3.0)), 0xffb48a, 120, spot_size=math.radians(42), spot_blend=1, shadow_soft_size=.3).rotation_euler = Vector((-.3, -.3, -1)).to_track_quat('-Z', 'Y').to_euler()
zoom = q == 'close'
cam = game_camera((kpos[0] + (0 if zoom else .55), kpos[1] + (0 if zoom else .55), 1.0 if zoom else .6), 230 if zoom else 545, res=(1280, 592) if q == 'low' else (1688, 780))
sc.cycles.max_bounces = 4
render(f'{out}/style_{q}.png', 24 if q == 'low' else 64)
