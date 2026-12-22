"""AI制作：倒木を渡った先の木と、大広場手前の大きな岩を除去する。
python RemoveBankObstructions.py <project folder> <output folder>
対象の幹・葉・岩と対応する判定だけを除去。地面・倒木・足場は維持する。
"""
from pathlib import Path
import sys,struct,json
import numpy as np

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
floor=root/'Game/Assets/modelData/Floor'
source=floor/'DiscoveryStage/Source/Nature'

def target(name,height,position,yaw):
    v=np.array([[float(x) for x in line.split()[1:4]] for line in (source/(name+'.obj')).read_text().splitlines() if line.startswith('v ')])
    low,high=v.min(axis=0),v.max(axis=0)
    pivot=np.array([(low[0]+high[0])/2,low[1],(low[2]+high[2])/2])
    p=(v-pivot)/(high[1]-low[1])*height;a=np.deg2rad(yaw)
    return np.unique(np.stack([p[:,0]*np.cos(a)+p[:,2]*np.sin(a),p[:,1],-p[:,0]*np.sin(a)+p[:,2]*np.cos(a)],axis=1)+position,axis=0)

targets={2:target('CommonTree_5',11000,[-2600,-60,10400],120),
         3:target('Rock_Medium_1',650,[-1150,0,10700],30)}
report={}
for area in [2,3]:
    p=targets[area]
    for suffix in ['', 'Collision']:
        name=f'GiantForest_Area{area}{suffix}.tkm'
        data=(floor/'GiantForest'/name).read_bytes();pos=4;pieces=[data[:4]];parts=[];total=0
        for part in range(struct.unpack_from('<H',data,2)[0]):
            start=pos;nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
            textures=[]
            for _ in range(5):
                size=struct.unpack_from('<I',data,pos)[0];pos+=4
                if size:textures.append(data[pos:pos+size].decode('ascii'));pos+=size+1
            v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14)[:,:3];pos+=nv*56
            index_offset=pos;nt=struct.unpack_from('<I',data,pos)[0];pos+=4
            ids=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3)-1;pos+=nt*6
            matched=np.zeros(nv,dtype=bool)
            eligible=bool(suffix) or any(('Bark_NormalTree' in tex or 'Leaves_NormalTree' in tex) if area==2 else 'Rocks_Diffuse' in tex for tex in textures)
            if eligible:
                for begin in range(0,nv,128):
                    distance=((v[begin:begin+128,:3,None].transpose(0,2,1)-p[None,:,:])**2).sum(axis=2).min(axis=1)
                    matched[begin:begin+128]=distance<.05**2
            hits=matched[ids]
            # 無関係な面を切断しない。対象は1面の頂点3個すべてが一致するものだけ。
            assert not (hits.any(axis=1)&~hits.all(axis=1)).any(),(name,part)
            keep=~hits.all(axis=1);removed=int((~keep).sum());total+=removed
            pieces.extend([data[start:index_offset],struct.pack('<I',int(keep.sum())),(ids[keep]+1).astype('<u2').tobytes()])
            if removed:parts.append(dict(texture=textures,vertices=int(matched.sum()),triangles=removed))
        assert pos==len(data)
        result=b''.join(pieces);assert len(data)-len(result)==total*6
        (out/name).write_bytes(result)
        report[name]=dict(removed_triangles=total,parts=parts)
assert report['GiantForest_Area2.tkm']['removed_triangles']>0
assert report['GiantForest_Area2Collision.tkm']['removed_triangles']==0
assert report['GiantForest_Area3.tkm']['removed_triangles']>0
assert report['GiantForest_Area3Collision.tkm']['removed_triangles']>0
(out/'RemoveBankObstructionsReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
