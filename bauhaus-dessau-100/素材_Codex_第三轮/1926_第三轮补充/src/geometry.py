"""White architectural study, metres, glTF Y-up; original layout is read only.
Run with Python 3.12, numpy, trimesh, scipy, shapely and mapbox-earcut.
Dimensions are research estimates, not a measured reconstruction.
"""
from pathlib import Path
import json, math, re, hashlib, struct
from functools import lru_cache
import numpy as np
import trimesh as tm
from shapely.geometry import Polygon, LineString, box as polygon_box
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
SHIFT=np.array([48.,0.,37.]);BASE=1.5;FH=4.25
PARTS=[];COUNTS={};W='';L=0;SOURCE='';CONF='photo_estimate';TOPIC=[];FACE=''
MATERIALS=['plaster_ext','plaster_int','plinth','concrete_struct','floor_top','ceiling','steel_frame','glass','door','rail_tube','radiator','roof','letter','furniture_wood','furniture_tube','textile','site_road','site_walk','site_grass','site_path','site_board','tree','figure']
GROUP={'columns':'structure','beams':'structure','slabs':'structure','stairs':'structure','roof':'structure','facade':'infill','walls':'infill','frames':'skin','glass':'skin','doors':'skin','balconies':'structure','rails':'skin','signage':'skin','furniture':'interior','folding_walls':'interior','radiators':'interior','landscape':'site','trees':'context'}

def state(wing,floor,source,confidence='photo_estimate',topic=(),face=''):
    global W,L,SOURCE,CONF,TOPIC,FACE
    W,L,SOURCE,CONF,TOPIC,FACE=wing,floor,source,confidence,list(topic),face

@lru_cache(maxsize=8192)
def chamfer_box(ext,b):
    e=np.array(ext)/2;b=min(b,min(ext)/4)
    if b<1e-5:return tm.creation.box(extents=ext)
    points=[]
    for sx in [-1,1]:
      for sy in [-1,1]:
       for sz in [-1,1]:
        for axis in range(3):
         q=e-b;q[axis]=e[axis];points.append(q*np.array([sx,sy,sz]))
    return tm.convex.convex_hull(points)

def emit(mesh,cat,label,mat,pivot=None,motion=None,note='',face=None,smooth_axis=None,layer='building'):
    if mesh is None or not len(mesh.faces):return
    name=f'{W}__L{L}__{cat}__{re.sub("[^a-zA-Z0-9_]","_",label)}'
    idx=COUNTS.get(name,0);COUNTS[name]=idx+1
    if idx:name+=f'_{idx:03}'
    world_bounds=mesh.bounds.copy()
    if pivot is None:pivot=np.array([(world_bounds[0,0]+world_bounds[1,0])/2,world_bounds[0,1],(world_bounds[0,2]+world_bounds[1,2])/2])
    else:pivot=np.asarray(pivot,dtype=float)-SHIFT
    mesh=mesh.copy();mesh.apply_translation(-pivot)
    metadata=dict(wing=W,floor=L,category=cat,source=SOURCE,confidence=CONF,period='1926',lod='L3',group=GROUP.get(cat,'interior'),topic=TOPIC,material_slot=mat,note=note or '几何采用图纸/照片的比例推定；不作实测尺寸标注。')
    if face or FACE:metadata['facade']=face or FACE
    if motion:metadata['pivot']={'origin':pivot.tolist(),'direction':motion['axis'],'angle_range_degrees':motion['range'],'joint':motion['joint'],'space':'glTF_world_Y_up'}
    PARTS.append(dict(name=name,mesh=mesh,position=pivot,extras=metadata,mat=mat,bounds=world_bounds.tolist(),smooth_axis=smooth_axis,layer=layer))

def box(x0,x1,y0,y1,z0,z1,cat,label,mat='plaster_ext',bevel=None,pivot=None,motion=None,note='',layer='building'):
    ext=np.array([x1-x0,y1-y0,z1-z0])
    if min(ext)<.001:return
    if bevel is None:bevel=0 if mat in {'glass','steel_frame'} else (.01 if cat in {'slabs','stairs','balconies'} else .015)
    mesh=chamfer_box(tuple(np.round(ext,6)),bevel).copy()
    mesh.apply_translation([(x0+x1)/2-48,(y0+y1)/2,(z0+z1)/2-37])
    emit(mesh,cat,label,mat,pivot,motion,note,layer=layer)

def pipe(a,b,r,label,cat='rails',mat='rail_tube',layer='building'):
    a=np.array(a,float);b=np.array(b,float)
    if np.linalg.norm(b-a)<.001:return
    mesh=tm.creation.cylinder(radius=r,segment=np.array([a-SHIFT,b-SHIFT]),sections=24)
    emit(mesh,cat,label,mat,note='圆管细部；截面尺寸为照片比例推定。',smooth_axis=(a-SHIFT,b-SHIFT),layer=layer)

def prism(poly,y0,y1,label,cat='balconies',mat='concrete_struct',pivot=None,layer='building'):
    mesh=tm.creation.extrude_polygon(poly,y1-y0,engine='earcut')
    q=mesh.vertices.copy();mesh.vertices=np.c_[q[:,0]-48,q[:,2]+y0,q[:,1]-37]
    mesh.invert() # swapping Y/Z changes handedness
    emit(mesh,cat,label,mat,pivot,layer=layer)

def planar(axis,v,u0,u1,y0,y1,depth,cat,label,mat,pivot=None,motion=None,bevel=None,layer='building'):
    if axis=='x':box(v-depth/2,v+depth/2,y0,y1,u0,u1,cat,label,mat,bevel,pivot,motion,layer=layer)
    else:box(u0,u1,y0,y1,v-depth/2,v+depth/2,cat,label,mat,bevel,pivot,motion,layer=layer)

def wall_windows(axis,v,lo,hi,y,h,windows,label,normal=1,mat='plaster_ext',thick=.32):
    """Closed wall pieces with real reveal depth, glass offset towards inside."""
    edges=sorted(set([lo,hi]+[max(lo,min(hi,t)) for a,b,c,d in windows for t in [a,b]]))
    for a,b in zip(edges,edges[1:]):
        mid=(a+b)/2;cuts=sorted((max(y,c),min(y+h,d)) for c0,c1,c,d in windows if c0<mid<c1)
        start=y
        for c,d in cuts+[(y+h,y+h)]:
            if c>start+.001:planar(axis,v,a,b,start,c,thick,'facade',label+'_wall',mat)
            start=max(start,d)
    for k,(a,b,c,d) in enumerate(windows):
        strip=label.startswith(('school_','bridge_','foyer_'))
        cols=64 if label=='school_north' else max(1,round((b-a)/(.605 if strip else .85)))
        shared_left=any(abs(prev[1]-a)<.0001 and prev[2]<=c and prev[3]>=d for prev in windows[:k])
        glazing(axis,v-normal*.085,a,b,c,d,f'{label}_w{k}',columns=cols,rows=[0,.12,.88,1] if strip else (2 if d-c<2.5 else 3),skip_left=shared_left)

def glazing(axis,v,lo,hi,y0,y1,label,columns=2,rows=2,moving=False,skip_left=False):
    us=np.linspace(lo,hi,columns+1)
    ys=np.array(rows)*(y1-y0)+y0 if isinstance(rows,list) else np.linspace(y0,y1,rows+1)
    nrows=len(ys)-1
    fw=.038;fh=.032
    for j,u in enumerate(us):
        if j==0 and skip_left:continue
        planar(axis,v,u-fw/2,u+fw/2,y0+.002,y1-.002,.065,'frames',label+f'_v{j}','steel_frame',bevel=0)
    for j,y in enumerate(ys):
        if j==0 and L>0 and (label.startswith('curtain_') or label=='entrance_curtain'):continue
        for k,(a,b) in enumerate(zip(us,us[1:])):
            planar(axis,v,a+fw/2,b-fw/2,y-fh/2,y+fh/2,.065,'frames',label+f'_h{j}_{k}','steel_frame',bevel=0)
    for i,(a,b) in enumerate(zip(us,us[1:])):
      for j,(c,d) in enumerate(zip(ys,ys[1:])):
        pivot=None;motion=None
        if moving and i in {max(1,columns//3),max(2,2*columns//3)} and j==nrows-3:
            pivot=[v,(c+d)/2,(a+b)/2] if axis=='x' else [(a+b)/2,(c+d)/2,v]
            motion={'axis':[0,1,0],'range':[-25,25],'joint':f'{W}_L{L}_{label}_{i}_{j}'}
            # leaf frame and glass share pivot; controller rotates them together.
            for aa,bb,cc,dd in [(a+.024,a+.052,c+.02,d-.02),(b-.052,b-.024,c+.02,d-.02),(a+.052,b-.052,c+.02,c+.05),(a+.052,b-.052,d-.05,d-.02)]:
                planar(axis,v+.004,aa,bb,cc,dd,.055,'frames',label+f'_sash_{i}_{j}','steel_frame',pivot,motion,0)
        planar(axis,v,a+.055,b-.055,c+.052,d-.052,.008,'glass',label+f'_pane_{i}_{j}','glass',pivot,motion,0)

def material(name):
    color={'steel_frame':(.64,.65,.63,1),'glass':(.68,.75,.75,.22),'rail_tube':(.71,.72,.69,1),'letter':(.84,.83,.79,1),'site_road':(.75,.75,.71,1),'site_grass':(.82,.83,.77,1),'tree':(.81,.83,.77,1),'roof':(.83,.83,.79,1)}.get(name,(.89,.87,.82,1))
    return {'name':name,'pbrMetallicRoughness':{'baseColorFactor':color,'metallicFactor':0,'roughnessFactor':.68 if name!='glass' else .25},'alphaMode':'BLEND' if name=='glass' else 'OPAQUE','doubleSided':False}

def export(parts,path,lod='L3'):
    tree={'asset':{'version':'2.0','generator':'Bauhaus white study Python 2026-11-08'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Bauhaus_1926_interiors','children':[]}],'meshes':[],'materials':[material(m) for m in MATERIALS],'accessors':[],'bufferViews':[],'buffers':[{'byteLength':0}]}
    data=bytearray();node_by_key={'':0};geom_cache={}
    def acc(arr,typ,ctype,target,bounds=False):
        arr=np.ascontiguousarray(arr);raw=arr.tobytes();off=len(data);data.extend(raw)
        while len(data)%4:data.append(0)
        bi=len(tree['bufferViews']);tree['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw),'target':target})
        a={'bufferView':bi,'componentType':ctype,'count':len(arr),'type':typ}
        if bounds:a.update(min=arr.min(axis=0).tolist(),max=arr.max(axis=0).tolist())
        idx=len(tree['accessors']);tree['accessors'].append(a);return idx
    for p in parts:
        e={**p['extras'],'lod':p['extras'].get('lod','L2') if lod.startswith('mixed') else lod};chain=[e['wing'],e['wing']+'/L'+str(e['floor']),e['wing']+'/L'+str(e['floor'])+'/'+e['category']]
        parent=0
        for key in chain:
            if key not in node_by_key:
                node_by_key[key]=len(tree['nodes']);tree['nodes'].append({'name':key,'children':[]});tree['nodes'][parent]['children'].append(node_by_key[key])
            parent=node_by_key[key]
        m=p['mesh'];verts=m.vertices[m.faces].reshape(-1,3).astype('<f4');norm=np.repeat(m.face_normals,3,axis=0).astype('<f4')
        if p['smooth_axis'] is not None:
            a,b=p['smooth_axis'];axis=(b-a)/np.linalg.norm(b-a);local_a=a-p['position'];q=verts-local_a
            radial=q-np.outer(q@axis,axis);radial/=np.maximum(np.linalg.norm(radial,axis=1)[:,None],1e-9)
            mask=np.abs(norm@axis)<.9;norm[mask]=radial[mask]
        key=hashlib.sha256(verts.tobytes()+norm.tobytes()+p['mat'].encode()+e['category'].encode()+e.get('surface_role','').encode()).hexdigest()
        if key not in geom_cache:
            pos_acc=acc(verts,'VEC3',5126,34962,True);nor_acc=acc(norm,'VEC3',5126,34962)
            groups={p['mat']:np.arange(len(verts),dtype='<u4')}
            if e['category']=='slabs':
                groups={}
                top_slot='roof' if e.get('surface_role')=='roof' else 'floor_top'
                labels=np.where(m.face_normals[:,1]>.95,top_slot,np.where(m.face_normals[:,1]<-.95,'ceiling',p['mat']))
                for label in np.unique(labels):groups[label]=(np.where(labels==label)[0][:,None]*3+np.arange(3)).reshape(-1).astype('<u4')
            prim=[]
            for label,indices in groups.items():prim.append({'attributes':{'POSITION':pos_acc,'NORMAL':nor_acc},'indices':acc(indices,'SCALAR',5125,34963),'material':MATERIALS.index(label),'mode':4})
            geom_cache[key]=len(tree['meshes']);tree['meshes'].append({'name':p['name']+'_geometry','primitives':prim})
        ni=len(tree['nodes']);tree['nodes'].append({'name':p['name'],'mesh':geom_cache[key],'translation':p['position'].tolist(),'extras':e});tree['nodes'][parent]['children'].append(ni)
    tree['buffers'][0]['byteLength']=len(data)
    raw=json.dumps(tree,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*((-len(raw))%4)
    result=struct.pack('<4sII',b'glTF',2,12+8+len(raw)+8+len(data))+struct.pack('<II',len(raw),0x4E4F534A)+raw+struct.pack('<II',len(data),0x004E4942)+data
    path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(result)
    return dict(file=str(path.relative_to(ROOT)),nodes=len(parts),unique_meshes=len(tree['meshes']),triangles=sum(len(p['mesh'].faces) for p in parts),bytes=len(result))

