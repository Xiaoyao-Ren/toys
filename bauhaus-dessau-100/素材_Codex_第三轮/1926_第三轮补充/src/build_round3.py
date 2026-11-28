"""Free, reproducible 1926-target explanatory additions; no surveyed dimensions.
Run using Python + packages in requirements.txt. Coordinate system preserved.
"""
from pathlib import Path
import json, struct, math, copy, hashlib
import numpy as np
import trimesh as tm
import geometry as g
import build_interiors as h
from integrate import read_parts, replace_mesh
ROOT=Path(__file__).resolve().parents[1];g.ROOT=ROOT
B=g.box;P=g.pipe;PL=g.planar
for slot in ['floor_stonewood','floor_triolin','section_cap','fold_panel']:
 if slot not in g.MATERIALS:g.MATERIALS.append(slot)
h.PALETTE.update(floor_stonewood=(.38,.38,.38,1),floor_triolin=(.31,.31,.31,1),section_cap=(.22,.22,.22,1),fold_panel=(.52,.52,.52,1))

def get_glb(path):
 d=path.read_bytes();n=struct.unpack_from('<I',d,12)[0];return json.loads(d[20:20+n]),bytearray(d[28+n:])

def put_glb(path,j,b):
 while len(b)%4:b.append(0)
 j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
 path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(s)+len(b))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b)

def crop(parts,lo,hi,mode='intersection'):
 bounds=np.array([lo,hi])-g.SHIFT
 cutter=tm.creation.box(extents=bounds[1]-bounds[0],transform=tm.transformations.translation_matrix(bounds.mean(axis=0)))
 out=[]
 for p in parts:
  a=np.array(p['bounds']);hit=np.all(np.minimum(a[1],bounds[1])-np.maximum(a[0],bounds[0])>1e-5)
  inside=np.all(a[0]>=bounds[0]-1e-5) and np.all(a[1]<=bounds[1]+1e-5)
  if not hit:
   if mode=='difference':out.append(p)
   continue
  if inside:
   if mode=='intersection':out.append(p)
   continue
  mesh=p['mesh'].copy();mesh.apply_translation(p['position'])
  result=getattr(tm.boolean,mode)([mesh,cutter],engine='manifold',check_volume=False)
  q=replace_mesh(p,result)
  if q:
   q['extras']=dict(q['extras'],section_closed=True,section_method='manifold_boolean_capped')
   out.append(q)
 return out

def corridor():
 g.PARTS=[];g.COUNTS={}
 h.state('borrowed_light','technical_school',1,'G1930 fig53 / fig6; teaching03; CMP pp61,63',
  '柜墙与其上双层玻璃借光有原书依据；本段位置、尺寸、柜门分格及桌椅为教学推定。')
 y=5.75;end=61.3
 B(-.18,11.67,y-.27,y-.025,54,end,'slabs','corridor_structure','concrete_struct',0)
 B(-.18,11.67,y-.025,y,54,end,'finishes','stonewood_finish','floor_stonewood',0)
 B(-.18,11.67,9.75,10.0,54,end,'slabs','ceiling_slab','ceiling',0)
 for z in [54.13,57.65,61.17]:B(.18,11.33,9.55,9.75,z-.12,z+.12,'beams','cross_beam','plaster_int',.005)
 # Actual exterior opening; no opaque box behind the glazing.
 g.wall_windows('x',0,54,end,y,4.22,[(54.23,61.06,y+1.0,9.48)],'school_borrowed_external',normal=-1)
 for x,sign in [(6.8,1),(11.5,-1)]:
  # Continuous storage wall, with a real door opening at the end.
  PL('x',x,54,60.0,y,y+2.35,.13,'walls','cupboard_partition_back','plaster_int',bevel=0)
  PL('x',x,61.08,end,y,y+2.35,.13,'walls','door_jamb','plaster_int',bevel=0)
  PL('x',x,60.0,61.08,y+2.1,y+2.35,.13,'walls','door_header','plaster_int',bevel=0)
  PL('x',x,60.04,61.04,y+.02,y+2.08,.045,'doors','classroom_door','door',bevel=.004)
  for k in range(8):
   a=54.08+k*.73;b=a+.71
   # Cabinet panels, shelves, doors and knobs remain separately addressable.
   xa,xb=sorted([x+sign*.075,x+sign*.62]);front=x+sign*.62
   for zz in [a,b-.02]:B(xa,xb,y+.08,y+2.31,zz,zz+.02,'cabinetry','cabinet_side','cabinet',.003)
   for yy in [y+.08,y+.78,y+1.50,y+2.31]:B(xa,xb,yy,yy+.025,a+.02,b-.02,'cabinetry','cabinet_shelf','cabinet',.003)
   for j,(yy,hh) in enumerate([(y+.12,.63),(y+.81,.66),(y+1.53,.75)]):
    PL('x',front,a+.03,b-.03,yy,yy+hh,.025,'cabinetry',f'cabinet_door_{k}_{j}','cabinet',bevel=.003)
    P((front+sign*.025,yy+.3,b-.12),(front+sign*.05,yy+.3,b-.12),.019,'cabinet_knob','hardware','nickel')
  # Two separate glass sheets, reflecting the original acoustic double-glazing description.
  for xx in [x-.045,x+.045]:g.glazing('x',xx,54.08,61.2,y+2.4,9.51,'borrowed_double_glazing',columns=8,rows=1)
  PL('x',x,54,end,y+2.35,y+2.40,.20,'frames','transom_sill','cabinet',bevel=.003)
 # Simple movable drawing tables, explicitly illustrative; not fig53 furniture reconstruction.
 for xx in [1.8,4.55]:
  for zz in [55.7,58.5]:
   B(xx-.62,xx+.62,y+.75,y+.79,zz-.43,zz+.43,'furniture','illustrative_drawing_table','furniture_wood',.008)
   for dx in [-.53,.53]:
    for dz in [-.34,.34]:B(xx+dx-.025,xx+dx+.025,y,y+.75,zz+dz-.025,zz+dz+.025,'furniture','table_leg','furniture_wood',.004)
 # Wall surfaces are open at both ends: this is a bounded cutout of a longer corridor.
 for p in g.PARTS:
  p['extras']['material_status']='非核定色号';p['extras']['section_region']='technical_school_L1_Z54_to61.3'
  if 'illustrative' in p['name'] or 'table_leg' in p['name']:p['extras']['evidence_status']='schematic_unverified'
 return g.PARTS.copy()

def festive_additions():
 g.PARTS=[];g.COUNTS={}
 h.state('auditorium_folding','festive_area',0,'G1930 fig56,69; CMP p45',
  '礼堂、舞台、食堂连通与钢管织物座椅有依据；12片单侧折叠链、开口尺寸、台阶及9×18排布均示意。',confidence='schematic')
 # Replace old stage and stairs with a solid stage, visible nosing and local steps.
 B(49.7,65.3,1.5,2.02,23.4,30.3,'slabs','stage_mass','concrete_struct',0)
 B(49.7,65.3,2.02,2.05,23.4,30.3,'finishes','stage_surface','floor_top',.004)
 B(49.7,65.3,1.99,2.065,30.27,30.34,'finishes','stage_front_edge','wood',.005)
 for i in range(3):B(62.9,64.65,1.5,1.5+(3-i)*(.55/3),30.34+i*.30,30.64+i*.30,'stairs',f'stage_step_{i}','floor_top',.005)
 for bank,z in [('canteen',23.4),('auditorium',30.3)]:
  # Jambs support a bounded opening; opening/panel count is interpretive.
  for a,b in [(49.65,52.0),(63.0,65.35)]:B(a,b,2.05,5.9,z-.12,z+.12,'walls',bank+'_jamb','plaster_int',.005)
  B(52,63,5.45,5.9,z-.12,z+.12,'walls',bank+'_lintel','plaster_int',.005)
  B(51.98,63.02,5.40,5.45,z-.045,z+.045,'hardware',bank+'_guide','steel_frame',.002)
  w=11/12
  for k in range(12):
   start=len(g.PARTS);x=52+k*w
   B(x+.008,x+w-.008,2.08,5.37,z-.0225,z+.0225,'folding_walls',f'{bank}_leaf_{k:02}','fold_panel',.004)
   # Shared pin at the leaf's start (hardware is schematic, chain geometry is exact).
   pin_z=z+(.0225 if k%2 else -.0225)
   for yy in [2.35,4.95]:P((x,yy-.045,pin_z),(x,yy+.045,pin_z),.012,f'{bank}_pin_{k:02}','hardware','nickel')
   for p in g.PARTS[start:]:p['extras'].update(fold_bank=bank,fold_leaf=k,fold_width=w,fold_thickness=.045,fold_origin=[52-48,2.05,z-37-.0225])
 # 162 seats is source-supported; 9x18 layout and all dimensions remain schematic.
 for row in range(9):
  z=32.25+row*.98
  for col in range(18):
   x=50.75+col*.61+(0.9 if col>=9 else 0)
   base=f'seat_r{row:02}_c{col:02}'
   # Seat faces toward -Z / stage; back at +Z.
   B(x-.225,x+.225,1.94,1.958,z-.23,z+.23,'furniture',base+'_fabric_seat','textile',.005)
   B(x-.225,x+.225,2.10,2.39,z+.19,z+.207,'furniture',base+'_fabric_back','textile',.005)
   for sx in [-.25,.25]:
    h.tube_path([(x+sx,1.52,z+.24),(x+sx,1.94,z+.24),(x+sx,1.94,z-.25),(x+sx,1.52,z-.25)],.012,base+'_frame','nickel','furniture')
    P((x+sx,1.94,z+.24),(x+sx,2.41,z+.24),.012,base+'_back','furniture','nickel')
    P((x+sx,2.14,z-.19),(x+sx,2.14,z+.24),.012,base+'_arm','furniture','nickel')
   P((x-.25,1.58,z+.24),(x+.25,1.58,z+.24),.009,base+'_tie','furniture','nickel')
 # Tie neighboring seats into two banks; aisle retained.
 for row in range(9):
  for a,b in [(50.50,55.88),(56.89,62.27)]:P((a,1.60,32.49+row*.98),(b,1.60,32.49+row*.98),.012,'row_link','furniture','nickel')
 return g.PARTS.copy()

def rig_folding(path):
 j,b=get_glb(path);nodes=j['nodes'];banks={}
 for i,node in enumerate(nodes):
  e=node.get('extras',{})
  if 'fold_bank' in e:banks.setdefault(e['fold_bank'],{}).setdefault(e['fold_leaf'],[]).append(i)
 if not banks:return
 def acc(a,typ):
  a=np.asarray(a,dtype='<f4');off=len(b);raw=a.tobytes();b.extend(raw)
  while len(b)%4:b.append(0)
  vi=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw)})
  v={'bufferView':vi,'componentType':5126,'count':len(a),'type':typ}
  if typ=='SCALAR':v.update(min=[float(a.min())],max=[float(a.max())])
  j['accessors'].append(v);return len(j['accessors'])-1
 times=np.linspace(0,4,65);fractions=(1-np.cos(times/4*np.pi))/2;ta=acc(times,'SCALAR');anim={'name':'Fold_Closed_to_Open_4s','samplers':[],'channels':[]}
 for bank,leaves in banks.items():
  prev=None
  for k,indices in sorted(leaves.items()):
   e=nodes[indices[0]]['extras'];w=e['fold_width'];t=e['fold_thickness'];origin=np.array(e['fold_origin']);origin[0]+=k*w;origin[2]+=t if k%2 else 0
   hi=len(nodes);hinge={'name':f'FOLD__{bank}__hinge_{k:02}','translation':origin.tolist() if k==0 else [w,0,t if k%2 else -t],'rotation':[0,0,0,1],'children':indices.copy(),
    'extras':{'fold_hinge':True,'bank':bank,'leaf':k,'coefficient':1 if k==0 else (-2 if k%2 else 2),'width_m':w,'thickness_m':t,'hinge_layout':'alternating_panel_faces','max_degrees':80,'mechanism_status':'schematic_not_measured'}}
   for ni in indices:
    for parent in nodes:
     if ni in parent.get('children',[]):parent['children'].remove(ni)
    nodes[ni]['translation']=(np.array(nodes[ni]['translation'])-origin).tolist()
   nodes.append(hinge)
   nodes[0 if prev is None else prev].setdefault('children',[]).append(hi);prev=hi
   angle=np.radians(80)*fractions*hinge['extras']['coefficient'];q=np.zeros((len(times),4));q[:,1]=np.sin(angle/2);q[:,3]=np.cos(angle/2)
   si=len(anim['samplers']);anim['samplers'].append({'input':ta,'output':acc(q,'VEC4'),'interpolation':'LINEAR'});anim['channels'].append({'sampler':si,'target':{'node':hi,'path':'rotation'}})
 for node in nodes:
  if node.get('children')==[]:node.pop('children')
 j['animations']=[anim];put_glb(path,j,b)

def patch_faces(parts):
 counts={}
 for p in parts:
  e=p['extras'];a=np.array(p['bounds'])+g.SHIFT;n=p['name'];face=None
  if e.get('hero')=='workshop_nw_corner' and e['category'] in ['frames','glass','facade','controls','hardware','radiators']:
   if 'west' in n or (a[0,2]>67.3):face='west'
   elif 'north' in n or (a[1,0]<45.5):face='north'
  if face:
   e['face']=face;e['face_basis']='geographic; north=-X, west=+Z in drawing coordinates';counts[face]=counts.get(face,0)+1
 return counts

def main():
 old=read_parts(ROOT/'input/round2.glb');face_counts=patch_faces(old)
 corridor_parts=corridor();festive=festive_additions();summaries=[]
 # Keep exterior and existing three hero interiors. Remove old single-leaf pivots and stage.
 kept=[p for p in old if not (p['extras']['wing']=='festive_area' and (p['extras']['category']=='folding_walls' or 'stage_access' in p['name'] or p['name'].endswith('__slabs__stage')))]
 lo=[-.18,5.48,54];hi=[11.67,10.0,61.3]
 kept=crop(kept,lo,hi,'difference')
 combined=kept+corridor_parts+festive
 summaries.append(g.export(combined,ROOT/'models/bauhaus_1926_round3.glb',lod='mixed_L2_L3'))
 summaries.append(g.export(corridor_parts,ROOT/'models/hero/borrowed_light.glb',lod='L3'))
 corridor_section=crop(corridor_parts,[-.18,5.48,57.1],[11.67,10.0,61.3])
 summaries.append(g.export(corridor_section,ROOT/'models/hero/borrowed_light_section.glb',lod='L3'))
 festive_context=[p for p in kept if p['extras']['wing']=='festive_area']
 summaries.append(g.export(festive_context+festive,ROOT/'models/hero/auditorium.glb',lod='mixed_L2_L3'))
 summaries.append(g.export([p for p in festive if 'fold_bank' in p['extras']],ROOT/'models/hero/folding_partition_only.glb',lod='L3'))
 bridge=crop([p for p in old if p['extras']['wing']=='administration_bridge'],[30.1,5.48,34.7],[36.1,14.6,42.6])
 for p in bridge:p['extras']=dict(p['extras'],section_closed=True,section_planes_drawing_X=[30.1,36.1],hero='bridge_section')
 summaries.append(g.export(bridge,ROOT/'models/hero/bridge_section_closed.glb',lod='mixed_L2_L3'))
 # Metadata-only face patches for the old workshop hero, preserving its geometry buffer.
 source=ROOT/'input/workshop_round2.glb'
 jj,bb=get_glb(source);lookup={p['name']:p['extras'].get('face') for p in old if p['extras'].get('face')}
 for node in jj['nodes']:
  if node.get('name') in lookup:node['extras']['face']=lookup[node['name']]
 put_glb(ROOT/'models/hero/workshop_nw_corner_face.glb',jj,bb)
 for file in ['models/bauhaus_1926_round3.glb','models/hero/auditorium.glb','models/hero/folding_partition_only.glb']:rig_folding(ROOT/file)
 records=[]
 for p in corridor_parts+festive+bridge:records.append({'name':p['name'],'position':p['position'].tolist(),'bounds':p['bounds'],**p['extras']})
 (ROOT/'reports/parts.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
 report={'outputs':summaries,'face_counts_combined':face_counts,'corridor_replace_bounds_drawing':[lo,hi],'corridor_nodes':len(corridor_parts),'festive_new_nodes':len(festive),'bridge_nodes':len(bridge),'seats':162,'seat_layout':'9x18 schematic','folding':'two continuous 12-leaf chains, 80 degrees, 4 seconds, mechanism schematic','source_sha256':hashlib.sha256((ROOT/'input/round2.glb').read_bytes()).hexdigest()}
 (ROOT/'reports/build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
