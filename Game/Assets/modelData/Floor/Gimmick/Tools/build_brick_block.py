# 崩れるブロック（レンガ）のモデルを作る。
# 幅200×奥行き200×高さ200の立方体。原点＝上面の中心（ゲーム側のCrumblingFloorと同じ基準）。
# 中心に暗い色の「目地（モルタル）」の箱を置き、そのまわりに角を少し落としたレンガを1個ずつ積む。
# レンガは段ごとに半分ずらして積み（長手積み）、角は段ごとに交互に組む。色は暖かい赤茶を5色から選ぶ。
import sys, math, random
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from PIL import Image
sys.path.insert(0, '/home/claude/work/stage')
from build_stage import MeshBuilder, box_mesh, export_tkm, write_dds_mips  # noqa: E402

OUT = Path(__file__).parent / 'out'; OUT.mkdir(exist_ok=True)
HALF = 100.0; HEIGHT = 200.0
ROWS = 5                      # 横の段の数（1段の高さ40）
DEPTH = 26.0                  # レンガの奥行き（外側の面から内側へ）
GAP = 2.2                     # 目地の幅の半分（レンガを各辺この分だけ小さくする）
BEVEL = 3.5                   # レンガの角を落とす大きさ
TEX = 'BrickBlock.dds'

# パレット：4×4マス。0〜4＝レンガ、5〜6＝上面の明るめのレンガ、7＝目地。
COLORS = [(178, 88, 58), (192, 102, 64), (162, 78, 54), (204, 118, 76), (150, 72, 52),
          (214, 132, 86), (198, 112, 70), (86, 64, 56)]
def uv(i):
    return ((i % 4 + 0.5) / 4, (i // 4 + 0.5) / 4)

rng = random.Random(7)
mesh = MeshBuilder()

def brick(x0, y0, z0, x1, y1, z1, color):
    """角を落とした箱（凸包）。目地の分だけ小さくしてから作る。"""
    x0 += GAP; y0 += GAP; z0 += GAP; x1 -= GAP; y1 -= GAP; z1 -= GAP
    b = min(BEVEL, (x1 - x0) / 3, (y1 - y0) / 3, (z1 - z0) / 3)
    pts = []
    for x in (x0, x1):
        for y in (y0, y1):
            for z in (z0, z1):
                sx = 1 if x == x0 else -1; sy = 1 if y == y0 else -1; sz = 1 if z == z0 else -1
                pts += [(x + sx * b, y, z), (x, y + sy * b, z), (x, y, z + sz * b)]
    pts = np.array(pts)
    hull = ConvexHull(pts); c = pts.mean(0); tris = []
    for s in hull.simplices:
        a, bb, cc = pts[s]
        n = np.cross(bb - a, cc - a)
        # 外向きが表（box_meshと同じ向き）
        tris.append(tuple(s) if np.dot(n, a - c) > 0 else (s[0], s[2], s[1]))
    used = sorted({i for t in tris for i in t}); remap = {o: k for k, o in enumerate(used)}
    mesh.add(pts[used], np.tile(uv(color), (len(used), 1)), [tuple(remap[i] for i in t) for t in tris])

def split(a, b, length, offset):
    """a〜bを長さlengthのレンガに分ける。offsetだけずらして始める（端は短いレンガになる）。"""
    cuts = [a]; x = a + offset
    while x < b - 8:
        if x > a + 8: cuts.append(x)
        x += length
    cuts.append(b)
    return list(zip(cuts[:-1], cuts[1:]))

def pick():
    return rng.randrange(5)

# 中の目地の箱（レンガのすき間から見える暗い色）。
# レンガの外側の面より十分内側に置く（外側に近いと、少し引っこんだレンガの前に目地の面が出てしまう）。
core = HALF - DEPTH + 6
mesh.add(*box_mesh(-core, -HEIGHT + 20, -core, core, -20, core, uv(7)))

row_h = HEIGHT / ROWS
L = 66.7
for r in range(ROWS):
    y0 = -HEIGHT + r * row_h; y1 = y0 + row_h
    zfull = (r % 2 == 0)     # 偶数段は前後（Z）の面が角まで、奇数段は左右（X）の面が角まで
    off = L / 2 if r % 2 else L
    for sign in (-1, 1):
        # 前後の面（z = ±HALF）
        xa, xb = (-HALF, HALF) if zfull else (-HALF + DEPTH, HALF - DEPTH)
        for a, b in split(xa, xb, L, off):
            jitter = rng.uniform(-1.2, 1.2)
            zo = sign * (HALF + jitter); zi = sign * (HALF - DEPTH)
            brick(a, y0, min(zo, zi), b, y1, max(zo, zi), pick())
        # 左右の面（x = ±HALF）
        za, zb = (-HALF + DEPTH, HALF - DEPTH) if zfull else (-HALF, HALF)
        for a, b in split(za, zb, L, off + 20):
            jitter = rng.uniform(-1.2, 1.2)
            xo = sign * (HALF + jitter); xi = sign * (HALF - DEPTH)
            brick(min(xo, xi), y0, a, max(xo, xi), y1, b, pick())

# 上面と下面：外周のレンガの内側を、細長いレンガで敷きつめる（上面は明るめの色）。
inner = HALF - DEPTH
for top in (True, False):
    y1 = 0.0 if top else -HEIGHT + 16; y0 = y1 - 16
    if top: y1 += rng.uniform(0, 0.6)
    n = 4; w = 2 * inner / n
    for i in range(n):
        za = -inner + i * w
        for a, b in split(-inner, inner, 46.0, 23.0 if i % 2 else 46.0):
            brick(a, y0, za, b, y1 + (rng.uniform(-0.8, 0.8) if top else 0), za + w,
                  rng.choice([5, 6, 1, 3]) if top else pick())
    # 外周のレンガの上面（=側面のいちばん上の段の天面）も上面の一部として見える。

p, u, t = mesh.arrays()
info = export_tkm(OUT / 'BrickBlock.tkm', [(TEX, p, u, t)], flat_shading=True)
print('vertices', info, 'tris', len(t))

# 当たり判定：同じ大きさの箱。
c = MeshBuilder(); c.add(*box_mesh(-HALF, -HEIGHT, -HALF, HALF, 0, HALF, uv(7)))
export_tkm(OUT / 'BrickBlockCollision.tkm', [(TEX, *c.arrays())])

# パレット画像（256×256、1マス64）。ミップマップ付きで書き出す。
img = Image.new('RGBA', (256, 256), (0, 0, 0, 255))
for i, col in enumerate(COLORS):
    img.paste(col + (255,), ((i % 4) * 64, (i // 4) * 64, (i % 4) * 64 + 64, (i // 4) * 64 + 64))
img.save(OUT / 'BrickBlock.png')
write_dds_mips(OUT / TEX, img)
np.savez(OUT / 'mesh.npz', p=p, u=u, t=t)
# 谷のスクリプト（build_canyon.py）が使う、レンガ1個の形。
np.savez(OUT.parent / 'Tools' / 'BrickBlockMesh.npz', p=p, u=u, t=t) if (OUT.parent / 'Tools').exists() else None
