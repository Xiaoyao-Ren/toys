"""Replace bounded regions with closed Boolean clipping; preserve the original source GLB.
The main stair's standalone exterior is only preview context. The integrated model retains L2 exterior.
"""
from pathlib import Path
import struct,json,numpy as np,trimesh as tm
import geometry as g
import build_interiors as hero
ROOT=Path(__file__).resolve().parents[1];g.ROOT=ROOT
ZONES={
 'workshop_nw_corner':[[44.95,5.48,51.82],[61.72,14.50,67.82]],
 'main_entrance':[[45.25,1.25,42.55],[61.38,14.25,51.65]],
 'studio_room':[[50.20,4.90,-1.50],[55.30,8.60,7.10]],
}

def read_parts(path):
 data=path.read_bytes();n=struct.unpack('<I',data[12:16])[0];j=json.loads(data[20:20+n]);buf=data[28+n:];cache={};parts=[]
 def acc(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
  k={'VEC3':3,'SCALAR':1}[a['type']]
  return np.frombuffer(buf,dtype=dtype,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
 for node in j['nodes']:
  if 'mesh' not in node:continue
  i=node['mesh']
  if i not in cache:
   mm=j['meshes'][i];pp=mm['primitives'];v=acc(pp[0]['attributes']['POSITION']);f=np.concatenate([acc(p['indices']).reshape(-1,3) for p in pp])
   mesh=tm.Trimesh(v.copy(),f.copy(),process=False);mesh.merge_vertices(digits_vertex=6);mesh.fix_normals();cache[i]=mesh
  e=node['extras'];p=dict(name=node['name'],mesh=cache[i],position=np.array(node.get('translation',[0,0,0])),extras=e.copy(),mat=e['material_slot'],smooth_axis=None,layer='building')
  p['bounds']=(p['mesh'].bounds+p['position']).tolist();parts.append(p)
 return parts

def replace_mesh(p,mesh):
 if mesh is None or len(mesh.faces)==0:return None
 mesh.remove_unreferenced_vertices();mesh.merge_vertices(digits_vertex=6);mesh.fix_normals()
 q=dict(p);q['mesh']=mesh
 # Boolean result is world-space; preserve the original pivot location for joints.
 mesh.apply_translation(-p['position']);q['bounds']=(mesh.bounds+p['position']).tolist();return q

if __name__=='__main__':
 old=read_parts(ROOT/'input/base_white.glb');new=[]
 for key in ZONES:new.extend(read_parts(ROOT/'models/hero'/f'{key}.glb'))
 zones={k:np.array(v,float)-g.SHIFT for k,v in ZONES.items()}
 cutters={k:tm.creation.box(extents=v[1]-v[0],transform=tm.transformations.translation_matrix(v.mean(axis=0))) for k,v in zones.items()}
 changes=[];kept=[];failures=[]
 for p in old:
  bounds=np.array(p['bounds']);keys=[k for k,b in zones.items() if np.all(np.minimum(bounds[1],b[1])-np.maximum(bounds[0],b[0])>1e-5)]
  if not keys:kept.append(p);continue
  if any(np.all(bounds[0]>=zones[k][0]-1e-5) and np.all(bounds[1]<=zones[k][1]+1e-5) for k in keys):
   changes.append({'old_node':p['name'],'action':'removed','zones':keys});continue
  mesh=p['mesh'].copy();mesh.apply_translation(p['position'])
  try:
   mesh=tm.boolean.difference([mesh]+[cutters[k] for k in keys],engine='manifold',check_volume=False)
   q=replace_mesh(p,mesh)
   if q:kept.append(q)
   changes.append({'old_node':p['name'],'action':'clipped' if q else 'removed','zones':keys})
  except Exception as e:failures.append({'node':p['name'],'error':str(e)})
 if failures:raise RuntimeError(failures[:5])
 inserted=[]
 for p in new:
  k=p['extras']['hero'];b=zones[k];bounds=np.array(p['bounds'])
  if not np.all(np.minimum(bounds[1],b[1])-np.maximum(bounds[0],b[0])>1e-6):continue
  if np.all(bounds[0]>=b[0]-1e-5) and np.all(bounds[1]<=b[1]+1e-5):inserted.append(p);continue
  mesh=p['mesh'].copy();mesh.apply_translation(p['position'])
  mesh=tm.boolean.intersection([mesh,cutters[k]],engine='manifold',check_volume=False)
  q=replace_mesh(p,mesh)
  if q:inserted.append(q)
 a=g.export(kept,ROOT/'models/context_without_hero.glb',lod='L2')
 b=g.export(kept+inserted,ROOT/'models/bauhaus_1926_with_interiors.glb',lod='mixed_L2_L3')
 # An insertion-only asset includes the exact cropped geometry used by the combined model.
 c=g.export(inserted,ROOT/'models/interior_patches.glb',lod='L3')
 for p in kept+inserted:
  if not p['mesh'].is_watertight:failures.append({'node':p['name'],'error':'non-watertight after clipping'})
 report={'status':'pass' if not failures else 'fail','coordinate_system':'metres, Y up; drawing X-48/Z-37','regions_drawing_coordinates':ZONES,'kept_nodes':len(kept),'inserted_nodes':len(inserted),'changed_nodes':changes,'failures':failures,'outputs':[a,b,c],'note':'Main staircase integration replaces interior only. Original L2 entrance canopy, steps, glazing and lettering remain. Standalone main_entrance exterior is provisional light context. No claim of a validated uninterrupted entrance-to-roof route.'}
 (ROOT/'reports/integration.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps({k:report[k] for k in ['status','kept_nodes','inserted_nodes','failures','outputs']},ensure_ascii=False))
