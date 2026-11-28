from pathlib import Path
import bpy,math,sys,json
from mathutils import Vector,Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_materials import apply,make,CATALOG
ROOT=Path(__file__).resolve().parents[1]
def setup(w,h,samples):
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=samples;s.cycles.use_denoising=True
 try:
  p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
  for d in p.devices:d.use=d.type=='METAL'
  s.cycles.device='GPU'
 except Exception:pass
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
 s.world=bpy.data.worlds.new('Preview world');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
 cd=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',cd);s.collection.objects.link(cam);s.camera=cam;cd.type='ORTHO'
 return s,cam
def light(pos,aim,power,size):
 d=bpy.data.lights.new('Softbox','AREA');o=bpy.data.objects.new('Softbox',d);bpy.context.scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler();d.energy=power;d.size=size
def C(p):return Vector((p[0]-48,37-p[2],p[1]))
mode=sys.argv[-1]
if mode=='fold':
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(ROOT/'models/hero/folding_partition_only.glb'));apply();s,cam=setup(960,600,12)
 hinges=[]
 for o in list(s.objects):
  if o.get('bank')=='canteen' or o.get('fold_bank')=='canteen':o.hide_render=True
  if o.get('fold_hinge'):
   o.animation_data_clear();o.rotation_mode='QUATERNION';hinges.append(o)
 cam.location=C([61,10,43]);aim=C([57,3.4,30.3]);cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=14
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,2.03));ground=bpy.context.object;ground.name='Preview_only_plane'
 light(C([55,13,36]),aim,1400,10);light(C([63,8,26]),aim,700,8)
 out=ROOT/'previews/fold_frames';out.mkdir(exist_ok=True)
 for f in range(49):
  theta=80*(.5-.5*math.cos(math.pi*f/48))
  for o in hinges:o.rotation_quaternion=Quaternion((0,0,1),math.radians(theta)*o['coefficient'])
  s.render.filepath=str(out/f'{f:03}.png');bpy.ops.render.render(write_still=True)
else:
 bpy.ops.wm.read_factory_settings(use_empty=True);s,cam=setup(440,360,32)
 cam.location=(3,-5,3);cam.rotation_euler=(Vector((0,0,.4))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.8
 bpy.ops.mesh.primitive_plane_add(size=200);floor=bpy.context.object;floor.name='Preview ground';m=bpy.data.materials.new('Preview floor');m.diffuse_color=(.25,.25,.25,1);floor.data.materials.append(m)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.64,location=(-.3,0,.66));sphere=bpy.context.object;bpy.ops.object.shade_smooth()
 bpy.ops.mesh.primitive_cube_add(size=1,location=(.58,-.25,.21));cube=bpy.context.object;cube.scale=(.40,.55,.38);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 bevel=cube.modifiers.new('Small real edge','BEVEL');bevel.width=.018;bevel.segments=3
 light((1,-3,5),(0,0,0),450,3);light((-3,1,3),(0,0,0),300,2)
 slots=['plaster_int','steel_frame','glass','terrazzo_light','terrazzo_dark','floor_stonewood','floor_triolin','wood','nickel','textile','concrete_struct','plinth']
 out=ROOT/'previews/material_swatches';out.mkdir(exist_ok=True)
 for key in slots:
  mat=make(next(r for r in CATALOG if r['slot']==key))
  for obj in [sphere,cube]:obj.data.materials.clear();obj.data.materials.append(mat)
  s.render.filepath=str(out/f'{key}.png');bpy.ops.render.render(write_still=True)
