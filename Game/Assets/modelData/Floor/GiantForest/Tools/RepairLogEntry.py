"""AI制作：倒木の手前の地面へ張り出す転落防止柵6個だけを削除する。
python RepairLogEntry.py <project folder> <output folder>
頂点データ・床・倒木・渡っている途中の柵は変更しない。
"""
from pathlib import Path
import struct,sys,json
import numpy as np

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
path=root/'Game/Assets/modelData/Floor/GiantForest/GiantForest_Area2Collision.tkm'
data=path.read_bytes();count=struct.unpack_from('<H',data,2)[0];pos=4;pieces=[data[:4]];removed=[]
for part in range(count):
    start=pos;nm,nv,isz=struct.unpack_from('<IIB',data,pos);pos+=12
    assert nm==1 and isz==2
    for _ in range(5):
        length=struct.unpack_from('<I',data,pos)[0];pos+=4
        if length:pos+=length+1
    v=np.frombuffer(data,dtype='<f4',count=nv*14,offset=pos).reshape(nv,14)[:,:3];pos+=nv*56
    index_count_offset=pos;nt=struct.unpack_from('<I',data,pos)[0];pos+=4
    ids=np.frombuffer(data,dtype='<u2',count=nt*3,offset=pos).reshape(nt,3)-1;pos+=nt*6
    keep=np.ones(nt,dtype=bool)
    # 元の生成器は、箱1個を連続した8頂点・12面で追加している。
    # 入口の柵は厚さ30、高さ650、長さ170。地面が下がる前の3区切り×左右。
    for offset in range(nv-7):
        p=v[offset:offset+8];mn=p.min(axis=0);mx=p.max(axis=0)
        if not (6500<mn[2]<6950 and mx[2]<7100 and -400<mn[0]<400):continue
        if not np.allclose(mx-mn,[30,650,170],atol=.03):continue
        corners=((abs(p-mn)<.01)|(abs(p-mx)<.01)).all(axis=1)
        if not corners.all() or len(np.unique(p,axis=0))!=8:continue
        faces=((ids>=offset)&(ids<offset+8)).all(axis=1)
        if faces.sum()!=12:continue
        assert keep[faces].all()
        keep[faces]=False
        removed.append(dict(part=part,minimum=mn.tolist(),maximum=mx.tolist(),triangles=12))
    # 使用しなくなった頂点はそのまま残し、それ以外のバイト列を維持する。
    pieces.extend([data[start:index_count_offset],struct.pack('<I',int(keep.sum())),(ids[keep]+1).astype('<u2').tobytes()])
assert pos==len(data)
assert len(removed) in (0,6),len(removed)
result=b''.join(pieces)
assert len(data)-len(result)==len(removed)*12*6
(out/path.name).write_bytes(result)
(out/'RepairLogEntryReport.json').write_text(json.dumps(dict(removed=removed,before_bytes=len(data),after_bytes=len(result)),indent=2)+'\n',encoding='utf-8')
print(f'Removed {len(removed)} entry guard boxes ({len(removed)*12} triangles). Other vertex and triangle data preserved.')
