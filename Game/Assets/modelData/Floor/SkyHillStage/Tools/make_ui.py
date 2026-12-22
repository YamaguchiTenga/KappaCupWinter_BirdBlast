import sys
sys.path.insert(0,'/home/claude/work/stage')
from build_stage import write_dds_mips
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FB=lambda s: ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc',s)
FM=lambda s: ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',s)
BROWN=(70,40,20,255); CREAM=(255,247,225,255); DARK=(90,62,40,235); GOLD=(255,214,70,255)
def save(im,name):
    im.save(f'out/{name}.png'); write_dds_mips(f'out/{name}.DDS', im)
def shadow_text(im,xy,t,f,fill,stroke,sw,anchor='mm',sh=8):
    s=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(s)
    d.text((xy[0]+sh*0.7,xy[1]+sh),t,font=f,fill=(0,0,0,150),anchor=anchor,stroke_width=sw,stroke_fill=(0,0,0,150))
    s=s.filter(ImageFilter.GaussianBlur(5)); im.alpha_composite(s)
    ImageDraw.Draw(im).text(xy,t,font=f,fill=fill,anchor=anchor,stroke_width=sw,stroke_fill=stroke)
# ロゴ（タイトルと副題）
im=Image.new('RGBA',(1100,330),(0,0,0,0))
# 副題は出さない（ロゴだけ）。縦の真ん中に置く
shadow_text(im,(550,165),'BIRD BLAST',FB(170),GOLD,BROWN,12)
save(im,'Title/Logo')
# ボタン（選ばれている／いない）
def button(text,on,name):
    im=Image.new('RGBA',(400,96),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((6,6,394,90),26,fill=CREAM if on else DARK,outline=BROWN,width=7)
    d.text((200,47),text,font=FM(44),fill=BROWN if on else (255,240,210,255),anchor='mm')
    if on:
        d.polygon([(30,34),(30,60),(52,47)],fill=BROWN)
    save(im,name)
for text,n in [('はじめる','Start'),('おわる','Quit'),('もう一度','Retry'),('タイトルへ','ToTitle')]:
    button(text,True,f'Title/Button_{n}_On'); button(text,False,f'Title/Button_{n}_Off')
# 操作のヒント
im=Image.new('RGBA',(560,50),(0,0,0,0)); d=ImageDraw.Draw(im)
d.text((280,25),'↑↓ でえらぶ　Ⓐ でけってい',font=FM(30),fill=(255,255,255,255),anchor='mm',stroke_width=3,stroke_fill=(30,30,30,255))
save(im,'Title/Hint')
# 画面を暗くする板（白。色は掛け算で変える）
save(Image.new('RGBA',(16,16),(255,255,255,255)),'Title/White')
# リザルトの板：見出しの文字は焼き込み、数字はゲームの文字で重ねる
im=Image.new('RGBA',(820,470),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle((8,8,812,462),34,fill=(255,247,225,240),outline=BROWN,width=9)
d.rounded_rectangle((26,26,794,444),26,outline=(200,160,110,255),width=3)
for y,t in [(110,'クリアタイム'),(220,'たおした敵'),(345,'ランク')]:
    d.text((70,y),t,font=FM(46),fill=BROWN,anchor='lm')
    d.line((70,y+42,750,y+42),fill=(220,190,150,255),width=3)
save(im,'Result/Panel')
for t,n,col in [('STAGE CLEAR!','Head_Clear',GOLD),('GAME OVER','Head_GameOver',(150,170,200,255))]:
    im=Image.new('RGBA',(1100,200),(0,0,0,0)); shadow_text(im,(550,100),t,FB(140),col,BROWN,11); save(im,f'Result/{n}')
for r,col in [('S',(255,200,40,255)),('A',(255,120,80,255)),('B',(90,170,255,255))]:
    im=Image.new('RGBA',(220,220),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse((10,10,210,210),fill=(255,255,255,255),outline=BROWN,width=9)
    d.text((110,104),r,font=FB(150),fill=col,anchor='mm',stroke_width=8,stroke_fill=BROWN)
    save(im,f'Result/Rank_{r}')
