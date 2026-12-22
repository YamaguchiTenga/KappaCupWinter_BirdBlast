"""AI制作：倒木を渡った先の木（CommonTree_5）全体を60下げる。
python GroundBankTree.py <project folder> <output folder>
生成元design.pyも同じ配置に合わせること。地面と他の木は変更しない。
"""
from pathlib import Path
import sys,struct,json
import numpy as np

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
floor=root/'Game/Assets/modelData/Floor'
source=floor/'DiscoveryStage/Source/Nature/CommonTree_5.obj'
v=np.array([[float(x) for x in line.split()[1:4]] for line in source.read_text().splitlines() if line.startswith('v ')])
low,high=v.min(axis=0),v.max(axis=0)
pivot=np.array([(low[0]+high[0])/2,low[1],(low[2]+high[2])/2])
p=(v-pivot)/(high[1]-low[1])*11000
angle=np.deg2rad(120)
p=np.unique(np.stack([p[:,0]*np.cos(angle)+p[:,2]*np.sin(angle),p[:,1],-p[:,0]*np.sin(angle)+p[:,2]*np.cos(angle)],axis=1)+[-2600,0,10400],axis=0)
report={}
for name in ['GiantForest_Area2.tkm','GiantForest_Area2Collision.tkm']:
    before=(floor/'GiantForest'/name).read_bytes();data=bytearray(before);pos=4;changed=[];allowed=set();parts=[]
    for part in range(struct.unpack_from('<H',data,2)[0]):
        nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
        textures=[]
        for _ in range(5):
            size=struct.unpack_from('<I',data,pos)[0];pos+=4
            if size:textures.append(data[pos:pos+size].decode('ascii'));pos+=size+1
        vertex_offset=pos
        v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14).copy();pos+=nv*56
        triangles=struct.unpack_from('<I',data,pos)[0];pos+=4+triangles*6
        if 'Collision' not in name and not any('Bark_NormalTree' in t or 'Leaves_NormalTree' in t for t in textures):continue
        ids=[]
        for start in range(0,nv,128):
            distances=((v[start:start+128,:3,None].transpose(0,2,1)-p[None,:,:])**2).sum(axis=2).min(axis=1)
            ids.extend(np.where(distances<.05**2)[0]+start)
        for i in ids:
            offset=vertex_offset+int(i)*56+4
            struct.pack_into('<f',data,offset,float(v[i,1])-60)
            allowed.update(range(offset,offset+4))
        parts.append(dict(texture=textures,vertices=len(ids)))
        changed.extend(ids)
    assert pos==len(data)
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,data)))
    report[name]=dict(vertices=len(changed),parts=parts)
    (out/name).write_bytes(data)
assert report['GiantForest_Area2.tkm']['vertices']==3790
# この木は通路の外にあり、元から木自体の当たり判定は含まれていない。
assert report['GiantForest_Area2Collision.tkm']['vertices']==0
(out/'GroundBankTreeReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
