"""AI制作：既存の骨格に、突進前の引き・構え・踏み出しを付けたTKAを生成する。
Blenderの --python で実行。引数はBatフォルダ、出力先TKA、任意の検証JSON。
既存のFly/Attackアニメーションやモデルは変更しない。
"""
import json
import math
import struct
import sys
from pathlib import Path
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
base = Path(args[0])
output = Path(args[1])
data = (base / 'Bat.tks').read_bytes()
count = struct.unpack_from('<I', data)[0]

def read_matrix(data, offset):
    values = struct.unpack_from('<12f', data, offset)
    result = Matrix.Identity(4)
    for c in range(4):
        for r in range(3):
            result[r][c] = values[c * 3 + r]
    return result

names, parents = [], []
offset = 4
for i in range(count):
    length = data[offset]
    names.append(data[offset + 1:offset + 1 + length].decode('ascii'))
    offset += length + 2
    parents.append(struct.unpack_from('<i', data, offset)[0])
    offset += 100
assert offset == len(data)

fly = (base / 'Bat_Fly.tka').read_bytes()
# 羽を横へ開いた姿勢を基準に、同じ骨格のローカル変換を編集する。
local = [read_matrix(fly, 8 + (10 * count + i) * 56 + 8) for i in range(count)]
world = []
for i, parent in enumerate(parents):
    world.append(local[i] if parent < 0 else world[parent] @ local[i])
pivot = world[names.index('Body.center.001')].translation.copy()
shoulders = {names.index(name) for name in ('Wing1.R.002', 'Wing1.L.002')}

def smooth(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)

def about(point, rotation):
    return Matrix.Translation(point) @ rotation @ Matrix.Translation(-point)

keys = []
samples = []
for frame in range(31):
    t = frame / 30.0
    pull = smooth(t / 0.45)
    launch = smooth((t - 0.8) / 0.2)
    hold = math.sin(t * math.pi * 18.0) * 0.7 if 0.45 < t < 0.8 else 0.0
    wing_angle = 52.0 * pull - 37.0 * launch + hold
    sweep_angle = 18.0 * pull * (1.0 - launch)
    pitch = -18.0 * pull + 40.0 * launch
    displacement = Vector((0, 10.0 * pull * (1.0 - launch), -26.0 * pull * (1.0 - launch)))
    root_change = Matrix.Translation(displacement) @ about(pivot, Matrix.Rotation(math.radians(pitch), 4, 'X'))
    posed = []
    for i, parent in enumerate(parents):
        current = root_change @ local[i] if parent < 0 else posed[parent] @ local[i]
        if i in shoulders:
            sign = 1.0 if world[i].translation.x > pivot.x else -1.0
            rotation = Matrix.Rotation(math.radians(sign * wing_angle), 4, 'Z') @ Matrix.Rotation(math.radians(sign * sweep_angle), 4, 'Y')
            current = about(current.translation, rotation) @ current
        posed.append(current)
        result = current if parent < 0 else posed[parent].inverted() @ current
        values = [result[r][c] for c in range(4) for r in range(3)]
        assert all(math.isfinite(value) for value in values)
        original_det = local[i].to_3x3().determinant()
        assert abs(original_det) > 1e-12
        assert abs(result.to_3x3().determinant() / original_det - 1.0) < 0.01
        keys.append(struct.pack('<If12f', i, t, *values))
    if frame in (0, 12, 24, 30):
        samples.append({'frame': frame, 'wing_degrees': wing_angle, 'body_pitch_degrees': pitch, 'offset': list(displacement)})

output.parent.mkdir(parents=True, exist_ok=True)
output.write_bytes(struct.pack('<II', count * 31, 0) + b''.join(keys))
check = output.read_bytes()
assert len(check) == 8 + count * 31 * 56
assert struct.unpack_from('<II', check) == (count * 31, 0)
for frame in range(31):
    for bone in range(count):
        actual_bone, time = struct.unpack_from('<If', check, 8 + (frame * count + bone) * 56)
        assert actual_bone == bone and abs(time - frame / 30) < 0.00001
report = {'ai_created': True, 'bones': count, 'frames': 31, 'seconds': 1.0, 'samples': samples}
if len(args) > 2:
    Path(args[2]).write_text(json.dumps(report, indent=2), encoding='utf8')
print('BAT_DIVE_READY ' + json.dumps(report))
