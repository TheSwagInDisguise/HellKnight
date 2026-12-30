"""Imp: a hunched, bat-winged ember demon with a spade tail and too many teeth."""
import math
import numpy as np
from lib import *

BONES = {
    'hips': (None, (-.10, 0, .66)),
    'spine': ('hips', (-.04, 0, .80)),
    'chest': ('spine', (.07, 0, .98)),
    'neck': ('chest', (.18, 0, 1.12)),
    'head': ('neck', (.24, 0, 1.18)),
    'jaw': ('head', (.27, 0, 1.13)),
    'tail1': ('hips', (-.22, 0, .66)),
    'tail2': ('tail1', (-.42, 0, .55)),
    'tail3': ('tail2', (-.60, 0, .47)),
    'tail4': ('tail3', (-.78, 0, .52)),
}
for s, y in (('.L', 1), ('.R', -1)):
    BONES.update({
        'uparm' + s: ('chest', (.11, .20 * y, 1.02)),
        'forearm' + s: ('uparm' + s, (.06, .30 * y, .80)),
        'hand' + s: ('forearm' + s, (.20, .32 * y, .60)),
        'thigh' + s: ('hips', (-.08, .115 * y, .64)),
        'shin' + s: ('thigh' + s, (.07, .165 * y, .42)),
        'foot' + s: ('shin' + s, (-.10, .165 * y, .20)),
        'wing1' + s: ('chest', (-.04, .10 * y, 1.10)),
        'wing2' + s: ('wing1' + s, (-.22, .40 * y, 1.40)),
    })
P = {k: np.array(v[1]) for k, v in BONES.items()}


def near(*names, power=5):
    """Smooth skinning: each vertex follows the closest bone segments (head to given end point)."""
    segs = [(n, P[a], np.asarray(b)) for n, a, b in names]
    def f(v):
        out = {}
        for n, a, b in segs:
            ab = b - a
            t = min(1, max(0, np.dot(v - a, ab) / max(1e-9, np.dot(ab, ab))))
            out[n] = out.get(n, 0) + 1 / (np.linalg.norm(v - a - ab * t) + .02) ** power
        s = sum(out.values())
        r = {k: x / s for k, x in out.items() if x / s > .04}
        s = sum(r.values())
        return {k: x / s for k, x in r.items()}
    return f


def build():
    m = Mesh(5)
    core = near(('hips', 'hips', P['spine']), ('spine', 'spine', P['chest']), ('chest', 'chest', P['neck']), ('neck', 'neck', P['head']))
    # Torso: pot belly, ridged back, hunched shoulders
    path = [(-.17, .11, .12), (-.12, .155, .15), (-.06, .165, .175), (.0, .16, .175), (.06, .165, .20), (.12, .145, .185), (.18, .095, .10), (.24, .08, .085)]
    zc = [.62, .67, .76, .86, .96, 1.05, 1.12, 1.17]
    pts = [v3(x, 0, z) for (x, _, _), z in zip(path, zc)]
    m.tube(pts, [p[2] for p in path], 'charred', core, seg=18, flat=.92)
    # Belly plates
    for i, (x, z, r) in enumerate(((.055, .68, .10), (.105, .755, .125), (.150, .835, .13), (.195, .915, .125), (.225, .99, .10))):
        m.ball((x - .030, 0, z), (.055, r * .80, .046), 'embercrack', core, seg=14, rows=7)
    for s in (1, -1):       # ribs, shoulder blades, chest
        for i in range(4):
            a = .5 + .0 * i
            z = .80 + .065 * i
            m.tube([v3(-.02 + .055 * i + .150 * math.sin(b - .9), s * .152 * math.cos(b - .9) * (1 + .05 * i), z - .05 * math.sin(b)) for b in np.linspace(0, 1.9, 6)], [.012, .017, .018, .017, .014, .010], 'charred', core, seg=7)
        m.ball((.165, s * .080, 1.01), (.070, .085, .062), 'charred', core)
        m.ball((-.03, s * .115, 1.04), (.075, .070, .090), 'charred', core)
    for i, (x, z) in enumerate(((-.27, .70), (-.225, .80), (-.17, .90), (-.115, 1.0), (-.045, 1.10), (.05, 1.19))):
        d = unit(v3(-.7, 0, .55))
        q = v3(x, 0, z) + v3(.035, 0, -.02)
        m.tube([q, q + d * .05, q + d * .10 + v3(-.015, 0, 0)], [.034, .020, .003], 'horn', core, seg=8)
    # Head: wide skull, heavy brow, muzzle
    h = P['head']
    m.ball(h + v3(.075, 0, .085), (.165, .165, .145), 'charred', 'head', seg=20, rows=12)
    m.ball(h + v3(.175, 0, .035), (.105, .118, .070), 'charred', 'head', seg=16, rows=8)
    m.ball(h + v3(.272, 0, .068), (.026, .042, .024), 'horn', 'head', seg=10, rows=6)
    m.tube([h + v3(.13, .145, .10), h + v3(.205, .085, .125), h + v3(.232, 0, .098), h + v3(.205, -.085, .125), h + v3(.13, -.145, .10)], [.022, .034, .030, .034, .022], 'charred', 'head', seg=10)
    m.ball(h + v3(.155, 0, -.045), (.112, .108, .036), 'charred', 'jaw', seg=16, rows=6)
    m.ball(h + v3(.17, 0, -.012), (.098, .098, .024), 'mortar', 'head', seg=14, rows=5)
    for i in range(9):
        a = math.radians(-76 + 19 * i)
        q = h + v3(.170 + .100 * math.cos(a), .104 * math.sin(a), .004)
        L = .050 if i in (2, 6) else .034
        m.tube([q, q + v3(.004, 0, -L)], [.0125, .0025], 'bone', 'head', seg=6)
        if i < 8:
            a += math.radians(9)
            q = h + v3(.160 + .100 * math.cos(a), .100 * math.sin(a), -.028)
            m.tube([q, q + v3(.004, 0, .030)], [.010, .002], 'bone', 'jaw', seg=6)
    a0, f0 = m.mark()
    s, y = '.L', 1
    m.ball(h + v3(.192, .076, .082), (.030, .034, .026), 'eyeglow', 'head', seg=12, rows=7)
    m.tube([h + v3(.06, .10, .19), h + v3(.055, .135, .27), h + v3(.01, .155, .36), h + v3(-.06, .145, .43), h + v3(-.10, .115, .47)], [.040, .034, .025, .013, .003], 'horn', 'head', seg=12)
    # ears
    g = []
    for i in range(6):
        t = i / 5
        c = h + v3(.02 - .10 * t, .150 + .16 * t, .085 + .08 * t)
        w = .055 * math.sin(math.pi * (.22 + .78 * t)) + .002
        g.append([c + v3(0, .012 * abs(k) , k * w) for k in (-1, -.5, 0, .5, 1)])
    m.shell(g, .010, 'charred', 'head')
    # Arm with long claws
    U, F, H = P['uparm.L'], P['forearm.L'], P['hand.L']
    aw = near(('chest', 'chest', U), ('uparm.L', 'uparm.L', F), ('forearm.L', 'forearm.L', H), ('hand.L', 'hand.L', H + v3(.08, 0, -.05)))
    m.ball(U + v3(0, .025, -.005), (.078, .062, .080), 'charred', aw)
    m.ball((U + F) / 2 + v3(.035, .01, 0), (.042, .044, .070), 'charred', aw)
    m.ball(F * .7 + H * .3 + v3(.0, .025, .0), (.052, .040, .048), 'charred', aw)
    m.tube([U + v3(-.01, -.05, 0), U + v3(0, .02, -.02), (U + F) / 2 + v3(-.01, .01, 0), F, (F + H) / 2 + v3(0, .01, -.005), H], [.080, .078, .054, .042, .050, .032], 'charred', aw, seg=12)
    m.ball(H + v3(.03, 0, -.03), (.050, .046, .040), 'charred', 'hand.L', seg=10, rows=6)
    for k in (-1, 0, 1):
        q = H + v3(.055, .032 * k, -.045)
        d = unit(v3(.8, .25 * k, -.55))
        m.tube([q, q + d * .05, q + d * .085 + v3(0, 0, -.018)], [.018, .016, .013], 'charred', 'hand.L', seg=7)
        e = q + d * .09 + v3(0, 0, -.02)
        m.tube([e, e + v3(.035, .006 * k, -.035), e + v3(.040, .006 * k, -.080)], [.015, .010, .002], 'horn', 'hand.L', seg=7)
    m.tube([F + v3(-.02, .02, 0), F + v3(-.085, .035, .02)], [.024, .003], 'horn', {'uparm.L': .5, 'forearm.L': .5}, seg=7)
    # Digitigrade leg
    T, K, A = P['thigh.L'], P['shin.L'], P['foot.L']
    lw = near(('hips', 'hips', T), ('thigh.L', 'thigh.L', K), ('shin.L', 'shin.L', A), ('foot.L', 'foot.L', A + v3(.04, 0, -.15)))
    m.ball(T + v3(.045, .03, -.09), (.080, .070, .110), 'charred', lw)
    m.ball((K + A) / 2 + v3(-.035, 0, .035), (.040, .042, .065), 'charred', lw)
    m.tube([T + v3(-.01, -.04, .03), T + v3(.03, .015, -.06), K, (K + A) / 2, A, A + v3(.05, 0, -.13)], [.115, .100, .062, .044, .036, .038], 'charred', lw, seg=12)
    m.ball(A + v3(.085, 0, -.160), (.070, .052, .036), 'charred', 'foot.L', seg=10, rows=6)
    for k in (-1, 0, 1):
        q = A + v3(.125, .034 * k, -.160)
        m.tube([q, q + v3(.050, .014 * k, .002), q + v3(.095, .020 * k, -.026)], [.024, .018, .003], 'horn', 'foot.L', seg=7)
    # Wing: arm bones plus a scalloped membrane
    S, E = P['wing1.L'], P['wing2.L']
    ww = near(('chest', 'chest', S), ('wing1.L', 'wing1.L', E), ('wing2.L', 'wing2.L', E + v3(-.45, .45, -.12)), power=4)
    m.tube([S + v3(.02, -.03, -.05), (S + E) / 2 + v3(-.01, -.02, .02), E], [.044, .032, .028], 'charred', ww, seg=10)
    m.tube([E, E + v3(.06, .02, .085)], [.022, .003], 'horn', 'wing2.L', seg=7)
    tips = [E + v3(-.28, .62, .10), E + v3(-.52, .50, -.22), E + v3(-.56, .22, -.52), E + v3(-.40, -.06, -.70)]
    fingers = []
    for tip in tips:
        mid = (E + tip) / 2 + unit(v3(-.3, .2, 1)) * .07
        c = [E, (E + mid) / 2 + v3(0, 0, .02), mid, (mid + tip) / 2 + v3(0, 0, .015), tip]
        m.tube(c, [.024, .019, .015, .011, .003], 'charred', ww, seg=7)
        fingers.append(c)
    base = [S + v3(-.02, -.02, -.02), S + v3(-.08, -.02, -.11), S + v3(-.14, -.03, -.20), S + v3(-.18, -.04, -.29), S + v3(-.20, -.05, -.38)]
    lead = [E, (S * .25 + E * .75), (S + E) / 2, (S * .75 + E * .25), S]
    def at(c, t):
        x = t * (len(c) - 1)
        i = min(len(c) - 2, int(x))
        return c[i] + (c[i + 1] - c[i]) * (x - i)
    fans = list(zip(fingers, fingers[1:])) + [(fingers[-1], [E, E * .7 + base[2] * .3, E * .45 + base[3] * .55, E * .2 + base[4] * .8, base[4]])]
    for A1, B1 in fans:
        g = []
        for i in range(8):
            t = .03 + .97 * i / 7
            a, b = at(A1, t), at(B1, t)
            row = []
            for j in range(7):
                u = j / 6
                pull = 4 * u * (1 - u)
                q = a * (1 - u) + b * u
                q = q + (E - q) * (.20 * pull * t * t) + v3(0, 0, -.035 * pull * t)
                row.append(q)
            g.append(row)
        m.shell(g, .008, 'wing', ww)
    g = [[E * (1 - u) + S * u * 1.0 for u in np.linspace(0, 1, 6)],
         [(E * .7 + base[2] * .3) * (1 - u) + (S * .6 + base[1] * .4) * u for u in np.linspace(0, 1, 6)],
         [(E * .4 + base[3] * .6) * (1 - u) + base[2] * u for u in np.linspace(0, 1, 6)],
         [base[4] * (1 - u) + base[4] * u + v3(0, -.004 * u, .004 * u) for u in np.linspace(0, 1, 6)]]
    m.shell(g, .008, 'wing', ww)
    m.mirror(a0, f0)
    # Tail with spade
    tw = near(('hips', 'hips', P['tail1']), ('tail1', 'tail1', P['tail2']), ('tail2', 'tail2', P['tail3']), ('tail3', 'tail3', P['tail4']), ('tail4', 'tail4', P['tail4'] + v3(-.15, 0, .12)))
    m.tube([P['hips'] + v3(-.04, 0, -.01), P['tail1'], (P['tail1'] + P['tail2']) / 2, P['tail2'], P['tail3'], P['tail4'], P['tail4'] + v3(-.10, 0, .07)],
           [.075, .062, .050, .040, .031, .024, .018], 'charred', tw, seg=10)
    q, d = P['tail4'] + v3(-.09, 0, .065), unit(v3(-.75, 0, .6))
    n = v3(0, 1, 0)
    V = [q, q + d * .05 + n * .085 - d * .035, q + d * .12 + n * .055, q + d * .22, q + d * .12 - n * .055, q + d * .05 - n * .085 - d * .035]
    up = np.cross(d, n)
    V += [q + d * .07 + up * .026, q + d * .07 - up * .026]
    F = [[i, (i + 1) % 6, 6] for i in range(6)] + [[(i + 1) % 6, i, 7] for i in range(6)]
    m.add(V, F, 'redcloth', 'tail4', smooth=False)
    m.fuse('charred', 8200, voxel=.0115, soften=3, relief=.011, scale=11)
    def soot(v):
        out = max(smoothstep(.24, .42, abs(v[1])) if v[0] > -.05 and v[2] < 1.0 else 0, 1 - smoothstep(.10, .48, v[2]))
        wing = smoothstep(.25, .75, abs(v[1])) * .75 if v[0] < -.2 and v[2] > .7 else 0
        return max(out * .95, wing, smoothstep(.3, .75, -v[0]) * .9 if abs(v[1]) < .12 else 0)
    m.soot = soot
    return m


if __name__ == '__main__':
    import sys
    out = sys.argv[1]
    reset()
    ob = build().object('imp')
    print('TRIS', tris(ob))
    for i, (loc, tgt) in enumerate((((2.6, 1.7, 1.7), (-.1, 0, .85)), ((-2.3, -2.3, 2.5), (-.1, 0, .85)))):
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
        render(f'{out}/imp_{i}.png', 20)
