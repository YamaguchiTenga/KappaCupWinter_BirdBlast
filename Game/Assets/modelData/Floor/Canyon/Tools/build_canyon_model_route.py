"""04検証：Floor内の既存木橋・谷の石柱・野営地モデルを再配置して固定道を作る。
前回の追加岩柱は除外し、既存Canyonの先頭3パーツを保持して組み直す。
実行：python build_canyon_model_route.py <04プロジェクト> <出力フォルダ>
"""
from pathlib import Path
import sys,math,struct,json,shutil
import numpy as np
r=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
f=r/'Game/Assets/modelData/Floor';src=f/'SkyHillStage';base=f/'Canyon'
sys.path.insert(0,str(src/'Tools'))
from build_stage import MeshBuilder,read_tkm,export_tkm,box_mesh,MultiProp
source=read_tkm(src/'DiscoveryStage.tkm');art={};collision=MeshBuilder();manifest=[]
def renamed(tex):
    name='ModelRoute_'+Path(tex).stem+'.dds';original=src/(Path(tex).stem+'.dds')
    assert original.exists(),original
    dest=o/name
    if not dest.exists():shutil.copyfile(original,dest)
    return name
def select(box,include):
    x0,x1,z0,z1=box;groups=[]
    for textures,v,t in source:
        tex=textures[0]
        if Path(tex).stem not in include:continue
        p=v[t,:3]
        mask=((p[:,:,0]>=x0)&(p[:,:,0]<=x1)&(p[:,:,2]>=z0)&(p[:,:,2]<=z1)).all(1)
        tt=t[mask]
        if len(tt):
            used,indices=np.unique(tt,return_inverse=True)
            groups.append((renamed(tex),v[used,:3].copy(),v[used,6:8].copy(),indices.reshape(-1,3)))
    assert groups,box
    return groups
bridge=select((5450,5950,11240,12760),{'B_WoodTrim'})
# Extract the complete original playable M5 column, using its original face order.
# M5 begins at its top-center fan and ends immediately before the tall slope cliff.
stone=[];active=False;finished=False
for textures,v,t in read_tkm(base/'CanyonTerrain.tkm')[:3]:
    points=v[t,:3]
    starts=np.flatnonzero(np.isclose(points,np.array([2700,0,8200]),atol=.001).all(2).any(1))
    ends=np.flatnonzero(np.isclose(points,np.array([1925,1500,10550]),atol=.001).all(2).any(1))
    lo=0
    if not active:
        if not len(starts):continue
        lo=int(starts[0]);active=True
    hi=int(ends[0]) if len(ends) else len(t)
    tt=t[lo:hi]
    if len(tt):
        used,indices=np.unique(tt,return_inverse=True)
        stone.append(('CanyonStrata.dds',v[used,:3].copy(),v[used,6:8].copy(),indices.reshape(-1,3)))
    if len(ends):finished=True;break
assert active and finished and stone
stone_points=np.concatenate([p for _,p,_,_ in stone])
assert abs(stone_points[:,1].max())<.001 and stone_points[:,0].min()>2000 and stone_points[:,0].max()<3400
def emit(groups,transform):
    for tex,p,uv,t in groups:art.setdefault(tex,MeshBuilder()).add(transform(p),uv,t)
def colbox(x0,y0,z0,x1,y1,z1):collision.add(*box_mesh(x0,y0,z0,x1,y1,z1,(.5,.5)))
NODES=[(2700,0,6250),(4200,-120,6200),(5800,-360,6200),(7600,-360,7400),
       (7600,-120,9800),(5600,120,9800),(4300,120,8200),(2700,0,8200)]
def stone_platform(center,width=1100,depth=1100,foundation=True):
    x,y,z=center
    def transform(p):
        q=p.copy();q[:,0]=(p[:,0]-2700)*width/1000+x;q[:,2]=(p[:,2]-8200)*depth/900+z
        q[:,1]=p[:,1]*(1 if foundation else (y+360)/2200)+y
        return q
    for tex,p,uv,t in stone:
        q=transform(p);art.setdefault(tex,MeshBuilder()).add(q,uv,t);collision.add(q,uv,t)
    manifest.append({'model':'Canyon/CanyonTerrain.tkm:original_M5_column','center':list(center),'width':width,'depth':depth})
for p in NODES[1:-1]:stone_platform(p)
def wooden_bridge(a,b,width=480):
    a=np.array(a,float);b=np.array(b,float);d=b-a;length=np.linalg.norm(d[[0,2]]);forward=d.copy();forward[1]=0;forward/=length;right=np.array([forward[2],0,-forward[0]])
    def transform(p):
        t=(p[:,2]-11240)/1520
        q=a[None,:]+t[:,None]*d[None,:]
        q+=((p[:,0]-5700)*width/480)[:,None]*right[None,:]
        q[:,1]+=p[:,1]-421.5
        return q
    emit(bridge,transform)
    # The floor follows the same gentle slope as the placed bridge; rails prevent slipping off its sides.
    for cross in [(-width/2,width/2,-40,0),(-width/2,-width/2+14,0,94),(width/2-14,width/2,0,94)]:
        u0,u1,y0,y1=cross
        p,uv,t=box_mesh(u0,y0,0,u1,y1,length,(.5,.5));q=a+p[:,2,None]/length*d+p[:,0,None]*right;q[:,1]+=p[:,1]
        collision.add(q,uv,t)
    manifest.append({'model':'SkyHillStage/DiscoveryStage.tkm:wood_bridge','from':a.tolist(),'to':b.tolist()})
def margin(direction,endpoint):
    if endpoint in (0,7):return 300
    # Original stone columns have rounded corners; overlap the deck farther than a square floor requires.
    return 430/max(abs(direction[0]),abs(direction[2]))
for i,(aa,bb) in enumerate(zip(NODES,NODES[1:])):
    aa=np.array(aa,float);bb=np.array(bb,float);d=bb-aa;horizontal=np.linalg.norm(d[[0,2]]);direction=d/horizontal
    start=aa+direction*margin(direction,i);end=bb-direction*margin(direction,i+1)
    if i==3:
        # Two 140-unit gaps in a fixed bridge, with a rest landing between them.
        for lo,hi in [(0,.30),(.30+140/np.linalg.norm(end-start),.70),(.70+140/np.linalg.norm(end-start),1)]:
            wooden_bridge(start+(end-start)*lo,start+(end-start)*hi)
    else:wooden_bridge(start,end)
# Reuse the original column shape for the perch and its three small steps.
stone_platform((6200,-180,5800),360,360,False)
for i in range(3):stone_platform((5950+i*85,-300+i*60,6000-i*80),200,260,False)
# Floor/Canyon/Tools already contains the supplied camp models. Dress the new platforms with those.
goblin='ModelRoute_GoblinCamp.dds';shutil.copyfile(base/'GoblinCamp.dds',o/goblin)
def camp(name,position,height,angle):
    model=MultiProp(base/'Tools'/(name+'.obj'),{'byndwalker_color_palette':goblin},double_sided=True)
    for tex,p,uv,t in model.transformed(position,height,angle):art.setdefault(tex,MeshBuilder()).add(p,uv,t)
for center,ang in [((4490,-120,5910),.35),((5310,120,10090),2.4)]:
    camp('tent_3',center,210,ang)
    x,y,z=center;colbox(x-120,y,z-110,x+120,y+170,z+110)
for x,y,z in NODES[1:-1]:
    # Place the branch fence at a corner, leaving the bridge entrances and main walking line open.
    camp('branch_fence_1',(x-300,y,z+480),130,0)
groups=[(tex,*m.arrays()) for tex,m in sorted(art.items())]
extra=o/'CanyonModelRouteExtra.tkm';report=export_tkm(extra,groups,flat_shading=True)
cp,cu,ct=collision.arrays();extra_col=o/'CanyonModelRouteCollision.tkm';export_tkm(extra_col,[('CanyonStrata.dds',cp,cu,ct)])
def prefix(data,count=3):
    ver,flag,num=struct.unpack_from('<BBH',data);assert num>=count;at=4
    for _ in range(count):
        nm,nv,isz=struct.unpack_from('<IIB',data,at);at+=12
        for m in range(nm):
            for s in range(5):
                n=struct.unpack_from('<I',data,at)[0];at+=4
                if n:at+=n+1
        at+=nv*56
        for m in range(nm):n=struct.unpack_from('<I',data,at)[0];at+=4+n*3*isz
    return ver,flag,data[4:at]
def remove_overlapping_background_columns(data,count=3):
    # Two complete old background objects overlap the new playable platforms.
    # Their original top-center fans identify exact object boundaries, avoiding cuts into neighbouring terrain.
    starts=[(4300,120,5000),(3900,-100,7700)]
    ends=[(900,-500,7300),(-700,-300,6000)]
    at=4;parts=[];removing=False;removed=0
    for _ in range(count):
        begin=at;nm,nv,isz=struct.unpack_from('<IIB',data,at);at+=12;assert nm==1
        for m in range(nm):
            for s in range(5):
                length=struct.unpack_from('<I',data,at)[0];at+=4
                if length:at+=length+1
        vertices=np.frombuffer(data,dtype='<f4',count=nv*14,offset=at).reshape(nv,14)[:,:3];at+=nv*56
        header=data[begin:at];nt=struct.unpack_from('<I',data,at)[0];at+=4
        dtype='<u2' if isz==2 else '<u4'
        indices=np.frombuffer(data,dtype=dtype,count=nt*3,offset=at).reshape(nt,3);at+=nt*3*isz
        points=vertices[indices.astype(np.int64)-1]
        start=np.zeros(nt,dtype=bool);end=np.zeros(nt,dtype=bool)
        for center in starts:start|=np.isclose(points,center,atol=.001).all(2).any(1)
        for center in ends:end|=np.isclose(points,center,atol=.001).all(2).any(1)
        keep=np.ones(nt,dtype=bool);last=0
        for i in np.flatnonzero(start|end):
            keep[last:i]=not removing;removing=bool(start[i]);last=int(i)
        keep[last:]=not removing
        removed+=int((~keep).sum());kept=indices[keep]
        parts.extend([header,struct.pack('<I',len(kept)),kept.tobytes()])
    assert not removing,'Background object end marker not found.'
    return b''.join(parts),removed
for target,extra in [('CanyonTerrain.tkm',extra),('CanyonCollision.tkm',extra_col)]:
    old=(base/target).read_bytes();ver,flag,_=prefix(old);original,removed=remove_overlapping_background_columns(old)
    print(target,'removed old background triangles',removed)
    new=extra.read_bytes();n=struct.unpack_from('<H',new,2)[0]
    (o/target).write_bytes(struct.pack('<BBH',ver,flag,3+n)+original+new[4:]);read_tkm(o/target)
np.savez(o/'model_route_collision.npz',positions=cp,triangles=ct,nodes=np.array(NODES))
(o/'model_route_manifest.json').write_text(json.dumps({'source_models':['SkyHillStage/DiscoveryStage.tkm:wood_bridge','Canyon/CanyonTerrain.tkm:original_M5_column','Canyon/Tools/tent_3.obj','Canyon/Tools/branch_fence_1.obj'],'placements':manifest,'report':report,'moving_platforms':0},ensure_ascii=False,indent=2),encoding='utf-8')
print('MODEL_ROUTE_READY',report,'collision_triangles',len(ct))
