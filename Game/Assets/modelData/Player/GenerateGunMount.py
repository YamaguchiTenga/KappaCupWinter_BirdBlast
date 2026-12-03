"""AI制作：リュックに銃の受けと固定ベルトを追加するモデル生成。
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

# 元モデルを残し、背中の装備に付く受けと2本のベルトを加えた別モデルを作る。
output.mkdir(parents=True, exist_ok=True)
skin = aim_world[storage_id] @ inverse[storage_id]
to_bind = skin.inverted()
normal_to_bind = skin.to_3x3().transposed()
vertices = []
triangles = []

def box(center, size):
    center, size = Vector(center), Vector(size)
    points = [center + Vector((x*size.x,y*size.y,z*size.z))*0.5
              for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                            (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        normal = (points[face[1]]-points[face[0]]).cross(points[face[2]]-points[face[0]]).normalized()
        n = (normal_to_bind @ normal).normalized()
        at = len(vertices)
        for i in face:
            p = to_bind @ points[i]
            vertices.append((*p,*n,0.5,0.5,1.0,0.0,0.0,0.0,storage_id,-1,-1,-1))
        # TKMとBlenderの表面の向きの違いに合わせる。
        triangles.extend([(at,at+2,at+1),(at,at+3,at+2)])

# リュックの本体まで届く受け。銃の外側をベルトで回り込んでつなぐ。
box((-16,9.5,36),(4,9,14))
for z,outer_x,center_y,width_y in [(32,-21.2,8,7.2),(41,-24.4,9.5,10.6)]:
    box((outer_x,center_y,z),(0.7,width_y,0.8))
    for y in (center_y-width_y/2,center_y+width_y/2):
        box(((outer_x-14)/2,y,z),(-14-outer_x,0.7,0.8))

part = bytearray(struct.pack('<IIB3x',1,len(vertices),2))
texture=b'GunMount.dds'
part += struct.pack('<I',len(texture))+texture+b'\0'+bytes(16)
for v in vertices:
    part += struct.pack('<12f4h',*v)
part += struct.pack('<I',len(triangles))
for triangle in triangles:
    part += struct.pack('<3H',*(i+1 for i in triangle))
new_model=bytearray(model)
struct.pack_into('<H',new_model,2,parts+1)
new_model += part
(output/'Player_WithGunMount.tkm').write_bytes(new_model)
(output/'Player_WithGunMount.tks').write_bytes(tks)
# 小さな単色テクスチャ。色は固定具の濃い茶色。
header=bytearray(128);header[:4]=b'DDS '
struct.pack_into('<7I',header,4,124,0x100f,4,4,16,0,0)
struct.pack_into('<8I',header,76,32,0x41,0,32,0xff,0xff00,0xff0000,0xff000000)
struct.pack_into('<I',header,108,0x1000)
(output/'GunMount.dds').write_bytes(header+bytes((75,51,31,255))*16)
assert new_model[4:len(model)]==model[4:]
assert all(v[8]==1.0 and v[12]==storage_id for v in vertices)
print('GUN_MOUNT_MODEL',json.dumps({'ai_created':True,'mesh_parts':parts+1,'mount_vertices':len(vertices),'mount_triangles':len(triangles),'bone':names[storage_id],'original_geometry':'unchanged'}))
