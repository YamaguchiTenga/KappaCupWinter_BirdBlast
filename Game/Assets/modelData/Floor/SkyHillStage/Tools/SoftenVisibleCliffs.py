"""AI制作：丘のルートから見える背景の崖を、足場・小物の接地を守ってならす。
python SoftenVisibleCliffs.py <project folder> <output folder> [input folder]
背景側の高さと色の急変を整理。荒野・崖登りの柱・ゲーム側C++は変更しない。
"""
from pathlib import Path
import sys,json,struct,hashlib,shutil
import numpy as np

def run(root,out,source_folder=None):
    root=Path(root).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    hill=root/'Game/Assets/modelData/Floor/SkyHillStage';source=Path(source_folder).resolve() if source_folder else hill
    current_hash={n:hashlib.sha256((source/n).read_bytes()).hexdigest() for n in ['DiscoveryStageTerrain.tkm','DiscoveryStageCollision.tkm']}
    for stamp_file in [source/'VisibleCliffStamp.json',hill/'Tools/VisibleCliffStamp.json']:
        if stamp_file.exists():
            stamp=json.loads(stamp_file.read_text(encoding='utf-8'))
            if stamp['output_sha256']==current_hash:
                for name in current_hash:
                    if (source/name).resolve()!=(out/name).resolve():shutil.copyfile(source/name,out/name)
                (out/'VisibleCliffStamp.json').write_text(json.dumps(stamp,indent=2)+'\n',encoding='utf-8')
                print('Already smoothed: kept the current terrain and collision without applying again.')
                return dict(already_smoothed=True)
    sys.path.insert(0,str(hill/'Tools'))
    import build_stage3 as stage
    def parse(path):
        data=bytearray(path.read_bytes());pos=4;parts=[]
        for _ in range(struct.unpack_from('<H',data,2)[0]):
            nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
            tex=[]
            for _ in range(5):
                n=struct.unpack_from('<I',data,pos)[0];pos+=4
                if n:tex.append(data[pos:pos+n].decode('ascii'));pos+=n+1
            offset=pos;v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14).copy();pos+=nv*56
            nt=struct.unpack_from('<I',data,pos)[0];pos+=4
            t=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3).astype(int)-1;pos+=nt*6
            parts.append(dict(tex=tex,v=v,t=t,offset=offset))
        assert pos==len(data)
        return data,parts
    file=source/'DiscoveryStageTerrain.tkm';data,parts=parse(file);before=bytes(data)
    active=[p for p in parts if p['tex'][0] in ('TerrainSurface.dds','CampGround.dds')]
    positions=[];triangles=[];indices=[];base=0
    for p in active:
        used=np.unique(p['t']);indices.append(used)
        remap=np.full(len(p['v']),-1);remap[used]=np.arange(len(used))
        positions.append(p['v'][used,:3]);triangles.append(remap[p['t']]+base);base+=len(used)
    original=np.concatenate(positions).astype(float);triangles=np.concatenate(triangles)
    keys,labels=np.unique(np.round(original,3),axis=0,return_inverse=True)
    count=np.bincount(labels)
    p=np.stack([np.bincount(labels,weights=original[:,i])/count for i in range(3)],axis=1)
    faces=labels[triangles]
    edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);edges=np.sort(edges,axis=1)
    edges=np.unique(edges,axis=0);e0,e1=edges.T
    horizontal=np.linalg.norm(p[e0][:,[0,2]]-p[e1][:,[0,2]],axis=1)
    keep=(horizontal>5)&(horizontal<175);e0,e1=e0[keep],e1[keep];length=horizontal[keep]
    ew=1/np.maximum(length,20);weight_sum=np.bincount(e0,weights=ew,minlength=len(p))+np.bincount(e1,weights=ew,minlength=len(p))
    def mean(y):
        s=np.bincount(e0,weights=ew*y[e1],minlength=len(p))+np.bincount(e1,weights=ew*y[e0],minlength=len(p))
        return np.where(weight_sum>0,s/np.maximum(weight_sum,1e-9),y)
    nearest=[]
    for start in range(0,len(p),4096):nearest.append(stage.walk_info(p[start:start+4096,0],p[start:start+4096,2])[0])
    nearest=np.concatenate(nearest)
    # 歩ける面・その縁80以内・森との接続部分は完全に固定する。
    w=np.clip((nearest-80)/160,0,1)*np.clip((2400-nearest)/400,0,1)
    w[(p[:,2]<0)|(p[:,2]>27800)]=0
    for x0,x1,z0,z1 in [(4550,5450,7550,8260),(5950,6850,7550,8260),(4500,5600,6050,7200)]:
        w[(p[:,0]>x0)&(p[:,0]<x1)&(p[:,2]>z0)&(p[:,2]<z1)]=0

    # 元の自然物の根元を固定する。樹冠全体ではなく、底の部品の広がりを使う。
    layout=json.loads((hill/'DiscoveryStageLayout.json').read_text(encoding='utf-8'))
    nature=root/'Game/Assets/modelData/Floor/DiscoveryStage/Source/Nature';radius_cache={};anchors=0
    for placement in layout['placements']:
        asset=placement['asset'];x,y,z=placement['position'];height=placement['height']
        if asset not in radius_cache:
            obj=nature/(asset+'.obj')
            if obj.exists():
                v=np.array([[float(a) for a in line.split()[1:4]] for line in obj.read_text().splitlines() if line.startswith('v ')])
                low,high=v.min(0),v.max(0);h=max(high[1]-low[1],1e-6)
                foot=v[v[:,1]<low[1]+h*.08];pivot=(low[[0,2]]+high[[0,2]])*.5
                radius_cache[asset]=float(np.linalg.norm((foot[:,[0,2]]-pivot)/h,axis=1).max())
            else:radius_cache[asset]=.2
        # 地形の網目40と補間の余白も含め、底の外周から100以内を固定する。
        radius=max(25,min(800,radius_cache[asset]*height))+100
        near=(abs(p[:,0]-x)<radius+100)&(abs(p[:,2]-z)<radius+100)&(w>0)
        ids=np.where(near)[0]
        if not len(ids):continue
        d=np.hypot(p[ids,0]-x,p[ids,2]-z)
        w[ids]=np.minimum(w[ids],np.clip((d-radius)/100,0,1));anchors+=1
    original_y=p[:,1].copy();y=original_y.copy()
    initial_residual=mean(y)-y
    # 一度の変化を抑えながら、細い筋と尖りを周囲へなじませる。
    for _ in range(90):y+=w*.5*np.clip(mean(y)-y,-8,8)
    y=np.clip(y,original_y-180,original_y+180)
    change=abs(y-original_y)>.05;y[~change]=original_y[~change]
    final_residual=mean(y)-y
    assert np.array_equal(y[w==0],original_y[w==0])
    # 元の段差を境に裏返ることはない。X/Zと三角形の接続は維持する。
    points=p.copy();points[:,1]=y
    n=np.cross(points[faces[:,1]]-points[faces[:,0]],points[faces[:,2]]-points[faces[:,0]])
    node_n=np.zeros_like(points)
    for i in range(3):np.add.at(node_n,faces[:,i],n)
    normal_y=node_n[:,1]/np.maximum(np.linalg.norm(node_n,axis=1),1e-9)
    steep=np.clip((.92-normal_y)/.5,0,1);steep=steep*steep*(3-2*steep)
    new_u=(steep*255+.5)/256
    allowed=set();base=0;written_y=0;written_uv=0
    for part,used in zip(active,indices):
        labs=labels[base:base+len(used)];base+=len(used)
        for vi,node in zip(used,labs):
            if change[node]:
                offset=part['offset']+int(vi)*56+4;struct.pack_into('<f',data,offset,float(y[node]));allowed.update(range(offset,offset+4));written_y+=1
            if w[node]>.01:
                u=float(part['v'][vi,6]*(1-w[node])+new_u[node]*w[node])
                if abs(u-part['v'][vi,6])>1e-5:
                    offset=part['offset']+int(vi)*56+24;struct.pack_into('<f',data,offset,u);allowed.update(range(offset,offset+4));written_uv+=1
    assert len(data)==len(before) and all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,data)))
    (out/file.name).write_bytes(data)
    mapping={tuple(np.round(q,3)):float(yy) for q,yy,c in zip(p,y,change) if c}
    collision_file=source/'DiscoveryStageCollision.tkm';cdata,cparts=parse(collision_file);collision_before=bytes(cdata);collision_count=0
    for part in cparts:
        for i,q in enumerate(part['v'][:,:3]):
            k=tuple(np.round(q,3))
            if k not in mapping:continue
            struct.pack_into('<f',cdata,part['offset']+i*56+4,mapping[k]);collision_count+=1
    (out/collision_file.name).write_bytes(cdata)
    # 目立つ箇所を数値で拾い、区間別の改善量を記録する。
    sections=[('入口',-2600,2000),('森の谷',2000,5750),('段々の坂と拠点',5750,10500),('谷の橋',10500,13000),('尾根道と回廊',13000,17700),('見張り塔',17700,20500),('柱渡り',20500,24000),('空の庭',24000,28000)]
    findings=[]
    for name,z0,z1 in sections:
        m=(p[:,2]>=z0)&(p[:,2]<z1)&(w>.2)
        findings.append(dict(section=name,candidates=int(m.sum()),changed=int((m&change).sum()),
            mean_ridge_before=float(np.mean(abs(initial_residual[m]))) if m.any() else 0,
            mean_ridge_after=float(np.mean(abs(final_residual[m]))) if m.any() else 0))
    report=dict(nodes_changed=int(change.sum()),vertex_heights_changed=written_y,uv_vertices_changed=written_uv,
                collision_vertices_updated=collision_count,protected_prop_anchors=anchors,
                walkable_and_protected_vertices_unchanged=True,maximum_height_change=float(abs(y-original_y).max()),sections=findings,
                input_sha256={file.name:hashlib.sha256(before).hexdigest(),collision_file.name:hashlib.sha256(collision_before).hexdigest()})
    (out/'VisibleCliffReport.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    stamp=dict(output_sha256={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in current_hash})
    (out/'VisibleCliffStamp.json').write_text(json.dumps(stamp,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
    return report

if __name__=='__main__':run(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None)
