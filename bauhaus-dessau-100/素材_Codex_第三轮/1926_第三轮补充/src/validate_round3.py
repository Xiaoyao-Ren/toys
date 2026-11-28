from pathlib import Path
import json,struct,hashlib,collections,math
import numpy as np,trimesh as tm
from shapely.geometry import Polygon
from build_round3 import get_glb
ROOT=Path(__file__).resolve().parents[1]
errors=[];files=[];datasets={}
def access(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];k={'VEC4':4,'VEC3':3,'SCALAR':1}[a['type']]
 return np.frombuffer(b,dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']],count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
def worlds(j,angle=0):
 out={}
 def visit(i,parent):
  n=j['nodes'][i];T=np.eye(4);T[:3,3]=n.get('translation',[0,0,0]);e=n.get('extras',{})
  if e.get('fold_hinge'):T[:3,:3]=tm.transformations.rotation_matrix(math.radians(angle)*e['coefficient'],[0,1,0])[:3,:3]
  elif 'rotation' in n:
   q=n['rotation'];T[:3,:3]=tm.transformations.quaternion_matrix([q[3],*q[:3]])[:3,:3]
  if 'scale' in n:T[:3,:3]=T[:3,:3]@np.diag(n['scale'])
  if 'matrix' in n:T=np.array(n['matrix']).reshape(4,4).T
  out[i]=parent@T
  for child in n.get('children',[]):visit(child,out[i])
 for i in j['scenes'][j.get('scene',0)]['nodes']:visit(i,np.eye(4))
 return out
for path in sorted((ROOT/'models').rglob('*.glb')):
 j,b=get_glb(path);W=worlds(j);meshhash={};bounds={};closed=True;normals=True;winding=True;triangles=0
 for mi,m in enumerate(j['meshes']):
  ps=m['primitives'];v=access(j,b,ps[0]['attributes']['POSITION']);faces=np.concatenate([access(j,b,p['indices']).reshape(-1,3) for p in ps])
  mesh=tm.Trimesh(v,faces,process=False);mesh.merge_vertices(digits_vertex=6);bounds[mi]=mesh.bounds
  meshhash[mi]=hashlib.sha256(v.tobytes()+faces.tobytes()).hexdigest()
  if not mesh.is_watertight:closed=False;errors.append([str(path.relative_to(ROOT)),'non_watertight',mi])
  if not mesh.is_winding_consistent:winding=False;errors.append([str(path.relative_to(ROOT)),'inconsistent_winding',mi])
  for p in ps:
   n=access(j,b,p['attributes']['NORMAL'])
   if not np.isfinite(n).all() or np.max(abs(np.linalg.norm(n,axis=1)-1))>1e-4:normals=False
 seen={};duplicates=[];names=set();signatures=set();worldbounds=[];cats=collections.Counter()
 for i,n in enumerate(j['nodes']):
  if 'mesh' not in n:continue
  if n['name'] in names:errors.append(['duplicate_name',n['name']])
  names.add(n['name']);cats[n.get('extras',{}).get('category')]+=1
  key=(meshhash[n['mesh']],tuple(np.round(W[i].reshape(-1),6)));signatures.add(key)
  if key in seen:duplicates.append([seen[key],n['name']])
  seen[key]=n['name'];q=tm.transform_points(tm.bounds.corners(bounds[n['mesh']]),W[i]);worldbounds.append([q.min(axis=0),q.max(axis=0)])
  triangles+=sum(j['accessors'][p['indices']]['count']//3 for p in j['meshes'][n['mesh']]['primitives'])
 if duplicates:errors.append(['exact_duplicate_mesh_world_pose',path.name,duplicates[:5]])
 if not normals:errors.append(['invalid_normals',path.name])
 record={'file':str(path.relative_to(ROOT)),'mesh_nodes':len(names),'unique_meshes':len(j['meshes']),'triangles':triangles,'watertight_parts':closed,'consistent_winding':winding,'finite_unit_normals':normals,'exact_duplicate_nodes':len(duplicates),'categories':dict(cats),'animations':len(j.get('animations',[])),'bytes':path.stat().st_size}
 files.append(record);datasets[path.name]={'j':j,'b':b,'W':W,'signatures':signatures,'bounds':worldbounds}
 # Every animation sampler includes unit quaternion values, an explicit start and end.
 for a in j.get('animations',[]):
  for sampler in a['samplers']:
   q=access(j,b,sampler['output']);t=access(j,b,sampler['input'])
   if abs(float(t[0,0]))>1e-5 or abs(float(t[-1,0])-4)>1e-5 or np.max(abs(np.linalg.norm(q,axis=1)-1))>1e-5:errors.append(['invalid_animation',path.name])
# Numerically inspect actual exported hinge hierarchy, not just the source formulas.
j=datasets['folding_partition_only.glb']['j'];motion=[]
for deg in np.linspace(0,80,17):
 W=worlds(j,deg);max_gap=0;overlap=0
 for bank in ['canteen','auditorium']:
  hinges=sorted([(n['extras']['leaf'],i) for i,n in enumerate(j['nodes']) if n.get('extras',{}).get('fold_hinge') and n['extras']['bank']==bank]);polys=[]
  for k,i in hinges:
   w=j['nodes'][i]['extras']['width_m'];t=j['nodes'][i]['extras']['thickness_m'];z0=-t if k%2 else 0;z1=z0+t
   q=tm.transform_points(np.array([[.008,0,z0],[w-.008,0,z0],[w-.008,0,z1],[.008,0,z1]]),W[i]);polys.append(Polygon(q[:,[0,2]]))
   if k<11:
    tip=tm.transform_points(np.array([[w,0,-t if k%2 else t]]),W[i])[0];max_gap=max(max_gap,float(np.linalg.norm(tip-W[hinges[k+1][1]][:3,3])))
  for a in range(12):
   for c in range(a+1,12):overlap=max(overlap,polys[a].intersection(polys[c]).area)
 motion.append({'degrees':float(deg),'max_hinge_gap_m':max_gap,'max_leaf_overlap_area_m2':overlap})
 if max_gap>1e-5 or overlap>1e-8:errors.append(['folding_integrity',float(deg),max_gap,overlap])
# Layer compatibility uses actual world matrices, not filenames alone.
main=datasets['bauhaus_1926_round3.glb'];site={}
for file in ['site.glb','trees.glb']:
 orig=ROOT.parent/'1926_白模版/models'/file;copy=ROOT/'models'/file
 same=hashlib.sha256(orig.read_bytes()).digest()==hashlib.sha256(copy.read_bytes()).digest() if orig.exists() else None
 dup=len(main['signatures']&datasets[file]['signatures']);j=datasets[file]['j'];bb=np.array(datasets[file]['bounds'])
 site[file]={'identical_to_round1':same,'exact_duplicates_with_combined':dup,'root_transform':{k:j['nodes'][0].get(k) for k in ['translation','rotation','scale','matrix']},'world_bounds':[bb[:,0].min(axis=0).tolist(),bb[:,1].max(axis=0).tolist()]}
 if same is False or dup:errors.append(['site_compatibility',file])
building_context_nodes=sum(n.get('extras',{}).get('category') in ['landscape','trees'] for n in main['j']['nodes'])
if building_context_nodes:errors.append('combined_contains_site_or_trees')
# Face patch retains original binary geometry and all transforms exactly.
orig=ROOT.parent/'1926_室内近景版/models/hero/workshop_nw_corner.glb'
if orig.exists():
 a,ab=get_glb(orig);c,cb=get_glb(ROOT/'models/hero/workshop_nw_corner_face.glb');face_patch={'binary_geometry_identical':ab==cb,'face_counts':dict(collections.Counter(n['extras']['face'] for n in c['nodes'] if n.get('extras',{}).get('face')))}
 if not face_patch['binary_geometry_identical']:errors.append('face_geometry_changed')
else:face_patch=None
report={'status':'pass' if not errors else 'fail','errors':errors,'files':files,'folding_samples':motion,'face_patch':face_patch,'site_overlay':site,'site_categories_in_combined':building_context_nodes,'scope':'Watertightness is per part, not whole building. Fold tests cover panel bodies/hinge continuity in 17 poses, not detailed historical hardware. Site roots inspected visually separately. No whole-building clash or historical accuracy certification.'}
(ROOT/'reports/validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({'status':report['status'],'errors':errors[:10],'files':[{k:v for k,v in f.items() if k not in ['categories']} for f in files],'site':site},ensure_ascii=False));raise SystemExit(bool(errors))
