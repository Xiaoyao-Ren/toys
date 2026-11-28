from pathlib import Path
import bpy,json
ROOT=Path(__file__).resolve().parents[1];checks=[]
for file in [ROOT/'materials/Bauhaus_1926_neutral_materials.blend']+list((ROOT/'models/hero').glob('*.blend')):
 bpy.ops.wm.open_mainfile(filepath=str(file));s=bpy.context.scene
 record={'file':str(file.relative_to(ROOT)),'meshes':sum(o.type=='MESH' for o in s.objects),'materials':len(bpy.data.materials),'material_assets':sum(m.asset_data is not None for m in bpy.data.materials),'external_images':[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file],'render_path':s.render.filepath,'fold_hinges':sum(bool(o.get('fold_hinge')) for o in s.objects)}
 if 'materials/' in str(file.relative_to(ROOT)):
  record['all_colour_status_marked']=all(m.get('colour_status')=='非核定色号' for m in bpy.data.materials)
  record['all_type_evidence_marked']=all(m.get('type_confidence') and m.get('evidence') for m in bpy.data.materials)
 checks.append(record);bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
(ROOT/'reports/blender_check.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
