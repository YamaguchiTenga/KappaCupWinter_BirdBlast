import numpy as np, math, sys
import build_stage2 as S
from PIL import Image, ImageDraw, ImageFont
step=40
xs=np.arange(S.GRID_X[0],S.GRID_X[1],step); zs=np.arange(S.GRID_Z[0],S.GRID_Z[1],step)
gx,gz=np.meshgrid(xs,zs); gy=S.terrain_height(gx,gz); d,_=S.walk_info(gx,gz)
lo,hi=-1100,2200
t=np.clip((gy-lo)/(hi-lo),0,1)
col=np.stack([60+150*t,110+120*t,60+60*t],-1)
col[d<=0]=[215,195,140]
img=Image.fromarray(col[::-1].astype(np.uint8))  # 上が+Z
W,H=img.size; dr=ImageDraw.Draw(img)
def P(x,z): return ((x-S.GRID_X[0])/step, H-(z-S.GRID_Z[0])/step)
F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',12)
for a,b,c,e,top,k in S.TERRACES: dr.rectangle([P(a,e),P(b,c)],outline=(120,60,30))
for l in S.LEDGES:
    a,b,c,e=l['box']; dr.rectangle([P(a,e),P(b,c)],outline=(120,60,30))
for a,b,c,e,h in S.TOWER_PLATFORMS: dr.rectangle([P(a,e),P(b,c)],outline=(90,90,90))
for cam in S.CAMERAS:
    s=cam['start'];e=cam['end']; dr.line([P(s[0],s[2]),P(e[0],e[2])],fill=(30,30,200),width=2)
    m=((s[0]+e[0])/2,(s[2]+e[2])/2); off=S.camera_offset(cam)
    dr.line([P(*m),P(m[0]+off[0],m[1]+off[2])],fill=(200,30,30),width=2)
    dr.text(P(m[0]+off[0],m[1]+off[2]),cam['name'],fill=(255,255,255),font=F)
for b in S.BATTLES:
    for (p,k) in b['spawns']:
        x,y=P(p[0],p[2]); dr.ellipse([x-3,y-3,x+3,y+3],fill=(220,40,40))
x,y=P(S.GOAL[0],S.GOAL[2]); dr.rectangle([x-5,y-5,x+5,y+5],fill=(255,220,0))
img=img.resize((W*2,H*2))
img.save('/home/claude/work/stage/new_map.png'); print(img.size)
