from pathlib import Path
import bpy,math,json,sys
from mathutils import Vector,Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_materials import apply,CATALOG,make
ROOT=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
quick='--quick' in args
only=args[args.index('--only')+1] if '--only' in args else ''
def C(p):return Vector((p[0]-48,37-p[2],p[1]))
def area(name,pos,target,power,size):
 d=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o)
 o.location=C(pos);o.rotation_euler=(C(target)-o.location).to_track_quat('-Z','Y').to_euler();d.energy=power;d.size=size
 o.visible_camera=False;o.visible_glossy=False;o.visible_transmission=False
def setup():
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=20 if quick else 64;s.cycles.use_denoising=True
 s.cycles.max_bounces=12;s.cycles.transmission_bounces=10;s.cycles.transparent_max_bounces=12
 try:
  p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
  for d in p.devices:d.use=d.type=='METAL'
  if any(d.type=='METAL' for d in p.devices):s.cycles.device='GPU'
 except Exception:pass
 s.render.resolution_x=1152 if quick else 1920;s.render.resolution_y=720 if quick else 1200;s.render.resolution_percentage=100
 s.world=bpy.data.worlds.new('Preview illumination');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.82,.88,1,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.55
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.6
 s.unit_settings.system='METRIC';s.render.image_settings.file_format='PNG'
 return s
shots={
 '01_corridor_section':dict(asset='hero/borrowed_light_section',pos=[13,10.1,36],target=[5.5,7.7,58.2],ortho=15),
 '02_corridor_inside':dict(asset='hero/borrowed_light',pos=[9.15,7.30,54.25],target=[8.7,8.0,60.8],lens=22),
 '03_auditorium':dict(asset='hero/auditorium',pos=[65,5.1,41.6],target=[56.5,3.15,28],lens=22,fold=.75,cut=True),
 '04_festive_section':dict(asset='hero/auditorium',pos=[81,24,54],target=[57,2.3,28],ortho=39,fold=1,cut=True),
 '05_bridge_section':dict(asset='hero/bridge_section_closed',pos=[19,16.5,57],target=[33.1,9.7,38.6],ortho=17),
 '06_site_overlay':dict(asset='bauhaus_1926_round3',pos=[140,97,129],target=[46,4,37],ortho=142,overlay=True,cut=False),
}
for name,c in shots.items():
 if only and name!=only:continue
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(ROOT/'models'/f"{c['asset']}.glb"))
 if c.get('overlay'):
  for file in ['site','trees']:bpy.ops.import_scene.gltf(filepath=str(ROOT/'models'/f'{file}.glb'))
 s=setup();apply();objects=[o for o in s.objects if o.type=='MESH'];s.frame_set(1)
 for o in s.objects:
  if o.get('fold_hinge'):
   o.animation_data_clear();o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion((0,0,1),math.radians(80)*c.get('fold',0)*o['coefficient'])
 if c.get('cut'):
  for o in objects:
   if o.get('category')=='roof' or o.get('floor',0)<0:o.hide_render=True
   # Keep distant enclosing wall; remove near eastern skin in the explanatory axon only.
   if name=='04_festive_section' and o.get('category') in ['facade','frames','glass'] and o.location.x>16.8:o.hide_render=True
 if 'corridor' in name:
  area('Exterior daylight',[-5,10,57.5],[5,7.5,57.5],1600,7)
  area('Open section fill',[9,11,47],[7,7.7,59],550,6)
 elif 'auditorium' in name or 'festive' in name:
  area('Roof cut light',[55,18,30],[57,2,28],2300,15);area('Side light',[72,9,30],[56,2,28],1800,11)
 else:area('Large softbox',[16,35,63],[35,8,39],2000,20)
 d=bpy.data.lights.new('Sun','SUN');o=bpy.data.objects.new('Sun',d);s.collection.objects.link(o);d.energy=1.4;d.angle=.12
 o.location=C([-30,80,90]);o.rotation_euler=(C([45,2,38])-o.location).to_track_quat('-Z','Y').to_euler()
 if name=='02_corridor_inside':d.energy=.8
 bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-1.6));o=bpy.context.object;o.name='Preview_only_ground';m=bpy.data.materials.new('Preview ground');m.diffuse_color=(.65,.65,.65,1);o.data.materials.append(m)
 cd=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',cd);s.collection.objects.link(cam);s.camera=cam
 cam.location=C(c['pos']);cam.rotation_euler=(C(c['target'])-cam.location).to_track_quat('-Z','Y').to_euler();cd.clip_start=.03;cd.clip_end=3000
 if 'ortho' in c:cd.type='ORTHO';cd.ortho_scale=c['ortho']
 else:cd.lens=c.get('lens',30)
 s.render.filepath=str(ROOT/'previews'/f'{name}.png');bpy.ops.render.render(write_still=True)
 # Save portable local scene per shot. Recreate hinge actions after inspection poses.
 for o in s.objects:
  if o.get('fold_hinge'):
   for frame,t in [(1,0),(49,.5),(97,1)]:
    o.rotation_quaternion=Quaternion((0,0,1),math.radians(80)*t*o['coefficient']);o.keyframe_insert('rotation_quaternion',frame=frame)
 s.frame_start=1;s.frame_end=97;s.render.fps=24;s.frame_set(1)
 s.render.filepath='//../../previews/'+name+'.png'
 bpy.ops.wm.save_as_mainfile(compress=True,filepath=str(ROOT/'models/hero'/f'{name}.blend'))
 print('DONE',name,flush=True)
