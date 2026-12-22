import numpy as np, build_stage3 as S, time
step=40
xs=np.arange(S.GRID_X[0],S.GRID_X[1]+1,step); zs=np.arange(S.GRID_Z[0],S.GRID_Z[1]+1,step)
gx,gz=np.meshgrid(xs,zs); gy=S.smooth_outside(gx,gz,S.terrain_height(gx,gz))
P=np.stack([gx,gy,gz],-1); nz,nx=gx.shape
a=P[:-1,:-1].reshape(-1,3); b=P[:-1,1:].reshape(-1,3); c=P[1:,1:].reshape(-1,3); d=P[1:,:-1].reshape(-1,3)
T=np.concatenate([np.stack([a,d,c],1),np.stack([a,c,b],1)])
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); T[n[:,1]<0]=T[n[:,1]<0][:,[0,2,1]]
V0=T[:,0];E1=T[:,1]-V0;E2=T[:,2]-V0;N=np.cross(E1,E2);MN=T.min(1);MX=T.max(1)
def vis_block(eye,pt):
    dv=pt-eye;L=np.linalg.norm(dv);lo=np.minimum(eye,pt)-1;hi=np.maximum(eye,pt)+1
    sel=np.all((MX>=lo)&(MN<=hi),axis=1)
    if not sel.any(): return None
    v0=V0[sel];e1=E1[sel];e2=E2[sel];nn=N[sel]
    p=np.cross(dv,e2);det=(e1*p).sum(1);ok=np.abs(det)>1e-9
    inv=np.where(ok,1/np.where(ok,det,1),0);tv=eye-v0
    u=(tv*p).sum(1)*inv;q=np.cross(tv,e1);v=(q*dv).sum(1)*inv;t=(e2*q).sum(1)*inv
    h=ok&((nn*dv).sum(1)<0)&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1-40/L)
    return t[h].min() if h.any() else None
t0=time.time(); pts=S.walk_samples(); bad=[]
for p in pts:
    eye,_=S.eye_for(p)
    h=vis_block(eye,p+[0,60,0])
    if h is not None: bad.append((S.nearest_camera(p),tuple(p.round()),round(float(h),2)))
print('samples',len(pts),'blocked',len(bad),time.time()-t0)
from collections import Counter; print(Counter(b[0] for b in bad))
for b in bad[:40]: print(b)
