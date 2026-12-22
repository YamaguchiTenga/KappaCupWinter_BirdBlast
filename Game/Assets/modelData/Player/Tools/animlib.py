# プレイヤー（鳥）の骨格・モデル・アニメーションを読み書きする共通処理（numpy版。Blender不要）。
import struct, numpy as np, math
from pathlib import Path
SRC=str(Path(__file__).resolve().parent.parent)+'/'
def mat(data, off):
    v=struct.unpack_from('<12f',data,off); M=np.eye(4)
    for c in range(4):
        for r in range(3): M[r,c]=v[c*3+r]
    return M
def flat(M): return [M[r,c] for c in range(4) for r in range(3)]
tks=open(SRC+'Player_WithGunMount.tks','rb').read()
COUNT=struct.unpack_from('<I',tks)[0]; NAMES=[];PARENTS=[];INV=[];BIND=[]
o=4
for i in range(COUNT):
    s=tks[o];NAMES.append(tks[o+1:o+1+s].decode());o+=s+2
    PARENTS.append(struct.unpack_from('<i',tks,o)[0]); BIND.append(mat(tks,o+4)); INV.append(mat(tks,o+52)); o+=100
IDS={n:i for i,n in enumerate(NAMES)}
def load_tka(name):
    d=open(SRC+name,'rb').read(); k,e=struct.unpack_from('<II',d); frames=[]
    for f in range(k//COUNT):
        t=struct.unpack_from('<f',d,8+f*COUNT*56+4)[0]
        frames.append((t,[mat(d,8+(f*COUNT+i)*56+8) for i in range(COUNT)]))
    return frames
def worlds(local):
    w=[]
    for i,p in enumerate(PARENTS): w.append(local[i] if p<0 else w[p]@local[i])
    return w
def rotmat(axis, deg):
    a=np.radians(deg); x,y,z=np.array(axis,float)/np.linalg.norm(axis); c,s=np.cos(a),np.sin(a)
    R=np.eye(4); R[:3,:3]=[[c+x*x*(1-c),x*y*(1-c)-z*s,x*z*(1-c)+y*s],[y*x*(1-c)+z*s,c+y*y*(1-c),y*z*(1-c)-x*s],[z*x*(1-c)-y*s,z*y*(1-c)+x*s,c+z*z*(1-c)]]; return R
def rotate(local,name,R):
    """骨nameを、自分の付け根を中心に、世界の向きでRだけ回す（子も一緒に動く）"""
    i=IDS[name]; w=worlds(local); cur=w[i]; p=cur[:3,3]
    T=np.eye(4);T[:3,3]=p; Ti=np.eye(4);Ti[:3,3]=-p
    ch=T@R@Ti@cur
    local[i]=ch if PARENTS[i]<0 else np.linalg.inv(w[PARENTS[i]])@ch
def rot_between(a,b):
    a=np.array(a,float);b=np.array(b,float);a/=np.linalg.norm(a);b/=np.linalg.norm(b)
    v=np.cross(a,b);c=np.dot(a,b)
    if np.linalg.norm(v)<1e-9: return np.eye(4)
    return rotmat(v,math.degrees(math.atan2(np.linalg.norm(v),c)))
def point_at(local,name,child,direction):
    w=worlds(local); src=w[IDS[child]][:3,3]-w[IDS[name]][:3,3]
    rotate(local,name,rot_between(src,direction))
def translate_root(local,name,d):
    i=IDS[name]; w=worlds(local); T=np.eye(4);T[:3,3]=d; ch=T@w[i]
    local[i]=ch if PARENTS[i]<0 else np.linalg.inv(w[PARENTS[i]])@ch
def write_tka(path, frames):
    keys=[]
    for t,local in frames:
        for i,M in enumerate(local):
            v=flat(M); assert all(math.isfinite(x) for x in v); keys.append(struct.pack('<If12f',i,t,*v))
    open(path,'wb').write(struct.pack('<II',len(keys),0)+b''.join(keys))
# ---- モデル（見た目の確認用） ----
def load_tkm(name='Player_WithGunMount.tkm'):
    m=open(SRC+name,'rb').read(); parts=struct.unpack_from('<H',m,2)[0]; o=4; P=[];W=[];I=[];UV=[];tris=[]
    base=0
    for part in range(parts):
        mats,verts,isz=struct.unpack_from('<IIB',m,o);o+=12
        for k in range(mats):
            for t in range(5):
                l=struct.unpack_from('<I',m,o)[0];o+=4
                if l:o+=l+1
        for v in range(verts):
            vals=struct.unpack_from('<12f4h',m,o);o+=56
            P.append(vals[0:3]);UV.append(vals[6:8]);W.append(vals[8:12]);I.append(vals[12:16])
        for k in range(mats):
            nt=struct.unpack_from('<I',m,o)[0];o+=4
            fmt={2:'H',4:'I'}[isz]; idx=struct.unpack_from('<%d%s'%(nt*3,fmt),m,o);o+=nt*3*isz
            tris+= [ (base+idx[j]-0, base+idx[j+1]-0, base+idx[j+2]-0) for j in range(0,len(idx),3)]
        base+=verts
    return np.array(P),np.array(UV),np.array(W),np.array(I),np.array(tris)
