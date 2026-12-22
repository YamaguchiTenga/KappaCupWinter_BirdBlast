"""AI制作：植物が吐く、葉付きの種。外部アセットを使わず形と色を生成する。"""
from pathlib import Path
import math
import struct
import json
import numpy as np

OUT = Path(__file__).resolve().parent/'PlantSeedAssets'
OUT.mkdir(exist_ok=True)
PALETTE = [(142,77,32,255),(172,99,43,255),(205,136,67,255),(233,177,94,255),
           (62,132,48,255),(103,174,57,255),(168,205,83,255),(145,65,152,255)]
vertices, indices, faces, face_colors = [], [], [], []
def triangle(points, color, normals=None):
    points = np.array(points, dtype=float)
    normal = np.cross(points[1]-points[0],points[2]-points[0])
    length = np.linalg.norm(normal)
    if length < 1e-7: return
    normal /= length
    base = len(vertices)
    for i,p in enumerate(points):
        n = normal if normals is None else np.array(normals[i])/np.linalg.norm(normals[i])
        vertices.append((*p,*n,(color+.5)/len(PALETTE),.5))
    indices.extend([base,base+1,base+2])
    faces.append([base,base+1,base+2]);face_colors.append(color)

def body_point(t,a):
    # Tail -Z, pointed nose +Z; the middle stays round enough to read from above.
    r = math.sin(t)**1.22
    return np.array([22*r*math.cos(a),20*r*math.sin(a),33*math.cos(t)])
def body_normal(t,a):
    p=body_point(t,a)
    return np.array([p[0]/22**2,p[1]/20**2,p[2]/33**2])
for row in range(18):
    t0=.001+(math.pi-.002)*row/18;t1=.001+(math.pi-.002)*(row+1)/18
    for col in range(32):
        a0=math.tau*col/32;a1=math.tau*(col+1)/32
        coords=[(t0,a0),(t1,a0),(t1,a1),(t0,a1)]
        p=[body_point(t,a) for t,a in coords];ns=[body_normal(t,a) for t,a in coords]
        color=1 if col%8<5 else 0
        if col%8==5:color=2
        for tri in [(0,1,2),(0,2,3)]:
            pts=[p[i] for i in tri];norm=[ns[i] for i in tri]
            if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),sum(norm))<0:
                pts.reverse();norm.reverse()
            triangle(pts,color,norm)
# Four slender, curved tan seams on the shell.
for a in [0,math.pi*.5,math.pi,math.pi*1.5]:
    for row in range(20):
        t0=.13+(math.pi-.26)*row/20;t1=.13+(math.pi-.26)*(row+1)/20
        p=[body_point(t,b)*1.012 for t,b in [(t0,a-.025),(t1,a-.025),(t1,a+.025),(t0,a+.025)]]
        for tri in [(0,1,2),(0,2,3)]:
            pts=[p[i] for i in tri]
            if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),sum(pts))<0:pts.reverse()
            triangle(pts,3)
# Small purple markings painted onto the shell, visible from either side.
for center_t,center_a in [(1.1,.8),(1.7,2.1),(1.5,4.2)]:
    center=body_point(center_t,center_a)*1.02
    for i in range(16):
        a0=i*math.tau/16;a1=(i+1)*math.tau/16
        p0=body_point(center_t+.12*math.sin(a0),center_a+.14*math.cos(a0))*1.02
        p1=body_point(center_t+.12*math.sin(a1),center_a+.14*math.cos(a1))*1.02
        pts=[center,p0,p1]
        if np.dot(np.cross(p0-center,p1-center),center)<0:pts.reverse()
        triangle(pts,7)
# Two thick, folded leaves; solid geometry stays visible while tumbling.
for side in [-1,1]:
    stem=np.array([side*2.,2.,-25.])
    tip=np.array([side*36.,10.,-38.])
    middle=(stem+tip)*.5
    front=middle+np.array([0,0,11])
    back=middle+np.array([0,0,-11])
    ridge=middle+np.array([0,7,0])
    bottom=middle+np.array([0,-2,0])
    for a,b,color in [(stem,front,5),(front,tip,5),(tip,back,4),(back,stem,4)]:
        pts=[a,b,ridge]
        if np.cross(b-a,ridge-a)[1]<0:pts.reverse()
        triangle(pts,color)
        triangle([b,a,bottom],4)
    # Pale central vein, slightly raised above the two folded surfaces.
    axis=tip-stem
    perp=np.array([-axis[2],0,axis[0]]);perp/=np.linalg.norm(perp)
    v=[stem+np.array([0,1,0]),ridge+perp*.8+np.array([0,.25,0]),tip+np.array([0,1,0]),ridge-perp*.8+np.array([0,.25,0])]
    triangle([v[0],v[1],v[2]],6);triangle([v[0],v[2],v[3]],6)

texture=b'PlantSeedPalette.dds'
mesh=bytearray(struct.pack('<BBHIIB3x',100,0,1,1,len(vertices),2))
mesh+=struct.pack('<I',len(texture))+texture+b'\0'+bytes(16)
for v in vertices:mesh+=struct.pack('<12f4h',*v,0,0,0,0,-1,-1,-1,-1)
mesh+=struct.pack('<I',len(indices)//3)+struct.pack('<'+'H'*len(indices),*(i+1 for i in indices))
(OUT/'PlantSeed.tkm').write_bytes(mesh)
palette=np.array([PALETTE],dtype=np.uint8)
header=bytearray(128);header[:4]=b'DDS '
struct.pack_into('<7I',header,4,124,0x100f,1,len(PALETTE),len(PALETTE)*4,0,1)
struct.pack_into('<8I',header,76,32,0x41,0,32,255,65280,16711680,4278190080)
struct.pack_into('<I',header,108,0x1000)
(OUT/'PlantSeedPalette.dds').write_bytes(header+palette.tobytes())
assert np.isfinite(vertices).all() and max(indices)<65535
(OUT/'preview_mesh.json').write_text(json.dumps({'vertices':vertices,'faces':faces,'colors':PALETTE,'face_colors':face_colors}))
info={'ai_created':True,'description':'Original brown seed with tan seams, purple spots and two folded green leaves. Standard opaque material.','forward_axis':'+Z','vertices':len(vertices),'triangles':len(indices)//3,'body_diameter_units':44,'body_length_units':66}
(OUT/'AssetInfo.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
print(info)
