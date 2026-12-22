"""AI制作（12/18）：Max で置ける「小物の部品」（見た目＋簡単な当たり判定）を作る。
python build_props.py <プロジェクトのフォルダ>
出力：
- Game/Assets/modelData/Props/<名前>.tkm        見た目（Y が上、底の真ん中が原点。大きさは素材のまま×100＝cm）
- Game/Assets/modelData/Props/<名前>_COL.tkm    簡単な当たり判定（箱・幹の円柱。草花などぶつからない物は作らない）
- Game/Assets/modelData/Props/ColBox.tkm        手で置く当たり判定の箱（200×200×200、中心が原点）
- StageMax/MaxImport/Props/<名前>.obj / _COL.obj  Max で置く用（見た目と、確認用の判定の形）
素材：Quaternius Stylized Nature MegaKit（Floor/DiscoveryStage/Source/Nature）と、
ByndWalker Lowpoly Goblin Camp（Floor/Canyon/Tools）。どちらも CC0。
"""
import sys, shutil, math
from pathlib import Path
import numpy as np
root = Path(sys.argv[1])
F = root / 'Game/Assets/modelData/Floor'
sys.path.insert(0, str(F / 'SkyHillStage/Tools'))
import build_stage as bs
OUT = root / 'Game/Assets/modelData/Props'; OUT.mkdir(parents=True, exist_ok=True)
MAX = root / 'StageMax/MaxImport/Props'; MAX.mkdir(parents=True, exist_ok=True)
TEXDIR = root / 'StageMax/MaxImport/textures'
NATURE = F / 'DiscoveryStage/Source/Nature'

# 当たり判定の種類：'box'（大きさの85%の箱）、'trunk'（幹の円柱）、'fence'（横長の薄い箱）、None（判定なし）
PROPS = {}
for n in ['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3', 'Pebble_Round_1', 'Pebble_Square_2', 'RockPath_Round_Small_1']:
    PROPS[n] = (NATURE / (n + '.obj'), 'box')
for n in ['CommonTree_1', 'CommonTree_3', 'CommonTree_5', 'TwistedTree_1', 'DeadTree_1', 'Pine_1', 'Pine_5']:
    PROPS[n] = (NATURE / (n + '.obj'), 'trunk')
for n in ['Bush_Common', 'Bush_Common_Flowers', 'Clover_1', 'Fern_1', 'Flower_3_Group', 'Grass_Common_Short',
          'Grass_Common_Tall', 'Grass_Wispy_Short', 'Mushroom_Common', 'Plant_7']:
    PROPS[n] = (NATURE / (n + '.obj'), None)
CAMP = F / 'Canyon/Tools'
for n in ['tent_1', 'tent_3', 'cabbin_2', 'branch_cage']:
    PROPS['Camp_' + n] = (CAMP / (n + '.obj'), 'box')
for n in ['branch_fence_1', 'branch_fence_2']:
    PROPS['Camp_' + n] = (CAMP / (n + '.obj'), 'fence')

def material_map(obj):
    """MTL の map_Kd から、マテリアル → DDS の名前。"""
    m = {}; mtl = obj.with_suffix('.mtl'); cur = None
    if mtl.exists():
        for line in mtl.read_text(errors='replace').splitlines():
            s = line.split(None, 1)
            if not s: continue
            if s[0] == 'newmtl': cur = s[1].strip()
            elif s[0] == 'map_Kd' and cur: m[cur] = Path(s[1].strip().replace('\\', '/')).stem + '.dds'
    return m

def tex_source(dds):
    stem = Path(dds).stem
    alias = {'Leaf_Pine_C': 'Leaves_NormalTree_C', 'byndwalker_base_color': 'GoblinCamp', 'byndwalker_color_palette': 'GoblinCamp'}
    stem = alias.get(stem, stem)
    for d in [F / 'GiantForest', F / 'SkyHillStage', F / 'Canyon']:
        p = d / (stem + '.dds')
        if p.exists(): return stem + '.dds', p
    return None, None

def write_obj(path, groups, mtl_name=None):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# AI制作：build_props.py。Y が上、底の真ん中が原点（Max では Flip ZY-axis で読む）。\n')
        if mtl_name: f.write(f'mtllib {mtl_name}\n')
        base = 1
        for tex, pos, uv, tri in groups:
            f.write(''.join('v %.3f %.3f %.3f\n' % tuple(p) for p in pos))
            f.write(''.join('vt %.5f %.5f\n' % (u, 1.0 - v) for u, v in uv))
            if mtl_name: f.write(f'usemtl {Path(tex).stem}\n')
            f.write(''.join('f %d/%d %d/%d %d/%d\n' % (a + base, a + base, b + base, b + base, c + base, c + base) for a, b, c in tri))
            base += len(pos)

def cylinder(radius, height, seg=12):
    pos = []; tri = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        pos += [(radius * math.cos(a), 0, radius * math.sin(a)), (radius * math.cos(a), height, radius * math.sin(a))]
    pos += [(0, 0, 0), (0, height, 0)]; c0, c1 = 2 * seg, 2 * seg + 1
    for i in range(seg):
        j = (i + 1) % seg
        a0, a1, b0, b1 = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1
        tri += [(a0, b1, b0), (a0, a1, b1), (c1, b1, a1), (c0, a0, b0)]
    pos = np.array(pos, float); tri = np.array(tri)
    # 外向きの面にそろえる（box_mesh と同じ向き：外から見て反時計回り＝ cross((b-a),(c-a)) が外向き）
    A, B, C = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    n = np.cross(B - A, C - A); m = (A + B + C) / 3; out = m - np.array([0, height / 2, 0])
    flip = (n * out).sum(1) < 0
    tri[flip] = tri[flip][:, [0, 2, 1]]
    return pos, np.full((len(pos), 2), 0.5), tri

report = []
for name, (obj, coltype) in PROPS.items():
    if not obj.exists(): print('skip', name); continue
    v = np.array([[float(x) for x in l.split()[1:4]] for l in obj.read_text(errors='replace').splitlines() if l.startswith('v ')])
    native_h = (v[:, 1].max() - v[:, 1].min()) * 100.0     # 素材はメートル → cm
    mm = material_map(obj)
    prop = bs.MultiProp(obj, mm, double_sided=True)
    groups = []
    for tex, pos, uv, tri in prop.transformed((0, 0, 0), native_h, 0.0):
        dds, srcp = tex_source(tex)
        if dds is None: print('  texture missing', name, tex); dds = 'Grass.dds'; srcp = F / 'GiantForest/Grass.dds'
        if not (OUT / dds).exists(): shutil.copyfile(srcp, OUT / dds)
        groups.append((dds, pos, uv, tri))
    bs.export_tkm(OUT / (name + '.tkm'), groups, flat_shading=True)
    with open(MAX / (name + '.mtl'), 'w', encoding='utf-8', newline='\n') as f:
        for dds in sorted({g[0] for g in groups}):
            f.write(f'newmtl {Path(dds).stem}\nKd 1 1 1\nmap_Kd ../textures/{Path(dds).stem}.png\n\n')
            png = TEXDIR / (Path(dds).stem + '.png')
            if not png.exists():
                from PIL import Image
                Image.open(OUT / dds).convert('RGBA').save(png)
    write_obj(MAX / (name + '.obj'), groups, name + '.mtl')
    P = np.concatenate([g[1] for g in groups]); lo, hi = P.min(0), P.max(0)
    col = None
    if coltype == 'box':
        c = (lo + hi) / 2; h = (hi - lo) / 2 * 0.85
        col = bs.box_mesh(c[0] - h[0], 0, c[2] - h[2], c[0] + h[0], hi[1] * 0.9, c[2] + h[2], (0.5, 0.5))
    elif coltype == 'fence':
        c = (lo + hi) / 2; h = (hi - lo) / 2
        d = max(h[2], 15.0) if h[0] >= h[2] else h[2]; w = h[0] if h[0] >= h[2] else max(h[0], 15.0)
        col = bs.box_mesh(c[0] - w, 0, c[2] - d, c[0] + w, hi[1], c[2] + d, (0.5, 0.5))
    elif coltype == 'trunk':
        # 幹（Bark のテクスチャの頂点）の、根もとの少し上（高さ5〜20%）の部分から、真ん中と太さを決める
        bark = np.concatenate([g[1] for g in groups if 'Bark' in g[0]] or [P])
        low = bark[(bark[:, 1] > hi[1] * 0.05) & (bark[:, 1] < hi[1] * 0.2)]
        if len(low) == 0: low = bark
        cxz = low[:, [0, 2]].mean(0)
        r = np.percentile(np.hypot(low[:, 0] - cxz[0], low[:, 2] - cxz[1]), 40)
        pos, uv, tri = cylinder(max(r, 10.0), hi[1] * 0.5)
        pos[:, 0] += cxz[0]; pos[:, 2] += cxz[1]
        col = (pos, uv, tri)
    if col is not None:
        bs.export_tkm(OUT / (name + '_COL.tkm'), [('Grass.dds', *col)])
        write_obj(MAX / (name + '_COL.obj'), [('Grass.dds', *col)])
    report.append((name, round(native_h), coltype))
# 手で置く当たり判定の箱（描かないので、テクスチャは何でもよい。ある物を指しておく）
bs.export_tkm(OUT / 'ColBox.tkm', [('Grass.dds', *bs.box_mesh(-100, -100, -100, 100, 100, 100, (0.5, 0.5)))])
for r in report: print(r)
