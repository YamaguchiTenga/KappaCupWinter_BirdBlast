"""AI制作：キノコの胞子・コウモリの音波リング。外部のモデルや画像は使用しない。

ゲーム座標はYが高さ、+Zが弾の進行方向。生成した形をTKMと確認用OBJへ出力する。
"""
from pathlib import Path
import math
import struct
import json
import numpy as np

OUT = Path(__file__).resolve().parent
OUT.mkdir(exist_ok=True)
PALETTE = [
    (147, 190, 53, 255), (217, 237, 113, 255), (91, 123, 33, 255),
    (255, 243, 184, 255), (147, 81, 198, 255), (226, 188, 255, 255),
    (97, 49, 147, 255), (251, 230, 255, 255), (120, 69, 37, 255),
    (183, 120, 64, 255), (219, 224, 211, 255), (133, 153, 154, 255),
    (250, 234, 188, 255), (210, 115, 47, 255), (88, 67, 43, 255),
    (255, 255, 255, 255),
]

class Mesh:
    def __init__(self):
        self.vertices, self.faces, self.colors = [], [], []

    def triangle(self, points, color, outward):
        points = np.array(points, dtype=float)
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        length = np.linalg.norm(normal)
        if length < 1e-7:
            return
        if np.dot(normal, outward) < 0:
            points = points[[0, 2, 1]]
            normal = -normal
        normal /= length
        base = len(self.vertices)
        for p in points:
            self.vertices.append((*p, *normal, (color + .5) / len(PALETTE), .5))
        self.faces.append([base, base + 1, base + 2])
        self.colors.append(color)

    def ellipsoid(self, center, radii, color, segments=20, rows=12):
        center, radii = np.array(center), np.array(radii)
        def point(t, a):
            return center + radii * (math.sin(t)*math.cos(a), math.sin(t)*math.sin(a), math.cos(t))
        for row in range(rows):
            t0, t1 = math.pi * row / rows, math.pi * (row + 1) / rows
            for col in range(segments):
                a0, a1 = math.tau * col / segments, math.tau * (col + 1) / segments
                p = [point(t0,a0),point(t1,a0),point(t1,a1),point(t0,a1)]
                for tri in ((0,1,2),(0,2,3)):
                    pts = np.array([p[i] for i in tri])
                    self.triangle(pts, color, pts.mean(axis=0)-center)

    def tube(self, z0, z1, r0, r1, color, segments=12):
        for i in range(segments):
            a, b = i*math.tau/segments, (i+1)*math.tau/segments
            p = [(r0*math.cos(a),r0*math.sin(a),z0), (r0*math.cos(b),r0*math.sin(b),z0),
                 (r1*math.cos(b),r1*math.sin(b),z1), (r1*math.cos(a),r1*math.sin(a),z1)]
            for tri in ((0,1,2),(0,2,3)):
                pts = [p[k] for k in tri]
                self.triangle(pts,color,(math.cos((a+b)/2),math.sin((a+b)/2),0))
            self.triangle([(0,0,z0),p[1],p[0]],color,(0,0,-1))
            self.triangle([(0,0,z1),p[3],p[2]],color,(0,0,1))

    def ring(self, radius, thickness, z, color, segments=48, rows=8):
        def point(a,b):
            return ((radius+thickness*math.cos(b))*math.cos(a),
                    (radius+thickness*math.cos(b))*math.sin(a),z+thickness*math.sin(b))
        for i in range(segments):
            a0,a1=i*math.tau/segments,(i+1)*math.tau/segments
            for j in range(rows):
                b0,b1=j*math.tau/rows,(j+1)*math.tau/rows
                p=[point(a0,b0),point(a1,b0),point(a1,b1),point(a0,b1)]
                a,b=(a0+a1)/2,(b0+b1)/2
                outward=(math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b))
                for tri in ((0,1,2),(0,2,3)):
                    self.triangle([p[k] for k in tri],color,outward)

    def save(self, name):
        assert len(self.vertices) < 65535 and np.isfinite(self.vertices).all()
        tex = b'EnemyProjectilePalette.dds'
        data=bytearray(struct.pack('<BBHIIB3x',100,0,1,1,len(self.vertices),2))
        data+=struct.pack('<I',len(tex))+tex+b'\0'+bytes(16)
        for v in self.vertices:
            data+=struct.pack('<12f4h',*v,0,0,0,0,-1,-1,-1,-1)
        ids=[i+1 for f in self.faces for i in f]
        data+=struct.pack('<I',len(self.faces))+struct.pack('<'+'H'*len(ids),*ids)
        (OUT/(name+'.tkm')).write_bytes(data)
        (OUT/(name+'.json')).write_text(json.dumps(dict(vertices=self.vertices,faces=self.faces,colors=self.colors)),encoding='utf-8')
        lines=['mtllib EnemyProjectilePalette.mtl']
        for v in self.vertices:
            lines.append('v '+' '.join(str(x) for x in v[:3]))
        for f,c in zip(self.faces,self.colors):
            lines += ['usemtl color'+str(c),'f '+' '.join(str(i+1) for i in f)]
        (OUT/(name+'.obj')).write_text('\n'.join(lines)+'\n',encoding='ascii')
        return dict(name=name,vertices=len(self.vertices),triangles=len(self.faces),bounds=[np.min(np.array(self.vertices)[:,:3],axis=0).tolist(),np.max(np.array(self.vertices)[:,:3],axis=0).tolist()])

reports=[]
spore=Mesh()
spore.ellipsoid((0,0,0),(15,15,15),0)
# 胞子の丸い突起。鋭い金属のトゲにならないよう先端も丸くする。
for i in range(10):
    z=1-2*(i+.5)/10
    a=i*math.pi*(3-math.sqrt(5))
    d=np.array([math.sqrt(1-z*z)*math.cos(a), math.sqrt(1-z*z)*math.sin(a), z])
    spore.ellipsoid(d*14.5,(4.0,4.0,4.0),1 if i%3 else 3,12,8)
reports.append(spore.save('MushroomSpore'))

wave=Mesh()
# 進行方向を囲む大小2本の輪。穴を残し、普通の球と区別する。
wave.ring(25,3.5,5,4)
wave.ring(25,1.2,8.0,5)
wave.ring(16,2.5,-10,5)
wave.ellipsoid((0,0,0),(6,6,10),7,16,10)
reports.append(wave.save('BatSoundWave'))

header=bytearray(128);header[:4]=b'DDS '
struct.pack_into('<7I',header,4,124,0x100f,1,len(PALETTE),len(PALETTE)*4,0,1)
struct.pack_into('<8I',header,76,32,0x41,0,32,255,65280,16711680,4278190080)
struct.pack_into('<I',header,108,0x1000)
(OUT/'EnemyProjectilePalette.dds').write_bytes(header+np.array(PALETTE,dtype=np.uint8).tobytes())
(OUT/'EnemyProjectilePalette.mtl').write_text('\n'.join('newmtl color'+str(i)+'\nKd '+' '.join(str(x/255) for x in c[:3]) for i,c in enumerate(PALETTE))+'\n',encoding='ascii')
(OUT/'AssetInfo.json').write_text(json.dumps(dict(ai_created=True,external_assets=False,forward_axis='+Z',models=reports,palette=PALETTE),indent=2)+'\n',encoding='utf-8')
print(json.dumps(reports))
