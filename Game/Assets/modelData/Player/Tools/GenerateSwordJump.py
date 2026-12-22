"""AI制作：既存のジャンプ姿勢から、剣を持ったままの上昇・落下姿勢を作る。
python GenerateSwordJump.py <プロジェクトのフォルダ> <出力フォルダ>
剣の構えを土台に、両脚・空いている翼・頭・尾だけ既存のジャンプ／落下から移す。
胴体と剣を持つ翼は維持し、別描画される剣と手の位置が離れないようにする。
"""
from pathlib import Path
import struct, sys, json
import numpy as np

root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
assets = root / 'Game/Assets/modelData/Player'
skeleton = (assets / 'Player_WithGunMount.tks').read_bytes()
count = struct.unpack_from('<I', skeleton)[0]
names, parents, offset = [], [], 4
for i in range(count):
    length = skeleton[offset]
    names.append(skeleton[offset + 1:offset + 1 + length].decode())
    offset += length + 2
    parents.append(struct.unpack_from('<i', skeleton, offset)[0])
    offset += 100

def read(name):
    data = (assets / name).read_bytes()
    keys, events = struct.unpack_from('<II', data)
    assert events == 0 and keys % count == 0 and len(data) == 8 + keys * 56
    frames = []
    for f in range(keys // count):
        matrices, time = [], None
        for i in range(count):
            bone, t, *v = struct.unpack_from('<If12f', data, 8 + (f * count + i) * 56)
            assert bone == i and (time is None or time == t)
            time = t
            matrix = np.eye(4); matrix[:3, :] = np.array(v).reshape(4, 3).T
            matrices.append(matrix)
        frames.append((time, matrices))
    return frames

def worlds(local):
    result = []
    for i, parent in enumerate(parents):
        result.append(local[i] if parent < 0 else result[parent] @ local[i])
    return result

roots = {'UpperLeg_L', 'UpperLeg_R', 'UpperWing_R', 'Head', 'Tail01'}
copied = set()
for i in range(count):
    p = i
    while p >= 0:
        if names[p] in roots:
            copied.add(i); break
        p = parents[p]
ready = read('Sword_Ready_Player.tka')[0][1]
ready_world = worlds(ready)
report = dict(ai_created=True, source_poses=['Sword_Ready_Player.tka', 'Jump_Player.tka', 'Fall_Player.tka'],
              copied_bones=[names[i] for i in sorted(copied)], clips=[])
for source, destination in [('Jump_Player.tka', 'Sword_Jump_Player.tka'),
                            ('Fall_Player.tka', 'Sword_Fall_Player.tka')]:
    frames = read(source)
    result = bytearray(struct.pack('<II', len(frames) * count, 0))
    max_hand_change = 0.0
    for time, pose in frames:
        local = [m.copy() for m in ready]
        for i in copied:
            local[i] = pose[i].copy()
        w = worlds(local)
        # 空いている翼を動かしても、銃は背中に固定したままにする。
        gun = names.index('Weapon_R')
        local[gun] = np.linalg.inv(w[parents[gun]]) @ ready_world[gun]
        w = worlds(local)
        for name in ['Hand_L', 'Weapon_R']:
            i = names.index(name)
            max_hand_change = max(max_hand_change, float(np.abs(w[i] - ready_world[i]).max()))
        for i, m in enumerate(local):
            assert np.isfinite(m).all()
            values = m[:3, :].T.flatten()
            result += struct.pack('<If12f', i, time, *values)
    assert max_hand_change < 1e-6
    (out / destination).write_bytes(result)
    report['clips'].append(dict(file=destination, frames=len(frames), duration=frames[-1][0],
                                sword_hand_and_stowed_gun_world_matrix_change=max_hand_change))
(out / 'SwordJumpInfo.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report))
