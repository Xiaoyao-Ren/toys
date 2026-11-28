"""Self-contained Blender asset library, with explicit material evidence metadata."""
from pathlib import Path
import bpy,json,sys
ROOT=Path(__file__).resolve().parents[1]
CATALOG=json.loads((ROOT/'materials/materials_1926.json').read_text())['materials']
def make(r):
 m=bpy.data.materials.new(r['slot']);m.use_nodes=True;m.diffuse_color=r['preview_rgba_linear'];m.use_fake_user=True
 for k,v in r.items():
  if k!='slot':m[k]=v
 n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF');out=n.get('Material Output')
 bs.inputs['Base Color'].default_value=r['preview_rgba_linear'];bs.inputs['Roughness'].default_value=r['roughness'];bs.inputs['Metallic'].default_value=r['metallic']
 style=r['shader_style']
 if style=='glass':
  bs.inputs['Transmission Weight'].default_value=1;bs.inputs['IOR'].default_value=1.45
  path=n.new('ShaderNodeLightPath');trans=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
  l.new(path.outputs['Is Shadow Ray'],mix.inputs[0]);l.new(bs.outputs[0],mix.inputs[1]);l.new(trans.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
 elif style in ['plaster','terrazzo','stonewood','textile','wood']:
  coord=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value={'plaster':85,'terrazzo':160,'stonewood':110,'textile':250,'wood':65}[style]
  l.new(coord.outputs['Object'],noise.inputs['Vector']);bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.1;bump.inputs['Distance'].default_value=.0015
  l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],bs.inputs['Normal'])
  if style in ['terrazzo','stonewood']:
   ramp=n.new('ShaderNodeValToRGB');g=r['preview_rgba_linear'][0];delta=.18 if style=='terrazzo' else .035
   ramp.color_ramp.elements[0].position=.35;ramp.color_ramp.elements[0].color=(max(.01,g-delta),)*3+(1,)
   ramp.color_ramp.elements[1].position=.65;ramp.color_ramp.elements[1].color=(min(.95,g+delta),)*3+(1,)
   l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],bs.inputs['Base Color'])
 m.asset_mark();m.asset_data.description=f"{r['type']} | {r['type_confidence']} | {r['evidence']} | 非核定色号"
 for tag in ['Bauhaus','1926_target','非核定色号']:m.asset_data.tags.new(tag)
 return m
def apply():
 old=list(bpy.data.materials);new={r['slot']:make(r) for r in CATALOG}
 for obj in bpy.context.scene.objects:
  if obj.type!='MESH':continue
  for slot in obj.material_slots:
   if slot.material:
    key=slot.material.name.split('.')[0]
    if key in new:slot.material=new[key]
 for m in old:
  if m.users==0:bpy.data.materials.remove(m)
 for name,m in new.items():m.name=name
 return new
if __name__=='__main__':
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for r in CATALOG:make(r)
 bpy.ops.wm.save_as_mainfile(compress=True,filepath=str(ROOT/'materials/Bauhaus_1926_neutral_materials.blend'))
 print('MATERIAL_ASSETS',len(CATALOG))
