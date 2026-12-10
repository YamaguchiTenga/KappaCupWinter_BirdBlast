"""AI制作：通常レーザーの白い芯・黄色い外周・水色の輪。画像テクスチャは使わない。"""
from pathlib import Path
import math,struct,json,hashlib

OUT=Path(__file__).resolve().parent/'LaserShotAssets'
OUT.mkdir(exist_ok=True)
def write_mesh(name,parts):
    vertices=[];indices=[]
    def grid(rows,columns,fn):
        start=len(vertices)
        for row in range(rows+1):
            for column in range(columns+1):vertices.append(fn(column/columns,row/rows))
        for row in range(rows):
            for column in range(columns):
                a=start+row*(columns+1)+column;b=a+1;c=a+columns+1;d=c+1
                for tri in ((a,c,b),(b,c,d)):
                    p,q,r=[vertices[i][:3] for i in tri]
                    u=[q[i]-p[i] for i in range(3)];v=[r[i]-p[i] for i in range(3)]
                    cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
                    if sum(cross[i]*vertices[tri[0]][3+i] for i in range(3))<0:tri=(tri[0],tri[2],tri[1])
                    indices.extend(tri)
    for kind,args in parts:
        if kind=='ellipsoid':
            radius,length,center,tag=args
            def point(u,v,r=radius,l=length,z=center,t=tag):
                a=u*math.tau;b=.001+v*(math.pi-.002)
                x=r*math.sin(b)*math.cos(a);y=r*math.sin(b)*math.sin(a);zz=l*math.cos(b)
                normal=[x/(r*r),y/(r*r),zz/(l*l)];size=math.sqrt(sum(n*n for n in normal));normal=[n/size for n in normal]
                return (x,y,z+zz,*normal,t,1-v)
            grid(14,32,point)
        elif kind=='ring':
            radius,width,depth,tag=args
            def point(u,v,r=radius,w=width,d=depth,t=tag):
                a=u*math.tau;b=v*math.tau
                n=(math.cos(b)*math.cos(a),math.cos(b)*math.sin(a),math.sin(b))
                return ((r+w*math.cos(b))*math.cos(a),(r+w*math.cos(b))*math.sin(a),d*math.sin(b),*n,t,v)
            grid(8,64,point)
    assert len(vertices)<65536
    data=bytearray(struct.pack('<BBH',100,0,1))
    data+=struct.pack('<IIB3x',1,len(vertices),2)+bytes(20)
    for v in vertices:data+=struct.pack('<12f4h',*v,0,0,0,0,-1,-1,-1,-1)
    data+=struct.pack('<I',len(indices)//3)
    data+=struct.pack('<'+'H'*len(indices),*[i+1 for i in indices])
    (OUT/name).write_bytes(data)
    assert all(math.isfinite(value) for v in vertices for value in v)
    return {'file':name,'vertices':len(vertices),'triangles':len(indices)//3,'sha256':hashlib.sha256(data).hexdigest()}

reports=[]
reports.append(write_mesh('LightBullet.tkm',[
    ('ellipsoid',(7.0,27.0,30.0,0)),
    ('ellipsoid',(10.0,31.0,30.0,1)),
    ('ellipsoid',(12.5,34.0,30.0,2)),
    ('ellipsoid',(3.7,28.0,-12.0,3)),
]))
reports.append(write_mesh('MuzzleRing.tkm',[
    ('ring',(33.0,1.0,.6,4)),
    ('ring',(33.0,2.5,.9,5)),
    ('ellipsoid',(12.0,7.0,0,6)),
]))
(OUT/'AssetInfo.json').write_text(json.dumps({'ai_created':True,'description':'Original procedural 3D meshes for a white/yellow laser projectile with cyan outline and a stationary expanding muzzle ring. Dedicated HLSL supplies all colours.','forward_axis':'+Z','muzzle_lifetime_seconds':.16,'models':reports},indent=2)+'\n',encoding='utf-8')
print(json.dumps(reports))
