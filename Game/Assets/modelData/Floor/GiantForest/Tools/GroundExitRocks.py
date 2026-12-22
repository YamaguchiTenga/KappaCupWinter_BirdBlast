"""AI実装：森の出口の岩8個を地面へ接地させる。X/Z・形・色は維持する。

python GroundExitRocks.py <プロジェクト> <出力先>
森と丘の接続補正の後に使用。下げた岩の当たり判定も同じ量だけ下げる。
"""
from pathlib import Path
import sys,json,struct
import numpy as np

ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=ROOT/'Game/Assets/modelData/Floor'
sys.path.insert(0,str(BASE/'SkyHillStage/Tools'))
from build_stage import read_tkm

def blocks(path):
    data=bytearray(Path(path).read_bytes());count=struct.unpack_from('<H',data,2)[0];pos=4;result=[]
    for k in range(count):
        nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
        tex=[]
        for i in range(5):
            size=struct.unpack_from('<I',data,pos)[0];pos+=4
            if size:tex.append(data[pos:pos+size].decode('ascii'));pos+=size+1
        vertex_offset=pos;v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14).copy();pos+=nv*56
        nt=struct.unpack_from('<I',data,pos)[0];pos+=4
        t=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3).astype(int)-1;pos+=nt*6
        result.append(dict(index=k,texture=tex[0],v=v,t=t,vertex_offset=vertex_offset))
    assert pos==len(data)
    return data,result

def components(v,t):
    parent=np.arange(len(v));first={}
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,b):parent[find(b)]=find(a)
    for i,p in enumerate(v):
        key=tuple(np.round(p[:3],2))
        if key in first:union(i,first[key])
        else:first[key]=i
    for a,b,c in t:union(a,b);union(a,c)
    labels=np.array([find(i) for i in range(len(v))]);return [np.where(labels==i)[0] for i in np.unique(labels)]

ground=[]
for filename,offset in [('GiantForest/GiantForest_Area7.tkm',0),('SkyHillStage/DiscoveryStageTerrain.tkm',26200)]:
    for tex,v,t in read_tkm(BASE/filename):
        if not any('ForestFloor' in s or 'ForestHillBlend' in s or 'TerrainSurface' in s for s in tex):continue
        p=v[:,:3].copy();p[:,2]+=offset;tris=p[t]
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);mn=tris[:,:,[0,2]].min(axis=1);mx=tris[:,:,[0,2]].max(axis=1)
        keep=(normals[:,1]>1e-5)&(mx[:,0]>-2200)&(mn[:,0]<2200)&(mx[:,1]>22700)&(mn[:,1]<24600)
        ground.append(tris[keep])
ground=np.concatenate(ground)
def ground_y(x,z):
    a,b,c=ground[:,0],ground[:,1],ground[:,2]
    den=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);ok=abs(den)>1e-6;den=np.where(ok,den,1)
    u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/den
    v=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/den
    hit=ok&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
    assert hit.any(),(x,z)
    return float((u*a[:,1]+v*b[:,1]+(1-u-v)*c[:,1])[hit].max())

data,parts=blocks(BASE/'GiantForest/GiantForest_Area7.tkm')
records=[];moves={};changed_vertices=0
for part in parts:
    if 'Rocks' not in part['texture']:continue
    v,t=part['v'],part['t'];groups=components(v,t)
    # 外側の本体は171または230頂点の1つの塊。裏面は1.5内側の小さな塊に分かれている。
    main=[g for g in groups if len(g)>=150];assert len(main)==9
    owners=np.full(len(v),-1,dtype=int)
    for j,g in enumerate(main):owners[g]=j
    main_ids=np.concatenate(main);main_positions=v[main_ids,:3].astype(float)
    for g in groups:
        if owners[g[0]]!=-1:continue
        distances=((v[g,:3,None].transpose(0,2,1)-main_positions[None,:,:])**2).sum(axis=2)
        near=distances.argmin(axis=1)
        assert np.sqrt(distances[np.arange(len(g)),near]).max()<2.1
        labels=owners[main_ids[near]];assert len(np.unique(labels))==1
        owners[g]=labels[0]
    for j,g in enumerate(main):
        p=v[g,:3];mn=p.min(axis=0);mx=p.max(axis=0)
        if mn[2]<22900 or mx[2]>24500:continue
        foot=p[p[:,1]<=mn[1]+3.]
        contacts=np.array([ground_y(float(q[0]),float(q[2]))-float(q[1]) for q in foot])
        # いちばん低い地面でも、岩の底が25だけ埋まるまで下げる。
        dy=min(0.,float(contacts.min())-25.)
        if dy>-.05:dy=0.
        ids=np.where(owners==j)[0]
        for i in ids:
            key=tuple(np.round(v[i,:3],2))
            if key in moves:assert abs(moves[key]-dy)<.001
            moves[key]=dy
            struct.pack_into('<f',data,part['vertex_offset']+int(i)*56+4,float(v[i,1])+dy)
        changed_vertices+=len(ids)
        records.append(dict(side='left' if p[:,0].mean()<0 else 'right',z_front=float(mn[2]),
                            y_shift=round(dy,3),bottom_before=float(mn[1]),bottom_after=round(float(mn[1])+dy,3),
                            maximum_base_gap_before=round(float(-contacts.min()),3),maximum_base_gap_after=round(float(-contacts.min()+dy),3),
                            vertices=len(ids)))
assert len(records)==8
(OUT/'GiantForest_Area7.tkm').write_bytes(data)

cdata,cparts=blocks(BASE/'GiantForest/GiantForest_Area7Collision.tkm');collision_count=0
for part in cparts:
    for i,p in enumerate(part['v']):
        key=tuple(np.round(p[:3],2))
        if key not in moves:continue
        dy=moves[key]
        struct.pack_into('<f',cdata,part['vertex_offset']+i*56+4,float(p[1])+dy);collision_count+=1
# この検証用データでは岩そのものの判定がなく、道の見えない壁で侵入を防いでいる。
# 対応する頂点がなければ判定データは一切変えない。
(OUT/'GiantForest_Area7Collision.tkm').write_bytes(cdata)
report=dict(rocks=records,collision_vertices_adjusted=collision_count,render_vertices_adjusted=changed_vertices)
(OUT/'GroundExitRocksReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
