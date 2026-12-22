import sys, numpy as np
sys.argv=['preview.py','/home/claude/work/stage/out3','/x']
sys.path.insert(0,'/home/claude/work/stage'); sys.path.insert(0,'/home/claude/clean')
import preview as P
import zrender as Z, build_stage3 as S
from PIL import Image, ImageDraw, ImageFont
shots=[]
def cam_shot(p,label):
    eye,tgt=S.eye_for(np.array(p,float))
    fn=f'/home/claude/work/stage/img3_{len(shots)}.png'
    Z.render(P,eye,tgt,50,(640,360),fn,marks=[p],title='')
    shots.append((fn,label))
pts=[((0,0,200),'1 はじまりの草原'),((0,0,3700),'2 森の抜け道（この先に壊せる岩）'),((-1500,0,4400),'2 森の回り道の広場'),
     ((2900,280,6900),'3 段々の坂'),((5700,420,6800),'4 村の広場'),((5800,420,9100),'5 裏通り'),
     ((4900,630,9600),'5 屋根の上'),((5700,420,11900),'6 谷の橋'),((7300,420,13600),'7 崖の尾根道'),
     ((9000,420,13620),'7 尾根道の先'),((10050,420,15300),'8 遺跡の回廊'),((10000,420,16900),'8 回廊の出口'),
     ((10000,420,18000),'9 見張り塔の庭'),((10000,1020,20400),'10 塔から岩の柱への橋'),((10450,1020,22000),'10 岩の柱渡り'),
     ((10250,1020,23500),'10 最後の柱'),((10000,1020,24700),'11 空の庭'),((10000,1020,25500),'11 空の庭の奥（ゴール）')]
for p,l in pts: cam_shot(p,l)
F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',18)
W,H=480,270; cols=3; rows=(len(shots)+cols-1)//cols
sheet=Image.new('RGB',(W*cols,(H+26)*rows),(255,255,255)); d=ImageDraw.Draw(sheet)
for i,(fn,l) in enumerate(shots):
    x=(i%cols)*W; y=(i//cols)*(H+26); d.text((x+4,y+2),l,fill=0,font=F)
    sheet.paste(Image.open(fn).resize((W,H)),(x,y+26))
sheet.save('/mnt/user-data/outputs/long_stage_views.jpg',quality=85)
Z.render(P,np.array([-4500,14000,-4000.]),np.array([5200,300,12000.]),55,(1400,900),'/mnt/user-data/outputs/long_stage_overview.png')
