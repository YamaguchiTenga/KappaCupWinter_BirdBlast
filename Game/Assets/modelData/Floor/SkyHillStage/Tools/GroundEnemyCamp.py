"""AI制作：敵の拠点の見張り台を、実際の地面から支える土手と判定を生成する。
python GroundEnemyCamp.py <project folder> <output folder>
BuildEnemyCamp.pyからも呼ぶ。台・敵の足場の高さは変更しない。
"""
from pathlib import Path
import sys,struct,json,math,shutil,subprocess
import numpy as np

def repair(root,out,source_folder=None):
    root=Path(root).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    hill=root/'Game/Assets/modelData/Floor/SkyHillStage'
    source=Path(source_folder).resolve() if source_folder else hill
    sys.path.insert(0,str(hill/'Tools'))
    from build_stage import export_tkm,read_tkm
    pads=[(4750.,5250.,7750.,8060.),(6150.,6650.,7750.,8060.)]
    def distance(x,z):
        distances=[]
        for x0,x1,z0,z1 in pads:
            dx=np.maximum(np.maximum(x0-80-x,x-(x1+80)),0.)
            dz=np.maximum(np.maximum(z0-80-z,z-(z1+80)),0.)
            distances.append(np.hypot(dx,dz))
        return np.minimum(*distances)
    def target(x,z):
        # 絶対高さの下限にする。同じ地形へ再実行しても少しずつ盛り上がらない。
        return 420.-800.*(distance(x,z)/220.)**2
    def read_parts(path):
        data=path.read_bytes();version,flag,count=struct.unpack_from('<BBH',data);pos=4;parts=[]
        for part in range(count):
            start=pos;nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
            textures=[]
            for _ in range(5):
                size=struct.unpack_from('<I',data,pos)[0];pos+=4
                if size:textures.append(data[pos:pos+size].decode('ascii'));pos+=size+1
            v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14).copy();pos+=nv*56
            indices_offset=pos;nt=struct.unpack_from('<I',data,pos)[0];pos+=4
            ids=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3).astype(int)-1;pos+=nt*6
            parts.append(dict(prefix=data[start:indices_offset],v=v,t=ids,tex=textures))
        assert pos==len(data)
        return version,flag,parts
    def kept_part(part,keep):
        if not keep.any():return None
        return part['prefix']+struct.pack('<I',int(keep.sum()))+(part['t'][keep]+1).astype('<u2').tobytes()
    terrain_source=source/'DiscoveryStageTerrain.tkm'
    if not terrain_source.exists():terrain_source=hill/'DiscoveryStageTerrain.tkm'
    version,flag,parts=read_parts(terrain_source)
    kept=[];patch_p=[];patch_uv=[];before_tri=[];after_tri=[];changed=0;selected_faces=0
    coverage=[]
    for part in parts:
        v,t=part['v'],part['t'];p=v[:,:3].astype(float);tri=p[t]
        # 実際の地形の頂点を使う。別の高さ関数で近似しない。
        select=(distance(tri[:,:,0],tri[:,:,2])<220).any(axis=1)
        if not select.any():
            kept.append(kept_part(part,np.ones(len(t),dtype=bool)));continue
        new_p=p.copy();new_p[:,1]=np.maximum(p[:,1],target(p[:,0],p[:,2]))
        change=(distance(p[:,0],p[:,2])<220)&(new_p[:,1]>p[:,1]+.01)
        new_p[~change,1]=p[~change,1];changed+=int(change.sum())
        chosen=new_p[t[select]];normal=np.cross(chosen[:,1]-chosen[:,0],chosen[:,2]-chosen[:,0])
        length=np.linalg.norm(normal,axis=1);assert (length>1e-6).all()
        steep=np.clip((.92-normal[:,1]/length)/.5,0,1);steep=steep*steep*(3-2*steep)
        u=np.repeat((steep*255+.5)/256,3)
        old_uv=v[t[select],6:8].reshape(-1,2)
        uv=np.stack([u,old_uv[:,1] if any('TerrainSurface' in s or 'CampGround' in s for s in part['tex']) else np.full(len(u),.125)],axis=1)
        patch_p.append(chosen.reshape(-1,3));patch_uv.append(uv)
        before_tri.append(tri[select]);after_tri.append(chosen);coverage.append(tri[select])
        selected_faces+=int(select.sum())
        piece=kept_part(part,~select)
        if piece:kept.append(piece)
    assert selected_faces>0
    patch_p=np.concatenate(patch_p);patch_uv=np.concatenate(patch_uv)
    patch_ids=np.arange(len(patch_p)).reshape(-1,3)
    # 専用の名前にしておき、再実行時は以前の物理パッチ全体を置き換える。
    export_tkm(out/'CampEarthworkPatch.tkm',[('CampGround.dds',patch_p,patch_uv,patch_ids)])
    shutil.copyfile(hill/'TerrainSurface.dds',out/'CampGround.dds')
    def append(parts,path,output,ver,flags):
        data=path.read_bytes();n=struct.unpack_from('<H',data,2)[0]
        (out/output).write_bytes(struct.pack('<BBH',ver,flags,len(parts)+n)+b''.join(parts)+data[4:])
        read_tkm(out/output)
    append(kept,out/'CampEarthworkPatch.tkm','DiscoveryStageTerrain.tkm',version,flag)

    version,flag,parts=read_parts(source/'DiscoveryStageCollision.tkm')
    kept=[];removed_floor=0;removed_walls=0
    # 台の下を支える地形に置き換わった場所だけ、元の床・高い透明の境界壁を外す。
    for part in parts:
        if any('CampGround' in tex for tex in part['tex']):continue
        p=part['v'][:,:3];t=part['t'];tri=p[t];center=tri.mean(axis=1)
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        nearby=(distance(center[:,0],center[:,2])<190)&(distance(tri[:,:,0],tri[:,:,2])<240).all(axis=1)
        floor=nearby&(np.max(abs(tri[:,:,1]-420),axis=1)<.02)&(normal[:,1]>0)
        walls=nearby&(abs(normal[:,1])<.01)&(tri[:,:,1].max(axis=1)>1400)&(tri[:,:,1].min(axis=1)>300)&(tri[:,:,1].max(axis=1)<2200)
        removed_floor+=int(floor.sum());removed_walls+=int(walls.sum())
        piece=kept_part(part,~(floor|walls))
        if piece:kept.append(piece)
    append(kept,out/'CampEarthworkPatch.tkm','DiscoveryStageCollision.tkm',version,flag)

    def sample(tris,x,z):
        a,b,c=tris[:,0],tris[:,1],tris[:,2]
        d=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);ok=abs(d)>1e-8;d=np.where(ok,d,1)
        u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/d
        v=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/d
        hit=ok&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
        assert hit.any(),(x,z)
        return float((u*a[:,1]+v*b[:,1]+(1-u-v)*c[:,1])[hit].max())
    before_tri=np.concatenate(before_tri);after_tri=np.concatenate(after_tri)
    checks=[]
    for x0,x1,z0,z1 in pads:
        before=[];after=[]
        for x in np.linspace(x0,x1,11):
            for z in np.linspace(z0,z1,13):
                before.append(sample(before_tri,x,z));after.append(sample(after_tri,x,z))
        assert min(after)>419.99 and max(after)<420.01
        checks.append(dict(footprint=[x0,x1,z0,z1],structure_bottom=400,
                           largest_gap_before=400-min(before),largest_gap_after=400-min(after),samples=len(after)))
    report=dict(pads=checks,changed_vertices=changed,patch_triangles=selected_faces,
                removed_floor_triangles=removed_floor,removed_invisible_wall_triangles=removed_walls,
                top_of_watch_platforms_unchanged=560,physics_matches_visual_patch=True)
    (out/'CampGroundingReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))
    # 整地のあとに、石段と広場の境目の折れ返り・色分けも整理する。
    subprocess.run([sys.executable,str(Path(__file__).with_name('SmoothCliffEdges.py')),
                    str(root),str(out),str(out)],check=True)
    # 最後に、歩ける面と小物の根元を固定して、ルート周辺の背景の崖をならす。
    from SoftenVisibleCliffs import run
    run(root,out,out)
    return report

if __name__=='__main__':repair(sys.argv[1],sys.argv[2])
