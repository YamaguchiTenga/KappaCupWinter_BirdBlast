# preview.pyのtris/shadedを使い、深度バッファで正しく前後関係を描く
import numpy as np, math, subprocess, struct
from PIL import Image, ImageDraw
def render(P, eye, target, fov, size, path, marks=(), title=''):
    W,H=size; eye=np.array(eye,float); target=np.array(target,float)
    fwd=target-eye; fwd/=np.linalg.norm(fwd); right=np.cross(fwd,[0,1,0]); right/=np.linalg.norm(right); up=np.cross(right,fwd)
    rel=P.tris-eye; x=rel@right; y=rel@up; z=rel@fwd
    center=P.tris.mean(1); facing=((eye-center)*P.normals).sum(1)>0
    sel=(z.min(1)>5)&facing
    F=1/math.tan(math.radians(fov)/2)
    sx=W/2+(-x[sel]/z[sel]*F)*(H/2); sy=H/2-(y[sel]/z[sel]*F)*(H/2)
    keep=(sx.max(1)>0)&(sx.min(1)<W)&(sy.max(1)>0)&(sy.min(1)<H)
    col=(P.shaded[sel][keep]*255).astype(np.float32)
    arr=np.concatenate([np.stack([sx[keep],sy[keep],z[sel][keep]],-1).reshape(-1,9),col],1).astype(np.float32)
    with open('/tmp/zr.bin','wb') as f: f.write(struct.pack('<iii',W,H,len(arr))); f.write(arr.tobytes())
    subprocess.run(['/home/claude/clean/zr','/tmp/zr.bin','/tmp/zr.ppm'],check=True)
    im=Image.open('/tmp/zr.ppm'); d=ImageDraw.Draw(im)
    def proj(p):
        r=np.array(p,float)-eye; zz=r@fwd; return (W/2+(-(r@right)/zz*F)*(H/2), H/2-((r@up)/zz*F)*(H/2))
    for m in marks:
        a=proj(m); b=proj(np.array(m)+[0,120,0]); w=max(3,(a[1]-b[1])*0.35)
        d.ellipse([a[0]-w,b[1],a[0]+w,a[1]],fill=(230,40,40),outline=(0,0,0))
    if title: d.rectangle([0,0,8+7*len(title),18],fill=(255,255,255)); d.text((4,3),title,fill=(0,0,0))
    im.save(path)
def cam_view(P, player, st, fov, path, title=''):
    off=np.array(st['offset'],float); tgt=np.array(player,float)+np.array(st['target'],float)
    f=-off.copy(); f[1]=0; f/=np.linalg.norm(f); tgt=tgt+f*st['ahead']
    render(P, tgt+off, tgt, fov, (640,360), path, marks=[player], title=title)
