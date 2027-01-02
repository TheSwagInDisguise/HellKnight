"""Bakes textures and writes game-ready USDZ files.

    python export.py <asset ...> --work <dir> [--size 1024]
Assets: knight, imp, archer, brute, wisp, priest, gorrath, vexis, malphor, knight_pike, knight_fists, and the room kits
"""
import argparse, os, sys, time
from PIL import Image, ImageFilter
from lib import *
import knight, imp, cinder, foes, foes2, bosses, realms

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../HellKnight/Models3D')


def finish(files, size):
    """The AO bake is painted into the albedo, cool and not quite to black; maps become JPEG to save space.

    Roughness and metalness carry no fine detail, so they are kept at half size: that is a third less memory a model."""
    out = {}
    for ch, p in files.items():
        im = Image.open(p).convert('RGB' if ch in ('color', 'normal', 'glow') else 'L')
        if ch == 'ao':
            continue
        if ch == 'color' and 'ao' in files:
            ao = np.asarray(Image.open(files['ao']).convert('L').filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(size / 1024)), float) / 255
            shade = (1 - AO * (1 - np.clip(ao * 1.15, 0, 1)))[..., None] ** np.array([1.0, 1.0, .88])
            im = Image.fromarray((np.asarray(im, float) * shade).clip(0, 255).astype('uint8'))
        if ch in ('rough', 'metal') or (ch == 'glow' and size > 1024):
            im = im.resize((size // 2, size // 2), Image.LANCZOS)
        q = p[:-4] + '.jpg'
        im.save(q, quality=90 if ch in ('normal', 'color') else 85, subsampling=0)
        out[ch] = q
    return out


REUSE = False
AO = .62         # how dark the deepest corner gets


def maps(ob, name, size, work):
    """Bakes, or with --reuse picks up the maps of an earlier bake (UVs are deterministic)."""
    chans = ('color', 'normal', 'rough', 'metal', 'glow')
    done = {c: os.path.join(work, f'{name}_{c}.png') for c in chans + ('ao',) if os.path.exists(os.path.join(work, f'{name}_{c}.png'))}
    if REUSE and len(done) >= 5:
        unwrap(ob, size)
        return finish(done, size)
    return finish(bake(ob, name, size, work), size)


def character(bones, build, name, size, work):
    reset()
    ob = build().object(name)
    n = tris(ob)
    files = maps(ob, name, size, work)
    use_baked(ob, baked_material(name, files, 3.0))
    rig = make_rig(bones)
    bind(ob, rig)
    path = os.path.join(OUT, name + '.usdz')
    export_usdz([rig, ob], path)
    return n, path


def kit(parts, name, size, work):
    """Bakes many pieces into one shared atlas and exports them as separately named meshes."""
    reset()
    obs = []
    for i, (k, make) in enumerate(parts.items()):
        o = Mesh.level(make().object(k))
        o.location = (i % 6 * 12, i // 6 * 12, 0)      # far apart so nothing occludes its neighbour
        o['piece'] = i
        a = o.data.attributes.new('piece', 'INT', 'FACE')
        a.data.foreach_set('value', [i] * len(o.data.polygons))
        obs.append(o)
    n = sum(tris(o) for o in obs)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    files = maps(ob, name, size, work)
    use_baked(ob, baked_material(name, files, 3.0))
    out = []
    for i, k in enumerate(parts):
        c = ob.copy(); c.data = ob.data.copy(); bpy.context.collection.objects.link(c)
        bm = bmesh.new(); bm.from_mesh(c.data)
        lay = bm.faces.layers.int['piece']
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] != i], context='FACES')
        bmesh.ops.translate(bm, verts=bm.verts, vec=(-(i % 6 * 12), -(i // 6 * 12), 0))
        bm.to_mesh(c.data); bm.free()
        c.name = c.data.name = 'p_' + k
        c.location = (0, 0, 0)
        out.append(c)
        print('  ', k, tris(c))
    path = os.path.join(OUT, name + '.usdz')
    export_usdz(out, path)
    return n, path


CHARS = {'knight': (knight.BONES, knight.build), 'imp': (imp.BONES, imp.build), **foes.MODELS, **foes2.MODELS, **bosses.MODELS}
SIZE = {'gorrath': 2048, 'vexis': 2048, 'malphor': 2048}
KITS = {'cinder_kit': (cinder.KIT, 2048), **realms.KITS}


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('assets', nargs='+'); a.add_argument('--work', required=True); a.add_argument('--size', type=int, default=1024)
    a.add_argument('--reuse', action='store_true')
    a = a.parse_args()
    REUSE = a.reuse
    for x in a.assets:
        t = time.time()
        n, p = kit(KITS[x][0], x, KITS[x][1], a.work) if x in KITS else character(*CHARS[x], x, SIZE.get(x, a.size), a.work)
        print(f'EXPORTED {x}: {n} tris, {os.path.getsize(p) / 1e6:.2f} MB, {time.time() - t:.0f}s')
