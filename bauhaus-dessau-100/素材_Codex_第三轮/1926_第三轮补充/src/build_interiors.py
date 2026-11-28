"""1926-target interpretive interior models. All dimensions not marked measured are estimates.
Free Python/trimesh toolchain. Original L2 file remains unchanged.
"""
from pathlib import Path
import json, math, struct, hashlib
import numpy as np
import trimesh as tm
from shapely.geometry import Polygon, box as polybox
import geometry as g
ROOT=Path(__file__).resolve().parents[1]
g.ROOT=ROOT
HERO='';NOTE='';STATUS='photo_supported_form_dimensions_estimated';JOINTS=[]
PALETTE={
 'plaster_ext':(.77,.755,.70,1),'plaster_int':(.79,.77,.715,1),'concrete_struct':(.72,.72,.68,1),
 'ceiling':(.81,.80,.755,1),'floor_top':(.43,.43,.395,1),'floor_magnesium':(.40,.385,.35,1),
 'steel_frame':(.19,.21,.20,1),'glass':(.73,.81,.80,.16),'rail_tube':(.075,.083,.075,1),
 'radiator':(.10,.12,.11,1),'terrazzo_light':(.71,.71,.665,1),'terrazzo_dark':(.055,.065,.06,1),
 'plinth':(.15,.17,.16,1),'door':(.26,.285,.26,1),'cabinet':(.72,.71,.65,1),
 'cabinet_back':(.52,.53,.47,1),'wood':(.40,.31,.21,1),'nickel':(.60,.62,.61,1),
 'porcelain':(.82,.83,.79,1),'textile':(.60,.58,.52,1),'linen':(.81,.79,.72,1),
 'weave_dark':(.23,.28,.27,1),'weave_light':(.74,.70,.59,1),'rubber':(.035,.04,.035,1),
 'curtain':(.75,.74,.68,1),'enamel':(.78,.77,.70,1),'light_diffuser':(.91,.90,.84,1),
}
for m in PALETTE:
 if m not in g.MATERIALS:g.MATERIALS.append(m)
g.GROUP.update({'hardware':'interior','lighting':'interior','cabinetry':'interior','fixtures':'interior','finishes':'infill','controls':'skin'})
_original_emit=g.emit
def emit(*args,**kwargs):
 n=len(g.PARTS);_original_emit(*args,**kwargs)
 for p in g.PARTS[n:]:
  p['extras'].update(hero=HERO,lod='L3',period='1926_target',evidence_status=STATUS,material_status='neutral_preview_unless_noted',dimension_status='estimate_not_measured')
  if NOTE:p['extras']['note']=NOTE+('；'+kwargs['note'] if kwargs.get('note') else '')
g.emit=emit

def material(name):
 c=PALETTE.get(name,(.70,.70,.65,1));metal=.78 if name=='nickel' else (.2 if name in ['steel_frame','rail_tube'] else 0)
 return {'name':name,'pbrMetallicRoughness':{'baseColorFactor':c,'metallicFactor':metal,'roughnessFactor':.27 if name in ['nickel','glass','porcelain'] else .57},'alphaMode':'BLEND' if name=='glass' else 'OPAQUE','doubleSided':False}
g.material=material

def state(hero,wing,floor,source,note='',confidence='photo_estimate'):
 global HERO,NOTE,STATUS
 HERO=hero;NOTE=note;STATUS='schematic_unverified' if confidence=='schematic' else 'photo_supported_form_dimensions_estimated'
 g.state(wing,floor,source,confidence,face=hero)

B=g.box;P=g.pipe;PL=g.planar

def sphere(pos,r,label,mat='nickel',cat='hardware'):
 m=tm.creation.uv_sphere(radius=r,count=[12,16]);m.apply_translation(np.array(pos)-g.SHIFT);g.emit(m,cat,label,mat)

def poly_extrude(points,axis,lo,hi,label,cat,mat):
 """Extrude a 2D polygon in orthogonal plane. Points use (X,Y) for Z, (Z,Y) for X."""
 m=tm.creation.extrude_polygon(Polygon(points),hi-lo,engine='earcut');v=m.vertices.copy()
 if axis=='z':m.vertices=np.c_[v[:,0]-48,v[:,1],v[:,2]+lo-37]
 elif axis=='x':m.vertices=np.c_[v[:,2]+lo-48,v[:,1],v[:,0]-37];m.invert()
 elif axis=='y':m.vertices=np.c_[v[:,0]-48,v[:,2]+lo,v[:,1]-37];m.invert()
 g.emit(m,cat,label,mat)

def tube_path(points,r,label,mat='rail_tube',cat='rails'):
 points=[p for i,p in enumerate(points) if i==0 or np.linalg.norm(np.array(p)-np.array(points[i-1]))>1e-6]
 for a,b in zip(points,points[1:]):P(a,b,r,label,cat,mat)
 for p in points[1:-1]:sphere(p,r,label+'_joint',mat,cat)

def rotate_recent(start,pivot,axis,joint,angle_range):
 pivot=np.array(pivot)-g.SHIFT
 for p in g.PARTS[start:]:
  offset=p['position']-pivot;p['mesh'].apply_translation(offset);p['position']=pivot.copy();p['smooth_axis']=None
  p['extras']['pivot']={'origin':pivot.tolist(),'direction':list(axis),'angle_range_degrees':list(angle_range),'joint':joint,'space':'glTF_world_Y_up'}
 JOINTS.append({'joint':joint,'origin':pivot.tolist(),'axis':list(axis),'range_degrees':list(angle_range),'parts':[p['name'] for p in g.PARTS[start:]],'status':'hinge_transform_available; hardware dimensions and historical motion limits estimated'})

def frame_grid(axis,v,us,ys,label,profile=True,open_cells=()):
 """T-ish steel sections with smaller rebate face; no modern aluminium extrusion claim."""
 for i,u in enumerate(us):
  PL(axis,v,u-.018,u+.018,ys[0],ys[-1],.064,'frames',label+f'_web_{i}','steel_frame',bevel=.001)
  if profile:PL(axis,v-.035,u-.027,u+.027,ys[0],ys[-1],.009,'frames',label+f'_flange_{i}','steel_frame',bevel=.001)
 for j,y in enumerate(ys):
  if (label.endswith('L2') and j==0) or ('boundary_strip' in label and j==len(ys)-1):continue
  for i,(a,b) in enumerate(zip(us,us[1:])):
   PL(axis,v,a+.019,b-.019,y-.016,y+.016,.058,'frames',label+f'_transom_{i}_{j}','steel_frame',bevel=.001)
   if profile:PL(axis,v-.032,a+.028,b-.028,y-.021,y+.021,.008,'frames',label+f'_rebate_{i}_{j}','steel_frame',bevel=.001)
 for i,(a,b) in enumerate(zip(us,us[1:])):
  for j,(c,d) in enumerate(zip(ys,ys[1:])):
   moving=(i,j) in open_cells
   if moving:
    start=len(g.PARTS)
    for aa,bb,cc,dd in [(a+.035,a+.055,c+.028,d-.028),(b-.055,b-.035,c+.028,d-.028),(a+.055,b-.055,c+.028,c+.048),(a+.055,b-.055,d-.048,d-.028)]:
     PL(axis,v-.043,aa,bb,cc,dd,.039,'frames',label+f'_leaf_{i}_{j}','steel_frame',bevel=.001)
    PL(axis,v-.045,a+.056,b-.056,c+.049,d-.049,.004,'glass',label+f'_glass_{i}_{j}','glass',bevel=0)
    pv=[v,(c+d)/2,(a+b)/2] if axis=='x' else [(a+b)/2,(c+d)/2,v]
    # Coupled centre-pivot vertical leaves, as visible in figure 50; exact pivots not measured.
    rotate_recent(start,pv,[0,1,0],label+f'_sash_{i}_{j}',[-42,42])
    for yy in [c+.02,d-.02]:
     pp=[v,yy,(a+b)/2] if axis=='x' else [(a+b)/2,yy,v]
     P(np.array(pp)-[0,.023,0],np.array(pp)+[0,.023,0],.017,label+'_pivot_pin','hardware','steel_frame')
   else:PL(axis,v,a+.035,b-.035,c+.028,d-.028,.004,'glass',label+f'_pane_{i}_{j}','glass',bevel=0)

def radiator_x(x0,x1,y,z,label):
 # Junkers-type tube bank study. Tubes, not a claim to exact factory rib geometry.
 for yy in [y+.10,y+.65]:P((x0,yy,z),(x1,yy,z),.035,label+'_header','radiators','radiator')
 for x in np.arange(x0+.045,x1-.025,.065):
  for zz in [z-.055,z+.055]:P((x,y+.11,zz),(x,y+.64,zz),.017,label+'_tube','radiators','radiator')
  P((x,y+.64,z-.055),(x,y+.64,z+.055),.017,label+'_top','radiators','radiator')
  P((x,y+.11,z-.055),(x,y+.11,z+.055),.017,label+'_bottom','radiators','radiator')
 for x in [x0+.2,x1-.2]:
  B(x-.06,x+.06,y,y+.10,z-.08,z+.08,'radiators',label+'_foot','radiator',.008)
 P((x1,y+.65,z),(x1+.18,y+.65,z),.017,label+'_valve_pipe','radiators','radiator')
 P((x1+.14,y+.65,z),(x1+.14,y+.75,z),.009,label+'_valve_stem','hardware','nickel')
 sphere((x1+.14,y+.76,z),.035,label+'_valve','rubber')

def door(axis,v,a,b,y,h,label,mat='door',angle=95):
 # Free-standing door jambs, leaf and handle. Door opening exists in surrounding wall.
 for u in [a,b]:PL(axis,v,u-.035,u+.035,y,y+h+.04,.13,'doors',label+'_jamb','cabinet',bevel=.003)
 PL(axis,v,a,b,y+h,y+h+.05,.13,'doors',label+'_head','cabinet',bevel=.003)
 start=len(g.PARTS);PL(axis,v,a+.01,b-.01,y+.012,y+h-.012,.041,'doors',label+'_leaf',mat,bevel=.003)
 pp=[v-.05,y+1.02,b-.13] if axis=='x' else [b-.13,y+1.02,v-.05]
 sphere(pp,.025,label+'_handle_rose','nickel')
 q=np.array(pp);q[2 if axis=='x' else 0]-=.105;P(pp,q,.012,label+'_lever','hardware','nickel')
 pv=[v,y,a+.01] if axis=='x' else [a+.01,y,v]
 rotate_recent(start,pv,[0,1,0],label,[0,angle])

def build_workshop():
 h='workshop_nw_corner';x0,x1,z0,z1=45.02,61.72,51.82,67.78
 for floor in [1,2]:
  y=1.5+floor*4.25
  state(h,'workshop',floor,'G023;G049;G061;G062;CMP037;CMP039','工坊西北角两层研究片段。柱网/层高沿用白模估值；型材为双折口钢窗关系的简化截面。')
  B(45.10,x1,y-.25,y,z0,67.70,'slabs','hero_floor','concrete_struct',.005)
  if floor==2:B(45.10,x1,y+4.00,y+4.25,z0,67.70,'slabs','hero_ceiling','concrete_struct',.005)
  for x in [46.5,51.5,56.5,61.5]:
   for z in [52.7,59.5,66.7]:B(x-.22,x+.22,y,y+4.0,z-.22,z+.22,'columns','hero_column','plaster_int',.009)
   B(x-.18,x+.18,y+3.60,y+4.00,52.48,66.92,'beams','hero_cross_beam','plaster_int',.007)
  for z in [52.7,59.5,66.7]:B(46.28,x1,y+3.63,y+4.0,z-.16,z+.16,'beams','hero_long_beam','plaster_int',.007)
  west_us=45.1+np.arange(28)*(46.8/76);west_us=west_us[west_us<x1-.05];west_us=np.r_[west_us,x1]
  ys=np.linspace(y,y+4.25,9); cells=[(i,j) for i in range(4,12) for j in [3,4]] if floor==1 else []
  frame_grid('z',z1,west_us,ys,'hero_west_L'+str(floor),open_cells=cells)
  frame_grid('x',x0,np.linspace(51.82,67.70,27),ys,'hero_north_L'+str(floor))
  if floor==1:
   frame_grid('z',z1,west_us,[5.48,5.75],'hero_boundary_strip',profile=True)
   frame_grid('x',x0,np.linspace(51.82,67.70,27),[5.48,5.75],'hero_north_boundary_strip',profile=True)
  state(h,'workshop',floor,'G062;CMP039','沿玻璃的连续低位管式散热器有文献依据；本模型管径、间距、阀门与连接方式为推定。')
  for k in range(4):radiator_x(45.60+k*4.,49.15+k*4.,y,67.17,'hero_radiator')
  # Short-face radiator bank: rotate a bank around the northwest corner, preserving world placement.
  a=len(g.PARTS)
  for k in range(3):radiator_x(46.0+k*4.6,50.1+k*4.6,y,66.6,'hero_north_radiator')
  for p in g.PARTS[a:]:
   m=p['mesh'];m.apply_translation(p['position']);v=m.vertices.copy()+g.SHIFT
   v[:,[0,2]]=np.c_[np.full(len(v),45.65)+(v[:,2]-66.6),67.15-(v[:,0]-46.)]
   # mapping swaps axes and reflects X -> preserves determinant +1
   m.vertices=v-g.SHIFT;bb=m.bounds.copy();pv=np.array([(bb[0,0]+bb[1,0])/2,bb[0,1],(bb[0,2]+bb[1,2])/2]);m.apply_translation(-pv);p['position']=pv;p['bounds']=bb.tolist();p['smooth_axis']=None
  if floor==1:
   state(h,'workshop',floor,'G062','图50可辨认成组开窗；联动杆的传动连接与行程未测得，部件标为示意，默认不展示为精确历史机构。','schematic')
   # Actuation shaft is a static reference separate from moving leaves; dynamic example updates cranks.
   P((47.60,y+2.48,67.42),(52.5,y+2.48,67.42),.012,'linkage_reference_shaft','controls','rail_tube')
   for x in [47.85,49.7,51.55]:
    P((x,y+2.48,67.42),(x,y+2.48,67.70),.009,'linkage_reference_bracket','controls','rail_tube')
   # Optional mobile work table proxies: purposefully separated from historical shell.
   state(h,'workshop',floor,'G062','工作台用于说明空间尺度；不是对指定1926工坊家具陈设的复原。','schematic')
   for x,z in [(53.0,62.1),(58.2,61.8)]:
    B(x-1.2,x+1.2,y+.76,y+.82,z-.48,z+.48,'furniture','worktable_top','wood',.004)
    for xx in [x-1.03,x+1.03]:
     for zz in [z-.35,z+.35]:B(xx-.035,xx+.035,y,y+.76,zz-.035,zz+.035,'furniture','worktable_leg','wood',.002)
    B(x-1.05,x+1.05,y+.22,y+.27,z-.035,z+.035,'furniture','worktable_stretcher','wood',.002)
 state(h,'workshop',3,'G049','延续白模屋顶薄女儿墙，尺寸推定。')
 B(45.0,45.3,14.25,14.47,51.82,67.80,'roof','north_roof_upstand','plaster_ext',.006)
 B(45.30,61.72,14.25,14.47,67.50,67.80,'roof','west_roof_upstand','plaster_ext',.006)


def flight(xstart,xend,z0,z1,y0,rise,n,label):
 run=abs(xend-xstart);direction=1 if xend>xstart else -1;going=run/n;rr=rise/n
 # One watertight stepped stair body over sloping underside, not isolated floating boxes.
 top=[(xstart,y0)]
 for i in range(n):top.extend([(xstart+direction*i*going,y0+(i+1)*rr),(xstart+direction*(i+1)*going,y0+(i+1)*rr)])
 points=top+[(xend,y0+rise-.22),(xstart,y0-.22)]
 poly_extrude(points,'z',z0,z1,label+'_body','stairs','terrazzo_light')
 for i in range(n):
  xx=xstart+direction*i*going;xx2=xx+direction*going;yt=y0+(i+1)*rr
  B(min(xx,xx2)-.012,max(xx,xx2)+.012,yt-.025,yt,z0,z1,'stairs',label+'_dark_tread','terrazzo_dark',.003)
  B(min(xx,xx2),max(xx,xx2),yt,yt+.001,z0+.003,z0+.008,'finishes',label+'_edge_mark','terrazzo_dark',0)
 for z,tag in [(z0-.09,'left'),(z1+.09,'right')]:
  poly_extrude([(xstart,y0),(xend,y0+rise),(xend,y0+rise+.72),(xstart,y0+.72)],'z',z-.08,z+.08,label+'_'+tag+'_solid_guard','walls','plaster_int')
  poly_extrude([(xstart,y0+.72),(xend,y0+rise+.72),(xend,y0+rise+.755),(xstart,y0+.755)],'z',z-.11,z+.11,label+'_'+tag+'_cap','rails','terrazzo_dark')
  for t in [.07,.50,.93]:
   x=xstart+(xend-xstart)*t;y=y0+rise*t
   P((x,y+.75,z),(x,y+.94,z),.012,label+'_rail_post','rails','rail_tube')
  tube_path([(xstart-direction*.18,y0+.94,z),(xstart,y0+.94,z),(xend,y0+rise+.94,z),(xend+direction*.18,y0+rise+.94,z)],.019,label+'_handrail','rail_tube')
 return {'start':[xstart,y0,(z0+z1)/2],'end':[xend,y0+rise,(z0+z1)/2],'risers':n,'riser_m':rr,'going_m':going,'width_m':z1-z0,'status':'estimated_from_plan_photo_not_measured'}

STAIR_FACTS=[]
def build_stair():
 h='main_entrance';state(h,'workshop',0,'G022;G023;G053;G054;G065','原书平面显示中央宽梯段与两侧回转梯段。本模型层高、半层高和每跑12级为比例推定，未作测绘认证。')
 for level in [0,1,2]:
  y=1.5+level*4.25;g.L=level
  # Full floor is outside the two-level stairwell opening.
  B(52.90,61.72,y-.25,y,42.40,51.82,'slabs','hero_foyer_floor','terrazzo_light',.004)
  if level==0:B(45.30,52.9,y-.25,y,42.4,51.82,'slabs','hero_lower_floor','terrazzo_light',.004)
  if level<2:
   STAIR_FACTS.append({'level':level,'central':flight(52.90,48.70,45.70,48.50,y,2.125,12,'hero_central_flight'),
    'return_north':flight(48.70,52.90,43.00,44.50,y+2.125,2.125,12,'hero_return_north'),
    'return_south':flight(48.70,52.90,49.70,51.20,y+2.125,2.125,12,'hero_return_south')})
   B(45.30,48.70,y+2.125-.22,y+2.125,42.70,51.50,'stairs','hero_half_landing','terrazzo_light',.004)
  # Side walls with front-to-back fenestration at the half landing, and a foyer door.
  if level<2:
   for z in [42.38,51.82]:
    B(48.72,53.2,y,y+4.25,z-.10,z+.10,'walls','hero_stair_sidewall','plaster_int',.004)
    B(45.28,48.72,y,y+.68,z-.10,z+.10,'walls','hero_side_window_sill','plaster_int',.003)
    B(45.28,48.72,y+3.8,y+4.25,z-.10,z+.10,'walls','hero_side_window_head','plaster_int',.003)
    # Figure 36's undivided large pane; subdivisions only around its perimeter.
    frame_grid('z',z,[45.28,48.72],[y+.68,y+3.8],'hero_large_view_window',profile=False)
    P((45.38,y+1.05,z-.17),(48.6,y+1.05,z-.17),.019,'hero_view_window_guard','rails','rail_tube')
  # Dark skirting is materially supported in B&W photo; exact colour still neutral.
  B(53.22,61.72,y,y+.11,51.68,51.79,'finishes','hero_skirt_back','terrazzo_dark',.002)
  B(61.50,61.72,y,y+4.0,42.4,51.82,'walls','hero_foyer_end','plaster_int',.004)
  if level==2:
   B(45.30,52.9,y+4.0,y+4.25,42.4,51.82,'slabs','hero_stair_roof','concrete_struct',.004)
  if level==2:B(52.9,61.72,y+4.,y+4.25,42.4,51.82,'slabs','hero_foyer_ceiling','concrete_struct',.004)
 # Main stair facade, explicit relatively small grid, not an opaque window sheet.
 state(h,'workshop',0,'G050;G054','主楼梯北面幕墙分格按照片近似；无分格侧面观景玻璃依据图36。')
 frame_grid('x',45.02,np.linspace(42.5,51.7,16),np.linspace(2.8,14.25,22),'hero_entrance_curtain')
 B(44.87,45.18,1.25,2.80,42.3,45.75,'facade','hero_entry_left','plaster_ext',.004)
 B(44.87,45.18,1.25,2.80,48.75,51.82,'facade','hero_entry_right','plaster_ext',.004)
 # Ground doorway below the glazing; internal stairs above create spatial depth.
 frame_grid('x',45.0,[45.75,47.25,48.75],[1.5,2.75],'hero_entry_door',profile=False)
 B(43.55,45.25,2.72,2.83,45.2,49.3,'slabs','hero_canopy','concrete_struct',.008)
 for i in range(3):B(43.35+i*.36,45.0,1.05+i*.15,1.20+i*.15,45.4,49.1,'stairs','hero_exterior_step','terrazzo_light',.003)
 # Foyer wall with plain door opening to workshops. Other auditorium entrance details remain context.
 for level in [0,1,2]:
  y=1.5+level*4.25;state(h,'workshop',level,'G023;G066','前厅联系门依据平面推定，未精绘图55全部三扇礼堂门及吊灯。')
  for a,b in [(53.2,54.65),(56.35,61.5)]:B(a,b,y,y+4.,51.72,51.94,'walls','hero_foyer_workshop_wall','plaster_int',.004)
  B(54.65,56.35,y+2.5,y+4.,51.72,51.94,'walls','hero_workshop_door_head','plaster_int',.004)
  door('z',51.83,54.65,56.35,y,2.5,'hero_workshop_door')


def basin(x,y,z):
 # Rounded rectangular rim + a concave bowl, not a solid white cube.
 outer=polybox(x-.32,z-.23,x+.32,z+.23).buffer(.055,join_style=1)
 inner=polybox(x-.25,z-.16,x+.25,z+.16).buffer(.055,join_style=1)
 g.prism(outer.difference(inner),y+.77,y+.82,'hero_basin_rim','fixtures','porcelain')
 # Bowl mesh: two concentric rings plus a recessed bottom, sealed outer underside.
 verts=[];rings=[]
 for rx,rz,yy in [(.30,.21,y+.79),(.16,.095,y+.65),(.15,.085,y+.625),(.315,.225,y+.745)]:
  ids=[]
  for t in np.linspace(0,2*math.pi,48,endpoint=False):ids.append(len(verts));verts.append([x+rx*math.cos(t),yy,z+rz*math.sin(t)])
  rings.append(ids)
 faces=[]
 for aa,bb in [(rings[0],rings[1]),(rings[2],rings[3]),(rings[3],rings[0])]:
  for i in range(48):j=(i+1)%48;faces.extend([[aa[i],bb[i],bb[j]],[aa[i],bb[j],aa[j]]])
 for ring,yy in [(rings[1],y+.65),(rings[2],y+.625)]:
  ci=len(verts);verts.append([x,yy,z])
  for i in range(48):faces.append([ring[i],ring[(i+1)%48],ci])
 m=tm.Trimesh(vertices=np.array(verts)-g.SHIFT,faces=faces,process=True);m.fix_normals();g.emit(m,'fixtures','hero_basin_bowl','porcelain')
 P((x,y+.650,z),(x,y+.653,z),.022,'hero_basin_drain','fixtures','nickel')
 for xx in [x-.15,x+.15]:
  tube_path([(xx,y+.79,z+.19),(xx,y+.99,z+.19),(xx,y+.99,z+.09)],.012,'hero_tap','nickel','fixtures')
  P((xx-.035,y+.96,z+.19),(xx+.035,y+.96,z+.19),.009,'hero_tap_cross','fixtures','nickel')
 tube_path([(x,y+.65,z),(x,y+.39,z),(x,y+.35,z+.13),(x,y+.55,z+.19)],.018,'hero_trap','nickel','fixtures')
 for xx in [x-.17,x+.17]:P((xx,y+.11,z+.19),(xx,y+.78,z+.19),.009,'hero_water_supply','fixtures','nickel')
 B(x-.23,x+.23,y+1.12,y+1.65,z+.23,z+.245,'fixtures','hero_mirror','nickel',.004)


def build_room():
 h='studio_room';y=5.05;x0,x1=50.3,55.2
 state(h,'studio_house',1,'G023;G043;G045;G081;CMP043;CMP045;LDA2019','选择东向第二单元作代表性样板间；不是某位具体学生或某个历史房号的精确复刻。空间定位沿用L2；床龛和双向柜关系依据史料重建。')
 B(x0,x1,y-.15,y,0,7.1,'slabs','hero_room_floor','concrete_struct',.004)
 B(x0,x1,y+3.30,y+3.55,0,7.1,'slabs','hero_room_ceiling','concrete_struct',.004)
 B(x0-.1,x0+.10,y,y+3.3,0,7.1,'walls','hero_room_north_wall','plaster_int',.003)
 # Shared cabinet wall: no duplicate masonry behind the cupboard recesses.
 for a,b in [(0,.45),(4.92,7.10)]:B(x1-.08,x1+.10,y,y+3.30,a,b,'walls','hero_shared_wall','plaster_int',.003)
 B(x1-.08,x1+.10,y+2.65,y+3.3,.45,4.92,'walls','hero_shared_high_wall','plaster_int',.003)
 # Corridor wall + opening. Corridor opposite wall remains a simple cuttable panel.
 for a,b in [(x0,52.25),(53.20,x1)]:B(a,b,y,y+3.3,5.08,5.25,'walls','hero_corridor_wall','plaster_int',.003)
 B(52.25,53.20,y+2.18,y+3.3,5.08,5.25,'walls','hero_corridor_door_head','plaster_int',.003)
 B(x0,x1,y,y+3.30,6.98,7.10,'walls','hero_corridor_opposite','plaster_int',.003)
 door('z',5.16,52.25,53.20,y,2.18,'hero_room_entry',angle=95)
 # Window + balcony door in the same location as the L2 offset opening.
 a,b,c,d=51.17,52.45,54.23,2.85
 for lo,hi in [(x0,a),(c,x1)]:B(lo,hi,y,y+3.3,-.16,.16,'facade','hero_east_pier','plaster_ext',.004)
 B(a,c,y+2.85,y+3.30,-.16,.16,'facade','hero_window_head','plaster_ext',.004)
 B(b,c,y,y+.88,-.16,.16,'facade','hero_window_sillwall','plaster_ext',.004)
 frame_grid('z',-.085,np.linspace(b,c,3),[y+.88,y+1.86,y+2.85],'hero_room_window')
 start=len(g.PARTS);frame_grid('z',-.085,[a,b],[y+.035,y+.88,y+1.86,y+2.85],'hero_balcony_door',profile=True)
 rotate_recent(start,[a,y,-.085],[0,1,0],'hero_balcony_door',[0,85])
 B(b-.02,c+.02,y+.87,y+.91,.12,.28,'finishes','hero_window_sill','terrazzo_light',.003)
 # Thin rounded balcony and 24-section curved rails.
 center=51.73;poly=polybox(center-.78,-1.3,center+.78,0).buffer(.1,join_style=1).intersection(polybox(center-1,-1.5,center+1,0))
 g.prism(poly,y-.13,y,'hero_balcony_slab','balconies','concrete_struct')
 pts=[(center-.78,-.08),(center-.78,-1.12)]
 pts += [(center-.60+.18*math.cos(t),-1.12+.18*math.sin(t)) for t in np.linspace(math.pi,1.5*math.pi,12)]
 pts += [(center+.60+.18*math.cos(t),-1.12+.18*math.sin(t)) for t in np.linspace(-math.pi/2,0,12)]
 pts += [(center+.78,-.08)]
 for yy in [.43,.73,1.03]:tube_path([(xx,y+yy,zz) for xx,zz in pts],.019,'hero_balcony_rail','nickel')
 for xx,zz in [pts[0],pts[10],pts[18],pts[-1]]:P((xx,y,zz),(xx,y+1.03,zz),.019,'hero_balcony_post','rails','nickel')
 # Bed niche against the shared partition. Its back panel is the adjacent room boundary.
 state(h,'studio_house',1,'G081;CMP045','床龛、行李架、折桌与两组反向使用的壁柜有史料支持；精确深度、分缝、五金和样板间定位为推定。')
 B(55.15,55.20,y,y+2.65,.45,2.87,'cabinetry','hero_bed_back','cabinet',.002)
 B(54.16,55.16,y,y+2.65,.45,.49,'cabinetry','hero_niche_head','cabinet',.002)
 B(54.16,55.16,y,y+2.65,2.84,2.88,'cabinetry','hero_niche_end','cabinet',.002)
 B(54.16,55.16,y+2.22,y+2.26,.49,2.84,'cabinetry','hero_luggage_shelf','cabinet',.002)
 P((54.24,y+2.15,.50),(54.24,y+2.15,2.83),.014,'hero_niche_curtain_rod','hardware','nickel')
 B(54.18,55.10,y+.17,y+.30,.57,2.71,'furniture','hero_bed_frame','door',.007)
 B(54.19,55.09,y+.30,y+.48,.58,2.70,'furniture','hero_mattress','linen',.03)
 B(54.23,55.05,y+.48,y+.62,.66,1.12,'furniture','hero_pillow','linen',.07)
 # A simple woven blanket with subdued stripes; not asserted as a verified 1926 Stölzl colourway.
 B(54.18,55.10,y+.48,y+.505,1.15,2.71,'furniture','hero_bedspread','textile',.009)
 B(54.16,54.19,y+.14,y+.49,1.15,2.71,'furniture','hero_bedspread_drop','textile',.008)
 for k,z in enumerate(np.arange(1.17,2.7,.12)):
  B(54.18,55.10,y+.505,y+.507,z,z+.036,'furniture','hero_blanket_stripe','weave_dark' if k%3 else 'weave_light',0)
  B(54.155,54.159,y+.14,y+.50,z,z+.036,'furniture','hero_blanket_drop_stripe','weave_dark' if k%3 else 'weave_light',0)
 # Two back-to-back-use cupboards, shown explicitly in the cutaway view.
 for idx,(a,b,faces_room) in enumerate([(2.91,3.88,True),(3.91,4.88,False)]):
  front=54.54;back=55.18
  for xx in [front,back]:
   if (xx==front and faces_room) or (xx==back and not faces_room):continue
   B(xx-.018,xx+.018,y+.08,y+2.60,a,b,'cabinetry','hero_cupboard_back','cabinet_back',.002)
  for zz in [a,b]:B(front,back,y+.08,y+2.6,zz-.018,zz+.018,'cabinetry','hero_cupboard_side','cabinet',.002)
  for yy in [.08,1.50,2.60]:B(front,back,y+yy,y+yy+.025,a,b,'cabinetry','hero_cupboard_shelf','cabinet',.002)
  px=front if faces_room else back
  start=len(g.PARTS);PL('x',px,a+.025,b-.025,y+.10,y+2.58,.028,'cabinetry',f'hero_cupboard_{idx}_door','cabinet',bevel=.002)
  P((px-.022 if faces_room else px+.022,y+1.08,b-.12),(px-.07 if faces_room else px+.07,y+1.08,b-.12),.012,'hero_cupboard_pull','hardware','nickel')
  rotate_recent(start,[px,y,a+.025],[0,1,0],f'hero_cupboard_{idx}',[0,-90 if faces_room else 90])
 # Folding shelf beside the bed, distinct from the unattested loose work desk.
 start=len(g.PARTS);B(53.65,54.18,y+.74,y+.78,.49,1.12,'cabinetry','hero_folding_table','wood',.003)
 rotate_recent(start,[54.18,y+.76,.49],[0,0,1],'hero_folding_table',[-90,0])
 P((54.14,y+.43,.82),(53.75,y+.74,.82),.012,'hero_folding_brace','hardware','nickel')
 # Basin location is inferred from a typical arrangement, not visible in fig.71.
 state(h,'studio_house',1,'G081_caption;LDA2019','洗手盆及冷热水有图注与文献依据；位置、盆形、镜子及管件为推定。','schematic')
 basin(51.20,y,4.79)
 # Work desk / stool and simple pendant are explicitly optional interpretation.
 state(h,'studio_house',1,'G081_caption','原书图注确认工作桌椅；这里是尺度代理，造型及摆放不宣称原件。灯具仅作中性空间照明。','schematic')
 B(52.55,53.55,y+.73,y+.77,.48,1.08,'furniture','hero_desk_top','wood',.005)
 for x in [52.63,53.47]:
  for z in [.56,1.0]:B(x-.025,x+.025,y,y+.73,z-.025,z+.025,'furniture','hero_desk_leg','wood',.002)
 B(52.80,53.28,y+.44,y+.48,1.46,1.90,'furniture','hero_chair_seat','wood',.008)
 for x in [52.84,53.24]:
  for z in [1.5,1.86]:B(x-.02,x+.02,y,y+(.85 if z==1.86 else .44),z-.02,z+.02,'furniture','hero_chair_leg','wood',.002)
 B(52.80,53.28,y+.70,y+.86,1.84,1.88,'furniture','hero_chair_back','wood',.005)
 P((52.7,y+3.30,2.8),(52.7,y+2.82,2.8),.004,'hero_lamp_cord','lighting','rail_tube')
 m=tm.creation.icosphere(subdivisions=3,radius=.14);m.apply_scale([1,.65,1]);m.apply_translation(np.array([52.7,y+2.70,2.8])-g.SHIFT);g.emit(m,'lighting','hero_pendant_globe','light_diffuser')
 # Skirting and recessed door thresholds.
 for x in [50.43,55.04]:B(x-.02,x+.02,y,y+.09,.15,4.98,'finishes','hero_skirt','plinth',.001)


def inventory(parts):
 return [dict(name=p['name'],**p['extras'],material=p['mat'],triangles=len(p['mesh'].faces),position=p['position'].tolist(),bounds=p['bounds'],local_bounds=p['mesh'].bounds.tolist()) for p in parts]

if __name__=='__main__':
 summaries=[]
 for key,fn in [('workshop_nw_corner',build_workshop),('main_entrance',build_stair),('studio_room',build_room)]:
  n=len(g.PARTS);fn();parts=g.PARTS[n:]
  # Recompute after explicitly transformed details.
  for p in parts:
   p['bounds']=(p['mesh'].bounds+p['position']).tolist()
   if p['extras']['floor']==2 and any(t in p['name'] for t in ['hero_ceiling','hero_stair_roof','hero_foyer_ceiling']):p['extras']['surface_role']='roof'
  summaries.append(g.export(parts,ROOT/'models/hero'/f'{key}.glb',lod='L3'))
 (ROOT/'reports/parts.json').write_text(json.dumps(inventory(g.PARTS),ensure_ascii=False,indent=2))
 (ROOT/'reports/joints.json').write_text(json.dumps(JOINTS,ensure_ascii=False,indent=2))
 (ROOT/'reports/stair_geometry.json').write_text(json.dumps(STAIR_FACTS,ensure_ascii=False,indent=2))
 (ROOT/'reports/build_summary.json').write_text(json.dumps(summaries,indent=2))
 print(json.dumps(summaries,ensure_ascii=False),flush=True)
