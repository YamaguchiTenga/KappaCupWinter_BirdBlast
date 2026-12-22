import numpy as np, build_stage3 as S, sys
from build_stage import read_tkm
T=np.concatenate([v[:,0:3][ids] for _,v,ids in read_tkm(sys.argv[1]+'/DiscoveryStageCollision.tkm')])
V0=T[:,0];E1=T[:,1]-V0;E2=T[:,2]-V0;MN=T.min(1);MX=T.max(1)
def ray(a,b):
    d=b-a;lo=np.minimum(a,b)-1;hi=np.maximum(a,b)+1;sel=np.all((MX>=lo)&(MN<=hi),axis=1)
    if not sel.any(): return None
    v0=V0[sel];e1=E1[sel];e2=E2[sel];p=np.cross(d,e2);det=(e1*p).sum(1);ok=np.abs(det)>1e-9
    inv=np.where(ok,1/np.where(ok,det,1),0);tv=a-v0;u=(tv*p).sum(1)*inv;q=np.cross(tv,e1);v=(q*d).sum(1)*inv;t=(e2*q).sum(1)*inv
    h=ok&(u>=0)&(v>=0)&(u+v<=1)&(t>=0)&(t<=1); return t[h].min() if h.any() else None
def floor_at(x,z,y0):
    t=ray(np.array([x,y0+300,z]),np.array([x,y0-600,z])); return None if t is None else y0+300-900*t
def walk(route,name):
    prev=None; problems=[]
    for (ax,ay,az),(bx,by,bz) in zip(route[:-1],route[1:]):
        n=int(max(abs(bx-ax),abs(bz-az))/40)+1
        for k in range(n+1):
            x=ax+(bx-ax)*k/n; z=az+(bz-az)*k/n; y=floor_at(x,z,max(ay,by))
            if y is None: problems.append(('no floor',round(x),round(z))); prev=None; continue
            if prev is not None:
                if y-prev[1]>75: problems.append(('step',round(x),round(z),round(prev[1]),round(y)))
                t=ray(np.array([prev[0][0],prev[1]+40,prev[0][1]]),np.array([x,max(y,prev[1])+40,z]))
                if t is not None and y-prev[1]<=75: problems.append(('wall',round(x),round(z),round(y)))
            prev=((x,z),y)
    print(name,len(problems),problems[:12])
H=420;K=1020
walk([(0,0,-300),(0,0,6800),(1250,0,6900),(1400,70,6900),(1550,140,6900),(2350,210,6900),(2600,280,6900),(3400,350,6900),(3600,420,6900),
      (4900,420,7000),(5700,420,7200),(5700,420,10400),(5700,420,13300),(6400,420,13600),(10000,420,13600),(10000,420,17900)],'main')
walk([(0,0,3000),(-150,0,3400),(-1500,0,3900),(-1500,0,5300),(-150,0,5800),(0,0,6000)],'detour')
walk([(5600,420,9100),(5450,490,9100),(5280,560,9100),(5100,630,9100),(4900,630,10200),(5280,560,10150),(5450,490,10150),(5700,420,10150)],'roof')
walk([(10100,420,14725),(9925,490,14725),(9725,560,14725)],'ruin')
for a,b,c,d,h in S.TOWER_PLATFORMS: print('platform',h,floor_at((a+b)/2,(c+d)/2,h))
for z in (19100,19960,20500,20970): print('tower bridge',z,floor_at(10000,z,K))
for f in S.FLOORS:
    if f['name'].startswith('pillar') or f['name']=='sky':
        cx,cy,cz=f['center']; print(f['name'],floor_at(cx,cz,K), 'gap-south',floor_at(cx,cz-f['rz']-60,K))
# 尾根道の手前に壁がないこと / 奥に壁があること
print('ridge south wall?',ray(np.array([8000,460,13600.]),np.array([8000,460,13100.])))
print('ridge north wall?',ray(np.array([8000,460,13600.]),np.array([8000,460,14100.])))
print('pillar side wall?',ray(np.array([10000,1060,21250.]),np.array([10600,1060,21250.])))
print('tower bridge fence?',ray(np.array([10000,1060,20500.]),np.array([10400,1060,20500.])))
