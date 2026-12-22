"""AI制作：リンゴの輪郭の光と、周囲の光を描く板を1つのTKMへまとめる。
python GenerateGoalGlow.py <プロジェクトのフォルダ> <出力フォルダ>
"""
from pathlib import Path
import struct, sys, json
import numpy as np

root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
source = root / 'Game/Assets/modelData/Items/GoalApple/GoalApple.tkm'
data = source.read_bytes()
assert struct.unpack_from('<H', data, 2)[0] == 1
nm, nv, size = struct.unpack_from('<IIB', data, 4)
assert nm == 1 and size == 2
offset = 16
for i in range(5):
    length = struct.unpack_from('<I', data, offset)[0]; offset += 4
    if length:
        offset += length + 1
vertex_offset = offset
vertices = np.frombuffer(data, '<f4', nv * 14, offset).reshape(nv, 14).copy()
offset += nv * 56
nt = struct.unpack_from('<I', data, offset)[0]; offset += 4
indices = np.frombuffer(data, '<u2', nt * 3, offset).copy()
assert offset + nt * 6 == len(data)
# UVのXが2.5ならリンゴの表面。0〜1なら周囲の光、とHLSL側で区別する。
vertices[:, 6] = 2.5
result = bytearray(data[:vertex_offset])
struct.pack_into('<I', result, 8, nv + 4)
result += vertices.tobytes()
for (x, y), (u, v) in zip([(-120, -120), (120, -120), (120, 120), (-120, 120)],
                           [(0, 1), (1, 1), (1, 0), (0, 0)]):
    result += struct.pack('<12f4h', x, y, 0, 0, 0, -1, u, v, 0, 0, 0, 0, -1, -1, -1, -1)
result += struct.pack('<I', nt + 2) + indices.tobytes()
result += struct.pack('<6H', nv + 1, nv + 2, nv + 3, nv + 1, nv + 3, nv + 4)
assert nv + 4 < 65535 and np.isfinite(vertices[:, :8]).all()
(out / 'GoalGlow.tkm').write_bytes(result)
(out / 'GoalGlowInfo.json').write_text(json.dumps(dict(ai_created=True, external_assets=False,
    source_model=str(source.name), vertices=nv+4, triangles=nt+2,
    halo_diameter=240, up_axis='+Y', shader='goalItemGlow.fx'), indent=2) + '\n', encoding='utf-8')
print('Generated goal glow mesh:', nv + 4, 'vertices,', nt + 2, 'triangles.')
