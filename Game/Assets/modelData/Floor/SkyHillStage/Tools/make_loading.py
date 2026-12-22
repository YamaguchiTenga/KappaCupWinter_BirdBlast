import sys
sys.path.insert(0,'/home/claude/work/stage')
from build_stage import write_dds_mips
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FB=lambda s: ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc',s)
FM=lambda s: ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',s)
import os; os.makedirs('out/Loading',exist_ok=True)
def save(im,name): im.save(f'out/{name}.png'); write_dds_mips(f'out/{name}.DDS', im)
im=Image.new('RGBA',(520,90),(0,0,0,0)); d=ImageDraw.Draw(im)
d.text((260,45),'NOW LOADING',font=FB(64),fill=(255,214,70,255),anchor='mm',stroke_width=6,stroke_fill=(70,40,20,255))
save(im,'Loading/NowLoading')
tips=['ヒント：風で吹き飛ばすと、敵を崖から落とせる','ヒント：右スティックを倒すと、武器を持ちかえられる','ヒント：落ちても、少し前の地点からやり直せる','ヒント：ゲージがたまると、SPEEDかPOWERが使える']
for i,t in enumerate(tips):
    im=Image.new('RGBA',(1300,80),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.text((650,40),t,font=FM(44),fill=(255,247,225,255),anchor='mm')
    save(im,f'Loading/Tip_{i}')
# 背景の柄：暗い緑から茶色へのグラデーション
im=Image.new('RGBA',(64,64)); d=ImageDraw.Draw(im)
for y in range(64):
    t=y/63; d.line([(0,y),(63,y)],fill=(int(28+20*t),int(46-10*t),int(34-6*t),255))
save(im,'Loading/Background')
