"""Shared toolkit for HellKnight's 3D art: mesh building, one material family, baking, export.

Conventions: metres, Z up, characters face +X, their left is +Y. One game ground unit is 0.02 m.
Every surface in the game comes out of `surface()`, which is what keeps the style consistent.
"""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion

UNIT = 0.02
CELL = 64 * UNIT


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.view_settings.view_transform = 'Standard'
    return s


# ---------------------------------------------------------------- mesh building

def v3(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def smoothstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Mesh:
    """Accumulates parts. Each part has one material and per-vertex bone weights."""

    def __init__(self, seed=1):
        self.V, self.F, self.M, self.W, self.S = [], [], [], [], []
        self.mats = []
        self.rng = random.Random(seed)
        self.soot = None        # v -> 0..1: where a creature is burnt or stained dark

    def fuse(self, mat, budget, voxel=.016, soften=6, relief=.008, scale=9.0):
        """Welds every part of one material into a single continuous skin with sinew relief, so limbs grow out of the body
        instead of poking into it. Bone weights are carried over from the parts."""
        ob, used, keep, mi = self._lift(mat)
        r = ob.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel
        s = ob.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = soften
        tex = bpy.data.textures.new('sinew', 'MUSGRAVE'); tex.noise_scale = 1 / scale; tex.musgrave_type = 'RIDGED_MULTIFRACTAL'
        d = ob.modifiers.new('d', 'DISPLACE'); d.texture = tex; d.strength = relief; d.mid_level = .5; d.texture_coords = 'LOCAL'
        s = ob.modifiers.new('s2', 'SMOOTH'); s.factor = .4; s.iterations = 1
        dg = bpy.context.evaluated_depsgraph_get()
        n = sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).data.polygons)
        c = ob.modifiers.new('c', 'DECIMATE'); c.ratio = min(1, budget / max(1, n)); c.use_symmetry = False
        out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        P = [np.array(v.co) for v in out.vertices]
        F = [list(p.vertices) for p in out.polygons]
        self._land(ob, P, F, used, keep, mi)

    def thin(self, mats, ratio):
        """Fewer triangles for small hard parts that nobody sees up close."""
        for mat in mats:
            ob, used, keep, mi = self._lift(mat)
            ob.modifiers.new('c', 'DECIMATE').ratio = ratio
            out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            self._land(ob, [np.array(v.co) for v in out.vertices], [list(p.vertices) for p in out.polygons], used, keep, mi)

    def _lift(self, mat):
        mi = self.mats.index(mat)
        keep = [i for i, k in enumerate(self.M) if k != mi]
        faces = [self.F[i] for i, k in enumerate(self.M) if k == mi]
        used = sorted({v for f in faces for v in f})
        at = {v: i for i, v in enumerate(used)}
        me = bpy.data.meshes.new('fuse')
        me.from_pydata([tuple(self.V[v]) for v in used], [], [[at[v] for v in f] for f in faces])
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new('fuse', me)
        bpy.context.collection.objects.link(ob)
        return ob, used, keep, mi

    def _land(self, ob, P, F, used, keep, mi):
        from mathutils.kdtree import KDTree
        kd = KDTree(len(used))
        for i, v in enumerate(used):
            kd.insert(tuple(self.V[v]), i)
        kd.balance()
        W = []
        for p in P:
            w = {}
            for _, i, dist in kd.find_n(tuple(p), 6):
                for b, x in self.W[used[i]].items():
                    w[b] = w.get(b, 0) + x / (dist + .01) ** 2
            t = sum(w.values())
            w = {b: x / t for b, x in w.items() if x / t > .04}
            t = sum(w.values())
            W.append({b: x / t for b, x in w.items()})
        self.F, self.M, self.S = [self.F[i] for i in keep], [self.M[i] for i in keep], [self.S[i] for i in keep]
        base = len(self.V)
        self.V += P; self.W += W
        for f in F:
            self.F.append([base + i for i in f]); self.M.append(mi); self.S.append(True)
        bpy.data.objects.remove(ob)
        # drop the vertices nothing uses any more
        live = sorted({v for f in self.F for v in f})
        at = {v: i for i, v in enumerate(live)}
        self.V, self.W = [self.V[v] for v in live], [self.W[v] for v in live]
        self.F = [[at[v] for v in f] for f in self.F]

    def add(self, verts, faces, mat, w=None, smooth=True):
        base = len(self.V)
        if mat not in self.mats:
            self.mats.append(mat)
        mi = self.mats.index(mat)
        for v in verts:
            v = np.asarray(v, float)
            self.V.append(v)
            self.W.append(w(v) if callable(w) else ({w: 1.0} if isinstance(w, str) else (w or {})))
        for f in faces:
            self.F.append([base + i for i in f])
            self.M.append(mi)
            self.S.append(smooth)
        return base, len(self.V)

    def mirror(self, start, faces_start):
        """Duplicates everything added since (start, faces_start) across the XZ plane, swapping .L/.R bones."""
        n = len(self.V)
        def flip(b):
            return b[:-1] + ('R' if b[-1] == 'L' else 'L') if b[-2:] in ('.L', '.R') else b
        for i in range(start, n):
            v = self.V[i]
            self.V.append(v3(v[0], -v[1], v[2]))
            self.W.append({flip(k): x for k, x in self.W[i].items()})
        for k in range(faces_start, len(self.F)):
            self.F.append([n + i - start for i in reversed(self.F[k])])
            self.M.append(self.M[k])
            self.S.append(self.S[k])

    def mark(self):
        return len(self.V), len(self.F)

    # ---- primitives

    def loft(self, rings, mat, w=None, seg=16, cap=(True, True), smooth=True):
        """rings: (centre, axis_u, axis_v, ru, rv[, power]) - superellipse cross-sections."""
        P = []
        for r in rings:
            c, u, v, ru, rv = r[:5]
            p = r[5] if len(r) > 5 else 2.0
            for k in range(seg):
                a = 2 * math.pi * k / seg
                ca, sa = math.cos(a), math.sin(a)
                x = math.copysign(abs(ca) ** (2 / p), ca)
                y = math.copysign(abs(sa) ** (2 / p), sa)
                P.append(np.asarray(c) + np.asarray(u) * ru * x + np.asarray(v) * rv * y)
        F = []
        for i in range(len(rings) - 1):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                F.append([a, b, b + seg, a + seg])
        n = len(rings)
        if cap[0]:
            F.append(list(reversed(range(seg))))
        if cap[1]:
            F.append([(n - 1) * seg + k for k in range(seg)])
        return self.add(P, F, mat, w, smooth)

    def tube(self, pts, radii, mat, w=None, seg=12, flat=1.0, up=(0, 0, 1), cap=(True, True), power=2.0, smooth=True, ends=True):
        """A limb/horn/cord along a polyline with rounded ends. `flat` squashes the second axis."""
        pts = [np.asarray(p, float) for p in pts]
        radii = list(radii) if hasattr(radii, '__len__') else [radii] * len(pts)
        if ends:
            d0, d1 = unit(pts[0] - pts[1]), unit(pts[-1] - pts[-2])
            r0, r1 = radii[0], radii[-1]
            pts = [pts[0] + d0 * r0 * .55, pts[0] + d0 * r0 * .3] + pts + [pts[-1] + d1 * r1 * .3, pts[-1] + d1 * r1 * .55]
            radii = [r0 * .45, r0 * .82] + radii + [r1 * .82, r1 * .45]
        rings, u = [], None
        for i, p in enumerate(pts):
            a = pts[max(0, i - 1)]
            b = pts[min(len(pts) - 1, i + 1)]
            t = unit(b - a)
            if u is None:
                h = np.asarray(up, float)
                if abs(np.dot(h, t)) > .95:
                    h = v3(1, 0, 0)
                u = unit(np.cross(h, t))
            else:
                u = unit(u - t * np.dot(u, t))
            v = np.cross(t, u)
            rings.append((p, u, v, radii[i], radii[i] * flat, power))
        return self.loft(rings, mat, w, seg, cap, smooth)

    def ball(self, c, r, mat, w=None, seg=14, rows=8):
        r = r if hasattr(r, '__len__') else (r, r, r)
        P, F = [np.asarray(c) + v3(0, 0, -r[2])], []
        for i in range(1, rows):
            a = -math.pi / 2 + math.pi * i / rows
            for k in range(seg):
                b = 2 * math.pi * k / seg
                P.append(np.asarray(c) + v3(r[0] * math.cos(a) * math.cos(b), r[1] * math.cos(a) * math.sin(b), r[2] * math.sin(a)))
        P.append(np.asarray(c) + v3(0, 0, r[2]))
        top = len(P) - 1
        for k in range(seg):
            F.append([0, 1 + (k + 1) % seg, 1 + k])
            q = 1 + (rows - 2) * seg
            F.append([top, q + k, q + (k + 1) % seg])
        for i in range(rows - 2):
            for k in range(seg):
                a, b = 1 + i * seg + k, 1 + i * seg + (k + 1) % seg
                F.append([a, b, b + seg, a + seg])
        return self.add(P, F, mat, w)

    def shell(self, grid, thick, mat, w=None, trim=None, trim_r=.008, lip=0.0, closed=False):
        """An armour plate: a grid of outer points given thickness, a soft lip and optional trim cord."""
        G = np.asarray(grid, float)
        m, n = G.shape[:2]
        N = np.zeros_like(G)
        for i in range(m):
            for j in range(n):
                du = G[min(m - 1, i + 1), j] - G[max(0, i - 1), j]
                dv = G[i, (j + 1) % n if closed else min(n - 1, j + 1)] - G[i, (j - 1) % n if closed else max(0, j - 1)]
                N[i, j] = unit(np.cross(du, dv))
        cen = G.reshape(-1, 3).mean(0)
        if sum(np.dot(N[i, j], G[i, j] - cen) for i in range(m) for j in range(n)) < 0:
            N = -N
            G, N = G[:, ::-1], N[:, ::-1]
        O = G.copy()
        if lip:
            O[0] += N[0] * lip
            O[-1] += N[-1] * lip
            if not closed:
                O[1:-1, 0] += N[1:-1, 0] * lip
                O[1:-1, -1] += N[1:-1, -1] * lip
        I = G - N * thick
        P = list(O.reshape(-1, 3)) + list(I.reshape(-1, 3))
        off = m * n
        F = []
        cols = n if closed else n - 1
        for i in range(m - 1):
            for j in range(cols):
                j2 = (j + 1) % n
                a, b, c, d = i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j
                F.append([a, d, c, b])
                F.append([off + a, off + b, off + c, off + d])
        for j in range(cols):
            j2 = (j + 1) % n
            F.append([j, j2, off + j2, off + j])
            q = (m - 1) * n
            F.append([q + j2, q + j, off + q + j, off + q + j2])
        if not closed:
            for i in range(m - 1):
                a, d = i * n, (i + 1) * n
                F.append([d, a, off + a, off + d])
                a, d = a + n - 1, d + n - 1
                F.append([a, d, off + d, off + a])
        r = self.add(P, F, mat, w)
        if trim:
            if closed:
                for row in (0, m - 1):
                    self.ring_cord(O[row], trim_r, trim, w)
            else:
                loop = [O[0, j] for j in range(n)] + [O[i, n - 1] for i in range(1, m)] + \
                       [O[m - 1, j] for j in range(n - 2, -1, -1)] + [O[i, 0] for i in range(m - 2, 0, -1)]
                self.ring_cord(loop, trim_r, trim, w)
        return r

    def ring_cord(self, loop, r, mat, w=None, seg=6):
        """A closed cord following a loop of points (gold trim, chains, rims)."""
        L = [np.asarray(p, float) for p in loop]
        n = len(L)
        c = sum(L) / n
        P, F = [], []
        for i in range(n):
            t = unit(L[(i + 1) % n] - L[i - 1])
            u = unit((L[i] - c) - t * np.dot(L[i] - c, t))
            v = np.cross(t, u)
            for k in range(seg):
                a = 2 * math.pi * k / seg
                P.append(L[i] + (u * math.cos(a) + v * math.sin(a)) * r)
        for i in range(n):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                c2, d = ((i + 1) % n) * seg + (k + 1) % seg, ((i + 1) % n) * seg + k
                F.append([a, b, c2, d])
        return self.add(P, F, mat, w)

    def stone(self, lo, hi, mat, bevel=.03, jitter=.012, w=None, cuts=2):
        """A hand-cut block: subdivided box with chipped, uneven edges."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        size = hi - lo
        bevel = min(bevel, size.min() * .35)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((lo + hi) / 2 + np.array(v.co) * size)
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=2, profile=.6, affect='EDGES')
        if cuts:
            longest = [e for e in bm.edges if e.calc_length() > size.max() * .45]
            bmesh.ops.subdivide_edges(bm, edges=longest, cuts=cuts, use_grid_fill=True)
        r = self.rng
        for v in bm.verts:
            v.co += Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * jitter
        bm.verts.index_update()
        P = [np.array(v.co) for v in bm.verts]
        F = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        return self.add(P, F, mat, w)

    def slab(self, poly, z, mat, drop=.13, round_=.022, chip=.006):
        """A flat-topped paving stone with any outline (counter-clockwise), its edges rounded and a little chipped."""
        c = np.mean([v3(*p, 0) for p in poly], 0)
        ring = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            p, q = v3(*p, 0), v3(*q, 0)
            n = max(1, int(np.linalg.norm(q - p) / .22))
            for i in range(n):
                v = p + (q - p) * i / n
                ring.append(v + (c - v) * (self.rng.uniform(0, chip) / max(.05, np.linalg.norm(c - v))))
        P, k = [], len(ring)
        for inset, dz in ((0, -drop), (0, -round_), (round_ * .35, -round_ * .3), (round_, 0)):
            for v in ring:
                P.append(v + (c - v) * (inset / max(.05, np.linalg.norm(c - v))) + v3(0, 0, z + dz))
        F = [[r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i] for r in range(3) for i in range(k)]
        F.append([3 * k + i for i in range(k)])
        return self.add(P, F, mat)

    def quad(self, pts, mat, w=None):
        return self.add(pts, [list(range(len(pts)))], mat, w)

    # ---- output

    def object(self, name, sharp=38):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.V], [], self.F)
        for m in self.mats:
            me.materials.append(get_surface(m))
        me.polygons.foreach_set('material_index', self.M)
        me.polygons.foreach_set('use_smooth', self.S)
        if self.soot:
            at = me.attributes.new('soot', 'FLOAT', 'POINT')
            at.data.foreach_set('value', [float(self.soot(v)) for v in self.V])
            at = me.attributes.new('form', 'FLOAT', 'POINT')
            at.data.foreach_set('value', [1.0] * len(self.V))
        me.validate()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        names = sorted({b for w in self.W for b in w})
        groups = {b: ob.vertex_groups.new(name=b) for b in names}
        for i, w in enumerate(self.W):
            tot = sum(w.values()) or 1
            for b, x in w.items():
                if x > 1e-4:
                    groups[b].add([i], x / tot, 'REPLACE')
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        lim = math.radians(sharp)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < lim
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        return ob

    @staticmethod
    def level(ob):
        """Shading normals follow the big faces, so a bevelled slab is flat on top instead of shaded like a cushion."""
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        w = ob.modifiers.new('level', 'WEIGHTED_NORMAL')
        w.keep_sharp = True
        w.weight = 90
        bpy.ops.object.modifier_apply(modifier='level')
        ob.select_set(False)
        return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ---------------------------------------------------------------- materials

def lin(h):
    def f(c):
        c /= 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return (f(h >> 16 & 255), f(h >> 8 & 255), f(h & 255), 1)


# name: (dark, light, rough lo/hi, metal, noise scale, bump, worn-edge colour or None, edge metal, cracks, glow)
SURF = {
    # characters
    'ashhide':  dict(a=0x4a3e40, b=0x9c8680, r=(.5, .78), m=0, n=7, bump=.9, edge=0xa98a80, em=0, wear=.6, dirt=1.0),
    'mane':     dict(a=0x1c161a, b=0x453a42, r=(.85, .98), m=0, n=44, bump=1, edge=0x5a4a50, em=0, wear=.5, dirt=.7),
    'hexcloth': dict(a=0x261f30, b=0x574868, r=(.7, .92), m=0, n=30, bump=.6, edge=0x9a84ae, em=0, wear=.55, dirt=.9),
    'hexlining': dict(a=0x47195c, b=0x8a36a4, r=(.7, .9), m=0, n=30, bump=.5, edge=0x9050a8, em=0, wear=.5, dirt=.8),
    'charred':  dict(a=0x481510, b=0x9e321e, r=(.42, .7), m=0, n=10, bump=.9, edge=0xd86a3c, em=0, wear=.6, dirt=1.0),
    'embercrack': dict(a=0x1a0806, b=0x3a130c, r=(.5, .75), m=0, n=9, bump=1, edge=0x8a3c22, em=0, wear=.4, dirt=.6, glow=0xff5a12, gs=1, molten=9, vein=.06, fill=.3),
    'wing':     dict(a=0x4c0e0c, b=0xa32618, r=(.5, .75), m=0, n=8, bump=.8, edge=0xb8482c, em=0, wear=.6, dirt=.7),
    'enamel':   dict(a=0x8f8268, b=0xd8cdb2, r=(.38, .62), m=.35, n=9, bump=.25, edge=0xf6efdc, em=.8, wear=.7, dirt=.8),
    'steel':    dict(a=0x3d3b3c, b=0x6d6a68, r=(.28, .5), m=1, n=14, bump=.2, edge=0xcac6bd, em=1, wear=.9, dirt=.8),
    'darksteel': dict(a=0x1d1b1d, b=0x38343a, r=(.34, .56), m=.9, n=12, bump=.25, edge=0x8b8580, em=1, wear=.7, dirt=.7),
    'gold':     dict(a=0x7a5418, b=0xc8963c, r=(.26, .46), m=1, n=16, bump=.15, edge=0xffdf93, em=1, wear=.8, dirt=.9),
    'leather':  dict(a=0x1d130e, b=0x3a261a, r=(.55, .8), m=0, n=26, bump=.5, edge=0x6d4c33, em=0, wear=.6, dirt=.6),
    'cloth':    dict(a=0x121013, b=0x252026, r=(.8, .95), m=0, n=40, bump=.5, edge=0x3f373c, em=0, wear=.4, dirt=.5),
    'redcloth': dict(a=0x4a0709, b=0x961016, r=(.75, .92), m=0, n=36, bump=.5, edge=0xc92a28, em=0, wear=.45, dirt=.6),
    'rug':      dict(a=0x25070a, b=0x560d12, r=(.85, .97), m=0, n=22, bump=.5, edge=0x7a2a1e, em=0, wear=.5, dirt=.95),
    'bone':     dict(a=0x8a7752, b=0xd9caa2, r=(.45, .7), m=0, n=12, bump=.4, edge=0xf5ebcf, em=0, wear=.5, dirt=.9),
    'horn':     dict(a=0x241b17, b=0x6e5a45, r=(.35, .6), m=0, n=16, bump=.5, edge=0xb59a76, em=0, wear=.5, dirt=.6),
    'impskin':  dict(a=0x4c1510, b=0x932e1e, r=(.42, .65), m=0, n=11, bump=.6, edge=0xe8703c, em=0, wear=.7, dirt=.8),
    'impbelly': dict(a=0x8a3a1c, b=0xd08048, r=(.45, .65), m=0, n=13, bump=.5, edge=0xd87c48, em=0, wear=.4, dirt=.7),
    'membrane': dict(a=0x5a0d0a, b=0xa82214, r=(.5, .7), m=0, n=9, bump=.5, edge=0xe05a2c, em=0, wear=.6, dirt=.5),
    'redglow':  dict(a=0x2a0000, b=0x400000, r=(.4, .5), m=0, n=5, bump=0, glow=0xff2a14, gs=1.0),
    'eyeglow':  dict(a=0x2a1500, b=0x402000, r=(.4, .5), m=0, n=5, bump=0, glow=0xffc53a, gs=1.0),
    # the rest of the bestiary
    'greencloth': dict(a=0x16281b, b=0x3a5a42, r=(.8, .95), m=0, n=34, bump=.5, edge=0x6f9668, em=0, wear=.5, dirt=.7),
    'oldbone':  dict(a=0x7b6c4c, b=0xcfc19a, r=(.45, .72), m=0, n=11, bump=.5, edge=0xf0e6c8, em=0, wear=.55, dirt=1.0, crack=2.2),
    'wood':     dict(a=0x2a170c, b=0x5e3a1e, r=(.5, .75), m=0, n=20, bump=.5, edge=0x9a6c40, em=0, wear=.6, dirt=.7),
    'string':   dict(a=0x9a9078, b=0xcfc6aa, r=(.7, .9), m=0, n=30, bump=.1),
    'hide':     dict(a=0x3a2150, b=0x7c4c9c, r=(.45, .7), m=0, n=9, bump=.8, edge=0xbb8cd4, em=0, wear=.6, dirt=.9),
    'fur':      dict(a=0x21142c, b=0x4c3060, r=(.85, .98), m=0, n=44, bump=1, edge=0x7c5698, em=0, wear=.5, dirt=.7),
    'purplecloth': dict(a=0x28123f, b=0x643398, r=(.7, .9), m=0, n=30, bump=.5, edge=0xa06cd6, em=0, wear=.5, dirt=.8),
    'palecloth': dict(a=0x6d6250, b=0xb0a486, r=(.75, .9), m=0, n=30, bump=.4, edge=0xd8ceb0, em=0, wear=.4, dirt=.9),
    'charskin': dict(a=0x140d0b, b=0x33211a, r=(.55, .8), m=0, n=9, bump=1, edge=0x6a4030, em=0, wear=.5, dirt=.6, glow=0xff5a12, gs=1, molten=5.5, vein=.05, fill=.25),
    'porcelain': dict(a=0xa89a88, b=0xe6dccb, r=(.28, .45), m=0, n=7, bump=.12, edge=0xf6efe2, em=0, wear=.3, dirt=.6, crack=.9),
    'palecold': dict(a=0x6f8ea6, b=0xc4dcea, r=(.25, .42), m=0, n=7, bump=.12, edge=0xeaf8ff, em=0, wear=.3, dirt=.5, crack=.8),
    'ice':      dict(a=0x3f7f9f, b=0xa8e0f4, r=(.08, .22), m=.1, n=6, bump=.5, edge=0xe8fbff, em=0, wear=.7, dirt=.2),
    'frostcloth': dict(a=0x1c2f42, b=0x4a6c88, r=(.7, .9), m=0, n=34, bump=.5, edge=0x9cc4dc, em=0, wear=.5, dirt=.6),
    'bronze':   dict(a=0x4f3414, b=0xa8792f, r=(.26, .46), m=1, n=12, bump=.25, edge=0xf0cc80, em=1, wear=.8, dirt=.9),
    'stormcloth': dict(a=0x23262e, b=0x4d5566, r=(.7, .9), m=0, n=34, bump=.5, edge=0x8f9bb4, em=0, wear=.5, dirt=.7),
    'frostglow': dict(a=0x001420, b=0x002030, r=(.4, .5), m=0, n=5, bump=0, glow=0x6fd6ff, gs=1),
    'stormglow': dict(a=0x201800, b=0x302400, r=(.4, .5), m=0, n=5, bump=0, glow=0xffe14a, gs=1),
    'cinderhide': dict(a=0x1c1210, b=0x4a3026, r=(.55, .8), m=0, n=9, bump=1, edge=0x8a5a42, em=0, wear=.55, dirt=.6, glow=0xff5a12, gs=1, molten=3.2, vein=.035, fill=.12),
    'gravesteel': dict(a=0x3a3428, b=0x7d735c, r=(.42, .68), m=.7, n=12, bump=.5, edge=0xb9ad8e, em=.9, wear=.75, dirt=.9),
    'mistcloth': dict(a=0x3d3f60, b=0x8589b4, r=(.7, .9), m=0, n=34, bump=.5, edge=0xb4b8e0, em=0, wear=.5, dirt=.7),
    'blackiron': dict(a=0x231d1d, b=0x4d4140, r=(.38, .62), m=.9, n=10, bump=.5, edge=0x94796a, em=1, wear=.8, dirt=.8),
    'kingsteel': dict(a=0x1d2147, b=0x424b8e, r=(.26, .46), m=.95, n=11, bump=.25, edge=0x98a2e0, em=1, wear=.8, dirt=.7),
    'silver':   dict(a=0x5c5a72, b=0xa8a6c4, r=(.24, .42), m=1, n=15, bump=.15, edge=0xe8e6ff, em=1, wear=.8, dirt=.9),
    'coldsilver': dict(a=0x4e525c, b=0x9298a6, r=(.38, .58), m=1, n=15, bump=.15, edge=0xd6dbe8, em=1, wear=.7, dirt=1),
    'nightcloth': dict(a=0x12122e, b=0x2b2d62, r=(.7, .9), m=0, n=36, bump=.5, edge=0x3c3e78, em=0, wear=.5, dirt=.5),
    'greenglow': dict(a=0x0a2000, b=0x103000, r=(.4, .5), m=0, n=5, bump=0, glow=0x55d828, gs=1),
    'pinkglow': dict(a=0x200014, b=0x300020, r=(.4, .5), m=0, n=5, bump=0, glow=0xf02ca0, gs=1),
    'violetglow': dict(a=0x0a0424, b=0x140a38, r=(.4, .5), m=0, n=5, bump=0, glow=0x7a50ff, gs=1),
    'emberglow': dict(a=0x200800, b=0x301000, r=(.4, .5), m=0, n=5, bump=0, glow=0xff6010, gs=1),
    'soulfire': dict(a=0x050505, b=0x0a0a0a, r=(.9, .95), m=0, n=4, bump=0, glow=0xffffff, gs=1),
    'soulhot':  dict(a=0x050505, b=0x0a0a0a, r=(.9, .95), m=0, n=4, bump=0, glow=0xffffff, gs=1),
    'bloodpool': dict(a=0x2a0204, b=0x5c060a, r=(.10, .22), m=0, n=6, bump=.15, glow=0x6a0408, gs=1),
    # Ossuary Wastes
    'mossstone': dict(a=0x282b1f, b=0x565a40, r=(.66, .92), m=0, n=3.0, bump=1, edge=0x8a8c68, em=0, wear=.45, dirt=1, crack=1.5),
    'mossstonelt': dict(a=0x3b3f2e, b=0x75775a, r=(.64, .9), m=0, n=3.6, bump=.9, edge=0xacac88, em=0, wear=.5, dirt=1, crack=1.2),
    'gravedirt': dict(a=0x0d0f09, b=0x1f2116, r=(.9, .98), m=0, n=9, bump=.7, dirt=.4),
    'root':     dict(a=0x1c140c, b=0x43331f, r=(.8, .95), m=0, n=18, bump=.8, edge=0x6c5638, em=0, wear=.4, dirt=.7),
    'mossrug':  dict(a=0x10190f, b=0x29402a, r=(.88, .98), m=0, n=22, bump=.6, edge=0x4a6440, em=0, wear=.5, dirt=.95),
    'oldbrass': dict(a=0x3a3a1a, b=0x7c7a3e, r=(.4, .65), m=.9, n=14, bump=.3, edge=0xc0bc78, em=1, wear=.6, dirt=1),
    'rustiron': dict(a=0x1c1710, b=0x43372a, r=(.55, .82), m=.7, n=13, bump=.6, edge=0x86755c, em=.8, wear=.6, dirt=.9),
    'bonepot':  dict(a=0x5c553f, b=0x9c9272, r=(.55, .8), m=0, n=8, bump=.5, edge=0xccc4a0, em=0, wear=.6, dirt=.95),
    'soulpool': dict(a=0x07100a, b=0x12241a, r=(.5, .8), m=0, n=2.2, bump=.6, glow=0x55d828, gs=1, molten=1.2, vein=.26, hot0=0x0c4a10, hot1=0x4fd024),
    'gravelight': dict(a=0x070c06, b=0x101a0e, r=(.7, .9), m=0, n=8, bump=1, glow=0x55d828, gs=1, molten=7, hot0=0x0c4a10, hot1=0x48c422),
    'soulflame': dict(a=0x040804, b=0x040804, r=(.9, .9), m=0, n=5, bump=0, glow=0x58d82a, gs=1),
    # Abyssal Throne
    'nightstone': dict(a=0x151926, b=0x2c3245, r=(.58, .84), m=0, n=2.4, bump=.4, edge=0x5c6784, em=0, wear=.45, dirt=.8, crack=.9),
    'nightstonelt': dict(a=0x272d3d, b=0x4c566e, r=(.54, .8), m=0, n=2.8, bump=.4, edge=0x8792b0, em=0, wear=.5, dirt=.8, crack=.8),
    'voidmortar': dict(a=0x05050c, b=0x0e0e1a, r=(.8, .95), m=0, n=9, bump=.3, dirt=.4),
    'kingiron': dict(a=0x1a1b2c, b=0x3c3e5c, r=(.32, .55), m=.9, n=14, bump=.3, edge=0x9698c8, em=1, wear=.7, dirt=.7),
    'nightrug': dict(a=0x150b24, b=0x371d58, r=(.9, .98), m=0, n=22, bump=.4, edge=0x573a80, em=0, wear=.4, dirt=.9),
    'voidpool': dict(a=0x06040f, b=0x120c26, r=(.3, .6), m=0, n=2.2, bump=.5, glow=0x7a50ff, gs=1, molten=1.1, vein=.24, hot0=0x260c78, hot1=0x7a48ff),
    'starlight': dict(a=0x05040c, b=0x0e0a1e, r=(.4, .7), m=0, n=8, bump=.4, glow=0x7a50ff, gs=1, molten=6, hot0=0x200a68, hot1=0x7446f4),
    'voidflame': dict(a=0x06040c, b=0x06040c, r=(.9, .9), m=0, n=5, bump=0, glow=0x7c54ff, gs=1),
    # Underfoot. Darker and quieter than the walls, and never shiny except where it is meant to be wet.
    'flag':     dict(a=0x1b1817, b=0x332e2c, r=(.76, .94), m=0, n=2.6, bump=.35, edge=0x4c4440, em=0, wear=.3, dirt=.9, crack=.9),
    'flaglt':   dict(a=0x211d1c, b=0x3c3633, r=(.74, .92), m=0, n=2.8, bump=.35, edge=0x564d47, em=0, wear=.3, dirt=.9, crack=.9),
    'flagworn': dict(a=0x292422, b=0x453e39, r=(.62, .8), m=0, n=2.2, bump=.2, edge=0x5c524b, em=0, wear=.3, dirt=.8),
    'flagwet':  dict(a=0x1b1817, b=0x332e2c, r=(.76, .94), m=0, n=2.6, bump=.3, edge=0x4c4440, em=0, wear=.3, dirt=.9, wet=.22),
    'trimstone': dict(a=0x2c2826, b=0x504844, r=(.68, .88), m=0, n=3.4, bump=.4, edge=0x74685e, em=0, wear=.45, dirt=.9),
    'inlay':    dict(a=0x24201f, b=0x453e3a, r=(.48, .68), m=.9, n=14, bump=.3, edge=0x7c7068, em=1, wear=.5, dirt=1),
    'mossflag': dict(a=0x1d2017, b=0x383b2a, r=(.78, .95), m=0, n=2.4, bump=.4, edge=0x52553c, em=0, wear=.3, dirt=.95, crack=.9),
    'mossflaglt': dict(a=0x232619, b=0x424531, r=(.76, .94), m=0, n=2.6, bump=.4, edge=0x5e6146, em=0, wear=.3, dirt=.95, crack=.9),
    'mossflagworn': dict(a=0x2c2e20, b=0x4d4f39, r=(.66, .84), m=0, n=2.2, bump=.2, edge=0x666a4c, em=0, wear=.3, dirt=.85),
    'mossflagwet': dict(a=0x1d2017, b=0x383b2a, r=(.78, .95), m=0, n=2.4, bump=.3, edge=0x52553c, em=0, wear=.3, dirt=.95, wet=.2),
    'mosstrim': dict(a=0x32352a, b=0x5c5e48, r=(.7, .9), m=0, n=3.2, bump=.5, edge=0x7c7e62, em=0, wear=.45, dirt=.95),
    'nightflag': dict(a=0x0e121b, b=0x1e2531, r=(.68, .88), m=0, n=2.0, bump=.22, edge=0x333d50, em=0, wear=.3, dirt=.85, crack=.6),
    'nightflaglt': dict(a=0x121722, b=0x252d3b, r=(.66, .86), m=0, n=2.2, bump=.22, edge=0x3c475c, em=0, wear=.3, dirt=.85, crack=.6),
    'nightflagworn': dict(a=0x1a202d, b=0x303a4a, r=(.56, .74), m=0, n=1.8, bump=.15, edge=0x465268, em=0, wear=.3, dirt=.75),
    'nightflagwet': dict(a=0x0e121b, b=0x1e2531, r=(.68, .88), m=0, n=2.0, bump=.2, edge=0x333d50, em=0, wear=.3, dirt=.85, wet=.16),
    'nighttrim': dict(a=0x202737, b=0x3c4659, r=(.6, .8), m=0, n=2.8, bump=.3, edge=0x66738e, em=0, wear=.45, dirt=.85),
    'oldgold':  dict(a=0x3d2f17, b=0x86693a, r=(.42, .62), m=1, n=15, bump=.2, edge=0xc2a266, em=1, wear=.6, dirt=1),
    # Leaded glass and woven rugs: flat clear colours, so the pattern reads from across a room
    'panedim':  dict(a=0x0a0503, b=0x140a06, r=(.35, .5), m=0, n=5, bump=.1, glow=0x46160a, gs=1),
    'pane':     dict(a=0x0a0503, b=0x140a06, r=(.35, .5), m=0, n=5, bump=.1, glow=0x8c360c, gs=1),
    'panehot':  dict(a=0x0a0503, b=0x140a06, r=(.35, .5), m=0, n=5, bump=.1, glow=0xe07a24, gs=1),
    'mosspanedim': dict(a=0x050a04, b=0x0a1208, r=(.35, .5), m=0, n=5, bump=.1, glow=0x1c3416, gs=1),
    'mosspane': dict(a=0x050a04, b=0x0a1208, r=(.35, .5), m=0, n=5, bump=.1, glow=0x366a22, gs=1),
    'mosspanehot': dict(a=0x050a04, b=0x0a1208, r=(.35, .5), m=0, n=5, bump=.1, glow=0x86cc4c, gs=1),
    'nightpanedim': dict(a=0x05040c, b=0x0a0814, r=(.35, .5), m=0, n=5, bump=.1, glow=0x1e1a4c, gs=1),
    'nightpane': dict(a=0x05040c, b=0x0a0814, r=(.35, .5), m=0, n=5, bump=.1, glow=0x4a32a4, gs=1),
    'nightpanehot': dict(a=0x05040c, b=0x0a0814, r=(.35, .5), m=0, n=5, bump=.1, glow=0xa494f0, gs=1),
    'rugbright': dict(a=0x50100f, b=0x86201a, r=(.88, .98), m=0, n=30, bump=.4, dirt=.6),
    'rugpale':  dict(a=0x54391e, b=0x7e5e34, r=(.85, .96), m=0, n=30, bump=.4, dirt=.7),
    'mossrugbright': dict(a=0x2c4a26, b=0x466c3a, r=(.88, .98), m=0, n=30, bump=.4, dirt=.6),
    'mossrugpale': dict(a=0x525038, b=0x7c7854, r=(.85, .96), m=0, n=30, bump=.4, dirt=.7),
    'nightrugbright': dict(a=0x2c1a50, b=0x452a76, r=(.88, .98), m=0, n=30, bump=.4, dirt=.6),
    'nightrugpale': dict(a=0x4e5468, b=0x767e94, r=(.85, .96), m=0, n=30, bump=.4, dirt=.7),
    # Distant ruins: one grey, tinted by the game for each realm
    'ruin':     dict(a=0x6a6a6a, b=0xa8a8a8, r=(.9, .98), m=0, n=2.6, bump=.8, edge=0xc8c8c8, em=0, wear=.3, dirt=1, crack=.8),
    # Cinder Halls
    'basalt': dict(a=0x23201f, b=0x48413e, r=(.66, .9), m=0, n=3.2, bump=.9, edge=0x7f7064, em=0, wear=.5, dirt=.95, crack=1.6),
    'basaltlt': dict(a=0x34302e, b=0x645a54, r=(.62, .88), m=0, n=3.6, bump=.8, edge=0x9c8c7e, em=0, wear=.55, dirt=.95, crack=1.2),
    'mortar':   dict(a=0x0d0a09, b=0x1b1512, r=(.9, .98), m=0, n=9, bump=.6, dirt=.4),
    'iron':     dict(a=0x1a1716, b=0x3a2f2a, r=(.45, .72), m=.85, n=15, bump=.4, edge=0x7d6c5f, em=1, wear=.7, dirt=.8),
    'clay':     dict(a=0x4f2a19, b=0x8b4e2d, r=(.5, .75), m=0, n=8, bump=.4, edge=0xc78a5e, em=0, wear=.6, dirt=.9),
    'wax':      dict(a=0xa98c60, b=0xe0cba0, r=(.4, .55), m=0, n=8, bump=.2, dirt=.6),
    'lava':     dict(a=0x120906, b=0x2a130b, r=(.7, .9), m=0, n=2.2, bump=1, glow=0xff5a12, gs=1.0, molten=1.35, vein=.2),
    'coal':     dict(a=0x0e0a09, b=0x241914, r=(.7, .9), m=0, n=8, bump=1, glow=0xff6a1f, gs=1.0, molten=9),
    'flame':    dict(a=0x100400, b=0x100400, r=(.9, .9), m=0, n=5, bump=0, glow=0xff8a2c, gs=1.0),
}


class Nodes:
    def __init__(self, tree):
        self.t = tree

    def __call__(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            s = n.inputs[k]
            if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                s.default_value = v
        return n

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        return self('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]

    def ramp(self, x, lo, hi):
        return self('ShaderNodeMapRange', {'Value': x, 'From Min': lo, 'From Max': hi}, clamp=True, interpolation_type='SMOOTHSTEP').outputs[0]

    def mix(self, f, a, b):
        n = self('ShaderNodeMix', data_type='RGBA')
        for s, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, s)
            else:
                s.default_value = v
        return n.outputs[2]

    def mixf(self, f, a, b):
        return self('ShaderNodeMix', {0: f, 2: a, 3: b}, data_type='FLOAT').outputs[0]


SOCK = {}


def get_surface(name):
    if name in bpy.data.materials and name in SOCK:
        return bpy.data.materials[name]
    d = SURF[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N = Nodes(t)
    co = N('ShaderNodeTexCoord').outputs['Object']
    s = d['n']
    big = N('ShaderNodeTexNoise', {'Vector': co, 'Scale': s * .35, 'Detail': 3.0}).outputs[0]
    mid = N('ShaderNodeTexNoise', {'Vector': co, 'Scale': s, 'Detail': 8.0, 'Roughness': .62}).outputs[0]
    fine = N('ShaderNodeTexNoise', {'Vector': co, 'Scale': s * 5, 'Detail': 4.0}).outputs[0]
    tone = N.math('ADD', N.math('MULTIPLY', big, .55), N.math('MULTIPLY', mid, .45))
    tone = N.ramp(tone, .36, .64)
    col = N.mix(tone, lin(d['a']), lin(d['b']))
    rough = N.mixf(N.ramp(fine, .35, .65), d['r'][0], d['r'][1])
    metal = float(d['m'])
    height = N.math('ADD', N.math('MULTIPLY', mid, .7), N.math('MULTIPLY', fine, .3))
    if d.get('crack'):
        warp = N('ShaderNodeVectorMath', {0: co, 1: N('ShaderNodeTexNoise', {'Vector': co, 'Scale': 2.5, 'Detail': 4.0}).outputs[1]}, operation='ADD').outputs[0]
        vor = N('ShaderNodeTexVoronoi', {'Vector': warp, 'Scale': d['crack']}, feature='DISTANCE_TO_EDGE').outputs[0]
        gate = N.ramp(N('ShaderNodeTexNoise', {'Vector': co, 'Scale': 1.1}).outputs[0], .46, .58)
        crack = N.math('MULTIPLY', N.math('SUBTRACT', 1.0, N.ramp(vor, .004, .028)), gate)
        col = N.mix(N.math('MULTIPLY', crack, .85), col, lin(0x0b0807))
        height = N.math('SUBTRACT', height, N.math('MULTIPLY', crack, .8))
    if d.get('wet'):        # water standing in the low places: dark, smooth and mirror-flat
        pool = N.ramp(N('ShaderNodeTexNoise', {'Vector': co, 'Scale': .9, 'Detail': 3.0, 'Distortion': .6}).outputs[0], .50, .56)
        col = N.mix(N.math('MULTIPLY', pool, .5), col, lin(0x050608))
        rough = N.mixf(pool, rough, d['wet'])
        height = N.mixf(pool, height, .5)
    # Grime gathers in cavities, edges get rubbed bright: this is the shared look.
    ao = N('ShaderNodeAmbientOcclusion', {'Distance': .09}, samples=5, only_local=True).outputs['AO']
    cav = N.math('MULTIPLY', N.math('SUBTRACT', 1.0, N.ramp(ao, .35, .95)), d.get('dirt', .5))
    grime = N.mix(.82, col, lin(0x0c0706))
    col = N.mix(cav, col, grime)
    if 'edge' in d:
        bev = N('ShaderNodeBevel', {'Radius': .014}, samples=6).outputs[0]
        geo = N('ShaderNodeNewGeometry').outputs['Normal']
        dot = N('ShaderNodeVectorMath', {0: bev, 1: geo}, operation='DOT_PRODUCT').outputs['Value']
        e = N.ramp(N.math('SUBTRACT', 1.0, dot), .004, .07)
        e = N.math('MULTIPLY', e, N.ramp(mid, .36, .56))
        e = N.math('MULTIPLY', N.math('MULTIPLY', e, N.ramp(ao, .55, .9)), d['wear'])
        col = N.mix(e, col, lin(d['edge']))
        metal = N.mixf(e, metal, float(d['em']))
        rough = N.mixf(e, rough, .34 if d['em'] else .6)
    # Creatures only (the attributes read 0 elsewhere): burnt extremities, light from above settled into the paint.
    soot = N('ShaderNodeAttribute', attribute_name='soot').outputs['Fac']
    form = N('ShaderNodeAttribute', attribute_name='form').outputs['Fac']
    if 'glow' not in d or d.get('molten'):
        nz = N('ShaderNodeSeparateXYZ', {0: N('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
        under = N.math('MULTIPLY', N.math('SUBTRACT', 1.0, N.ramp(nz, -.9, .5)), form)
        col = N.mix(N.math('MULTIPLY', under, .4), col, N.mix(.75, col, lin(0x0a0509)))
        s2 = N.math('MULTIPLY', N.ramp(N.math('ADD', soot, N.math('MULTIPLY', N.math('SUBTRACT', mid, .5), .9)), .1, .9), form)
        col = N.mix(s2, col, N.mix(.72, col, lin(0x0d0a0a)))
    glow = None
    if 'glow' in d:
        g = 1.0
        if d.get('molten'):
            w2 = N('ShaderNodeVectorMath', {0: co, 1: N('ShaderNodeTexNoise', {'Vector': co, 'Scale': d['molten'] * .8, 'Detail': 5.0}).outputs[1]}, operation='ADD').outputs[0]
            vor = N('ShaderNodeTexVoronoi', {'Vector': w2, 'Scale': d['molten']}, feature='DISTANCE_TO_EDGE').outputs[0]
            g = N.math('ADD', N.math('SUBTRACT', 1.0, N.ramp(vor, .005, d.get('vein', .13))), N.math('MULTIPLY', N.ramp(big, .54, .72), d.get('fill', .55)), clamp=True)
            height = N.math('SUBTRACT', height, N.math('MULTIPLY', g, .8))
            hot = N.mix(N.math('POWER', g, 2.0) if g != 1.0 else 1.0, lin(d.get('hot0', 0x8a1402)), lin(d.get('hot1', 0xf55a10)))      # the engine's exposure lifts these towards yellow, so they start red
            glow = N.mix(g, (0, 0, 0, 1), hot)
        else:
            glow = N.mix(1.0, (0, 0, 0, 1), lin(d['glow']))
            if name == 'soulfire':      # hot at the skull, dying down along the licks; the paint is what the game tints
                st = N('ShaderNodeMapping', {0: co, 3: (9.0, 9.0, 2.6)}).outputs[0]
                f = N('ShaderNodeTexNoise', {'Vector': st, 'Scale': 1.0, 'Detail': 4.0, 'Distortion': 1.2}).outputs[0]
                hot = N.math('MULTIPLY', N.math('SUBTRACT', 1.0, soot), N.mixf(N.ramp(f, .34, .64), .22, 1.0))
                glow = N.mix(hot, (.012, .012, .012, 1), (.80, .80, .80, 1))
            if name == 'flame':
                z = N('ShaderNodeSeparateXYZ', {0: N('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
                glow = N.mix(N.ramp(z, .05, .8), lin(0xff6c12), lin(0xd83404))
    bump = N('ShaderNodeBump', {'Height': height, 'Strength': d['bump'], 'Distance': .02 if s < 6 else .007}).outputs[0]
    bsdf = N('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Metallic': metal, 'Normal': bump})
    if glow is not None:
        t.links.new(glow, bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 4 * d['gs']
    out = N('ShaderNodeOutputMaterial', {'Surface': bsdf.outputs[0]})
    out.name = 'OUT'
    emit = N('ShaderNodeEmission')
    img = N('ShaderNodeTexImage')
    SOCK[name] = dict(color=col, rough=rough, metal=metal, glow=glow, bsdf=bsdf, out=out, emit=emit, img=img)
    return m


# ---------------------------------------------------------------- baking

def unwrap(ob, size):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name='st')
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=2.2 / size, area_weight=.3)
        bpy.ops.object.mode_set(mode='OBJECT')


def bake(ob, name, size, outdir, ao_dist=.35, samples=8, glow=True):
    """UV-unwraps and bakes albedo / normal / roughness / metallic / AO (+ emissive) for one object."""
    sc = bpy.context.scene
    os.makedirs(outdir, exist_ok=True)
    unwrap(ob, size)
    sc.render.bake.margin = 6
    sc.world = sc.world or bpy.data.worlds.new('w')
    sc.world.light_settings.distance = ao_dist
    mats = [m.name for m in ob.data.materials]
    files = {}
    has_glow = glow and any(SOCK[m]['glow'] is not None for m in mats)
    for ch in ['color', 'normal', 'rough', 'metal', 'ao'] + (['glow'] if has_glow else []):
        im = bpy.data.images.new(f'{name}_{ch}', size, size, alpha=False)
        im.colorspace_settings.name = 'sRGB' if ch in ('color', 'glow') else 'Non-Color'
        for m in mats:
            k = SOCK[m]
            t = bpy.data.materials[m].node_tree
            k['img'].image = im
            t.nodes.active = k['img']
            if ch in ('normal', 'ao'):
                t.links.new(k['bsdf'].outputs[0], k['out'].inputs['Surface'])
            else:
                src = k[ch]
                e = k['emit'].inputs['Color']
                for l in list(e.links):
                    t.links.remove(l)
                if isinstance(src, bpy.types.NodeSocket):
                    t.links.new(src, e)
                else:
                    x = float(src or 0)
                    e.default_value = (x, x, x, 1)
                t.links.new(k['emit'].outputs[0], k['out'].inputs['Surface'])
        sc.cycles.samples = samples if ch != 'ao' else 16
        bpy.ops.object.bake(type={'normal': 'NORMAL', 'ao': 'AO'}.get(ch, 'EMIT'))
        p = os.path.join(outdir, f'{name}_{ch}.png')
        im.filepath_raw = p
        im.file_format = 'PNG'
        im.save()
        files[ch] = p
    return files


def baked_material(name, files, glow_strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    def tex(ch):
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(files[ch], check_existing=True)
        n.image.colorspace_settings.name = 'sRGB' if ch in ('color', 'glow') else 'Non-Color'
        return n.outputs[0]
    t.links.new(tex('color'), b.inputs['Base Color'])
    t.links.new(tex('rough'), b.inputs['Roughness'])
    t.links.new(tex('metal'), b.inputs['Metallic'])
    nm = t.nodes.new('ShaderNodeNormalMap')
    t.links.new(tex('normal'), nm.inputs['Color'])
    t.links.new(nm.outputs[0], b.inputs['Normal'])
    if 'glow' in files:
        t.links.new(tex('glow'), b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = glow_strength
    return m


def use_baked(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set('material_index', [0] * len(ob.data.polygons))
    ob.data.update()


# ---------------------------------------------------------------- rig

def make_rig(bones, name='rig'):
    """bones: name -> (parent, head). Each bone points up so rest rotations stay simple."""
    arm = bpy.data.armatures.new(name)
    a = bpy.data.objects.new(name, arm)
    bpy.context.collection.objects.link(a)
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.mode_set(mode='EDIT')
    for b, (par, head) in bones.items():
        e = arm.edit_bones.new(b)
        e.head = head
        e.tail = Vector(head) + Vector((0, 0, .1))
        if par:
            e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')
    return a


def bind(ob, rig):
    ob.parent = rig
    m = ob.modifiers.new('rig', 'ARMATURE')
    m.object = rig


def apply_pose(rig, pose, offset=(0, 0, 0), root='hips'):
    """pose: bone -> Quaternion in model axes, relative to the parent's motion."""
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        rest = pb.bone.matrix_local.to_quaternion()
        q = pose.get(pb.name, Quaternion())
        pb.rotation_quaternion = rest.inverted() @ q @ rest
        pb.location = rest.inverted() @ Vector(offset) if pb.name == root else (0, 0, 0)
    bpy.context.view_layer.update()


def export_usdz(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.wm.usd_export(filepath=path, selected_objects_only=True, export_animation=False, export_armatures=True,
                          only_deform_bones=False, convert_orientation=True, export_global_forward_selection='NEGATIVE_Z',
                          export_global_up_selection='Y', root_prim_path='/root', export_textures_mode='NEW',
                          generate_preview_surface=True, convert_world_material=False, export_lights=False, export_cameras=False, export_custom_properties=False)


# ---------------------------------------------------------------- preview from the game camera

def game_camera(target=(0, 0, 0), height_units=545, fov=25, res=(1280, 592)):
    """45 degree azimuth, 30 degree elevation, looking toward +x,+y: the in-game view."""
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = math.radians(fov)
    dist = height_units * UNIT / 2 / math.tan(math.radians(fov) / 2)
    el = math.radians(30)
    d = Vector((math.cos(el) * math.sqrt(.5), math.cos(el) * math.sqrt(.5), -math.sin(el)))
    cam.location = Vector(target) - d * dist
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    return cam


def light(kind, loc, color, energy, **kw):
    l = bpy.data.lights.new('l', kind)
    l.color = lin(color)[:3]
    l.energy = energy
    for k, v in kw.items():
        setattr(l, k, v)
    o = bpy.data.objects.new('l', l)
    o.location = loc
    bpy.context.collection.objects.link(o)
    return o


def world(color, strength):
    w = bpy.data.worlds.new('world')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = lin(color)
    w.node_tree.nodes['Background'].inputs[1].default_value = strength
    bpy.context.scene.world = w


def render(path, samples=48):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
