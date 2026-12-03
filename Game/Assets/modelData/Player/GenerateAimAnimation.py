"""AI制作：銃を水平に向けて狙う、レーザー用の構えポーズ。
Blender --python で実行。引数: Player素材フォルダ 出力TKA [検証JSON]
既存モデル、骨格、Idleアニメーションは変更しない。
"""
import json, math, struct, sys
from pathlib import Path
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
base, output = Path(args[0]), Path(args[1])

def matrix(data, offset):
    values = struct.unpack_from('<12f', data, offset)
    result = Matrix.Identity(4)
    for c in range(4):
        for r in range(3):
            result[r][c] = values[c * 3 + r]
    return result

tks = (base / 'Player_Animated.tks').read_bytes()
count = struct.unpack_from('<I', tks)[0]
names, parents, offset = [], [], 4
for i in range(count):
    size = tks[offset]
    names.append(tks[offset+1:offset+1+size].decode('ascii'))
    offset += size + 2
    parents.append(struct.unpack_from('<i', tks, offset)[0])
    offset += 100
assert offset == len(tks)
ids = {name: i for i, name in enumerate(names)}
idle = (base / 'Idle_Player.tka').read_bytes()
neutral = [matrix(idle, 8 + i * 56 + 8) for i in range(count)]

def worlds(local):
    result = []
    for i, p in enumerate(parents):
        result.append(local[i] if p < 0 else result[p] @ local[i])
    return result

def rotate(local, name, rotation):
    i = ids[name]
    world = worlds(local)
    current = world[i]
    pivot = current.translation
    changed = Matrix.Translation(pivot) @ rotation @ Matrix.Translation(-pivot) @ current
    local[i] = changed if parents[i] < 0 else world[parents[i]].inverted() @ changed

def point_at(local, name, child, direction):
    world = worlds(local)
    source = world[ids[child]].translation - world[ids[name]].translation
    rotation = source.normalized().rotation_difference(Vector(direction).normalized()).to_matrix().to_4x4()
    rotate(local, name, rotation)

# 既存の射撃開始姿勢を土台にし、反動を含めず、構えだけをループさせる。
shoot = (base / 'Shoot_Player.tka').read_bytes()
ready = [matrix(shoot, 16 + i * 56) for i in range(count)]
duration, fps = 1.0, 30
frames = round(duration * fps) + 1
keys = []
for frame in range(frames):
    t = frame / fps
    breath = math.sin(t / duration * math.tau)
    local = [m.copy() for m in ready]
    # 少し前傾して狙いを定める。足元と骨の長さは変えない。
    rotate(local, 'Body01', Matrix.Rotation(math.radians(4 + breath * 0.35), 4, 'X'))
    rotate(local, 'Head', Matrix.Rotation(math.radians(-2), 4, 'X'))
    # 銃を持つ右の翼を前へ出す。肘を少し上げ、前腕はほぼ水平に保つ。
    point_at(local, 'UpperWing_R', 'LowerWing_R', (-0.07, -1.0, 0.12 + breath * 0.005))
    point_at(local, 'LowerWing_R', 'Hand_R', (-0.06, -1.0, 0.0))
    for i, transform in enumerate(local):
        values = [transform[r][c] for c in range(4) for r in range(3)]
        assert all(math.isfinite(v) for v in values)
        assert abs(transform.to_3x3().determinant() / ready[i].to_3x3().determinant() - 1.0) < 0.005
        # 回転だけで制作し、関節間の長さが変わっていないことも確認する。
        assert abs(transform.translation.length - ready[i].translation.length) < 0.001
        keys.append(struct.pack('<If12f', i, t, *values))
data = struct.pack('<II', len(keys), 0) + b''.join(keys)
assert len(data) == 8 + count * frames * 56
for bone in range(count):
    first = struct.unpack_from('<12f', data, 16 + bone * 56)
    last = struct.unpack_from('<12f', data, 16 + ((frames - 1) * count + bone) * 56)
    assert max(abs(a - b) for a, b in zip(first, last)) < 1e-5
output.parent.mkdir(parents=True, exist_ok=True)
output.write_bytes(data)
print('AIM_POSE', json.dumps({'ai_created': True, 'bones': count, 'frames': frames, 'seconds': duration, 'bytes': len(data)}))

