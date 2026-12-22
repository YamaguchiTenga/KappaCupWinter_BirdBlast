import numpy as np, build_stage3 as S
keys=[((-700,1000,-1000),(0,-100,1500)),((150,1050,1100),(0,-210,3300)),((-900,800,3000),(0,-150,5300)),
      ((900,1000,5200),(2600,150,6900)),((3300,1400,5600),(5700,420,7400)),((4300,1700,8600),(5700,420,11300)),
      ((7600,1500,10800),(5700,420,12500))]
P=np.array([k[0] for k in keys],float)
def cr(p0,p1,p2,p3,t):
    return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3)
worst=1e9
for i in range(len(P)-1):
    p0=P[max(i-1,0)];p1=P[i];p2=P[i+1];p3=P[min(i+2,len(P)-1)]
    for t in np.linspace(0,1,40):
        q=cr(p0,p1,p2,p3,t); g=float(S.terrain_height(np.array([q[0]]),np.array([q[2]]))[0])
        worst=min(worst,q[1]-g)
        if q[1]-g<300: print('low',i,round(t,2),q.round(),round(g))
print('min clearance',worst)
gx=10000;gz=24950
for a in np.linspace(0,2*np.pi,24,endpoint=False):
    x=gx+1600*np.cos(a); z=gz+1600*np.sin(a); g=float(S.terrain_height(np.array([x]),np.array([z]))[0])
    if 1020+700-g<300: print('orbit low',round(a,2),g)
print('orbit ok')
