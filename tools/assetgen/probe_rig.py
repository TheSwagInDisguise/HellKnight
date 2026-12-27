import bpy, sys, math
from mathutils import Vector
out=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.25,depth=2,location=(0,0,1))
o=bpy.context.object
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.bisect  # noqa
bpy.ops.object.mode_set(mode='OBJECT')
import bmesh
bm=bmesh.new(); bm.from_mesh(o.data)
for i in range(1,16):
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,-1+i/8),plane_no=(0,0,1))
bm.to_mesh(o.data); bm.free()
o.data.uv_layers.new(name='st') if not o.data.uv_layers else None
arm=bpy.data.armatures.new('rig'); a=bpy.data.objects.new('rig',arm); bpy.context.collection.objects.link(a)
bpy.context.view_layer.objects.active=a; bpy.ops.object.mode_set(mode='EDIT')
b1=arm.edit_bones.new('low'); b1.head=(0,0,0); b1.tail=(0,0,1)
b2=arm.edit_bones.new('high'); b2.head=(0,0,1); b2.tail=(0,0,2); b2.parent=b1
bpy.ops.object.mode_set(mode='OBJECT')
g1=o.vertex_groups.new(name='low'); g2=o.vertex_groups.new(name='high')
for v in o.data.vertices:
    z=(o.matrix_world@v.co).z; w=min(1,max(0,(z-.8)/.4)); g1.add([v.index],1-w,'REPLACE'); g2.add([v.index],w,'REPLACE')
o.parent=a; m=o.modifiers.new('a','ARMATURE'); m.object=a
mat=bpy.data.materials.new('m'); mat.use_nodes=True; p=mat.node_tree.nodes['Principled BSDF']
p.inputs['Base Color'].default_value=(.7,.05,.04,1); p.inputs['Roughness'].default_value=.4; o.data.materials.append(mat)
bpy.ops.wm.usd_export(filepath=out,export_animation=False,export_armatures=True,only_deform_bones=False,convert_orientation=True,export_global_forward_selection='NEGATIVE_Z',export_global_up_selection='Y',root_prim_path='/root')
