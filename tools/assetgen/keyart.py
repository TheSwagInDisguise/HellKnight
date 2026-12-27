"""Menu and icon art rendered from the game's own models: python keyart.py title|icon out.png [samples] [width]"""
import sys, math
from lib import *
import clips, export, cinder
which, out = sys.argv[1], sys.argv[2]
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 12
width = int(sys.argv[4]) if len(sys.argv) > 4 else (900 if which == 'title' else 512)
sc = reset()


def actor(name, clip, frame, loc, yaw, scale=1):
    ob = export.CHARS[name][1]().object(name)
    rig = make_rig(export.CHARS[name][0], 'r' + name)
    bind(ob, rig)
    ps = list(clips.poses(name, clip))
    apply_pose(rig, *ps[int(frame * (len(ps) - 1))])
    dg = bpy.context.evaluated_depsgraph_get()
    f = bpy.data.objects.new(name, bpy.data.meshes.new_from_object(ob.evaluated_get(dg)))
    bpy.context.collection.objects.link(f)
    bpy.data.objects.remove(ob)
    f.location, f.rotation_euler, f.scale = loc, (0, 0, math.radians(yaw)), (scale,) * 3
    return f


def piece(kit, name, loc, yaw=0):
    o = export.KITS[kit][0][name]().object(name)
    o.location, o.rotation_euler = loc, (0, 0, math.radians(yaw))
    return o


def haze(y, color, strength, size, z):
    """A soft glowing card standing in for lit smoke."""
    me = bpy.data.meshes.new('haze')
    w, h = size
    me.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new('haze', me)
    bpy.context.collection.objects.link(o)
    o.location = (0, y, z)
    m = bpy.data.materials.new('haze')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N = Nodes(t)
    co = N('ShaderNodeTexCoord')
    ma = N('ShaderNodeMapping', {'Vector': co.outputs['Object']})
    ma.inputs['Scale'].default_value = (1 / w, 1, 1 / h)
    g = N('ShaderNodeTexGradient', {'Vector': ma.outputs[0]})
    g.gradient_type = 'SPHERICAL'
    n = N('ShaderNodeTexNoise', {'Vector': co.outputs['Object'], 'Scale': .9, 'Detail': 6})
    a = N('ShaderNodeMath', {0: g.outputs['Fac'], 1: n.outputs[0]})
    a.operation = 'MULTIPLY'
    e = N('ShaderNodeEmission', {'Color': lin(color), 'Strength': strength})
    mix = N('ShaderNodeMixShader', {0: a.outputs[0], 1: N('ShaderNodeBsdfTransparent').outputs[0], 2: e.outputs[0]})
    N('ShaderNodeOutputMaterial', {'Surface': mix.outputs[0]})
    me.materials.append(m)
    o.visible_shadow = False
    return o


cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
bpy.context.collection.objects.link(cam)
sc.camera = cam
world(0x20140f, .15)
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = -.15
if which == 'title':
    actor('knight', 'idle', 0, (0, 0, 0), -78)
    piece('cinder_kit', 'door', (0, 12.4, 0))
    for s in (-1, 1):
        for k in range(4):
            piece('cinder_kit', 'wall3' if k % 2 else 'wall0', (s * (1.9 + 1.28 * k), 12.4, 0))
    for i in range(3):
        for s in (-1, 1):
            piece('cinder_kit', 'pillar', (s * (2.7 + .25 * i), 1.2 + 2.9 * i, 0))
        for s in (-1, 1):
            piece('cinder_props', 'brazier', (s * 1.75, 2.5 + 2.9 * i, 0))
            o = piece('cinder_props', 'flame', (s * 1.75, 2.5 + 2.9 * i, 1.12))
            o.scale = (2, 2, 2)
            light('POINT', (s * 1.75, 2.4 + 2.9 * i, 1.7), 0xff7a30, 90, shadow_soft_size=.25)
    for x in range(-2, 3):
        for y in range(-2, 6):
            piece('cinder_kit', f'floor{(x * 3 + y) % 3}', (x * 2.56, y * 2.56, 0), 90 * ((x + y) % 4))
    haze(12.9, 0xff3c0c, 4.0, (2.2, 2.4), 1.0)
    haze(12.0, 0xc02408, .8, (7, 4.5), 2.4)
    haze(6.6, 0xa01c06, .35, (5, 1.6), .5)
    a = light('AREA', (0, 12, 6.5), 0xff5a20, 700, size=4)
    a.rotation_euler = (math.radians(-70), 0, 0)
    k = light('AREA', (-3.4, -4.2, 4.2), 0xffe0c4, 260, size=1.6)
    k.rotation_euler = (Vector((0, 0, 1.2)) - k.location).to_track_quat('-Z', 'Y').to_euler()
    r = light('AREA', (2.6, 2.2, 3.0), 0xff5522, 380, size=1)
    r.rotation_euler = (Vector((0, 0, 1.4)) - r.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 42
    cam.location = (0, -8.6, 1.25)
    cam.rotation_euler = (Vector((0, 0, .80)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = width, int(width * .46)
else:
    actor('knight', 'idle', 0, (0, 0, 0), -62)
    haze(1.6, 0xd02806, 2.6, (1.05, 1.05), 1.95)
    k = light('AREA', (-2.4, -3.2, 3.4), 0xffe6d0, 230, size=1.2)
    k.rotation_euler = (Vector((0, 0, 1.8)) - k.location).to_track_quat('-Z', 'Y').to_euler()
    for s in (-1, 1):
        r = light('AREA', (s * 1.8, 1.6, 2.6), 0xff5a20, 330, size=.8)
        r.rotation_euler = (Vector((0, 0, 1.8)) - r.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 122
    cam.location = (0, -5.2, 1.7)
    cam.rotation_euler = (Vector((.03, 0, 1.86)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x = sc.render.resolution_y = width
render(out, samples)
