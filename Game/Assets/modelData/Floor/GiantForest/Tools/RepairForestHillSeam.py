"""AI制作：巨大な森と風見の丘の接続だけを補正する（Python + NumPy）。

python repair_forest_hill_seam.py <プロジェクト> <出力フォルダ>
生成後のモデルを入力にする。未変更の部品はバイナリのまま保持する。
通常のステージ再生成後にも、このツールを最後に実行して出力をコピーする。
"""
from pathlib import Path
import sys,struct,json,math,hashlib
import numpy as np

ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=ROOT/'Game/Assets/modelData/Floor'
sys.path.insert(0,str(BASE/'SkyHillStage/Tools'))
from build_stage import export_tkm,read_tkm
OFFSET=26200.;JOIN=23600.;START=22900.
X0,X1,Z0,Z1=-4500.,6500.,22800.,24600.
ATLAS='ForestHillBlend.dds';WIDTH,HEIGHT=4096,1024

def parts(path):
    data=Path(path).read_bytes();version,flat,count=struct.unpack_from('<BBH',data);pos=4;result=[]
    for _ in range(count):
        start=pos;nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12
        assert nm==1 and isz==2
        textures=[]
        for i in range(5):
            length=struct.unpack_from('<I',data,pos)[0];pos+=4
            if length:textures.append(data[pos:pos+length].decode('ascii'));pos+=length+1
        vertices=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14).copy();pos+=nv*56
        nt=struct.unpack_from('<I',data,pos)[0];pos+=4
        triangles=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3).astype(int)-1;pos+=nt*6
        result.append(dict(texture=textures[0],attrs=vertices[:,[0,1,2,6,7]].astype(float),tri=triangles,raw=data[start:pos]))
    assert pos==len(data)
    return data[:4],result

def write_parts(path,header,items):
    chunks=[]
    for i,item in enumerate(items):
        if 'raw' in item:chunks.append(item['raw']);continue
        a,t=item['attrs'],item['tri']
        if not len(t):continue
        tmp=OUT/f'_part_{i}.tkm'
        export_tkm(tmp,[(item['texture'],a[:,:3],a[:,3:5],t)],flat_shading=bool(header[1]))
        _,sub=parts(tmp);chunks.extend(s['raw'] for s in sub);tmp.unlink()
    Path(path).write_bytes(header[:2]+struct.pack('<H',len(chunks))+b''.join(chunks))

def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)

def clipped(poly,axis,value,greater):
    result=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        dp=(p[axis]-value)*(1 if greater else -1);dq=(q[axis]-value)*(1 if greater else -1)
        if dp>=-1e-7:result.append(p)
        if (dp>1e-7 and dq<-1e-7) or (dp<-1e-7 and dq>1e-7):
            result.append(p+(q-p)*(dp/(dp-dq)))
    return result

def append_poly(poly,extra,tri,base):
    if len(poly)<3:return
    for i in range(1,len(poly)-1):
        p=np.array([poly[0],poly[i],poly[i+1]])
        if np.linalg.norm(np.cross(p[1,:3]-p[0,:3],p[2,:3]-p[0,:3]))<1e-7:continue
        j=base+len(extra);extra.extend(p);tri.append([j,j+1,j+2])

def split_region(item,zoffset=0):
    a=item['attrs'].copy();a[:,2]+=zoffset;t=item['tri'];pts=a[t,:3]
    mn=pts.min(axis=1);mx=pts.max(axis=1)
    hit=(mx[:,0]>X0)&(mn[:,0]<X1)&(mx[:,2]>Z0)&(mn[:,2]<Z1)
    if not hit.any():return [item]
    full=hit&(mn[:,0]>=X0)&(mx[:,0]<=X1)&(mn[:,2]>=Z0)&(mx[:,2]<=Z1)
    inner=t[full].tolist();outer=t[~hit].tolist();extra=[]
    for tri in t[hit&~full]:
        poly=list(a[tri])
        for axis,value,greater in [(0,X0,True),(0,X1,False),(2,Z0,True),(2,Z1,False)]:
            append_poly(clipped(poly,axis,value,not greater),extra,outer,len(a))
            poly=clipped(poly,axis,value,greater)
            if not poly:break
        append_poly(poly,extra,inner,len(a))
    if extra:a=np.vstack([a,np.array(extra)])
    a[:,2]-=zoffset
    blend=a.copy();blend[:,3]=(blend[:,0]-X0)/(X1-X0)
    blend[:,4]=(blend[:,2]+zoffset-Z0)/(Z1-Z0)
    return [dict(texture=item['texture'],attrs=a,tri=np.array(outer,dtype=int)),
            dict(texture=ATLAS,attrs=blend,tri=np.array(inner,dtype=int))]

fh,fp=parts(BASE/'GiantForest/GiantForest_Area7.tkm')
hh,hp=parts(BASE/'SkyHillStage/DiscoveryStageTerrain.tkm')
flags=[any(p['texture']==ATLAS for p in group) for group in (fp,hp)]
if any(flags):
    if all(flags):print('Both models already contain the repaired seam. Regenerate originals before applying a new version.');sys.exit(0)
    raise RuntimeError('Only one model has been regenerated. Regenerate both forest and hill before repairing.')
floor=next(p for p in fp if 'ForestFloor' in p['texture'])
grass=[p for p in hp if p['texture']=='TerrainSurface.dds']
edge=[]
for p in grass:
    a=p['attrs'];sel=np.abs(a[:,2]+OFFSET-JOIN)<.001;edge.extend(a[sel])
edge=np.array(edge);assert len(edge)>100
profile={}
for v in edge:
    x=round(float(v[0]),5)
    if x not in profile or v[1]>profile[x][1]:profile[x]=v
edge=np.array([profile[k] for k in sorted(profile)])

# 森の元の高さを補間し、最後の700だけを丘の実際の端へ近づける。
old=floor['attrs'];ox=np.unique(old[:,0]);oz=np.unique(old[:,2]);height=np.full((len(oz),len(ox)),np.nan)
height[np.searchsorted(oz,old[:,2]),np.searchsorted(ox,old[:,0])]=old[:,1]
assert np.isfinite(height).all()
xs=np.unique(np.r_[ox,edge[(edge[:,0]>=ox[0])&(edge[:,0]<=ox[-1]),0]])
zs=np.r_[np.arange(START,JOIN,100.),JOIN]
new=[]
for z in zs:
    j=max(0,min(len(oz)-2,int(np.searchsorted(oz,z)-1)));r=(z-oz[j])/(oz[j+1]-oz[j])
    old_y=np.interp(xs,ox,height[j]*(1-r)+height[j+1]*r)
    end_y=np.interp(xs,edge[:,0],edge[:,1]);s=smooth((z-START)/(JOIN-START))
    ys=old_y*(1-s)+end_y*s
    new.extend(np.stack([xs,ys,np.full_like(xs,z),xs/600.,-np.full_like(xs,z)/600.],axis=1))
strip=np.array(new);st=[];nx=len(xs)
for j in range(len(zs)-1):
    for i in range(nx-1):
        a=j*nx+i;st.extend([(a,a+nx,a+1),(a+1,a+nx,a+nx+1)])
st=np.array(st,dtype=int)
assert np.max(np.abs(strip[-nx:,1]-np.interp(xs,edge[:,0],edge[:,1])))<1e-5

# 元の森の地面は22900より手前だけ残す。少し先へ潜らせる旧処理は取り除く。
pts=old[floor['tri'],:3];mn=pts[:,:,2].min(axis=1);mx=pts[:,:,2].max(axis=1)
kept=floor['tri'][mx<=START].tolist();extra=[]
for t in floor['tri'][(mn<START)&(mx>START)]:append_poly(clipped(list(old[t]),2,START,False),extra,kept,len(old))
attrs=np.vstack([old,np.array(extra).reshape(-1,5),strip]);base=len(old)+len(extra)
tri=np.vstack([np.array(kept,dtype=int),st+base])
new_floor=dict(texture=floor['texture'],attrs=attrs,tri=tri)
forest=[]
for p in fp:
    forest.extend(split_region(new_floor) if p is floor else [p])
hill=[]
for p in hp:hill.extend(split_region(p,OFFSET) if p['texture']=='TerrainSurface.dds' else [p])
write_parts(OUT/'GiantForest_Area7.tkm',fh,forest)
write_parts(OUT/'DiscoveryStageTerrain.tkm',hh,hill)

# 森の当たり判定も、元の地面の三角形だけ同じ新しい地面へ置き換える。
ch,cp=parts(BASE/'GiantForest/GiantForest_Area7Collision.tkm')
ground_heights={(round(float(p[0]),3),round(float(p[2]),3)):float(p[1]) for p in old}
replaced=0;collision=[]
for p in cp:
    a,t=p['attrs'],p['tri']
    # OBJからの変換で高さの小数点以下が丸められているので、0.002だけ誤差を許す。
    is_ground=np.array([abs(v[1]-ground_heights.get((round(float(v[0]),3),round(float(v[2]),3)),float('inf')))<.002 for v in a])
    ground=is_ground[t].all(axis=1);replaced+=int(ground.sum())
    if not ground.any():collision.append(p);continue
    ca=np.vstack([a,attrs]);ct=np.vstack([t[~ground],tri+len(a)])
    collision.append(dict(texture=p['texture'],attrs=ca,tri=ct))
assert replaced==len(floor['tri']),(replaced,len(floor['tri']))
write_parts(OUT/'GiantForest_Area7Collision.tkm',ch,collision)

def read_rgba(path):
    d=Path(path).read_bytes();h,w=struct.unpack_from('<II',d,12)
    assert d[84:88]==bytes(4) and struct.unpack_from('<5I',d,88)==(32,255,65280,16711680,4278190080)
    return np.frombuffer(d,dtype=np.uint8,count=w*h*4,offset=128).reshape(h,w,4).copy()

def texture_sample(image,u,v,repeat=False):
    h,w=image.shape[:2]
    if repeat:u=u%1;v=v%1
    x=u*w-.5;y=v*h-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=x-ix;fy=y-iy
    if repeat:x0=ix%w;x1=(ix+1)%w;y0=iy%h;y1=(iy+1)%h
    else:x0=np.clip(ix,0,w-1);x1=np.clip(ix+1,0,w-1);y0=np.clip(iy,0,h-1);y1=np.clip(iy+1,0,h-1)
    return (image[y0,x0,:3]*(1-fx)[...,None]*(1-fy)[...,None]+image[y0,x1,:3]*fx[...,None]*(1-fy)[...,None]+
            image[y1,x0,:3]*(1-fx)[...,None]*fy[...,None]+image[y1,x1,:3]*fx[...,None]*fy[...,None])

# 両側で同じ世界座標UVを使い、森の模様から丘の元の草・土の色へ連続的に変える。
x=X0+(np.arange(WIDTH)+.5)/WIDTH*(X1-X0)
z=Z0+(np.arange(HEIGHT)+.5)/HEIGHT*(Z1-Z0)
gx,gz=np.meshgrid(x,z)
uv=np.empty((HEIGHT,WIDTH,2),dtype=np.float32)
uv[:,:,0]=np.interp(x,edge[:,0],edge[:,3]);uv[:,:,1]=np.interp(x,edge[:,0],edge[:,4])
for p in grass:
    a=p['attrs'].copy();a[:,2]+=OFFSET;pt=a[p['tri']]
    mn=pt[:,:,[0,2]].min(axis=1);mx=pt[:,:,[0,2]].max(axis=1)
    sel=(mx[:,0]>X0)&(mn[:,0]<X1)&(mx[:,1]>=JOIN)&(mn[:,1]<Z1)
    for pts in pt[sel]:
        px=(pts[:,0]-X0)/(X1-X0)*WIDTH-.5;py=(pts[:,2]-Z0)/(Z1-Z0)*HEIGHT-.5
        ix0=max(0,int(math.ceil(px.min())));ix1=min(WIDTH-1,int(math.floor(px.max())))
        iy0=max(0,int(math.ceil(py.min())),int(np.searchsorted(z,JOIN)));iy1=min(HEIGHT-1,int(math.floor(py.max())))
        if ix0>ix1 or iy0>iy1:continue
        xx,yy=np.meshgrid(np.arange(ix0,ix1+1),np.arange(iy0,iy1+1))
        den=(py[1]-py[2])*(px[0]-px[2])+(px[2]-px[1])*(py[0]-py[2])
        if abs(den)<1e-8:continue
        u=((py[1]-py[2])*(xx-px[2])+(px[2]-px[1])*(yy-py[2]))/den
        v=((py[2]-py[0])*(xx-px[2])+(px[0]-px[2])*(yy-py[2]))/den
        mask=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
        patch=uv[iy0:iy1+1,ix0:ix1+1]
        values=u[...,None]*pts[0,3:5]+v[...,None]*pts[1,3:5]+(1-u-v)[...,None]*pts[2,3:5]
        patch[mask]=values[mask]
moss=texture_sample(read_rgba(BASE/'GiantForest/ForestFloor_A7.dds'),gx/600.,-gz/600.,True)
grass_color=texture_sample(read_rgba(BASE/'SkyHillStage/TerrainSurface.dds'),uv[:,:,0],uv[:,:,1])
# 土と草が交ざる位置を緩く波打たせ、定規で切ったような線をなくす。
wobble=65*np.sin(gx/137.)+35*np.sin(gx/51.+gz/197.)
ratio=smooth((gz-Z0+wobble)/(Z1-Z0))
ratio=np.where(gz<Z0+100,smooth((gz-Z0)/(Z1-Z0)),ratio)
ratio=np.where(gz>Z1-100,smooth((gz-Z0)/(Z1-Z0)),ratio)
rgb=np.clip(moss*(1-ratio[...,None])+grass_color*ratio[...,None],0,255).astype(np.uint8)
rgba=np.concatenate([rgb,np.full((HEIGHT,WIDTH,1),255,dtype=np.uint8)],axis=2)
header=bytearray(128);header[:4]=b'DDS '
struct.pack_into('<7I',header,4,124,0x100f,HEIGHT,WIDTH,WIDTH*4,0,1)
struct.pack_into('<8I',header,76,32,0x41,0,32,255,65280,16711680,4278190080);struct.pack_into('<I',header,108,0x1000)
(OUT/ATLAS).write_bytes(header+rgba.tobytes())
report=dict(join_z=JOIN,blend_z=[Z0,Z1],forest_geometry_adjust_z=[START,JOIN],old_ground_triangles_replaced=replaced,
            boundary_columns=len(xs),max_vertex_height_gap=0,atlas=[WIDTH,HEIGHT],
            generated=['GiantForest_Area7.tkm','GiantForest_Area7Collision.tkm','DiscoveryStageTerrain.tkm',ATLAS])
(OUT/'RepairReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
