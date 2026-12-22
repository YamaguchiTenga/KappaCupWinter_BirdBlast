import sys, numpy as np
sys.argv=['preview.py','/home/claude/work/stage/out2','/x']
sys.path.insert(0,'/home/claude/work/stage'); sys.path.insert(0,'/home/claude/clean')
import preview as P, zrender as Z, build_stage2 as S
from PIL import Image
ims=[]
for k,p in enumerate([(5700,420,5300),(5700,420,6000),(5700,420,6700),(5700,420,7300)]):
    eye,tgt=S.eye_for(np.array(p,float)); fn=f'/home/claude/work/stage/br_{k}.png'
    Z.render(P,eye,tgt,50,(800,450),fn,marks=[p]); ims.append(fn)
sh=Image.new('RGB',(1600,900))
for i,fn in enumerate(ims): sh.paste(Image.open(fn),((i%2)*800,(i//2)*450))
sh.save('/mnt/user-data/outputs/bridge_after.png')
