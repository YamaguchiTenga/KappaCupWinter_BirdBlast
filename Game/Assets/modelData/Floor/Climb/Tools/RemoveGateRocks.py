"""AI制作：ゲート前の移動経路に重なる判定なしの岩3個を取り除く。
python RemoveGateRocks.py <project folder> <output folder>
足場・判定・他の小物は変えず、対象の描画インデックスだけ除去する。
"""
from pathlib import Path
import sys,struct,json
import numpy as np

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
name='HillClimbProps.tkm'
data=(root/'Game/Assets/modelData/Floor/Climb'/name).read_bytes()
count=struct.unpack_from('<H',data,2)[0];pos=4;pieces=[data[:4]];removed=0
expected=[([9500.325,2036.0,54590.504],[9635.984,2117.282,54700.359]),
          ([9319.401,2036.0,54604.102],[9457.018,2116.762,54716.352]),
          ([9391.765,2121.0,54446.082],[9594.684,2241.0,54626.301])]
found=[]
for part in range(count):
    start=pos;nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12;assert nm==1 and isz==2
    textures=[]
    for _ in range(5):
        size=struct.unpack_from('<I',data,pos)[0];pos+=4
        if size:textures.append(data[pos:pos+size].decode('ascii'));pos+=size+1
    v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14)[:,:3];pos+=nv*56
    index_offset=pos;nt=struct.unpack_from('<I',data,pos)[0];pos+=4
    ids=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3)-1;pos+=nt*6
    keep=np.ones(nt,dtype=bool)
    if any('Q_Rocks' in tex for tex in textures):
        tri=v[ids]
        # 2個は最後の小足場（上面2040）の飾り、1個は頂上の左の入口（上面2125）。
        selected=((tri>=[9310,2035,54440])&(tri<=[9650,2242,54720])).all(axis=(1,2))
        assert selected.sum() in (0,732),int(selected.sum())
        for low,high in expected:
            matches=((tri>=np.array(low)-.02)&(tri<=np.array(high)+.02)).all(axis=(1,2))
            assert matches.sum() in (0,244),int(matches.sum())
            if matches.any():found.append([low,high])
        keep[selected]=False;removed+=int(selected.sum())
    pieces.extend([data[start:index_offset],struct.pack('<I',int(keep.sum())),(ids[keep]+1).astype('<u2').tobytes()])
assert pos==len(data)
assert removed in (0,732)
if removed:assert len(found)==3
result=b''.join(pieces);assert len(data)-len(result)==removed*6
(out/name).write_bytes(result)
report=dict(removed_rocks=3 if removed else 0,removed_triangles=removed,vertices_unchanged=True,collision_unchanged=True)
(out/'RemoveGateRocksReport.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
