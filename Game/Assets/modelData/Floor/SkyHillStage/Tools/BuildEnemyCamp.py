"""AI制作：丘の普通の家を敵の物資集積所に置き換える。
python BuildEnemyCamp.py <project folder> <output folder>
現在の丘モデルへの後処理。足場の上面の高さ・敵の配置は変更しない。
見張り台の下はGroundEnemyCamp.pyで整地し、見た目と判定を合わせる。
元のbuild_stage3.pyで再生成した後にもこの処理を実行する。
"""
from pathlib import Path
import sys,struct,json,math,shutil
import numpy as np

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
base=root/'Game/Assets/modelData/Floor';hill=base/'SkyHillStage'
sys.path.insert(0,str(hill/'Tools'))
import build_stage3 as stage
import build_stage as bs
from build_stage import MeshBuilder,StructureBuilder,RawProp,box_mesh,export_tkm,read_tkm
source=base/'DiscoveryStage/Source/Buildings/obj';goblin=base/'Canyon/Tools'
houses=[]
for x0,x1,z0,z1,solid in stage.HOUSES:
    y=420. if solid else float(stage.terrain_height(np.array([(x0+x1)/2]),np.array([(z0+z1)/2]))[0])
    houses.append(dict(box=(x0,x1,z0,z1),base=y,solid=solid))

# 家の建築部品だけを除去。地面は別のモデルなので対象に含まれない。
def remove_original(path,collision=False):
    data=path.read_bytes();ver,flag,count=struct.unpack_from('<BBH',data);pos=4;pieces=[];reports=[]
    assert b'GoblinCamp.dds' not in data,'既に敵の拠点へ置換済み。元のモデルを再生成してから実行する。'
    for part in range(count):
        start=pos;nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
        tex=[]
        for _ in range(5):
            n=struct.unpack_from('<I',data,pos)[0];pos+=4
            if n:tex.append(data[pos:pos+n].decode('ascii'));pos+=n+1
        v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14)[:,:3];pos+=nv*56
        index_offset=pos;nt=struct.unpack_from('<I',data,pos)[0];pos+=4
        ids=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3)-1;pos+=nt*6
        triangles=v[ids];remove=np.zeros(nt,dtype=bool)
        if collision:
            for h in houses:
                if not h['solid']:continue
                x0,x1,z0,z1=h['box'];lo=np.array([x0,380,z0]);hi=np.array([x1,1320,z1])
                corners=((abs(triangles-lo)<.02)|(abs(triangles-hi)<.02)).all(axis=(1,2))
                within=((triangles>=lo-.02)&(triangles<=hi+.02)).all(axis=(1,2))
                remove|=corners&within
        elif any(t.startswith('B_') for t in tex):
            for h in houses:
                x0,x1,z0,z1=h['box'];lo=np.array([x0-55,h['base']-30,z0-55]);hi=np.array([x1+55,h['base']+1100,z1+55])
                remove|=((triangles>=lo-.02)&(triangles<=hi+.02)).all(axis=(1,2))
            # 屋上を走れる家並み。移動経路は木箱の積み台として同じ外形・高さに作り直す。
            lo=np.array([4640,400,8890]);hi=np.array([5210,950,10310])
            remove|=((triangles>=lo-.02)&(triangles<=hi+.02)).all(axis=(1,2))
            # 家の壁に付いていた灯りも一緒に除去し、空中に残さない。
            for z in (9500,9700):
                lo=np.array([6329,679,z-26]);hi=np.array([6351,781,z+26])
                remove|=((triangles>=lo-.02)&(triangles<=hi+.02)).all(axis=(1,2))
        keep=~remove
        reports.append(dict(texture=tex,removed=int(remove.sum()),remaining=int(keep.sum())))
        if keep.any():pieces.append(data[start:index_offset]+struct.pack('<I',int(keep.sum()))+(ids[keep]+1).astype('<u2').tobytes())
    assert pos==len(data)
    if collision:assert sum(r['removed'] for r in reports)==24
    else:
        assert sum(r['removed'] for r in reports)>10000
        assert all(r['remaining']==0 for r in reports if any('RoundTiles' in t for t in r['texture']))
    return ver,flag,pieces,reports

visual_original=remove_original(hill/'DiscoveryStage.tkm')
collision_original=remove_original(hill/'DiscoveryStageCollision.tkm',True)
B=StructureBuilder(source);C=MeshBuilder();palette=MeshBuilder();extras={}

def collider(box):C.add(*box_mesh(*box,(.5,.5)))
def add_palette(points,triangles,color):palette.add(np.array(points,float),np.tile(bs.palette_uv(color),(len(points),1)),np.array(triangles))
def ellipsoid(center,radii,color,segments=10,rings=6):
    p=[]
    for j in range(rings+1):
        t=.001+(math.pi-.002)*j/rings
        for i in range(segments):
            a=math.tau*i/segments
            p.append(np.array(center)+np.array(radii)*[math.sin(t)*math.cos(a),math.cos(t),math.sin(t)*math.sin(a)])
    tris=[]
    for j in range(rings):
        for i in range(segments):
            a=j*segments+i;b=j*segments+(i+1)%segments;c=b+segments;d=a+segments
            tris.extend([(a,b,c),(a,c,d)])
    p=np.array(p);t=np.array(tris);n=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
    reverse=(n*(p[t].mean(axis=1)-center)).sum(axis=1)<0;t[reverse]=t[reverse][:,::-1]
    add_palette(p,t,color)

ground=[]
for tex,v,t in read_tkm(hill/'DiscoveryStageTerrain.tkm'):
    p=v[:,:3];tri=p[t];mn=tri.min(axis=1);mx=tri.max(axis=1)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    ground.append(tri[(mx[:,0]>3800)&(mn[:,0]<8100)&(mx[:,2]>6000)&(mn[:,2]<10800)&(normal[:,1]>1e-5)])
ground=np.concatenate(ground)
def height(x,z):
    a,b,c=ground[:,0],ground[:,1],ground[:,2]
    den=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);ok=abs(den)>1e-6;den=np.where(ok,den,1)
    u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/den
    v=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/den
    hit=ok&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
    assert hit.any(),(x,z)
    return float((u*a[:,1]+v*b[:,1]+(1-u-v)*c[:,1])[hit].max())
def ground_base(x,z,r=35):return min(height(x+dx,z+dz) for dx,dz in [(0,0),(-r,-r),(r,-r),(r,r),(-r,r)])-5

gprops={}
def goblin_prop(name,box,turn=0,solid=False):
    if name not in gprops:
        gprops[name]=RawProp(goblin/(name+'.obj'),True)
    for tex,p,uv,t in gprops[name].fit(box,turn):extras.setdefault('GoblinCamp.dds',MeshBuilder()).add(p,uv,t)
    if solid:collider(box)

def flag(x,y,z):
    B.put('Prop_Support',(x-7,y-10,z-7,x+7,y+360,z+7),0)
    collider((x-7,y-10,z-7,x+7,y+360,z+7))
    # 赤い切れ込み旗。両面を別の面として作り、後ろからも見えるようにする。
    points=np.array([[x+8,y+340,z],[x+155,y+325,z],[x+133,y+275,z],
                     [x+155,y+230,z],[x+8,y+240,z]],float)
    tri=np.array([(0,1,2),(0,2,4),(4,2,3)])
    add_palette(points,np.concatenate([tri,tri[:,::-1]]),5)
    # 敵の印：白い3本の爪痕。
    for side in [-1,1]:
        for i in range(3):
            x0=x+40+i*29;y0=y+267
            q=[[x0,y0,z+side],[x0+11,y0+1,z+side],
               [x0+28,y0+52,z+side],[x0+15,y0+52,z+side]]
            tri=[(0,1,2),(0,2,3)]
            if side<0:tri=[tuple(reversed(t)) for t in tri]
            add_palette(q,tri,6)

def grain_pile(x,y,z):
    # 奪った鳥のエサ。木箱の上に金色と茶色の粒を積む。
    for layer in range(3):
        n=4-layer
        for i in range(n):
            for j in range(n):
                ellipsoid((x+(i-(n-1)/2)*25,y+layer*17+9,z+(j-(n-1)/2)*26),(16,10,21),11 if (i+j)%3 else 2)

stockpiles=[]
# 元の飾りの家は斜面の上にあった。物資は広場の平らな場所へ移して接地させる。
for index,(cx,cz) in enumerate([(4920.,7180.),(6350.,6830.),(6310.,7350.)]):
    for i,(dx,dz) in enumerate([(-80,-60),(45,-50),(-75,65)]):
        x,z=cx+dx,cz+dz;y=ground_base(x,z,48)
        box=(x-55,y,z-55,x+55,y+110,z+55)
        B.put('Crate_Wooden',box,i%4);collider(box)
        if i==0:grain_pile(x,y+110,z)
        if i==2:
            upper=(x-43,y+110,z-43,x+43,y+198,z+43);B.put('Crate_Wooden',upper,1);collider(upper)
    for dx,dz in [(150,20),(120,130)]:
        x,z=cx+dx,cz+dz;y=ground_base(x,z)
        box=(x-37,y,z-37,x+37,y+100,z+37);B.put('Barrel',box,0);collider(box)
    for dx in [-150,0,150]:
        x,z=cx+dx,cz+220;y=ground_base(x,z,25)
        goblin_prop('branch_fence_1',(x-75,y,z-20,x+75,y+145,z+20),index%2,True)
    fx,fz=cx-210,cz-110;flag(fx,ground_base(fx,fz,7),fz)
    stockpiles.append([cx,cz])

for h in houses[3:]:
    x0,x1,z0,z1=h['box'];cx=(x0+x1)/2;cz=(z0+z1)/2;y=420.
    # 三角の布テント。通路側にはみ出さないよう、元の家より小さい外形に収める。
    box=(x0+50,y,z0+50,x1-50,y+280,z1-50)
    goblin_prop('tent_3',box,1 if cz<9600 else 3)
    # 判定はテントの内側へ収める。屋根の外側に大きな透明の箱を残さない。
    collider((cx-120,y,cz-130,cx+120,y+175,cz+130))
    B.put('Crate_Wooden',(x0+70,y,z0+15,x0+180,y+100,z0+125),0)
    collider((x0+70,y,z0+15,x0+180,y+100,z0+125));grain_pile(x0+125,y+100,z0+70)
    flag(x1-35,y,z0+30)

# 旧屋上と全く同じ外形・高さの物資置き場。登る木箱と元の判定は残す。
for ix in range(2):
    for iz in range(7):
        x0=4650+275*ix;z0=8900+200*iz
        B.put('Crate_Wooden',(x0,410,z0,x0+275,627,z0+200),(ix+iz)%4)
B.tiles('Floor_WoodDark',4650,5200,8900,10300,630,tile=200,thickness=3)
for z0 in range(8900,10300,200):goblin_prop('branch_fence_1',(4654,630,z0,4680,710,z0+200),1)
flag(4675,630,8950)

visual_groups=[(t,*m.arrays()) for t,m in B.meshes.items()]+[(t,*m.arrays()) for t,m in extras.items()]+[('DiscoveryPalette.dds',*palette.arrays())]
export_tkm(out/'EnemyCampAdded.tkm',visual_groups,flat_shading=True)
export_tkm(out/'EnemyCampCollisionAdded.tkm',[('DiscoveryPalette.dds',*C.arrays())])
def append_parts(original,addition,name):
    ver,flag,parts,reports=original;data=addition.read_bytes();n=struct.unpack_from('<H',data,2)[0]
    (out/name).write_bytes(struct.pack('<BBH',ver,flag,len(parts)+n)+b''.join(parts)+data[4:])
    read_tkm(out/name)
append_parts(visual_original,out/'EnemyCampAdded.tkm','DiscoveryStage.tkm')
append_parts(collision_original,out/'EnemyCampCollisionAdded.tkm','DiscoveryStageCollision.tkm')
shutil.copyfile(base/'Canyon/GoblinCamp.dds',out/'GoblinCamp.dds')
report=dict(houses_replaced=5,roof_walkway=dict(box=[4650,5200,8900,10300],height=630),
            original_visual_parts=visual_original[3],original_collision_parts=collision_original[3],
            stockpiles=stockpiles,flags=6,food_piles=5,tents=2,
            new_collision_triangles=len(C.arrays()[2]))
(out/'EnemyCampReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if not k.startswith('original_')}))
from GroundEnemyCamp import repair
repair(root,out,out)
