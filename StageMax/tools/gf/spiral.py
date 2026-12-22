import numpy as np
from geo import *
TRUNK=np.array([0,480,22800.]); S=520.0; TRUNK_R=1150.0
V,F,lab=lib('Mushroom_Laetiporus')
plates={}
for c in set(lab):
    P=V[lab==c]; plates[round(P[:,1].max()*1000)]=P
low_c=plates[227][:, [0,2]].mean(0); top_c=plates[1000][:, [0,2]].mean(0)
def rot(v,yaw):  # Max の Z 回転をゲームの xz に：Max(x,-z) を回して戻す
    a=np.radians(yaw); X,Y=v[0],-v[1]; X2=X*np.cos(a)-Y*np.sin(a); Y2=X*np.sin(a)+Y*np.cos(a); return np.array([X2,-Y2])
def build(n=5, start_xz=(0,21300), gap=420, base=480.0, trunk=None, trunk_r=None, quiet=False):
    global TRUNK, TRUNK_R
    if trunk is not None: TRUNK=np.array(trunk,float)
    if trunk_r is not None: TRUNK_R=trunk_r
    stacks=[]; cur=np.array(start_xz,float)
    for k in range(n):
        best=None
        for yaw in range(0,360,15):
            lc=rot(low_c,yaw)*S; tc=rot(top_c,yaw)*S
            org=cur-lc
            inst=place('Mushroom_Laetiporus',(org[0],base,org[1]),S,yaw)
            G,_,_=inst.verts_game()
            d=np.linalg.norm(G[:,[0,2]]-TRUNK[[0,2]],axis=1).min()
            if d<TRUNK_R: continue
            top=org+tc
            # 幹のまわりを時計回り（上から見て x+ 側へ回る）に進むほど良い。幹から離れすぎない
            ang=np.degrees(np.arctan2(top[0]-TRUNK[0], -(top[1]-TRUNK[2])))%360
            r=np.linalg.norm(top-TRUNK[[0,2]])
            score=ang - 0.05*abs(r-1700)
            if best is None or score>best[0]: best=(score,yaw,org,top,ang,r,d)
        score,yaw,org,top,ang,r,d=best
        stacks.append((org[0],base,org[1],yaw)); 
        if not quiet: print(k,'yaw',yaw,'org',org.round(),'top plate',top.round(),'ang',round(ang),'r',round(r),'trunk clear',round(d))
        # 次の段：上の板から、幹のまわりの接線の向きに gap 進んだ所に、次の一番下の板を置く
        t=np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))])   # 接線（角度が増える向き）
        cur=top+t*gap; base+=S-120
    return stacks
if __name__=='__main__': build()
