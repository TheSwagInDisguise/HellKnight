"""Contact sheet of exported room pieces as the game loads them: python kitcheck.py cinder_kit out.png"""
import sys, math, os
from lib import *
name, out = sys.argv[1], sys.argv[2]
sc = reset()
bpy.ops.wm.usd_import(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../HellKnight/Models3D', name + '.usdz'))
obs = [o for o in bpy.data.objects if o.type == 'MESH']
cols = 5
for i, o in enumerate(obs):
    m = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = Matrix.Translation(Vector((1, -1, 0)) * (i % cols * 3.1) + Vector((-1, -1, 0)) * (i // cols * 5.0)) @ m
rows = (len(obs) - 1) // cols + 1
world(0x8a8690, .9)
s = light('SUN', (0, 0, 5), 0xffffff, 3); s.rotation_euler = (math.radians(35), 0, math.radians(-20))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 24
sc.render.resolution_x = 1400; sc.render.resolution_y = int(1400 * (rows * 3.7 + 2) / 24)
c = Vector((1, -1, 0)) * (cols - 1) * 1.55 + Vector((-1, -1, 0)) * (rows - 1) * 2.5 + Vector((0, 0, 1.2)); d = Vector((.612, .612, -.5))
cam.location = c - d * 50; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'Standard'
render(out, 12)
print([o.name for o in obs])
