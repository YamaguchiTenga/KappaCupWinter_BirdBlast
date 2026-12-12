# UIの作り直し（2回目）：Kenney「UI Pack - Adventure」の部品と、今の武器アイコンを組み合わせて、DDSを作る。
# build_ui.py の関数（nine / hbar / tint / save）を使う。
import numpy as np, math
from PIL import Image
exec(open('/home/claude/ui/build_ui.py').read().split('# ---- HP')[0])

def hue_shift(im, deg, sat=1.0, val=1.0):
    a=im.split()[3]; hsv=np.array(im.convert('RGB').convert('HSV')).astype(np.float32)
    hsv[...,0]=(hsv[...,0]+deg/360*255)%255; hsv[...,1]=np.clip(hsv[...,1]*sat,0,255); hsv[...,2]=np.clip(hsv[...,2]*val,0,255)
    out=Image.fromarray(hsv.astype(np.uint8),'HSV').convert('RGBA'); out.putalpha(a); return out

def cut_gap(im, gap_deg):
    """輪の画像の、真下の左右gap_deg度ぶんを透明にする（状態の旗を下に置くための切れ目）"""
    a=np.array(im); h,w=a.shape[:2]; y,x=np.mgrid[0:h,0:w]
    ang=np.degrees(np.arctan2(x-(w-1)/2,y-(h-1)/2))   # 真下が0度
    a[...,3]=np.where(np.abs(ang)<gap_deg,0,a[...,3]); return Image.fromarray(a)

GAP=30
# ---- 武器のメダル（今の武器を大きく出す） ----
for nm in ['Laser','Bomb','Wind']:
    m=L('round_brown').resize((256,256),Image.LANCZOS)
    ic=Image.open(OLD+'WeaponIcons/'+nm+'Icon_Selected.png').convert('RGBA').resize((168,168),Image.LANCZOS)
    m.alpha_composite(ic,(44,44)); save(m,'Medal_'+nm)
# ---- 熱の輪（メダルの周り） ----
save(cut_gap(tint(L('minimap_ring_brown'),(140,140,140)),GAP),'HeatRingTrack')
save(cut_gap(L('minimap_ring_white'),GAP),'HeatRingFill')
# ---- 状態の旗（SPEED=青 / POWER=金 / OVERHEAT=赤） ----
b=L('banner_hanging')
save(hue_shift(b,200,0.9),'Banner_Speed')
save(hue_shift(b,38,1.0,1.05),'Banner_Power')
save(hue_shift(b,0,1.1,0.85),'Banner_Overheat')
# ---- HP：宝石の飾り＋丸いバー ----
gem=L('round_brown_dark').resize((96,96),Image.LANCZOS)
j=L('minimap_icon_jewel_red').resize((56,56),Image.LANCZOS); gem.alpha_composite(j,(20,20)); save(gem,'HpGem')
W,H=360,26
save(tint(hbar(L('progress_white'),W,H),(95,62,35)),'HpTrack2')
save(tint(hbar(L('progress_white'),W,H),(255,214,140)),'HpTrail')
save(hbar(L('progress_red'),W,H),'HpFill2')
print('done')
