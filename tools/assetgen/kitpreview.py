"""Quick look at unbaked room pieces: python kitpreview.py <kit> out.png piece..."""
import sys, math
from lib import *
import export
name, out, want = sys.argv[1], sys.argv[2], sys.argv[3:]
sc = reset()
parts = export.KITS[name][0]
want = want or list(parts)
cols = 5
for i, k in enumerate(want):
    o = parts[k]().object(k)
    print(k, tris(o))
    o.location = Vector((1, -1, 0)) * (i % cols * 2.1) + Vector((-1, -1, 0)) * (i // cols * 3.6)
rows = (len(want) - 1) // cols + 1
world(0x8a8690, .9)
s = light('SUN', (0, 0, 5), 0xffffff, 3); s.rotation_euler = (math.radians(35), 0, math.radians(-20))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 16
sc.render.resolution_x = 1300; sc.render.resolution_y = int(1300 * (rows * 3.4 + 1.2) / 16)
c = Vector((1, -1, 0)) * (cols - 1) * 1.05 + Vector((-1, -1, 0)) * (rows - 1) * 1.8 + Vector((0, 0, 1.3)); d = Vector((.612, .612, -.5))
cam.location = c - d * 50; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
render(out, 6)
