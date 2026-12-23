import sys, math, json, numpy as np, tkmio, build_info
sys.path.insert(0,'/home/claude/cam')
import propose as Pp
L=json.load(open('src/DiscoveryStageLayout.json',encoding='utf-8'))
PL=L['placements']; PP=np.array([p['position'] for p in PL]); PH=np.array([p['height'] for p in PL])
# ---- 当たり判定（床の高さを調べる） ----
col=tkmio.Tkm('src/DiscoveryStageCollision.tkm'); CT=np.concatenate([t[3] for t in col.triangles()])
cn=np.cross(CT[:,1]-CT[:,0],CT[:,2]-CT[:,0]); flat=np.abs(cn[:,1])/np.maximum(np.linalg.norm(cn,axis=1),1e-9)>0.9
FT=CT[flat]
def ground(x,z,yhint):
    # (x,z)を含む床の三角形の高さのうち、yhint+250以下で一番高いもの
    a=FT[:,0];b=FT[:,1];c=FT[:,2]
    def s(p,q,r): return (p[:,0]-r[0])*(q[:,2]-r[1])-(q[:,0]-r[0])*(p[:,2]-r[1])
    pt=(x,z)
    d1=(x-b[:,0])*(a[:,2]-b[:,2])-(a[:,0]-b[:,0])*(z-b[:,2])
    d2=(x-c[:,0])*(b[:,2]-c[:,2])-(b[:,0]-c[:,0])*(z-c[:,2])
    d3=(x-a[:,0])*(c[:,2]-a[:,2])-(c[:,0]-a[:,0])*(z-a[:,2])
    inside=~(((d1<0)|(d2<0)|(d3<0))&((d1>0)|(d2>0)|(d3>0)))
    ys=FT[inside][:,:,1].mean(1)
    ys=ys[ys<yhint+250]
    return ys.max() if len(ys) else None
# ---- 小物の三角形と、どの配置（木や岩）のものか ----
files=[f'DiscoveryStageProps_{i}.tkm' for i in range(6)]
TRI=[];OWN=[];REF=[]
tk={}
for fi,f in enumerate(files):
    t=tkmio.Tkm('src/'+f); tk[f]=t
    for pi,p in enumerate(t.parts):
        idx=p['lists'][0]['idx']-1; nv=p['nvert']
        # 頂点を共有する三角形をつなぐ（union-find）→ ひとかたまり＝1つの配置の部品
        par=np.arange(nv)
        def find(a):
            while par[a]!=a:
                par[a]=par[par[a]]; a=par[a]
            return a
        for tri in idx:
            r0=find(tri[0])
            for v in tri[1:]:
                r=find(v)
                if r!=r0: par[r]=r0
        roots=np.array([find(v) for v in idx[:,0]])
        pos=p['pos'][idx]
        for r in np.unique(roots):
            sel=roots==r; tp=pos[sel]; flat3=tp.reshape(-1,3); c=flat3.mean(0); top=flat3[:,1].max(); bot=flat3[:,1].min()
            d=np.hypot(PP[:,0]-c[0],PP[:,2]-c[2])
            # 持ち主の候補：この部品の高さまで届く大きさで、横に離れすぎていない配置。
            # （葉のかたまりが、近くの草の配置のものと間違えられないようにする）
            ok=(PP[:,1]+PH*1.15>=top)&(PP[:,1]-60<=bot+PH*0.6)&(d<np.maximum(150,0.75*PH))
            if ok.any():
                dd=np.where(ok,d,1e9); k=int(np.argmin(dd)); owner=k
            else:
                k=int(np.argmin(d)); owner=k if d[k]<max(250,0.7*PH[k]) else -1
            TRI.append(tp); OWN.append(np.full(sel.sum(),owner)); REF.append(np.stack([np.full(sel.sum(),fi),np.full(sel.sum(),pi),np.nonzero(sel)[0]],1))
TRI=np.concatenate(TRI);OWN=np.concatenate(OWN);REF=np.concatenate(REF)
print('prop tris',len(TRI),'unowned',(OWN<0).sum())
np.save('own.npy',OWN); np.save('ref.npy',REF)
V0=TRI[:,0];E1=TRI[:,1]-V0;E2=TRI[:,2]-V0;MN=TRI.min(1);MX=TRI.max(1)
def hits(a,b,margin=30):
    d=b-a;Lr=np.linalg.norm(d); lo=np.minimum(a,b)-1;hi=np.maximum(a,b)+1
    sel=np.nonzero(np.all((MX>=lo)&(MN<=hi),axis=1))[0]
    if not len(sel): return sel
    v0=V0[sel];e1=E1[sel];e2=E2[sel]
    p=np.cross(d,e2);det=(e1*p).sum(1);ok=np.abs(det)>1e-9
    inv=np.where(ok,1/np.where(ok,det,1),0);tv=a-v0
    u=(tv*p).sum(1)*inv;q=np.cross(tv,e1);v=(q*d).sum(1)*inv;t=(e2*q).sum(1)*inv
    h=ok&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1-margin/Lr)
    return sel[h]
# ---- カメラの位置を、新しい設定どおりに計算して、鳥との間をふさぐ配置を集める ----
from sheet_secs import SECS
def eye_tgt(p,st):
    off=np.array(st['offset'],float); tgt=np.array(p,float)+np.array(st['target'],float)
    f=-off.copy(); f[1]=0; f/=np.linalg.norm(f); tgt=tgt+f*st['ahead']; return tgt+off
blocking={}
def check(p,st,label,along=None):
    eye=eye_tgt(p,st)
    pts=[[0,40,0],[0,90,0],[40,60,0],[-40,60,0],[0,60,40],[0,60,-40]]
    if along is not None:
        # 進む先と後ろの道（鳥の前後250・500）も、見えているかを調べる
        for k in (-500,-250,250,500): pts.append(list(np.array(along)*k+[0,30,0]))
    for dp in pts:
        for ti in hits(eye,np.array(p)+dp):
            o=int(OWN[ti])
            blocking.setdefault(o,set()).add((label,tuple(np.round(p))))
SEG=[(np.array(s,float),np.array(e,float)) for s,e in SECS]
def seg_dist(p,s,e):
    d=(e-s)*[1,0,1]; L2=d@d; t=np.clip(((p-s)*[1,0,1])@d/L2,0,1); c=s+d*t; return np.hypot(*(p-c)[[0,2]]), t
c9=np.array([2400,0,21800.]);dist9,h9,top9=Pp.ORBIT
def setting_for(i,p):
    if i!=9: return Pp.setting(i)
    if p[1]>=top9: return Pp.setting(9)
    o=p-c9;o[1]=0;o/=np.linalg.norm(o); st=dict(Pp.setting(9)); st['offset']=tuple(o*dist9+[0,h9,0]); return st
count=0
for i,(s,e) in enumerate(SEG):
    lo=np.minimum(s,e)-1400; hi=np.maximum(s,e)+1400
    for x in np.arange(lo[0],hi[0]+1,150):
        for z in np.arange(lo[2],hi[2]+1,150):
            p=np.array([x,(s[1]+e[1])/2,z])
            ds=[seg_dist(p,a,b)[0] for a,b in SEG]
            if int(np.argmin(ds))!=i: continue
            g=ground(x,z,p[1]+400 if i==9 else p[1])
            if g is None or g<p[1]-600: continue
            p[1]=g
            # 床があるか（地面の三角形の上か）を確かめるため、壁の内側だけ：groundが見つかった点を使う
            dirv=(e-s)*[1,0,1]; dirv/=np.linalg.norm(dirv)
            check(p,setting_for(i,p),('grid',i),None); count+=1
# 道の上（真ん中の線）
for i,(s0,e0) in enumerate(SEG):
    n=max(2,int(np.linalg.norm(e0-s0)/100)); dirv=(e0-s0)*[1,0,1]; dirv/=np.linalg.norm(dirv)
    for k in range(n+1):
        p=s0+(e0-s0)*k/n; g=ground(p[0],p[2],p[1]+(400 if i==9 else 0))
        if g is None: continue
        p=p.copy(); p[1]=g; check(p,setting_for(i,p),('path',i),dirv)
# 塔の足場の上
for p in build_info.tower_points():
    p=np.array(p,float); check(p,setting_for(9,p),9)
print('samples',count)
TREE_ROLES=('landmark_tree','forest','gorge_tree')
remove=[]
for o,labs in blocking.items():
    if o<0: continue
    pl=PL[o]; role=pl['role']
    pts=set(x[1] for x in labs)
    labs=[x[0] for x in labs]
    labs=[l if isinstance(l,tuple) else ('grid',l) for l in labs]
    on_path=any(l[0]=='path' for l in labs)
    if role in ('cover_rock','path_pebble'): continue
    if role in TREE_ROLES or 'Tree' in pl['asset'] or on_path:
        remove.append(o)
        print(pl['asset'],role,[round(v) for v in pl['position']],sorted(set(l[1] for l in labs)),'道' if on_path else '広場', '隠れる地点',len(pts))
json.dump(sorted(remove),open('remove_ids.json','w'))
print('remove',len(remove))
np.save('own.npy',OWN); np.save('ref.npy',REF)
