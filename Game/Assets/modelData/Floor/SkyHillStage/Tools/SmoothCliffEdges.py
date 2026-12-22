"""AI制作：崖の折れ返った頂点と重複した草/岩のUVをそろえ、歯形を解消する。
python SmoothCliffEdges.py <project folder> <output folder> [input model folder]
対象は丘の広場周辺。影響する地形の面は物理判定用にも出力する。
"""
from pathlib import Path
import sys,struct,json,hashlib
import numpy as np
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
folder=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else root/'Game/Assets/modelData/Floor/SkyHillStage'
path=folder/'DiscoveryStageTerrain.tkm'
before=path.read_bytes();data=bytearray(before);pos=4;records=[]
for part in range(struct.unpack_from('<H',data,2)[0]):
    nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
    tex=[]
    for _ in range(5):
        n=struct.unpack_from('<I',data,pos)[0];pos+=4
        if n:tex.append(data[pos:pos+n].decode('ascii'));pos+=n+1
    offset=pos;v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14).copy();pos+=nv*56
    index_offset=pos;nt=struct.unpack_from('<I',data,pos)[0];pos+=4
    t=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3).astype(int)-1;pos+=nt*6
    if tex[0] not in ('TerrainSurface.dds','CampGround.dds'):continue
    records.append(dict(v=v,offset=offset,tex=tex[0],t=t,index_offset=index_offset,nt=nt))
assert pos==len(data)
# この付近の同一3D座標を共有する頂点へ、同じ草/岩の配分を渡す。
all_v=np.concatenate([r['v'] for r in records]);p=all_v[:,:3]
region=(p[:,0]>3500)&(p[:,0]<8100)&(p[:,2]>5800)&(p[:,2]<10600)
keys,labels=np.unique(np.round(p[region],3),axis=0,return_inverse=True)
uv=all_v[region,6:8]
u=np.full(len(keys),np.inf);np.minimum.at(u,labels,uv[:,0])
max_u=np.full(len(keys),-np.inf);np.maximum.at(max_u,labels,uv[:,0])
new_u=u[labels]
region_ids=np.where(region)[0];changed_ids=region_ids[abs(new_u-uv[:,0])>1e-6]
all_v[region_ids,6]=new_u
# 元の輪郭寄せで同じX/Zに折り畳まれた頂点を、1つの高さへそろえる。
xz_keys,xz_ids=np.unique(np.round(p[region][:,[0,2]],3),axis=0,return_inverse=True)
top=np.full(len(xz_keys),-np.inf);np.maximum.at(top,xz_ids,p[region,1])
old_y=all_v[region_ids,1].copy();all_v[region_ids,1]=top[xz_ids]
rp=all_v[region_ids,:3]
# 最後の石段と広場の接続部を高さ420の地面としてつなぐ。
# 以前は低い地面と高い地面の境界を同じ線へ折り畳み、紙状の崖ができていた。
dx=np.maximum(np.maximum(4750-rp[:,0],rp[:,0]-5400),0.)
dz=np.maximum(np.maximum(6320-rp[:,2],rp[:,2]-6920),0.)
distance=np.hypot(dx,dz);desired=410.-800.*(distance/180.)**2
all_v[region_ids,1]=np.where(distance<180,np.maximum(all_v[region_ids,1],desired),all_v[region_ids,1])
# 石の床と地面を同じ高さにするとちらつくため、床の直下は10下へ収める。
under_stone=(rp[:,0]>=3500)&(rp[:,0]<=4850)&(rp[:,2]>=6380)&(rp[:,2]<=7420)
all_v[region_ids[under_stone],1]=np.minimum(all_v[region_ids[under_stone],1],410.)
xz_u=np.full(len(xz_keys),np.inf);np.minimum.at(xz_u,xz_ids,all_v[region_ids,6])
all_v[region_ids,6]=xz_u[xz_ids]
all_v[region_ids[distance<.01],6]=.5/256
position_changes=int(np.sum(abs(old_y-top[xz_ids])>.001))
allowed=set();base=0;changed=0
for record in records:
    v=record['v'];new=all_v[base:base+len(v)];ids=np.where(abs(v[:,6]-new[:,6])>1e-6)[0]
    for i in ids:
        offset=record['offset']+int(i)*56+24
        struct.pack_into('<f',data,offset,float(new[i,6]));allowed.update(range(offset,offset+4))
    for i in np.where(abs(v[:,1]-new[:,1])>.001)[0]:
        offset=record['offset']+int(i)*56+4
        struct.pack_into('<f',data,offset,float(new[i,1]));allowed.update(range(offset,offset+4))
    changed+=len(ids);base+=len(v)
assert len(before)==len(data)
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,data)))
# 上へ向かない折れ返りや、平面上でつぶれた針状の面を対象範囲だけ外す。
pieces=[];last=0;base=0;removed=0;patch=[]
for record in records:
    new=all_v[base:base+len(record['v'])];base+=len(record['v']);t=record['t'];tri=new[t,:3]
    r=(tri[:,:,0]>3500)&(tri[:,:,0]<8100)&(tri[:,:,2]>5800)&(tri[:,:,2]<10600)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    bad=r.all(axis=1)&(normal[:,1]<.05)
    keep=~bad;removed+=int(bad.sum())
    patch.append(tri[r.all(axis=1)&keep])
    offset=record['index_offset']
    pieces.extend([data[last:offset],struct.pack('<I',int(keep.sum())),(t[keep]+1).astype('<u2').tobytes()])
    last=offset+4+record['nt']*6
pieces.append(data[last:]);data=b''.join(pieces)
(out/path.name).write_bytes(data)
sys.path.insert(0,str(root/'Game/Assets/modelData/Floor/SkyHillStage/Tools'))
from build_stage import export_tkm
patch=np.concatenate(patch);points=patch.reshape(-1,3)
export_tkm(out/'CliffSurfaceCollision.tkm',[('TerrainSurface.dds',points,np.full((len(points),2),.5),np.arange(len(points)).reshape(-1,3))])
from build_stage import read_tkm
def key(t):return tuple(sorted(tuple(np.round(p,3)) for p in t))
collision_path=folder/'DiscoveryStageCollision.tkm'
raw=collision_path.read_bytes();cursor=4;parts=[];known=set();walls_removed=0
for _ in range(struct.unpack_from('<H',raw,2)[0]):
    start=cursor;nm,nv,isz=struct.unpack_from('<IIB',raw,cursor);cursor+=12;assert nm==1 and isz==2
    for _ in range(5):
        n=struct.unpack_from('<I',raw,cursor)[0];cursor+=4
        if n:cursor+=n+1
    v=np.frombuffer(raw,dtype='<f4',count=nv*14,offset=cursor).reshape(nv,14)[:,:3];cursor+=nv*56
    count_offset=cursor;nt=struct.unpack_from('<I',raw,cursor)[0];cursor+=4
    ids=np.frombuffer(raw,dtype='<u2',count=nt*3,offset=cursor).reshape(nt,3).astype(int)-1;cursor+=nt*6
    tri=v[ids];center=tri.mean(1);normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);span=np.ptp(tri[:,:,1],axis=1)
    walls=(center[:,0]>4570)&(center[:,0]<5580)&(center[:,2]>6140)&(center[:,2]<7100)&(abs(normal[:,1])<.05)&(span>1590)&(span<1680)
    keep=~walls;walls_removed+=int(walls.sum())
    parts.append(raw[start:count_offset]+struct.pack('<I',int(keep.sum()))+(ids[keep]+1).astype('<u2').tobytes())
    known.update(key(t) for t in tri[keep])
additional=[]
for t in patch:
    k=key(t)
    if k not in known:additional.append(t);known.add(k)
if additional:
    add=np.array(additional).reshape(-1,3)
    export_tkm(out/'CliffAdditionalCollision.tkm',[('TerrainSurface.dds',add,np.full((len(add),2),.5),np.arange(len(add)).reshape(-1,3))])
    extra=(out/'CliffAdditionalCollision.tkm').read_bytes();num=struct.unpack_from('<H',extra,2)[0]
else:extra=b'\0'*4;num=0
(out/collision_path.name).write_bytes(raw[:2]+struct.pack('<H',len(parts)+num)+b''.join(parts)+extra[4:])
read_tkm(out/path.name);read_tkm(out/collision_path.name)
report=dict(changed_uv_vertices=changed,conflicting_positions_before=int((max_u-u>.3).sum()),changed_height_vertices=int(np.sum(abs(old_y-all_v[region_ids,1])>.001)),removed_folded_triangles=removed,removed_invisible_wall_triangles=walls_removed,added_collision_triangles=len(additional),
            input_sha256={path.name:hashlib.sha256(before).hexdigest(),collision_path.name:hashlib.sha256(raw).hexdigest()})
(out/'CliffColorReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
