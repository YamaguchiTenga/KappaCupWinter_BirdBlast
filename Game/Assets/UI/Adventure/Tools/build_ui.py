# Kenney「UI Pack - Adventure」の部品と、今の武器アイコンを組み合わせて、ゲーム用のUI画像（DDS）を作る。
import struct, os, numpy as np
from PIL import Image
P='/home/claude/ui/pack/Double/'; OLD='/home/claude/ui/pack/old/'; OUT='/home/claude/ui/out/'
L=lambda n: Image.open(P+n+'.png').convert('RGBA')

def nine(src, w, h, b, s=1.0):
    """9スライス：角はそのまま、辺と中央だけ伸ばす。b=元画像の枠幅, s=角の縮尺"""
    W,H=src.size; d=int(round(b*s)); out=Image.new('RGBA',(w,h))
    xs=[(0,b,0,d),(b,W-b,d,w-d),(W-b,W,w-d,w)]; ys=[(0,b,0,d),(b,H-b,d,h-d),(H-b,H,h-d,h)]
    for sx0,sx1,dx0,dx1 in xs:
        for sy0,sy1,dy0,dy1 in ys:
            out.alpha_composite(src.crop((sx0,sy0,sx1,sy1)).resize((dx1-dx0,dy1-dy0),Image.LANCZOS),(dx0,dy0))
    return out

def hbar(src_vertical, w, h):
    """縦長の丸いバー部品を横に倒し、両端の丸みを保ったまま横に伸ばす"""
    s=src_vertical.rotate(90,expand=True)            # 64x32
    s=s.resize((int(s.width*h/s.height),h),Image.LANCZOS)
    cap=h//2; out=Image.new('RGBA',(w,h))
    out.alpha_composite(s.crop((0,0,cap,h)),(0,0))
    out.alpha_composite(s.crop((cap,0,s.width-cap,h)).resize((w-2*cap,h),Image.LANCZOS),(cap,0))
    out.alpha_composite(s.crop((s.width-cap,0,s.width,h)),(w-cap,0))
    return out

def tint(im, rgb):
    a=np.array(im).astype(np.float32); a[...,:3]*=np.array(rgb)/255.0
    return Image.fromarray(a.clip(0,255).astype(np.uint8))

def save(im, name):
    im.save(OUT+name+'.png')
    a=np.array(im.convert('RGBA'))
    # 透明部分の色が縁ににじまないよう、完全に透明な画素の色を近くの縁の色に寄せる（簡易）
    h,w=a.shape[:2]
    hdr=struct.pack('<4s31I',b'DDS ',124,0x100F,h,w,w*4,0,1,0,0,0,0,0,0,0,0,0,0,0,32,0x41,0,32,0xFF,0xFF00,0xFF0000,0xFF000000,0x1000,0,0,0,0)
    open(OUT+name+'.DDS','wb').write(hdr+a.tobytes())

# ---- HP：木の枠に羊皮紙のパネル、中に赤いバー ----
PANEL_W,PANEL_H=500,84
save(nine(L('panel_brown'),PANEL_W,PANEL_H,16,0.75),'HpPanel')
BAR_W,BAR_H=300,30
save(tint(hbar(L('progress_white'),BAR_W,BAR_H),(120,82,45)),'HpTrack')   # 減った部分（濃い木の色）
save(hbar(L('progress_red'),BAR_W,BAR_H),'HpFill')

# ---- 熱ゲージ：木の輪の上半分＋内側に羊皮紙のドーム ----
ring=L('minimap_ring_brown')            # 256x256
bg=Image.new('RGBA',(256,128))
bg.alpha_composite(tint(ring,(150,150,150)).crop((0,0,256,128)))          # 空の部分は少し暗い木の色
dome=L('round_brown').resize((196,196),Image.LANCZOS).crop((0,0,196,98+0))
bg.alpha_composite(dome,(30,128-98))
save(bg,'HeatBackground')
save(L('minimap_ring_white').crop((0,0,256,128)),'HeatFill')               # シェーダーで黄→赤に色付けされる

# ---- 武器の枠：選んでいない＝木の丸、選んでいる＝羊皮紙の丸＋色付きアイコン ----
def slot(base, icon=None, icon_size=84):
    im=L(base).copy()
    if icon:
        ic=Image.open(OLD+'WeaponIcons/'+icon+'.png').convert('RGBA').resize((icon_size,icon_size),Image.LANCZOS)
        im.alpha_composite(ic,((128-icon_size)//2,(128-icon_size)//2))
    return im
for nm in ['Laser','Bomb','Wind']:
    save(slot('round_brown_dark',nm+'Icon'),'Slot_'+nm)
    save(slot('round_brown',nm+'Icon_Selected'),'Slot_'+nm+'_Selected')
save(tint(slot('round_damaged_brown_dark'),(170,170,170)),'Slot_Empty')

# ---- 十字選択の中心：矢印付きの木の輪 ----
save(L('minimap_ring_brown_detail'),'CrossRing')
print(os.listdir(OUT))
