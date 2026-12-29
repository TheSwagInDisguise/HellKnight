"""Portraits of those who speak: python patrons.py outdir names... [--w 512] [--s 48]
Busts face +X, head centred on the origin. Rendered with a clear background, straight into the game's Sprites."""
import sys, math
import numpy as np
from lib import *

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
g = lambda x, c, w: np.exp(-((x - c) / w) ** 2)


def face(m, mat, c=(0, 0, 0), eyes='mortar', k=1.0, stern=0.0, shut=False):
    """A carved mask: brow, sockets, nose, cheekbones, mouth and chin pushed out of an egg."""
    c = np.asarray(c, float)
    G = []
    for v in np.linspace(.97, -.98, 90):
        row = []
        for a in np.linspace(-1.5, 1.5, 81):
            r = math.sqrt(max(0, 1 - abs(v) ** 2.3))
            ry = .086 * r * (1 - .30 * max(0, -v) ** 1.6)
            y = ry * math.sin(a); s = abs(y)
            x = .100 * r * math.cos(a) ** .85 if math.cos(a) > 0 else 0
            n = smoothstep(.20, -.20, v) * (1 if v > -.24 else math.exp(-((v + .24) / .045) ** 2))
            x += .034 * n * math.exp(-(y / (.0095 + .006 * n)) ** 2)
            x += .012 * g(v, .27 - stern * .9 * (.05 - s), .065) * math.exp(-(y / .066) ** 4)
            x -= .026 * g(s, .034, .019) * g(v, .115, .082)
            x += .009 * g(s, .050, .020) * g(v, -.10, .11)
            x -= .006 * g(s, .040, .016) * g(v, -.42, .16)
            w = math.exp(-(y / .024) ** 2)
            x += (.010 * g(v, -.450, .034) + .011 * g(v, -.545, .036) - .008 * g(v, -.497, .014)) * w
            x += .012 * g(v, -.82, .10) * math.exp(-(y / .024) ** 2)
            row.append(c + k * v3(x, y, .140 * v))
        G.append(row)
    m.shell(G, .008 * k, mat)
    for s in (1, -1):
        q = c + k * v3(.064, s * .034, .016)
        if shut:
            m.ball(q, (.020 * k, .021 * k, .017 * k), mat, seg=18, rows=12)
            m.tube([q + k * v3(.010, d, -.010 - .004 * math.cos(d * 80)) for d in np.linspace(-.019, .019, 9)], .0016 * k, 'mortar', seg=5)
        else:
            m.ball(q, (.016 * k, .019 * k, .012 * k), 'mortar', seg=16, rows=10)
            m.ball(q + k * v3(.012, 0, 0), (.007 * k, .012 * k, .0065 * k), eyes, seg=12, rows=8)


def drape(m, prof, mat, trim=None, folds=.05, freq=9, a0=0, a1=360, seg=90, thick=.010, tear=0.0):
    """Cloth hung round the figure: (z, rx, ry, dx) rows with folds that deepen downward."""
    out = []
    for i, (z, rx, ry, dx) in enumerate(prof):
        t = i / (len(prof) - 1)
        row = []
        for j, a in enumerate(np.radians(np.linspace(a0, a1, seg, endpoint=a1 - a0 < 360))):
            f = 1 + folds * t * (math.sin(a * freq + 2.2 * t) + .5 * math.sin(a * freq * 2.3 + 1))
            row.append(v3(dx + rx * f * math.cos(a), ry * f * math.sin(a), z - (tear * (j * 7 % 5) / 5 if i == len(prof) - 1 else 0)))
        out.append(row)
    m.shell(out, thick, mat, trim=trim, trim_r=.006, closed=a1 - a0 >= 360)


SHOULDER = [(-.16, .075, .085, -.02), (-.22, .11, .16, -.02), (-.28, .15, .27, -.02), (-.38, .19, .34, -.02), (-.52, .22, .37, -.02), (-.72, .24, .40, -.02)]


def stole(m, mat, trim, w=.030, y0=.075):
    for s in (1, -1):
        P = [(-.185, .070), (-.23, .112), (-.29, .152), (-.38, .180), (-.50, .204), (-.66, .216)]
        G = [[v3(x + .012 - .35 * (s * y0 * (1 + .5 * i / 5) + d) ** 2, s * y0 * (1 + .5 * i / 5) + d, z) for d in np.linspace(-w, w, 5)] for i, (z, x) in enumerate(P)]
        m.shell(G, .006, mat, trim=trim, trim_r=.0045)


def neck(m, mat):
    m.tube([(-.02, 0, -.06), (-.015, 0, -.15), (-.02, 0, -.26)], [.052, .050, .085], mat, seg=20)


def spike(m, q, d, r, L, mat, bend=0, seg=7):
    q, d = np.asarray(q, float), unit(np.asarray(d, float))
    m.tube([q, q + d * L * .5 + v3(0, 0, bend * .4), q + d * L + v3(0, 0, bend)], [r, r * .62, .002], mat, seg=seg)


def ignar():
    m = Mesh(1); R = m.rng
    neck(m, 'cinderhide'); face(m, 'cinderhide', eyes='emberglow', stern=1.0)
    m.ball((-.02, 0, .03), (.105, .092, .130), 'cinderhide', seg=24, rows=14)
    drape(m, SHOULDER, 'blackiron', 'gold', folds=.01)
    # A crown of upright blades, and a mane and beard of fire
    m.loft([((-.012, 0, z), X, Y, .112 + d, .100 + d, 2) for z, d in ((.066, 0), (.070, .010), (.092, .012), (.097, 0))], 'gold', seg=36)
    for i in range(11):
        a = 2 * math.pi * i / 11
        L = .20 if i == 0 else (.15 if i % 2 == 0 else .10)
        q = v3(-.012 + .118 * math.cos(a), .106 * math.sin(a), .090)
        spike(m, q, (.25 * math.cos(a), .25 * math.sin(a), 1), .017, L, 'gold', seg=4)
    for i in range(46):
        a = math.radians(70 + 220 * R.random()); h = R.random()
        q = v3(-.02 + .10 * math.cos(a), .092 * math.sin(a), .07 - .13 * h)
        d = v3(math.cos(a) - .4, 1.1 * math.sin(a), .7 - .9 * h)
        spike(m, q, d, .020, .10 + .10 * R.random(), 'emberglow' if i % 3 == 0 else 'cinderhide', .05)
    for i in range(34):
        y = -.065 + .13 * R.random()
        q = v3(.075 - 6 * y * y, y, -.085 - .02 * R.random())
        spike(m, q, (.35, y * 5, -1), .015, .08 + .11 * R.random() * (1 - abs(y) * 8), 'emberglow' if i % 3 == 0 else 'cinderhide', -.01)
    for s in (1, -1):
        for r, z in ((.155, -.275), (.142, -.235)):
            G = [[v3(-.02 + r * math.cos(e) * math.sin(a), s * (.20 + r * math.cos(e) * math.cos(a)), z + .75 * r * math.sin(e)) for a in np.linspace(-1.8, 1.8, 21)] for e in np.linspace(-.4, 1.4, 9)]
            m.shell(G, .012, 'blackiron', trim='gold', trim_r=.007)
        for k in range(3):
            spike(m, (-.10 + .08 * k, s * .25, -.15), (-.1 + .1 * k, s * .8, 1), .026, .15, 'horn')
    m.ball((.160, 0, -.335), (.016, .024, .030), 'emberglow', seg=16, rows=10)
    m.ring_cord([(.166, .032 * math.cos(a), -.335 + .039 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)], .009, 'gold')
    return m, (0xffd0a0, 0xff5a12, 0xff3a08)


def sereth():
    m = Mesh(2); R = m.rng
    neck(m, 'palecold'); face(m, 'palecold', eyes='frostglow')
    m.ball((-.02, 0, .02), (.100, .088, .130), 'mortar', seg=24, rows=14)
    drape(m, SHOULDER, 'frostcloth', 'silver', folds=.03)
    stole(m, 'nightcloth', 'silver')
    # Widow's veil thrown back over a crown of ice
    drape(m, [(.165, .02, .02, -.04), (.155, .085, .080, -.035), (.110, .125, .112, -.03), (.03, .140, .125, -.03), (-.08, .150, .140, -.035), (-.20, .185, .215, -.05), (-.36, .235, .32, -.06), (-.60, .27, .38, -.06)], 'frostcloth', 'silver', folds=.05, freq=11, a0=52, a1=308, thick=.006)
    for i in range(13):
        a = math.radians(-84 + 14 * i)
        L = .24 - .10 * abs(i - 6) / 6 if i % 2 == 0 else .10
        q = v3(-.02 + .118 * math.cos(a), .110 * math.sin(a), .095)
        spike(m, q, (.35 * math.cos(a), .55 * math.sin(a), 1), .016, L, 'ice', seg=5)
    m.loft([((-.02, 0, z), X, Y, .118 + d, .108 + d, 2) for z, d in ((.085, 0), (.088, .008), (.104, .008), (.108, 0))], 'silver', seg=36)
    for s in (1, -1):       # frozen tears
        m.tube([(.088, s * .036, -.006), (.092, s * .040, -.035), (.082, s * .042, -.068)], [.0012, .0017, .0032], 'frostglow', seg=7)
        for k in range(5):
            spike(m, (-.06 + .04 * k, s * (.27 + .01 * k), -.26), (-.2 + .1 * k, s * .9, .8), .020, .11 + .05 * (k % 2), 'ice', seg=5)
    m.ball((.135, 0, -.27), (.014, .017, .025), 'frostglow', seg=12, rows=8)
    m.ring_cord([(.128 + .004 * math.cos(a), .030 * math.cos(a), -.27 + .042 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], .006, 'silver')
    return m, (0xd8ecff, 0x4ab8ff, 0x3a70ff)


def kharos():
    m = Mesh(3)
    neck(m, 'mortar'); face(m, 'bronze', eyes='stormglow', stern=1.6, k=1.04)
    m.ball((-.02, 0, .03), (.112, .100, .132), 'bronze', seg=28, rows=16)
    drape(m, SHOULDER, 'stormcloth', 'bronze', folds=.05)
    stole(m, 'nightcloth', 'bronze')
    # Helm: brow band, beaked nasal, tall crest and spread wings
    m.loft([((-.012, 0, z), X, Y, .122 + d, .108 + d, 2) for z, d in ((.045, 0), (.049, .008), (.074, .010), (.080, 0))], 'bronze', seg=36)
    m.tube([(.118, 0, .09), (.142, 0, .045), (.150, 0, .0), (.140, 0, -.045)], [.014, .017, .014, .003], 'bronze', seg=8, flat=.7)
    for i in range(16):
        a = -.6 + 2.9 * i / 15
        q = v3(-.02 - .118 * math.sin(a - .9), 0, .03 + .135 * math.cos(a - .9))
        spike(m, q, (-.35 - math.sin(a - .9), 0, .4 + math.cos(a - .9)), .017, .13 + .05 * math.sin(i), 'stormglow' if i % 4 == 0 else 'stormcloth', .01)
    for s in (1, -1):
        for k in range(7):
            q = v3(-.02 - .010 * k, s * .104, .075 - .014 * k)
            L = .30 - .030 * k
            d = unit(v3(-.35, s * (.35 + .10 * k), 1 - .13 * k))
            n = unit(np.cross(d, v3(1, 0, 0)))
            V, F = [], []
            for i, (t, w) in enumerate(((0, .012), (.35, .021), (.75, .018), (1, .002))):
                p = q + d * L * t + v3(-.05 * t * t, s * .05 * t * t, 0)
                V += [p + n * w, p + X * .005, p - n * w, p - X * .005]
            for i in range(3):
                for j in range(4):
                    F.append([4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j])
            m.add(V, F, 'bronze' if k % 3 else 'gold')
        m.ball((-.01, s * .112, .055), (.028, .014, .028), 'stormglow', seg=14, rows=8)
        G = [[v3(-.02 + .15 * math.cos(e) * math.sin(a), s * (.20 + .15 * math.cos(e) * math.cos(a)), -.27 + .11 * math.sin(e)) for a in np.linspace(-1.8, 1.8, 21)] for e in np.linspace(-.5, 1.4, 9)]
        m.shell(G, .012, 'bronze', trim='gold', trim_r=.007)
    # A bolt worn at the throat
    P = [(.175, .025, -.24), (.18, -.018, -.30), (.185, .012, -.305), (.185, -.028, -.38)]
    m.tube(P, [.005, .0065, .005, .001], 'stormglow', seg=6)
    return m, (0xfff0c8, 0xffd23a, 0x5a78ff)


def vey():
    m = Mesh(4)
    neck(m, 'porcelain'); face(m, 'porcelain', shut=True)
    drape(m, SHOULDER, 'redcloth', 'gold', folds=.04)
    stole(m, 'palecloth', 'gold')
    # Wimple, deep red veil and a halo of thorns
    drape(m, [(.120, .060, .060, .030), (.105, .104, .092, .006), (.04, .112, .103, -.004), (-.06, .108, .103, -.006), (-.13, .108, .106, .0), (-.20, .150, .170, .0), (-.27, .175, .235, -.01)], 'palecloth', None, folds=.02, freq=13, a0=46, a1=314, thick=.006)
    drape(m, [(.175, .02, .02, -.04), (.160, .090, .085, -.03), (.115, .130, .118, -.022), (.03, .145, .132, -.025), (-.08, .155, .150, -.03), (-.20, .195, .225, -.05), (-.36, .24, .33, -.06), (-.60, .27, .38, -.06)], 'redcloth', 'gold', folds=.05, freq=9, a0=40, a1=320, thick=.008)
    c = v3(-.12, 0, .05)
    for r, t in ((.225, .008), (.245, .005)):
        m.ring_cord([c + r * (Y * math.cos(a) + Z * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)], t, 'gold', seg=8)
    for i in range(24):
        a = 2 * math.pi * i / 24
        d = Y * math.cos(a) + Z * math.sin(a)
        spike(m, c + d * .245, d, .009, .105 if i % 2 == 0 else .05, 'gold', seg=5)
        if i % 4 == 0:
            m.ball(c + d * .235 + X * .008, .013, 'redglow', seg=10, rows=7)
    for s in (1, -1):       # weeping blood
        m.tube([(.089, s * .034, -.004), (.094, s * .037, -.035), (.090, s * .040, -.075), (.066, s * .038, -.115)], [.0012, .0016, .0018, .0030], 'redglow', seg=7)
    m.ball((.172, 0, -.33), (.014, .020, .027), 'redglow', seg=16, rows=10)
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        spike(m, (.17, .022 * math.cos(a), -.33 + .029 * math.sin(a)), (0, math.cos(a), math.sin(a)), .007, .045, 'gold', seg=5)
    return m, (0xffe2d0, 0xff2038, 0xa01028)


def ombrae():
    m = Mesh(5)
    m.ball((-.03, 0, .0), (.105, .095, .145), 'mortar', seg=24, rows=14)
    neck(m, 'mortar')
    drape(m, SHOULDER, 'purplecloth', None, folds=.06)
    stole(m, 'nightcloth', 'silver')
    # A deep hood over nothing but a crescent mask and too many eyes
    H = [(.235, .02, .015, -.10), (.215, .085, .070, -.07), (.165, .150, .125, -.03), (.08, .185, .152, .0), (-.03, .190, .158, .005), (-.13, .180, .160, -.005), (-.22, .20, .23, -.03), (-.36, .24, .33, -.05), (-.60, .27, .39, -.05)]
    drape(m, H, 'purplecloth', 'silver', folds=.05, freq=7, a0=42, a1=318, thick=.012)
    G = []
    for t in np.linspace(-1.35, 1.35, 46):
        w = .052 * math.cos(t * 1.12)
        G.append([v3(.075 + .030 * math.cos(u) * math.cos(t * .8), -.010 + .080 * math.cos(t) - w * (1 + math.sin(u)) - .02, .128 * math.sin(t)) for u in np.linspace(-1.5, 1.5, 13)])
    m.shell(G, .007, 'silver')
    m.ball((.104, .010, .018), (.006, .017, .0085), 'violetglow', seg=14, rows=8)
    for y, z, r in ((-.046, .050, .0085), (-.060, .010, .0065), (-.044, -.028, .0075), (-.066, .078, .005), (-.030, .088, .0055), (-.058, -.062, .005), (-.026, -.070, .006), (-.076, .035, .004)):
        m.ball((.058, y, z), (.004, r * 1.5, r), 'violetglow', seg=12, rows=7)
        m.ball((.0625, y, z), (.002, r * .35, r * .9), 'mortar', seg=8, rows=5)
    for i in range(7):      # moons of silver hung on the breast
        a = -1.05 + .35 * i
        q = v3(.155 + .045 * math.cos(a), .22 * math.sin(a), -.31 - .055 * math.cos(a))
        m.ball(q, (.008, .016, .016), 'silver', seg=14, rows=8)
    m.tube([(.150 + .045 * math.cos(a), .24 * math.sin(a), -.295 - .055 * math.cos(a)) for a in np.linspace(-1.3, 1.3, 25)], .0045, 'silver', seg=6)
    return m, (0xd8ccff, 0x9a50ff, 0x5030c0)


def keeper():
    """The Ash-Keeper, who minds the Sanctum: an old bone face, a lantern, and a great many candles."""
    m = Mesh(6); R = m.rng
    neck(m, 'oldbone'); face(m, 'oldbone', eyes='eyeglow', k=1.02)
    m.ball((-.02, 0, .03), (.100, .088, .128), 'oldbone', seg=24, rows=14)
    drape(m, SHOULDER, 'leather', None, folds=.07)
    H = [(.205, .02, .02, -.08), (.190, .080, .075, -.055), (.140, .135, .118, -.03), (.05, .155, .135, -.015), (-.06, .160, .145, -.01), (-.15, .175, .175, -.01), (-.24, .21, .26, -.03), (-.38, .24, .34, -.05), (-.62, .27, .39, -.05)]
    drape(m, H, 'cloth', 'leather', folds=.08, freq=8, a0=44, a1=316, thick=.012, tear=.05)
    for i in range(30):     # an ash-grey beard
        y = -.05 + .10 * R.random()
        spike(m, (.074 - 7 * y * y, y, -.090 - .02 * R.random()), (.18, y * 3, -1), .011, .13 + .15 * R.random() * (1 - abs(y) * 9), 'palecloth', -.01, seg=5)
    for s in (1, -1):       # candles burning on his shoulders
        for k in range(4):
            q = v3(-.10 + .055 * k, s * (.25 + .035 * (k % 2)), -.225 - .015 * k)
            h = .055 + .045 * ((k * 3 + (s > 0)) % 3) / 2
            m.tube([q - Z * .03, q + Z * h], [.017, .014], 'wax', seg=12)
            m.ball(q + Z * (h + .020), (.0065, .0065, .017), 'flame', seg=10, rows=7)
    return m, (0xffe6c4, 0xffa040, 0x7088b0)


ALL = dict(ignar=ignar, sereth=sereth, kharos=kharos, vey=vey, ombrae=ombrae, keeper=keeper)


def guardian(name, out, w, s):
    """The realm guardians, from their own models."""
    import clips, export
    sc = reset()
    ob = export.CHARS[name][1]().object(name)
    rig = make_rig(export.CHARS[name][0]); bind(ob, rig)
    apply_pose(rig, *list(clips.poses(name, 'idle'))[0])
    bpy.context.view_layer.update()
    h = rig.matrix_world @ rig.pose.bones['head'].head
    at, tall, key, rim = {'gorrath': ((.05, 0, .10), 1.15, 0xffd0a0, 0xff5a12), 'vexis': ((.05, 0, .10), 1.15, 0xe8ffd8, 0x6ae030), 'malphor': ((.05, 0, .12), 1.15, 0xd8d8ff, 0x6a50ff)}[name]
    c = h + Vector(at)
    world(rim, .10)
    for loc, col, e, size in (((2.2, -1.7, 1.6), key, 110, .9), ((-1.5, 1.9, .9), rim, 170, .7), ((-1.5, -1.9, .3), rim, 90, .7)):
        l = light('AREA', c + Vector(loc), col, e, size=size)
        l.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(23)
    d = Vector((1, -.36, .06)).normalized() * tall / 2 / math.tan(math.radians(11.5))
    cam.location = c + d
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = w, int(w * 1.25)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    render(f'{out}/{name}.png', s)


def shoot(name, out, w=512, s=48):
    sc = reset()
    m, (key, rim, fill) = ALL[name]()
    K = 4       # the materials' grain is made for whole figures, so the bust is enlarged to suit
    m.V = [v * K for v in m.V]
    m.object(name, sharp=60)
    world(fill, .10)
    def lamp(loc, col, e, size, at=(0, 0, 0)):
        l = light('AREA', [K * q for q in loc], col, e * K * K, size=size * K)
        l.rotation_euler = (Vector(at) - l.location).to_track_quat('-Z', 'Y').to_euler()
    lamp((1.1, -.85, .80), key, 17, .45)
    lamp((-.75, .95, .45), rim, 34, .35)
    lamp((-.75, -.95, .10), rim, 20, .35)
    lamp((.9, .9, -.7), fill, 5, .6, (0, 0, -.2))
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 85
    cam.location = (1.75 * K, -.62 * K, .02 * K)
    cam.rotation_euler = (Vector((0, 0, -.045 * K)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = w, int(w * 1.25)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = math.radians(23)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    render(f'{out}/{name}.png', s)


if __name__ == '__main__':
    a = sys.argv[1:]
    w = int(a.pop(a.index('--w') + 1)) if '--w' in a else 512
    s = int(a.pop(a.index('--s') + 1)) if '--s' in a else 48
    a = [x for x in a if not x.startswith('--')]
    for n in a[1:]:
        (shoot if n in ALL else guardian)(n, a[0], w, s)
