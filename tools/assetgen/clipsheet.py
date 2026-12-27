"""Contact sheet of a character's clips from the game camera angle: python clipsheet.py knight out.png [azimuth]"""
import sys, math, os
from lib import *
import clips, export
name, out = sys.argv[1], sys.argv[2]
yaw = float(sys.argv[3]) if len(sys.argv) > 3 else -45
sc = reset()
bones, cl, _ = clips.SETS[name]
src = export.CHARS[name][1]()
base = src.object(name)
for m in base.data.materials:          # flat colours keep this quick
    d = SURF[m.name]; t = m.node_tree; t.nodes.clear(); N = Nodes(t)
    b = N('ShaderNodeBsdfPrincipled', {'Base Color': lin(d['b']), 'Roughness': .6}) if 'glow' not in d else N('ShaderNodeEmission', {'Color': lin(d['glow']), 'Strength': 2.0})
    N('ShaderNodeOutputMaterial', {'Surface': b.outputs[0]})
rows = list(cl)
cols = 7
sx, sy = 2.5, 2.7
for r, c in enumerate(rows):
    ps = list(clips.poses(name, c))
    for k in range(cols):
        pose, off = ps[min(len(ps) - 1, round(k * (len(ps) - (0 if cl[c][1] else 1)) / (cols if cl[c][1] else cols - 1)))]
        ob = base.copy(); bpy.context.collection.objects.link(ob)
        rig = make_rig(bones, f'r{r}_{k}'); bind(ob, rig); apply_pose(rig, pose, off)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); f = bpy.data.objects.new('f', me); bpy.context.collection.objects.link(f)
        f.rotation_euler = (0, 0, math.radians(yaw)); f.location = (k * sx, 0, -r * sy)
        bpy.data.objects.remove(ob); bpy.data.objects.remove(rig)
bpy.data.objects.remove(base)
world(0x9a949c, 1.0)
s = light('SUN', (0, 0, 5), 0xffffff, 3); s.rotation_euler = (math.radians(40), 0, math.radians(30))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; W, H = cols * sx, len(rows) * sy
sc.render.resolution_x = 1400; sc.render.resolution_y = int(1400 * H / W)
cam.data.ortho_scale = max(W, H)
c = Vector(((cols - 1) * sx / 2, 0, -(len(rows) - 1) * sy / 2 + .95)); d = Vector((0, 1, -.36)).normalized()
cam.location = c - d * 40; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'Standard'
render(out, 4)
