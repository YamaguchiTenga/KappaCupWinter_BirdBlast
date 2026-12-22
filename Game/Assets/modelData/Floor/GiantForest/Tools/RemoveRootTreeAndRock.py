"""AI制作（12/17）：倒木を渡った先の巨大な木（CommonTree_1）と、根っこの広場の手前で通路へ張り出した岩を、見た目から消す。
python RemoveRootTreeAndRock.py <project folder> <output folder>
どちらも当たり判定はない（岩の判定は前に外してある）ので、見た目のモデル（GiantForest_Area3.tkm）だけを変える。
地面・草・ほかの木や石はそのまま。
- 木：design.py の put(3, 'CommonTree_1', (-2700, 0, 11300), 15000, 30)。幹（Bark_NormalTree）と葉（Leaves_NormalTree_C）。
  元のOBJを design.py と同じ置き方で動かし、頂点の位置が一致する三角形だけを消す（RemoveBankObstructions.py と同じ方法）。
- 岩：エリア3に残っていた Rocks_Diffuse の岩（x −1640〜−735、z 10260〜11100）。エリア3の Rocks_Diffuse はこの1個だけ。
"""
from pathlib import Path
import sys, struct, json
import numpy as np

root = Path(sys.argv[1]).resolve(); out = Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
floor = root / 'Game/Assets/modelData/Floor'
source = floor / 'DiscoveryStage/Source/Nature'

def target(name, height, position, yaw):
    """design.py の place と同じ置き方で、元のOBJの頂点をゲーム座標へ動かす。"""
    v = np.array([[float(x) for x in line.split()[1:4]] for line in (source / (name + '.obj')).read_text().splitlines() if line.startswith('v ')])
    low, high = v.min(axis=0), v.max(axis=0)
    pivot = np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
    p = (v - pivot) / (high[1] - low[1]) * height; a = np.deg2rad(yaw)
    return np.unique(np.stack([p[:, 0] * np.cos(a) + p[:, 2] * np.sin(a), p[:, 1], -p[:, 0] * np.sin(a) + p[:, 2] * np.cos(a)], axis=1) + position, axis=0)

tree = target('CommonTree_1', 15000, [-2700, 0, 11300], 30)
ROCK_LOW = np.array([-1640.0, -10.0, 10260.0]); ROCK_HIGH = np.array([-735.0, 660.0, 11100.0])

name = 'GiantForest_Area3.tkm'
data = (floor / 'GiantForest' / name).read_bytes(); pos = 4; pieces = [data[:4]]; parts = []; total = 0
dropped_parts = 0; dropped_bytes = 0
for part in range(struct.unpack_from('<H', data, 2)[0]):
    start = pos; nm, nv, isz = struct.unpack_from('<IIB', data, pos); pos += 12; assert nm == 1 and isz == 2
    textures = []
    for _ in range(5):
        size = struct.unpack_from('<I', data, pos)[0]; pos += 4
        if size: textures.append(data[pos:pos + size].decode('ascii')); pos += size + 1
    v = np.frombuffer(data, dtype='<f4', count=nv * 14, offset=pos).reshape(nv, 14)[:, :3]; pos += nv * 56
    index_offset = pos; nt = struct.unpack_from('<I', data, pos)[0]; pos += 4
    ids = np.frombuffer(data, dtype='<u2', count=nt * 3, offset=pos).reshape(nt, 3) - 1; pos += nt * 6
    matched = np.zeros(nv, dtype=bool)
    if any('Bark_NormalTree' in t or 'Leaves_NormalTree' in t for t in textures):
        for begin in range(0, nv, 128):
            d = ((v[begin:begin + 128, None, :] - tree[None, :, :]) ** 2).sum(axis=2).min(axis=1)
            matched[begin:begin + 128] = d < 0.05 ** 2
    if any('Rocks_Diffuse' in t for t in textures):
        matched |= ((v >= ROCK_LOW) & (v <= ROCK_HIGH)).all(axis=1)
    hits = matched[ids]
    # 関係ない面を切らない。消すのは、三角形の頂点3つがすべて一致するものだけ。
    assert not (hits.any(axis=1) & ~hits.all(axis=1)).any(), (name, part, textures)
    keep = ~hits.all(axis=1); removed = int((~keep).sum()); total += removed
    if keep.sum() == 0:
        # 三角形が1つも残らない部分（岩）は、部分ごと取り除く（中身が空のメッシュを作らない）。
        dropped_parts += 1; dropped_bytes += pos - start
    else:
        pieces.extend([data[start:index_offset], struct.pack('<I', int(keep.sum())), (ids[keep] + 1).astype('<u2').tobytes()])
    if removed: parts.append(dict(texture=textures, vertices=int(matched.sum()), triangles=removed, triangles_left=int(keep.sum())))
assert pos == len(data)
# 部分の数（先頭から2バイト目の16ビット）を、取り除いた分だけ減らす。
pieces[0] = data[:2] + struct.pack('<H', struct.unpack_from('<H', data, 2)[0] - dropped_parts)
result = b''.join(pieces)
(out / name).write_bytes(result)
report = {name: dict(removed_triangles=total, removed_mesh_parts=dropped_parts, parts=parts)}
(out / 'RemoveRootTreeAndRockReport.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
