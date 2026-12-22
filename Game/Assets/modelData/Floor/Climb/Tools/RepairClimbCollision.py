"""AI制作：崖登りの判定を、細かな地層の凹凸から閉じた柱へ置き換える。
12/17：低い足場の柱が高い足場の柱に入り込んでいる部分を削る処理を追加（隠れた上面に乗って埋まる不具合の対策）。
python RepairClimbCollision.py <project> <output folder>
見た目のTKMは変更せず、草の高さと土の縁の外周を基準にする。
"""
from pathlib import Path
from collections import Counter
import sys, json
import numpy as np

root=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
base=root/'Game/Assets/modelData/Floor'
sys.path.insert(0,str(base/'SkyHillStage/Tools'))
from build_stage import read_tkm, export_tkm

def triangles(path):
    return np.concatenate([v[:,:3][t] for _,v,t in read_tkm(path)]).astype(float)

render=triangles(base/'Climb/HillClimb.tkm')
old=triangles(base/'Climb/HillClimbCollision.tkm')
normal=np.cross(render[:,1]-render[:,0],render[:,2]-render[:,0])
flat=(np.ptp(render[:,:,1],axis=1)<.001)&(normal[:,1]>0)
heights=[1020+85*i for i in range(14)]+[2900,2500,2350,1500,1250,1000]
result=[]; report=[]

# ----- 1回目：柱ごとの中心と、上面の外周（土の縁の外側＝元の輪郭の1.04倍）を集める -----
rings=[]
for height in heights:
    top=render[flat & (abs(render[:,0,1]-height)<.001)]
    assert len(top)==40,(height,len(top))
    # 上面の扇形40面が共有する頂点が、この柱の中心。
    vertices,counts=np.unique(np.round(top.reshape(-1,3),3),axis=0,return_counts=True)
    center=vertices[counts.argmax()]
    assert counts.max()==40
    ring=vertices[counts<40]
    assert len(ring)==40
    ring=ring[np.argsort(np.arctan2(ring[:,2]-center[2],ring[:,0]-center[0]))]
    # 草の外周は元の輪郭の0.94倍、土の縁は1.04倍。
    # 見えている縁の外側まで上面を支え、細かな段の途中へ足が落ちないようにする。
    ring[:,[0,2]]=center[[0,2]]+(ring[:,[0,2]]-center[[0,2]])*(1.04/.94)
    rings.append((center,ring))

# ----- 12/17 追加：低い足場の柱が、高い足場の柱の中に入り込んでいる部分を削る（AI制作） -----
# 例：S14（高さ2040）の上面の約4割が、頂上（2125）の柱の中にあった。
# ジャンプで頂上のふちを通り抜けたとき、鳥が頂上の中に隠れたS14の上面に乗り、85沈んで「埋まった」ように見えた。
# 判定だけを削る。削る部分は高い柱の中なので、もともと立てる場所ではなく、遊べる広さは変わらない。
# 対象は道の足場14本どうし（背景の崖は登れないので対象にしない）。
def inside_polygon(px,pz,poly):
    """点(px,pz)が多角形poly（XZの点の並び）の中にあるか（偶奇判定）。"""
    inside=False
    for i in range(len(poly)):
        x0,z0=poly[i]; x1,z1=poly[(i+1)%len(poly)]
        if (z0>pz)!=(z1>pz) and px<x0+(pz-z0)*(x1-x0)/(z1-z0):
            inside=not inside
    return inside

PATH_COUNT=14

def seg_intersect(p1,p2,p3,p4):
    """線分p1p2と線分p3p4の交点。交わらなければNone。返り値は(p1p2上の割合, p3p4上の割合, 交点)。"""
    d1=p2-p1; d2=p4-p3; den=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(den)<1e-12: return None
    w=p3-p1
    t=(w[0]*d2[1]-w[1]*d2[0])/den; u=(w[0]*d1[1]-w[1]*d1[0])/den
    if 0<=t<1 and 0<=u<1: return t,u,p1+d1*t
    return None

def subtract(A,B):
    """多角形Aから多角形Bと重なる部分を除いた形（XZ）。輪郭どうしがちょうど2か所で交わる場合だけ扱う。
    Aの輪郭のうちBの外にある部分 ＋ Bの輪郭のうちAの中にある部分、をつないで新しい輪郭にする。"""
    na,nb=len(A),len(B); hits=[]
    for i in range(na):
        for j in range(nb):
            r=seg_intersect(A[i],A[(i+1)%na],B[j],B[(j+1)%nb])
            if r: hits.append((i+r[0],j+r[1],r[2]))
    if not hits: return A
    assert len(hits)==2,len(hits)
    hits.sort(key=lambda h:h[0])
    def arc(P,s,e):
        """輪郭Pの、位置s（小数）からeまで進む途中の頂点。"""
        n=len(P); out=[]; k=int(np.floor(s))+1
        while ((k-s)%n)<=((e-s)%n) and len(out)<n:
            out.append(P[k%n]); k+=1
        return out
    (sa,sb,x0),(ea,eb,x1)=hits
    # Aの x0→x1 の部分がBの外か、x1→x0 の部分がBの外かを、途中の点で調べる
    a01=arc(A,sa,ea); a10=arc(A,ea,sa)
    mid=lambda pts,p,q: pts[len(pts)//2] if pts else (p+q)/2
    if not inside_polygon(*mid(a01,x0,x1),B):
        start,end,a_part,b_s,b_e=x0,x1,a01,eb,sb
    else:
        start,end,a_part,b_s,b_e=x1,x0,a10,sb,eb
    # Bの end→start の部分のうち、Aの中にあるほう（向きは2通り試す）
    fwd=arc(B,b_s,b_e); back=arc(B[::-1],(nb-b_s)%nb,(nb-b_e)%nb)
    b_part=fwd if (fwd and inside_polygon(*fwd[len(fwd)//2],A)) else back
    return np.array([start]+a_part+[end]+b_part)

trimmed=[]
for i,(center,ring) in enumerate(rings):
    own=ring[:,[0,2]]
    higher=[rings[j][1][:,[0,2]] for j in range(PATH_COUNT) if i<PATH_COUNT and heights[j]>heights[i]]
    poly=own
    for h in higher:
        poly=subtract(poly,h)
    if poly is own:
        trimmed.append((center,ring,False)); continue
    c=poly.mean(axis=0)
    center=np.array([c[0],center[1],c[1]])
    ring=np.column_stack([poly[:,0],np.full(len(poly),center[1]),poly[:,1]])
    trimmed.append((center,ring,True))

def signed_area(poly):
    x,z=poly[:,0],poly[:,1]
    return 0.5*np.sum(x*np.roll(z,-1)-np.roll(x,-1)*z)

def ear_clip(poly):
    """単純な多角形（XZ）を三角形に分ける（耳切り法）。返り値は点の番号の組。"""
    idx=list(range(len(poly))); tris=[]
    sign=np.sign(signed_area(poly))
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    while len(idx)>3:
        for k in range(len(idx)):
            i0,i1,i2=idx[k-1],idx[k],idx[(k+1)%len(idx)]
            a,b,c=poly[i0],poly[i1],poly[i2]
            if cross(a,b,c)*sign<=0: continue              # へこんだ角は耳ではない
            # ほかの点が三角形の中にあれば耳ではない
            inside=False
            for m in idx:
                if m in (i0,i1,i2): continue
                p=poly[m]
                if cross(a,b,p)*sign>0 and cross(b,c,p)*sign>0 and cross(c,a,p)*sign>0:
                    inside=True; break
            if inside: continue
            tris.append((i0,i1,i2)); idx.pop(k); break
        else:
            raise RuntimeError('ear clipping failed')
    tris.append(tuple(idx))
    return tris

# ----- 2回目：柱の形（上面・垂直な側面・底）を作る -----
for height,(center,ring,was_trimmed) in zip(heights,trimmed):
    bottom=ring.copy();bottom[:,1]=-1200
    if was_trimmed:
        # 削った柱：外周の形が中心から見て扇形にならないことがあるので、上面と底は耳切り法で三角形に分ける。
        # 一直線に並んだ点（高い柱の辺に沿わせた点）を先に取り除く。上面・底・側面で同じ点を使い、穴を作らない。
        poly=ring[:,[0,2]]
        changed=True
        while changed:
            changed=False
            for k in range(len(poly)):
                a,b,c=poly[k-1],poly[k],poly[(k+1)%len(poly)]
                if abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))<1.0:
                    poly=np.delete(poly,k,axis=0); changed=True; break
        ring=np.column_stack([poly[:,0],np.full(len(poly),center[1]),poly[:,1]])
        bottom=ring.copy();bottom[:,1]=-1200
        tris=ear_clip(poly)
        assert abs(sum(abs(signed_area(poly[list(t)])) for t in tris)-abs(signed_area(poly)))<1.0
        faces=[]
        for t in tris:
            tri=[ring[t[0]],ring[t[1]],ring[t[2]]]
            if np.cross(tri[1]-tri[0],tri[2]-tri[0])[1]<0: tri=[tri[0],tri[2],tri[1]]
            faces.append(tri)
            btri=[bottom[t[0]],bottom[t[1]],bottom[t[2]]]
            if np.cross(btri[1]-btri[0],btri[2]-btri[0])[1]>0: btri=[btri[0],btri[2],btri[1]]
            faces.append(btri)
        count=len(ring)
        # 側面の向き：外周の回る向きに合わせて、外向きが表になるようにする
        flip=signed_area(poly)<0
        for i in range(count):
            j=(i+1)%count
            a,b=(i,j) if not flip else (j,i)
            faces.extend([[ring[a],ring[b],bottom[b]],[ring[a],bottom[b],bottom[a]]])
        shape=np.array(faces)
        n=np.cross(shape[:,1]-shape[:,0],shape[:,2]-shape[:,0])
        caps=n[:2*len(tris)]; sides=n[2*len(tris):]; side_tris=shape[2*len(tris):]
        assert (caps[::2,1]>0).all() and (caps[1::2,1]<0).all()
        assert np.max(abs(sides[:,1]))<.01
        # 側面は外向き：面の真ん中から法線の向きへ少し進んだ点が、外周の外にある
        for t_,nn in zip(side_tris[::7],sides[::7]):
            m=t_.mean(axis=0); d=nn[[0,2]]/np.linalg.norm(nn[[0,2]])
            assert not inside_polygon(*(m[[0,2]]+d*2.0),poly)
    else:
        bottom_center=center.copy();bottom_center[1]=-1200
        faces=[]
        count=len(ring)
        for i in range(count):
            j=(i+1)%count
            faces.extend([[center,ring[j],ring[i]],
                          [ring[i],ring[j],bottom[j]],[ring[i],bottom[j],bottom[i]],
                          [bottom_center,bottom[i],bottom[j]]])
        shape=np.array(faces)
        n=np.cross(shape[:,1]-shape[:,0],shape[:,2]-shape[:,0])
        assert (n[::4,1]>0).all() and (n[3::4,1]<0).all()
        # 側面は垂直。地面として拾われる途中の棚を作らない。
        assert np.max(abs(n.reshape(-1,4,3)[:,1:3,1]))<.01
        side_normal=n.reshape(-1,4,3)[:,1:3,:]
        side_center=shape.mean(axis=1).reshape(-1,4,3)[:,1:3,:]-center
        assert (np.sum(side_normal[:,:,[0,2]]*side_center[:,:,[0,2]],axis=2)>0).all()
    # 穴のない柱か確認する。各辺は、隣り合う2枚の面で共有される。
    edges=Counter()
    for triangle in np.round(shape,3):
        for a,b in ((0,1),(1,2),(2,0)):
            edges[tuple(sorted((tuple(triangle[a]),tuple(triangle[b]))))]+=1
    assert all(count==2 for count in edges.values()), height
    result.append(shape)
    report.append(dict(center=center.tolist(),top_height=height,triangles=len(shape),trimmed_overlap=was_trimmed))

def inside_box(t,low,high):
    return ((t>=np.array(low)-.02)&(t<=np.array(high)+.02)).all(axis=(1,2))

# 元の木の橋と谷底の箱は、そのままの三角形を残す。
bridge_low=np.array((9480,1253,52995));bridge_high=np.array((10260,1275,53165))
# 12/17：橋の右はしを縮めた判定でも読み直せるよう、右はしのXが10260以外の箱も探す。
bridge_corners=((abs(old[:,:,[1,2]]-bridge_low[[1,2]])<.02)|(abs(old[:,:,[1,2]]-bridge_high[[1,2]])<.02)).all(axis=(1,2)) \
    & ((abs(old[:,:,0]-bridge_low[0])<.02)|(old[:,:,0]>10100)).all(axis=1)
bridge=old[inside_box(old,bridge_low,bridge_high)&bridge_corners]
floor=render[inside_box(render,(7000,-1240,52300),(13000,-1200,55700))]
assert len(bridge)==12 and len(floor)==12,(len(bridge),len(floor))
# 12/17：橋の右はし（x 10260）は、S6（高さ1360）の柱の中まで入っていて、S6の中に隠れた橋の上面（1275）があった。
# S14と同じく埋まる原因になるので、橋の右はしを、S6の柱の壁のところで止める。
s6=[r for h,r in zip(heights,trimmed) if h==1360][0][1][:,[0,2]]
def leftmost_x(poly,z):
    xs=[]
    for i in range(len(poly)):
        x0,z0=poly[i]; x1,z1=poly[(i+1)%len(poly)]
        if (z0>z)!=(z1>z): xs.append(x0+(z-z0)*(x1-x0)/(z1-z0))
    return min(xs) if xs else None
edge=[leftmost_x(s6,z) for z in np.linspace(bridge_low[2],bridge_high[2],20)]
# 壁は橋の幅のあいだで少し曲がっている（x 10152〜10199）。いちばん手前で止めると角にすき間ができ、
# いちばん奥で止めると角が柱の中に入るので、その真ん中で止める（すき間も入り込みも25くらいまで）。
xs=[x for x in edge if x is not None]
bridge_end=(min(xs)+max(xs))/2
bridge=bridge.copy()
bridge[:,:,0]=np.where(bridge[:,:,0]>10100,min(bridge_high[0],bridge_end),bridge[:,:,0])
result.extend([bridge,floor]); all_triangles=np.concatenate(result)
assert np.isfinite(all_triangles).all()
positions=all_triangles.reshape(-1,3)
indices=np.arange(len(positions)).reshape(-1,3)
uv=np.full((len(positions),2),.5)
info=export_tkm(out/'HillClimbCollision.tkm',[('ClimbPalette.dds',positions,uv,indices)])
# 書き出して読み戻した座標を確認する。
assert np.allclose(triangles(out/'HillClimbCollision.tkm'),all_triangles,atol=.01)
report=dict(bridge_end_x=float(bridge_end),before_triangles=len(old),after_triangles=len(all_triangles),pillars=report,
            bridge_preserved=True,valley_floor_preserved=True,output=info)
(out/'RepairClimbCollisionReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='pillars'}))
