"""AI制作（12/18）：今のステージのモデル（tkm）を、3ds Max で読み込めるOBJ（＋MTL＋PNG）に書き出す。
python export_stage_obj.py <プロジェクトのフォルダ> <出力フォルダ> [項目名 ...]
- ゲームと同じ位置に置いた座標で書き出す（Stage.cpp で SetPosition しているずらし量を足してある）。
- OBJ はゲームと同じ「Y が上」の座標。Max の OBJ 読み込みで「Flip ZY-axis」をオンにすると、
  Max では (x, -z, y) になる（K2のレベル書き出しがゲームへ戻すときの変換と同じ向き）。単位はそのまま（1 = 1cm）。
- テクスチャは tkm と同じフォルダの DDS を PNG にして、出力フォルダの textures に置く。
- 当たり判定のモデルは、名前の最後が _COL のファイルにする（Max では隠しておく用）。
"""
import sys, struct
from pathlib import Path
import numpy as np
from PIL import Image

root = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
(out / 'textures').mkdir(exist_ok=True)
F = root / 'Game/Assets/modelData/Floor'
FOREST_SHIFT = (0, 0, 4000)
SKYHILL = (0, 0, 26200)
CANYON = (10000, 1020, 56000)
TUNNEL = (10250, 2125, 54500)
ITEMS = {}
for a in (1, 2, 3, 4):
    ITEMS[f'Forest_A{a}'] = (F / f'GiantForest/GiantForest_Area{a}.tkm', FOREST_SHIFT)
    ITEMS[f'Forest_A{a}_COL'] = (F / f'GiantForest/GiantForest_Area{a}Collision.tkm', FOREST_SHIFT)
ITEMS['Forest_A7'] = (F / 'GiantForest/GiantForest_Area7.tkm', (0, 0, 0))
ITEMS['Forest_A7_COL'] = (F / 'GiantForest/GiantForest_Area7Collision.tkm', (0, 0, 0))
ITEMS['Hill_Terrain'] = (F / 'SkyHillStage/DiscoveryStageTerrain.tkm', SKYHILL)
ITEMS['Hill_Model'] = (F / 'SkyHillStage/DiscoveryStage.tkm', SKYHILL)
ITEMS['Hill_COL'] = (F / 'SkyHillStage/DiscoveryStageCollision.tkm', SKYHILL)
for t in range(28):
    ITEMS[f'Hill_Props{t:02d}'] = (F / f'SkyHillStage/DiscoveryStageProps_{t}.tkm', SKYHILL)
ITEMS['Climb_Terrain'] = (F / 'Climb/HillClimb.tkm', (0, 0, 0))
ITEMS['Climb_Props'] = (F / 'Climb/HillClimbProps.tkm', (0, 0, 0))
ITEMS['Climb_COL'] = (F / 'Climb/HillClimbCollision.tkm', (0, 0, 0))
ITEMS['WarpTunnel'] = (F / 'Warp/WarpTunnel.tkm', TUNNEL)
ITEMS['WarpTunnel_COL'] = (F / 'Warp/WarpTunnelCollision.tkm', TUNNEL)
ITEMS['Canyon_Terrain'] = (F / 'Canyon/CanyonTerrain.tkm', CANYON)
ITEMS['Canyon_Blocks'] = (F / 'Canyon/CanyonBlocks.tkm', CANYON)
ITEMS['Canyon_Props'] = (F / 'Canyon/CanyonProps.tkm', CANYON)
ITEMS['Canyon_COL'] = (F / 'Canyon/CanyonCollision.tkm', CANYON)

def read_tkm(path):
    d = path.read_bytes(); pos = 4; parts = []
    for _ in range(struct.unpack_from('<H', d, 2)[0]):
        nm, nv, isz = struct.unpack_from('<IIB', d, pos); pos += 12
        mats = []
        for m in range(nm):
            tex = []
            for _ in range(5):
                s = struct.unpack_from('<I', d, pos)[0]; pos += 4
                if s: tex.append(d[pos:pos + s].decode('ascii', 'replace')); pos += s + 1
                else: tex.append('')
            mats.append(tex[0])
        v = np.frombuffer(d, '<f4', nv * 14, pos).reshape(nv, 14); pos += nv * 56
        for m in range(nm):
            nt = struct.unpack_from('<I', d, pos)[0]; pos += 4
            ids = np.frombuffer(d, '<u2' if isz == 2 else '<u4', nt * 3, pos).reshape(nt, 3).astype(np.int64) - 1
            pos += nt * 3 * isz
            parts.append((mats[m] or 'none', v, ids))
    assert pos == len(d)
    return parts

done_tex = set()
def texture_png(tkm_dir, name):
    if not name or name == 'none': return None
    stem = Path(name).stem; png = out / 'textures' / (stem + '.png')
    if stem in done_tex or png.exists():
        done_tex.add(stem); return 'textures/' + png.name
    for cand in [tkm_dir / name, tkm_dir / (stem + '.dds'), tkm_dir / (stem + '.DDS')]:
        if cand.exists():
            try:
                Image.open(cand).convert('RGBA').save(png)
                done_tex.add(stem); return 'textures/' + png.name
            except Exception as e:
                print('  texture failed', cand.name, e); return None
    print('  texture missing', name); return None

def export(key):
    path, off = ITEMS[key]
    if not path.exists():
        print('skip (missing)', key); return
    parts = read_tkm(path)
    off = np.array(off, float)
    objp = out / (key + '.obj'); mtlp = out / (key + '.mtl')
    mats = {}
    with open(objp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# AI制作：{path.name} をゲームと同じ位置（ずらし {tuple(off)}）で書き出したもの。Y が上。\n')
        f.write(f'mtllib {mtlp.name}\n')
        base = 1
        for i, (tex, v, ids) in enumerate(parts):
            used, inv = np.unique(ids, return_inverse=True)
            P = v[used, :3] + off; UV = v[used, 6:8]
            f.write(f'o {key}_{i:02d}_{Path(tex).stem}\n')
            f.write(''.join('v %.2f %.2f %.2f\n' % tuple(p) for p in P))
            f.write(''.join('vt %.5f %.5f\n' % (u, 1.0 - w) for u, w in UV))
            mname = Path(tex).stem
            mats[mname] = tex
            f.write(f'usemtl {mname}\n')
            T = inv.reshape(-1, 3) + base
            f.write(''.join('f %d/%d %d/%d %d/%d\n' % (a, a, b, b, c, c) for a, b, c in T))
            base += len(used)
    with open(mtlp, 'w', encoding='utf-8', newline='\n') as f:
        for m, tex in mats.items():
            f.write(f'newmtl {m}\nKd 1 1 1\n')
            png = texture_png(path.parent, tex)
            if png: f.write(f'map_Kd {png}\n')
            f.write('\n')
    print('ok', key, objp.stat().st_size // 1024, 'KB')

keys = sys.argv[3:] or list(ITEMS)
for k in keys: export(k)
