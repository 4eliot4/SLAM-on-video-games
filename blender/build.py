import bpy as b,csv,math,os
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=8
s.view_settings.view_transform='Standard'
s.world=b.data.worlds.new('Night');s.world.color=(.006,.009,.014)
def mat(name,col=None,opacity=1):
 m=b.data.materials.new(name);m.use_nodes=True
 nodes=m.node_tree.nodes;nodes.clear();link=m.node_tree.links.new
 out=nodes.new('ShaderNodeOutputMaterial');out.location=(450,0)
 e=nodes.new('ShaderNodeEmission');e.location=(0,-80)
 if col:
  e.inputs[0].default_value=(*col,1);m.diffuse_color=(*col,opacity)
 else:
  a=nodes.new('ShaderNodeAttribute');a.attribute_name='Col';a.location=(-240,0)
  link(a.outputs['Color'],e.inputs[0])
 if opacity<1:
  trans=nodes.new('ShaderNodeBsdfTransparent');trans.location=(0,110)
  mix=nodes.new('ShaderNodeMixShader');mix.location=(220,0);mix.inputs[0].default_value=opacity
  link(trans.outputs[0],mix.inputs[1]);link(e.outputs[0],mix.inputs[2]);e=mix
 link(e.outputs[0],out.inputs[0])
 return m
for file,title,radius,alpha in [('paths.csv','Estimates',.075,1),('replay.csv','Replay',.105,.24)]:
 coll=b.data.collections.new(title);s.collection.children.link(coll)
 paths={}
 for row in list(csv.reader(open(file)))[1:]:paths.setdefault(row[0],[]).append(list(map(float,row[2:])))
 for name,rows in paths.items():
  curve=b.data.curves.new(title+' '+name,'CURVE');curve.dimensions='3D';curve.bevel_depth=radius;curve.bevel_resolution=2
  ob=b.data.objects.new(curve.name,curve);coll.objects.link(ob)
  curve.materials.append(mat(curve.name,[(v/255)**2.2 for v in rows[0][3:]],alpha))
  prev=None
  for row in rows:
   v=Vector(row[:3])
   if prev is None or (v-prev).length>9:spl=curve.splines.new('POLY')
   else:spl.points.add(1)
   spl.points[-1].co=(*v,1);prev=v
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Mirage_paths.blend'),compress=True)
import sys
scene_file=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "Mirage_scene.ply"
b.ops.wm.ply_import(filepath=os.path.abspath(scene_file))
o=b.context.object
m=mat('Scene RGB');o.data.materials.append(m)
g=b.data.node_groups.new('Scene point radius','GeometryNodeTree')
g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
i=g.nodes.new('NodeGroupInput');i.location=(-240,0)
p=g.nodes.new('GeometryNodeMeshToPoints');p.inputs['Radius'].default_value=.05 if "dense" in scene_file else .092
a=g.nodes.new('GeometryNodeSetMaterial');a.inputs['Material'].default_value=m;a.location=(220,0)
out=g.nodes.new('NodeGroupOutput');out.location=(450,0)
for x,y in [(i,p),(p,a),(a,out)]:g.links.new(x.outputs[0],y.inputs[0])
o.modifiers.new('Scene density','NODES').node_group=g
b.ops.object.camera_add(location=(-17,-22,115))
cam=b.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=152;cam.data.clip_end=400
s.render.resolution_x=1600;s.render.resolution_y=1450;s.render.resolution_percentage=100
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.region_3d.view_perspective='CAMERA';sp.shading.color_type='MATERIAL'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Mirage_compare.blend'),compress=True)
s.render.resolution_percentage=35;s.cycles.samples=2;s.render.filepath=os.path.abspath('check.png')
b.ops.render.render(write_still=True)
