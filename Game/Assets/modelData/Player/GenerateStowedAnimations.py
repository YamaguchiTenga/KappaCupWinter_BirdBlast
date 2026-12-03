"""AI制作：待機・歩行・ボム構えの銃を背中の装備の横に固定したバリエーション。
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

# 銃の頂点はPistolではなくWeapon_Rの骨に付いている。
weapon_id, storage_id = ids['Weapon_R'], ids['BackPack']
inverse = []
offset = 4
for bone in range(count):
    size = tks[offset]; offset += size + 2
    inverse.append(matrix(tks, offset + 52)); offset += 100
aim = (base / 'Aim_Player.tka').read_bytes()
aim_local = [matrix(aim, 16 + i * 56) for i in range(count)]
aim_world = worlds(aim_local)
model = (base / 'Player_Animated.tkm').read_bytes()
parts = struct.unpack_from('<H', model, 2)[0]
offset = 4
gun_points = []
for part in range(parts):
    materials, vertices, index_size = struct.unpack_from('<IIB', model, offset); offset += 12
    for material in range(materials):
        for texture in range(5):
            length = struct.unpack_from('<I', model, offset)[0]; offset += 4
            if length: offset += length + 1
    for vertex in range(vertices):
        values = struct.unpack_from('<12f4h', model, offset); offset += 56
        if any(weight > 0 and bone == weapon_id for weight,bone in zip(values[8:12],values[12:16])):
            assert values[8:12][values[12:16].index(weapon_id)] > 0.999
            gun_points.append(aim_world[weapon_id] @ inverse[weapon_id] @ Vector(values[:3]))
    for material in range(materials):
        triangles = struct.unpack_from('<I', model, offset)[0]; offset += 4 + triangles * 3 * index_size
assert offset == len(model) and gun_points
gun_center = Vector(tuple((min(p[a] for p in gun_points)+max(p[a] for p in gun_points))/2 for a in range(3)))
rotate_down = Matrix.Rotation(math.radians(-20), 4, 'Y') @ Matrix.Rotation(math.pi/2, 4, 'X')
new_center = Vector((-21, 12, 39))
stowed_world = Matrix.Translation(new_center) @ rotate_down @ Matrix.Translation(-gun_center) @ aim_world[weapon_id]
# 収納中は手から離し、背中の装備の側面へ固定する。
storage_relative = aim_world[storage_id].inverted() @ stowed_world
# 手ぶらの待機姿勢を用意する。歩行中は両翼・手首をこの姿勢に固定する。
folded = [m.copy() for m in neutral]
point_at(folded,'UpperWing_R','LowerWing_R',(-0.07,1.0,-0.22))
point_at(folded,'LowerWing_R','Hand_R',(-0.06,1.0,-0.22))
steady_arm_ids = [ids[name] for name in ('UpperWing_R','LowerWing_R','Hand_R',
                                       'UpperWing_L','LowerWing_L','Hand_L')]
output.mkdir(parents=True, exist_ok=True)
# 歩行モーションだけの再生倍率。移動速度や他のモーションには影響しない。
walk_animation_speed = 1.3
reports = []
for source_name, target_name, relax_wing in [
    ('Idle_Player.tka', 'Idle_Stowed_Player.tka', True),
    ('Walk_Player.tka', 'Walk_Stowed_Player.tka', True),
    ('BombHold_Player.tka', 'BombHold_Stowed_Player.tka', False)
]:
    source = (base / source_name).read_bytes()
    key_count, event_count = struct.unpack_from('<II',source)
    assert event_count == 0 and key_count % count == 0 and len(source) == 8 + key_count * 56
    result = bytearray(source)
    for frame in range(key_count // count):
        local = [matrix(source,16+(frame*count+i)*56) for i in range(count)]
        if source_name == 'Walk_Player.tka':
            # 元の歩行に入っている手首や翼の揺れを使わず、体の横に保つ。
            for bone in steady_arm_ids:
                local[bone] = folded[bone].copy()
        elif relax_wing:
            # 普段は銃を持つ翼を体の横へ畳み、手ぶらの姿勢にする。
            point_at(local,'UpperWing_R','LowerWing_R',(-0.07,1.0,-0.22))
            point_at(local,'LowerWing_R','Hand_R',(-0.06,1.0,-0.22))
        world = worlds(local)
        local[weapon_id] = world[parents[weapon_id]].inverted() @ (world[storage_id] @ storage_relative)
        for bone in range(count):
            if source_name == 'Walk_Player.tka':
                key_offset = 8 + (frame * count + bone) * 56
                original_time = struct.unpack_from('<f', source, key_offset + 4)[0]
                struct.pack_into('<f', result, key_offset + 4, original_time / walk_animation_speed)
            values = [local[bone][r][c] for c in range(4) for r in range(3)]
            assert all(math.isfinite(v) for v in values)
            struct.pack_into('<12f',result,16+(frame*count+bone)*56,*values)
        actual = worlds(local)[weapon_id]
        expected = worlds(local)[storage_id] @ storage_relative
        assert max(abs(actual[r][c]-expected[r][c]) for r in range(4) for c in range(4)) < 0.0001
    (output/target_name).write_bytes(result)
    reports.append({'source':source_name,'output':target_name,'frames':key_count//count,'bytes':len(result)})
print('STOWED_ANIMATIONS',json.dumps({'ai_created':True,'gun_vertices':len(gun_points),'gun_center':list(new_center),'clips':reports}))

