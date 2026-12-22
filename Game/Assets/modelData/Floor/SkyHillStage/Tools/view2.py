import sys, numpy as np
sys.argv=['preview.py','/home/claude/work/stage/out2','/x']
sys.path.insert(0,'/home/claude/work/stage'); sys.path.insert(0,'/home/claude/clean')
import preview as P
import zrender as Z, build_stage2 as S
from PIL import Image, ImageDraw, ImageFont
shots=[]
def cam_shot(p,label):
    eye,tgt=S.eye_for(np.array(p,float))
    fn=f'/home/claude/work/stage/img2_{len(shots)}.png'
    Z.render(P,eye,tgt,50,(640,360),fn,marks=[p],title='')
    shots.append((fn,label))
pts=[((0,0,200),'はじまりの草原'),((0,0,2200),'草原（戦闘）'),((700,0,3400),'段々の坂の入口'),((2900,280,3400),'段々の坂（2段目）'),
     ((4300,420,3400),'段々の坂の上'),((5700,420,3300),'村の広場'),((5200,420,4100),'村の広場（奥の左）'),
     ((5700,420,5100),'橋の手前'),((5700,420,6200),'谷の橋'),((5700,420,8000),'見張り塔の庭'),((6900,420,9200),'塔の東側'),
     ((5180,840,9440),'塔の足場'),((5700,1020,9800),'塔から空の庭への橋'),((5700,1020,11500),'空の庭'),((6400,1020,12300),'空の庭（奥の右）')]
for p,l in pts: cam_shot(p,l)
F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',18)
W,H=480,270; cols=3; rows=(len(shots)+cols-1)//cols
sheet=Image.new('RGB',(W*cols,(H+26)*rows),(255,255,255)); d=ImageDraw.Draw(sheet)
for i,(fn,l) in enumerate(shots):
    x=(i%cols)*W; y=(i//cols)*(H+26); d.text((x+4,y+2),l,fill=0,font=F)
    sheet.paste(Image.open(fn).resize((W,H)),(x,y+26))
sheet.save('/mnt/user-data/outputs/new_stage_views.png')
# 全体の見下ろし
Z.render(P,np.array([-2500,6500,-1500.]),np.array([4200,300,7000.]),55,(1280,720),'/mnt/user-data/outputs/new_stage_overview.png')
