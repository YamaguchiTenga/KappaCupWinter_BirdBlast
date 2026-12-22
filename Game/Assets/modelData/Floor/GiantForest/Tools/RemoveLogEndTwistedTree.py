"""AI制作（12/17）：最初の倒木を渡りきった所の左にある、ねじれた木（TwistedTree）を見た目から消す。
python RemoveLogEndTwistedTree.py <project folder> <output folder>
この木はエリア1のモデル（GiantForest_Area1.tkm）に入っている。根もとは倒木の先（x −1050〜150、z 8550〜9750）にあり、
幹は倒木の上へ傾いている。エリア1のねじれた木はこの1本だけなので、幹（Bark_TwistedTree）と葉（Leaves_TwistedTree_C）の
部分（メッシュ）を丸ごと取り除く。地面・倒木・ほかの小物・当たり判定は変更しない。
"""
from pathlib import Path
import sys, struct, json
import numpy as np

root = Path(sys.argv[1]).resolve(); out = Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
name = 'GiantForest_Area1.tkm'
data = (root / 'Game/Assets/modelData/Floor/GiantForest' / name).read_bytes()
pos = 4; kept = []; report = []
for part in range(struct.unpack_from('<H', data, 2)[0]):
    start = pos; nm, nv, isz = struct.unpack_from('<IIB', data, pos); pos += 12; assert nm == 1 and isz == 2
    textures = []
    for _ in range(5):
        size = struct.unpack_from('<I', data, pos)[0]; pos += 4
        if size: textures.append(data[pos:pos + size].decode('ascii')); pos += size + 1
    v = np.frombuffer(data, dtype='<f4', count=nv * 14, offset=pos).reshape(nv, 14)[:, :3]; pos += nv * 56
    nt = struct.unpack_from('<I', data, pos)[0]; pos += 4
    ids = np.frombuffer(data, dtype='<u2', count=nt * 3, offset=pos).reshape(nt, 3) - 1; pos += nt * 6
    if any(t in ('Bark_TwistedTree.dds', 'Leaves_TwistedTree_C.dds') for t in textures):
        used = v[np.unique(ids)]
        if 'Bark_TwistedTree.dds' in textures:
            # 根もと（高さ400より下）が、すべて倒木の先の左にあること＝この1本だけであることを確かめる
            base = used[used[:, 1] < 400]
            assert len(base) and (base[:, 0] > -1150).all() and (base[:, 0] < 200).all() and (base[:, 2] > 8400).all() and (base[:, 2] < 9800).all()
        report.append(dict(texture=textures, triangles=int(nt), minimum=used.min(0).round(1).tolist(), maximum=used.max(0).round(1).tolist()))
        continue
    kept.append(data[start:pos])
assert pos == len(data) and len(report) == 2
result = data[:2] + struct.pack('<H', len(kept)) + b''.join(kept)
(out / name).write_bytes(result)
(out / 'RemoveLogEndTwistedTreeReport.json').write_text(json.dumps(dict(removed_parts=report), indent=2) + '\n', encoding='utf-8')
print(json.dumps(report))
