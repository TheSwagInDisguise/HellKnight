"""Bakes textures and writes game-ready USDZ files.

    python export.py <asset ...> --work <dir> [--size 1024]
Assets: knight, imp, probe_kit
"""
import argparse, os, sys, time
from PIL import Image
from lib import *
import knight, imp, cinder

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../HellKnight/Models3D')


def finish(files, size):
    """AO is folded lightly into albedo (RealityKit has no AO-only channel we rely on); maps become JPEG to save space."""
    out = {}
    for ch, p in files.items():
        im = Image.open(p).convert('RGB' if ch in ('color', 'normal', 'glow') else 'L')
        if ch == 'ao':
            continue
        q = p[:-4] + '.jpg'
        im.save(q, quality=90 if ch in ('normal', 'color') else 85, subsampling=0)
        out[ch] = q
    return out


REUSE = False


def maps(ob, name, size, work):
    """Bakes, or with --reuse picks up the maps of an earlier bake (UVs are deterministic)."""
    chans = ('color', 'normal', 'rough', 'metal', 'glow')
    done = {c: os.path.join(work, f'{name}_{c}.jpg') for c in chans if os.path.exists(os.path.join(work, f'{name}_{c}.jpg'))}
    if REUSE and len(done) >= 4:
        unwrap(ob, size)
        return done
    return finish(bake(ob, name, size, work), size)


def character(mod, name, size, work):
    reset()
    ob = mod.build().object(name)
    n = tris(ob)
    files = maps(ob, name, size, work)
    use_baked(ob, baked_material(name, files, 3.0))
    rig = make_rig(mod.BONES)
    bind(ob, rig)
    path = os.path.join(OUT, name + '.usdz')
    export_usdz([rig, ob], path)
    return n, path


def probe_kit(size, work):
    """A few static pieces side by side, enough to judge the materials inside RealityKit."""
    reset()
    m = Mesh(1)
    def put(part, loc):
        base = len(m.V)
        for v in part.V:
            m.V.append(v + np.array(loc)); m.W.append({})
        for f, mi, s in zip(part.F, part.M, part.S):
            k = part.mats[mi]
            if k not in m.mats:
                m.mats.append(k)
            m.F.append([base + i for i in f]); m.M.append(m.mats.index(k)); m.S.append(s)
    for i in range(2):
        for j in range(2):
            put(cinder.floor(21 + i + 2 * j), (i * 2.56 - 1.28, j * 2.56 - 1.28, 0))
    for i, kd in enumerate(('plain', 'arch', 'plain', 'pilaster')):
        put(cinder.wall(31 + i, kd), (-1.92 + i * CELL, 2.56, 0))
    put(cinder.pillar(), (1.7, .9, 0)); put(cinder.urn(), (1.7, -.6, 0))
    ob = m.object('probe_kit')
    n = tris(ob)
    files = maps(ob, 'probe_kit', size, work)
    use_baked(ob, baked_material('probe_kit', files, 3.0))
    path = os.path.join(OUT, 'probe_kit.usdz')
    export_usdz([ob], path)
    return n, path


def kit(parts, name, size, work):
    """Bakes many pieces into one shared atlas and exports them as separately named meshes."""
    reset()
    obs = []
    for i, (k, make) in enumerate(parts.items()):
        o = make().object(k)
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


KITS = {'cinder_kit': (cinder.KIT, 2048), 'cinder_props': (cinder.PROPS, 1024)}


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('assets', nargs='+'); a.add_argument('--work', required=True); a.add_argument('--size', type=int, default=1024)
    a.add_argument('--reuse', action='store_true')
    a = a.parse_args()
    REUSE = a.reuse
    for x in a.assets:
        t = time.time()
        n, p = kit(KITS[x][0], x, KITS[x][1], a.work) if x in KITS else probe_kit(a.size, a.work) if x == 'probe_kit' else character({'knight': knight, 'imp': imp}[x], x, a.size, a.work)
        print(f'EXPORTED {x}: {n} tris, {os.path.getsize(p) / 1e6:.2f} MB, {time.time() - t:.0f}s')
