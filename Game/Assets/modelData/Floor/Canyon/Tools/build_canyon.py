# 新エリア「崩れる道の谷」（荒野）のモデルと配置を作る。
# 出力：
#   CanyonTerrain.tkm   … 岩の柱（台地）と谷底。地層の縞の色。見た目と当たり判定の両方に使う
#   CanyonBlocks.tkm    … 崩れないレンガのブロックをまとめた1つのモデル（描画を軽くするため）
#   CanyonCollision.tkm … 当たり判定（地形＋崩れないブロックの箱）
#   CanyonStrata.dds    … 色の表（地層の縞・台地の上の砂・谷底）
#   CanyonLayout.h      … ゲーム側へ渡す配置（崩れるブロック・戻り地点・スタート地点）。C++からincludeする
# 座標はすべて「谷の原点」から見た値。ゲーム側でCanyonOffsetだけずらして置く。
import sys, math, random
from pathlib import Path
import numpy as np
from PIL import Image
# 地形の書き出しなどの共通部分は、風見の丘のスクリプト（build_stage.py）を使う。
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'SkyHillStage' / 'Tools'))
sys.path.insert(0, '/home/claude/work/stage')
from build_stage import MeshBuilder, box_mesh, export_tkm, write_dds_mips  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
OUT.mkdir(parents=True, exist_ok=True)
# レンガ1個の形（build_brick_block.py が書き出す BrickBlockMesh.npz）。
BRICK = np.load(Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / 'BrickBlockMesh.npz')
rng = random.Random(11)

# ---------------------------------------------------------------- 色の表（16列×4段）
# 0段目：地層の色　1段目：地層の段差（少し暗い）　2段目：台地の上の砂　3段目：谷底
STRATA = [(214, 110, 64), (232, 140, 80), (190, 84, 62), (160, 70, 78), (124, 62, 96),
          (206, 98, 70), (240, 160, 96), (176, 80, 64), (222, 124, 72), (146, 66, 88)]
SAND = [(224, 170, 106), (212, 158, 98), (230, 180, 116)]
FLOOR = (66, 44, 70)
def cell(col, row):
    return ((col + 0.5) / 16, (row + 0.5) / 4)
img = Image.new('RGBA', (256, 256), (0, 0, 0, 255))
for i, c in enumerate(STRATA):
    img.paste(c + (255,), (i * 16, 0, i * 16 + 16, 64))
    img.paste(tuple(int(v * 0.72) for v in c) + (255,), (i * 16, 64, i * 16 + 16, 128))
for i, c in enumerate(SAND):
    img.paste(c + (255,), (i * 16, 128, i * 16 + 16, 192))
img.paste(FLOOR + (255,), (0, 192, 256, 256))
img.save(OUT / 'CanyonStrata.png')
write_dds_mips(OUT / 'CanyonStrata.dds', img)

# ---------------------------------------------------------------- 地層（すべての柱で高さをそろえる）
FLOOR_Y = -2200.0
TOP_FILLET = 25.0
bands = []           # (上の高さ, 下の高さ, 色の番号)
y = 1700.0; k = 0   # いちばん高い柱（落石の坂の崖、高さ1500）より上から始める
while y > FLOOR_Y:
    h = rng.uniform(90, 200)
    bands.append((y, max(FLOOR_Y, y - h), k % len(STRATA)))
    y -= h; k += 1

# ---------------------------------------------------------------- 岩の柱（台地）
SEG = 96
def outline(rx, rz, seed):
    """角の丸い四角（スーパー楕円）に、少しでこぼこを足した輪郭。角度ごとの (x, z) の向きと半径。"""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    pts = []
    for i in range(SEG):
        a = 2 * math.pi * i / SEG
        c, s = math.cos(a), math.sin(a)
        p = 4.0
        rad = (abs(c / rx) ** p + abs(s / rz) ** p) ** (-1 / p)
        rad *= 1 + 0.025 * math.sin(3 * a + ph[0]) + 0.015 * math.sin(7 * a + ph[1]) + 0.008 * math.sin(13 * a + ph[2])
        pts.append((c * rad, s * rad))
    return np.array(pts)

terrain = MeshBuilder()
def ring_strip(mesh, ring_a, ring_b, uv_a, uv_b):
    """2つの輪（上・下）の間を四角形でつなぐ。外向きが表。"""
    n = len(ring_a)
    pos = np.concatenate([ring_a, ring_b]); uvs = np.array([uv_a] * n + [uv_b] * n)
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [(i, n + j, n + i), (i, j, n + j)]
    mesh.add(pos, uvs, tris)

def mesa(cx, cz, rx, rz, top, seed, walkable=True):
    """台地を1本作る。上面は平ら（砂の色）、縁は少し丸め、側面は地層ごとに少し出っ張りを変える。"""
    base = outline(rx, rz, seed)
    r = random.Random(seed * 7 + 1)
    def ring(factor, yy, wobble=None):
        f = factor if wobble is None else factor * wobble
        pts = base * (f[:, None] if np.ndim(f) else f)
        return np.column_stack([cx + pts[:, 0], np.full(len(pts), yy), cz + pts[:, 1]])
    sand = cell(r.randrange(3), 2)
    # 上面：中心からの扇形
    rim = ring(0.94, top)
    pos = np.vstack([[cx, top, cz], rim]); uvs = np.array([sand] * (SEG + 1))
    tris = [(0, 1 + (i + 1) % SEG, 1 + i) for i in range(SEG)]
    terrain.add(pos, uvs, tris)
    # 縁の丸め
    ring_strip(terrain, ring(0.94, top), ring(0.985, top - 8), sand, sand)
    ring_strip(terrain, ring(0.985, top - 8), ring(1.0, top - TOP_FILLET), sand, sand)
    # 側面：地層ごとの帯。帯ごとに出っ張り（太さの倍率）を変え、帯の境目に小さな段差の面を作る。
    prev_ring = ring(1.0, top - TOP_FILLET); prev_uv = sand
    angles = np.arange(SEG) * 2 * math.pi / SEG
    for (y0, y1, ci) in bands:
        a = min(y0, top - TOP_FILLET); b = y1
        if b >= a: continue
        depth = (top - a) / 2200.0
        bulge = 1.0 + r.uniform(-0.035, 0.045) + 0.06 * depth
        ph = r.uniform(0, 6.28)
        wob = 1 + 0.018 * np.sin(5 * angles + ph)
        upper = ring(bulge, a, wob); lower = ring(bulge, b + 2.0, wob)
        col = cell(ci, 0); dark = cell(ci, 1)
        # 段差の面（上の帯の下端 → この帯の上端）
        ring_strip(terrain, prev_ring, upper, prev_uv if prev_uv == sand else dark, dark)
        ring_strip(terrain, upper, lower, col, col)
        prev_ring = lower; prev_uv = col
        if b <= FLOOR_Y: break
    return dict(cx=cx, cz=cz, rx=rx, rz=rz, top=top, walkable=walkable)

# 歩ける台地（M1〜M4）と、背景の柱。
MESAS = [
    mesa(0, 0, 700, 600, 0.0, 1),         # M1 スタート
    mesa(100, 2600, 650, 650, 0.0, 2),    # M2
    mesa(2900, 2700, 550, 700, 0.0, 3),   # M3
    mesa(2700, 5950, 700, 650, 0.0, 4),   # M4
    mesa(2700, 8200, 500, 450, 0.0, 5),   # M5 動く足場で渡った先
    mesa(1925, 10550, 425, 1750, 1500.0, 6),   # 落石の坂の崖（左側の高い壁）
    mesa(2650, 12750, 1300, 1150, 600.0, 7),   # M6 落石の坂を登りきった広い台地（ゴブリンの拠点。奥にゴール）
]

# ---------------------------------------------------------------- 落石の坂（崖ぞいの一本道）
# 崖（左の高い壁）の右側にくっついた、細い坂道。M5（高さ0）から M6（高さ600）まで登る。
# 断面：内側は崖にめりこませ、外側は谷へ切り立つ。下側は崖へ向かって斜めに戻す（崖から張り出した岩棚に見える）。
SLOPE_Z0, SLOPE_Z1 = 8550.0, 11700.0     # 坂の始まりと終わり（Z）
SLOPE_Y0, SLOPE_Y1 = 0.0, 600.0         # 始まりと終わりの高さ
SLOPE_INNER_X = 2300.0                  # 内側の端（崖の中へ入れておく）
SLOPE_WIDTH = 330.0                     # 崖の面（x=2350）から外側の端までの幅
def slope_height(z):
    t = min(1.0, max(0.0, (z - (SLOPE_Z0 + 150)) / (SLOPE_Z1 - 150 - (SLOPE_Z0 + 150))))
    return SLOPE_Y0 + (SLOPE_Y1 - SLOPE_Y0) * t
def slope_outer_x(z):
    # 外側の端を少しうねらせる（まっすぐな板に見えないように）。
    return 2350.0 + SLOPE_WIDTH + 25.0 * math.sin(z / 260.0) + 12.0 * math.sin(z / 97.0)
def add_quad(mesh, pts, uv, outward):
    pts = np.array(pts, float); tris = []
    for a, b, c in [(0, 1, 2), (0, 2, 3)]:
        nrm = np.cross(pts[b] - pts[a], pts[c] - pts[a])
        tris.append((a, b, c) if np.dot(nrm, outward) >= 0 else (a, c, b))
    mesh.add(pts, np.array([uv] * 4), tris)
SLOPE_STEPS = 60
rock_side = cell(2, 1)   # 側面と下側：暗めの岩の色
for i in range(SLOPE_STEPS):
    za = SLOPE_Z0 + (SLOPE_Z1 - SLOPE_Z0) * i / SLOPE_STEPS
    zb = SLOPE_Z0 + (SLOPE_Z1 - SLOPE_Z0) * (i + 1) / SLOPE_STEPS
    ya, yb = slope_height(za), slope_height(zb)
    oa, ob = slope_outer_x(za), slope_outer_x(zb)
    sand = cell(0, 2)
    # 上面（歩く面）
    add_quad(terrain, [(SLOPE_INNER_X, ya, za), (oa, ya, za), (ob, yb, zb), (SLOPE_INNER_X, yb, zb)], sand, (0, 1, 0))
    # 外側の面（谷側。上の縁を少し丸めるため、8だけ下げた位置から切り立たせる）
    add_quad(terrain, [(oa, ya, za), (ob, yb, zb), (ob - 10, yb - 160, zb), (oa - 10, ya - 160, za)], rock_side, (1, 0, 0))
    # 下側（崖へ斜めに戻る面）
    add_quad(terrain, [(oa - 10, ya - 160, za), (ob - 10, yb - 160, zb), (SLOPE_INNER_X, yb - 420, zb), (SLOPE_INNER_X, ya - 420, za)], rock_side, (0.6, -0.8, 0))
# 坂の両端のふた（始まりはM5に、終わりはM6にめりこむので見えにくいが、すき間をふさぐ）
for z, out in [(SLOPE_Z0, -1), (SLOPE_Z1, 1)]:
    y = slope_height(z); o = slope_outer_x(z)
    add_quad(terrain, [(SLOPE_INNER_X, y, z), (o, y, z), (o - 10, y - 160, z), (SLOPE_INNER_X, y - 420, z)], rock_side, (0, 0, out))

for i, (x, z, r, t) in enumerate([(-1500, 1500, 420, -400), (1600, 600, 380, -250), (-1200, 3800, 460, 200),
                                  (1200, 4300, 380, 320), (4500, 1800, 420, -300), (4300, 5000, 460, 120),
                                  (900, 7300, 520, -500), (3900, 7700, 480, -100), (-700, 6000, 420, -300),
                                  (-2300, 300, 520, 150), (5400, 3600, 500, 250)]):
    mesa(x, z, r * rng.uniform(0.85, 1.1), r * rng.uniform(0.85, 1.1), t, 100 + i, walkable=False)

# 谷底：大きな板（暗い色）。
fl = cell(0, 3)
# 谷底は広めにする（霧で見えなくなるので、端が見えないように）。
# 手前側（Zの負）は、風見の丘の下に入らないよう -2500 まで（霧がかかりはじめる位置）。
terrain.add(*box_mesh(-20000, FLOOR_Y - 50, -2500, 25000, FLOOR_Y, 30000, fl))

# ---------------------------------------------------------------- ブロックの道
# 1文字＝ブロック1個（200×200）。'#'＝崩れない、'C'＝崩れる、'.'＝なし。
# 行は奥（Z+）へ、列は右（X+）へ並ぶ。origin＝左下（最初の行・最初の列）のブロックの中心。
BLOCK = 200.0
BRIDGES = [
    dict(origin=(-200, 700), rows=[      # 1本目：M1 → M2（まっすぐ、途中から崩れる）
        "###",
        "#C#",
        "CCC",
        "C.C",
        "CCC",
        "#C#",
        "###"]),
    dict(origin=(700, 2400), rows=[      # 2本目：M2 → M3（横へ長い、ほとんど崩れる。SPEEDの出番）
        "CCCCCCC##",
        "C.CC.CC##",
        "CCCCCCC##"]),
    dict(origin=(2200, 3400), rows=[     # 3本目：M3 → M4（ジグザグ）
        "..###",
        "..#C.",
        "..CC.",
        ".CC..",
        "CC...",
        "C#...",
        "CCC..",
        "..CC.",
        "..#C#",
        "..###"]),
]
blocks_mesh = MeshBuilder()
collision = MeshBuilder()
crumbling = []
bp, bu, bt = BRICK['p'], BRICK['u'], BRICK['t']
for br in BRIDGES:
    ox, oz = br['origin']
    for ri, row in enumerate(br['rows']):
        for ci, ch in enumerate(row):
            x = ox + ci * BLOCK; z = oz + ri * BLOCK
            if ch == '#':
                blocks_mesh.add(bp + np.array([x, 0.0, z]), bu, bt)
                collision.add(*box_mesh(x - 100, -200, z - 100, x + 100, 0, z + 100, cell(0, 3)))
            elif ch == 'C':
                crumbling.append((x, 0.0, z))

# 当たり判定：地形はそのまま使う（見た目と同じ形）。

# ---------------------------------------------------------------- 荒野の小物と、ゴブリンの拠点（12/16 追加）
# 素材：Quaternius Stylized Nature MegaKit（枯れ木・岩・小石・枯れ草・ねじれた木）と、
#       Medieval Village MegaKit / Fantasy Props MegaKit（樽・木箱・旗・たいまつ・荷車・柵・角材・床板・壁・屋根）。
# 色：岩と小石は谷の色に合う赤茶（CanyonRock.dds）、草は枯れ草の色（CanyonDryGrass.dds）。どちらも1色の小さな画像。
import build_stage as bs
QUAT = Path('/home/claude/work/quat'); VILLAGE = Path('/home/claude/work/build2/obj')
for name, col in [('CanyonRock', (168, 96, 70)), ('CanyonDryGrass', (196, 168, 104))]:
    write_dds_mips(OUT / (name + '.dds'), Image.new('RGBA', (256, 256), col + (255,)))
NATURE_MAP = {
    'DeadTree_1': {'Bark_DeadTree': 'Q_BarkDead.png'}, 'DeadTree_2': {'Bark_DeadTree': 'Q_BarkDead.png'},
    'DeadTree_3': {'Bark_DeadTree': 'Q_BarkDead.png'}, 'DeadTree_4': {'Bark_DeadTree': 'Q_BarkDead.png'},
    'TwistedTree_1': {'Bark_TwistedTree': 'Q_BarkTwisted.png', 'Leaves_TwistedTree': 'Q_LeavesAutumn.png'},
    'Rock_Medium_1': {'Rocks': 'CanyonRock.dds'}, 'Rock_Medium_2': {'Rocks': 'CanyonRock.dds'}, 'Rock_Medium_3': {'Rocks': 'CanyonRock.dds'},
    'Pebble_Round_2': {'PathRocks': 'CanyonRock.dds'}, 'Pebble_Round_3': {'PathRocks': 'CanyonRock.dds'},
    'Pebble_Square_1': {'PathRocks': 'CanyonRock.dds'}, 'Pebble_Square_3': {'PathRocks': 'CanyonRock.dds'},
    'Grass_Wispy_Short': {'Grass': 'CanyonDryGrass.dds'}, 'Grass_Wispy_Tall': {'Grass': 'CanyonDryGrass.dds'},
}
VILLAGE_MAP = dict(bs.BUILD_MATERIALS); VILLAGE_MAP['MI_WoodTrim_Wear'] = 'B_WoodTrim.png'; VILLAGE_MAP['MI_RoundTiles'] = 'B_RoundTiles.png'
_props = {}
def _prop(name):
    if name not in _props:
        if name in NATURE_MAP:
            _props[name] = bs.MultiProp(QUAT / (name + '.obj'), NATURE_MAP[name], double_sided=('Grass' in name or 'Twisted' in name))
        else:
            _props[name] = bs.MultiProp(VILLAGE / (name + '.obj'), VILLAGE_MAP, double_sided=('Banner' in name))
    return _props[name]
deco = {}
def put(name, x, y, z, h, ang, scale=None):
    for tex, pos, uv, tri in _prop(name).transformed((x, y, z), h, ang, scale):
        deco.setdefault(tex, MeshBuilder()).add(pos, uv, tri)
bs.BUILD_MATERIALS.setdefault('MI_RoundTiles', 'B_RoundTiles.png')   # 小屋の屋根（丸瓦）
sb = bs.StructureBuilder(VILLAGE)

# 置いてはいけない場所（道の上）：ブロック・動く足場・強い風の道・落石の坂の道のまわり。
keepout = []
for br in BRIDGES:
    ox, oz = br['origin']
    for ri, row in enumerate(br['rows']):
        for ci, ch in enumerate(row):
            if ch != '.':
                keepout.append((ox + ci * BLOCK, oz + ri * BLOCK, 260.0))
keepout += [(2700, 6800 + 100 * k, 260.0) for k in range(9)]             # 動く足場
def free(x, z):
    return all((x - kx) ** 2 + (z - kz) ** 2 > kr * kr for kx, kz, kr in keepout)

def rim_points(m, count, rmin, rmax, seed):
    """台地の上面の、縁に近い帯（半径の割合 rmin〜rmax）から、道の上を避けて点を選ぶ。"""
    r = random.Random(seed); pts = []
    tries = 0
    while len(pts) < count and tries < count * 40:
        tries += 1
        a = r.uniform(0, 2 * math.pi); f = r.uniform(rmin, rmax)
        c, s_ = math.cos(a), math.sin(a)
        rad = (abs(c / m['rx']) ** 4 + abs(s_ / m['rz']) ** 4) ** (-1 / 4) * f
        x, z = m['cx'] + c * rad, m['cz'] + s_ * rad
        if free(x, z) and all((x - px) ** 2 + (z - pz) ** 2 > 90 ** 2 for px, pz in pts):
            pts.append((x, z))
    return pts

for i, m in enumerate(MESAS):
    if i == 6:
        continue                       # 拠点（M6）はあとで別に飾る
    r = random.Random(1000 + i)
    walk = m['walkable']
    # 枯れ木（歩ける台地は縁に1〜2本、背景の柱は大きめに1〜2本。シルエットで荒野らしさを出す）
    for (x, z) in rim_points(m, r.randint(1, 2), 0.72, 0.88, 1100 + i):
        put(r.choice(['DeadTree_1', 'DeadTree_2', 'DeadTree_3', 'DeadTree_4']), x, m['top'] - 6, z,
            r.uniform(380, 520) if walk else r.uniform(500, 750), r.uniform(0, 6.28))
    # 岩（大きめ）
    for (x, z) in rim_points(m, r.randint(2, 3) if walk else 2, 0.78, 0.93, 1200 + i):
        put(r.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, m['top'] - 15, z, r.uniform(90, 170), r.uniform(0, 6.28))
    if not walk:
        continue
    # 小石と枯れ草（歩ける台地だけ。小さいので道の近くでもじゃまにならないが、縁寄りに置く）
    for (x, z) in rim_points(m, r.randint(4, 6), 0.55, 0.9, 1300 + i):
        put(r.choice(['Pebble_Round_2', 'Pebble_Round_3', 'Pebble_Square_1', 'Pebble_Square_3']), x, m['top'] - 3, z, r.uniform(18, 34), r.uniform(0, 6.28))
    for (x, z) in rim_points(m, r.randint(6, 9), 0.6, 0.95, 1400 + i):
        put(r.choice(['Grass_Wispy_Short', 'Grass_Wispy_Tall']), x, m['top'] - 2, z, r.uniform(35, 70), r.uniform(0, 6.28))

# 落石の坂：崖側の端に小石と枯れ草を少し
for k in range(10):
    z = SLOPE_Z0 + 300 + k * 280 + random.uniform(-60, 60)
    y = slope_height(z)
    put(random.choice(['Grass_Wispy_Short', 'Pebble_Round_2', 'Pebble_Square_1']), 2385, y - 2, z, random.uniform(25, 50), random.uniform(0, 6.28))

# ----- ゴブリンの拠点（M6：中心 (2650, 12750)、上面600） -----
CAMP_Y = 600.0
camp_col = MeshBuilder()
def col_box(x0, y0, z0, x1, y1, z1):
    camp_col.add(*box_mesh(x0, y0, z0, x1, y1, z1, cell(0, 3)))

def watchtower(cx, cz, height=300.0, size=260.0):
    """見張り台：角材の柱4本と、床板の台。上にアーチャーが乗る。"""
    h = size / 2
    for dx in (-h + 20, h - 20):
        for dz in (-h + 20, h - 20):
            sb.put('Prop_Support', (cx + dx - 18, CAMP_Y, cz + dz - 18, cx + dx + 18, CAMP_Y + height, cz + dz + 18), 0)
    sb.tiles('Floor_WoodDark', cx - h, cx + h, cz - h, cz + h, CAMP_Y + height + 20, tile=130.0, thickness=20.0)
    for dx in (-h, h):   # 手すり代わりの柵（左右）
        sb.put('Prop_WoodenFence_Single', (cx + dx - 8, CAMP_Y + height + 20, cz - h, cx + dx + 8, CAMP_Y + height + 90, cz + h), 1)
    col_box(cx - h, CAMP_Y + height, cz - h, cx + h, CAMP_Y + height + 20, cz + h)
    for dx in (-h + 20, h - 20):
        for dz in (-h + 20, h - 20):
            col_box(cx + dx - 18, CAMP_Y, cz + dz - 18, cx + dx + 18, CAMP_Y + height, cz + dz + 18)
    # 登るための木箱の段（手前に2段）
    put('Crate_Wooden', cx, CAMP_Y, cz - h - 60, 100, 0.0)
    col_box(cx - 50, CAMP_Y, cz - h - 110, cx + 50, CAMP_Y + 100, cz - h - 10)
    put('Crate_Wooden', cx + 100, CAMP_Y, cz - h - 60, 190, 0.0, scale=(100, 190, 100))
    col_box(cx + 50, CAMP_Y, cz - h - 110, cx + 150, CAMP_Y + 190, cz - h - 10)

def hut(cx, cz, w=420.0, d=360.0, wall_h=230.0):
    """小屋：でこぼこのレンガの壁4枚と、丸瓦の屋根。"""
    x0, x1, z0, z1 = cx - w / 2, cx + w / 2, cz - d / 2, cz + d / 2
    t = 24.0
    sb.put('Wall_UnevenBrick_Door_Round', (x0, CAMP_Y, z0, x1, CAMP_Y + wall_h, z0 + t), 0)
    sb.put('Wall_UnevenBrick_Straight', (x0, CAMP_Y, z1 - t, x1, CAMP_Y + wall_h, z1), 2)
    sb.put('Wall_UnevenBrick_Window_Wide_Round', (x0, CAMP_Y, z0, x0 + t, CAMP_Y + wall_h, z1), 1)
    sb.put('Wall_UnevenBrick_Straight', (x1 - t, CAMP_Y, z0, x1, CAMP_Y + wall_h, z1), 3)
    sb.put('Roof_RoundTiles_6x6', (x0 - 30, CAMP_Y + wall_h - 10, z0 - 30, x1 + 30, CAMP_Y + wall_h + 190, z1 + 30), 0)
    col_box(x0, CAMP_Y, z0, x1, CAMP_Y + wall_h + 120, z1)

watchtower(1950, 13450)
watchtower(3450, 13350)
# 小屋の代わりに、ゴブリンの野営地の素材のテントと小屋（ByndWalker - Lowpoly Goblin Camp。無料版はCC0）。
# 木や枝や布で組んだ粗末な見た目。モデルはメートル単位なので、高さを決めて拡大する。
GOBLIN = HERE   # OBJ（tent_1 など）と色の表（byndwalker_base_color.png → GoblinCamp.dds）は Tools に置いてある
GOBLIN_MAP = {'byndwalker_color_palette': 'GoblinCamp.dds'}
write_dds_mips(OUT / 'GoblinCamp.dds', Image.open(GOBLIN / 'byndwalker_base_color.png').convert('RGBA'))
_gprops = {}
def gput(name, x, z, h, ang, y=CAMP_Y):
    if name not in _gprops:
        _gprops[name] = bs.MultiProp(GOBLIN / (name + '.obj'), GOBLIN_MAP, double_sided=True)
    for tex, pos, uv, tri in _gprops[name].transformed((x, y, z), h, ang):
        deco.setdefault(tex, MeshBuilder()).add(pos, uv, tri)
def tent(name, cx, cz, h, ang, half):
    gput(name, cx, cz, h, ang)
    col_box(cx - half, CAMP_Y, cz - half, cx + half, CAMP_Y + h * 0.8, cz + half)
tent('cabbin_2', 2050, 12500, 430, 0.35, 230)      # 枝と板で組んだ、わら屋根の小屋
tent('tent_1', 3350, 12300, 400, 2.6, 190)         # 丸いわら葺きのテント
tent('tent_3', 2950, 13250, 330, 1.2, 170)         # 布の三角テント
tent('tent_3', 1700, 12950, 300, -0.6, 150)
# 枝の檻（つかまった鳥が入っているイメージ。中は空）
gput('branch_cage', 2350, 13250, 300, 0.4)
col_box(2230, CAMP_Y, 13130, 2470, CAMP_Y + 300, 13370)
# 樽と木箱の山
for (x, z, n) in [(2450, 12150, 3), (2950, 12050, 2), (3050, 13650, 4), (2250, 13700, 3)]:
    for k in range(n):
        a = k * 2.1
        kind = 'Barrel' if k % 2 == 0 else 'Crate_Wooden'
        px, pz = x + 70 * math.cos(a), z + 70 * math.sin(a)
        put(kind, px, CAMP_Y, pz, 95 if kind == 'Barrel' else 90, a)
    col_box(x - 110, CAMP_Y, z - 110, x + 110, CAMP_Y + 95, z + 110)
# 荷車
put('Prop_Wagon', 3500, CAMP_Y, 12900, 210, 1.2)
col_box(3350, CAMP_Y, 12780, 3650, CAMP_Y + 150, 13020)
# 旗（入口の左右と、見張り台の横）と、たいまつ
# 旗は、布の部分が別のモデルで柱だけだと絞首台のように見えたので、置かないことにした（12/16）。
for (x, z) in [(2450, 11780), (2850, 11780), (2650, 13850)]:
    put('Torch_Metal', x, CAMP_Y, z, 150, 0.0)
# 入口の両側の柵
# 枝の柵（ゴブリンの野営地の素材）。入口の左右に、少しずつ向きを変えて並べる。
for k in range(3):
    gput(['branch_fence_1', 'branch_fence_2'][k % 2], 1700 + k * 240, 11720, 150, random.uniform(-0.15, 0.15))
    gput(['branch_fence_2', 'branch_fence_1'][k % 2], 3150 + k * 240, 11720, 150, math.pi + random.uniform(-0.15, 0.15))
col_box(1550, CAMP_Y, 11690, 2270, CAMP_Y + 120, 11740)
col_box(3080, CAMP_Y, 11690, 3800, CAMP_Y + 120, 11740)
# 拠点のまわりの枯れ木・岩・枯れ草
for (x, z, kind, h) in [(1500, 12100, 'DeadTree_3', 520), (3850, 12000, 'DeadTree_1', 480), (2650, 13950, 'TwistedTree_1', 560),
                        (1550, 13800, 'Rock_Medium_2', 160), (3800, 13700, 'Rock_Medium_1', 150)]:
    put(kind, x, CAMP_Y - 6, z, h, random.uniform(0, 6.28))
for k in range(16):
    a = random.uniform(0, 6.28); f = random.uniform(0.6, 0.92)
    x = 2650 + math.cos(a) * 1300 * f; z = 12750 + math.sin(a) * 1150 * f
    put(random.choice(['Grass_Wispy_Short', 'Grass_Wispy_Tall', 'Pebble_Round_3']), x, CAMP_Y - 2, z, random.uniform(30, 60), random.uniform(0, 6.28))

prop_groups = [(t, *m.arrays()) for t, m in sorted(deco.items())] + [(t, *m.arrays()) for t, m in sorted(sb.meshes.items())]
info_p = export_tkm(OUT / 'CanyonProps.tkm', prop_groups, flat_shading=True)
print('props', info_p, sorted(set(t for t, *_ in prop_groups)))
collision.add(*camp_col.arrays())
import pickle; pickle.dump(prop_groups, open(OUT / 'props_groups.pkl', 'wb'))

tp, tu, tt = terrain.arrays()
collision.add(tp, tu, tt)

info_t = export_tkm(OUT / 'CanyonTerrain.tkm', [('CanyonStrata.dds', tp, tu, tt)], flat_shading=False)
info_b = export_tkm(OUT / 'CanyonBlocks.tkm', [('BrickBlock.dds', *blocks_mesh.arrays())], flat_shading=True)
cp, cu, ct = collision.arrays()
info_c = export_tkm(OUT / 'CanyonCollision.tkm', [('CanyonStrata.dds', cp, cu, ct)])

# ---------------------------------------------------------------- ギミックの配置
# 強い風：範囲（中心・半分の大きさ）と、吹く向き（水平）と強さ（1秒あたりに押す距離）。
WINDS = [dict(center=(0, 150, 1300), half=(450, 300, 600), dir=(1, 0, 0), strength=380.0, phase=0.0)]
# 落ちてくる岩：地面の位置と、最初の待ち時間（ずらして、同時に落ちないようにする）。
ROCKS = [((2800, 0, 2450), 0.0), ((3080, 0, 2800), 1.3), ((2750, 0, 3120), 2.6)]
# 落石の坂：上から順に落ちてくる（上の岩ほど早く落ちはじめ、落ちる波が坂を下ってくる）。
SLOPE_ROCK_Z = [11200, 10650, 10100, 9550, 9000]
ROCKS += [((2510, round(slope_height(z), 1), z), 0.5 + 0.55 * k) for k, z in enumerate(SLOPE_ROCK_Z)]
# 行き来する足場：2点（上面の中心）と、片道にかける時間（秒）。
PLATFORMS = [((2700, 0, 6800), (2700, 0, 7600), 2.4)]

# ---------------------------------------------------------------- 落ちてくる岩と、落ちる場所の印のモデル
def load_obj(path):
    v = []; f = []
    for l in open(path):
        if l.startswith('v '): v.append(list(map(float, l.split()[1:4])))
        elif l.startswith('f '):
            ids = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]
            f += [(ids[0], ids[i], ids[i + 1]) for i in range(1, len(ids) - 1)]
    return np.array(v), np.array(f)
rv, rf = load_obj(HERE / 'Rock_Medium_1.obj' if (HERE / 'Rock_Medium_1.obj').exists() else '/home/claude/work/quat/Rock_Medium_1.obj')
lo, hi = rv.min(0), rv.max(0)
# 岩：底の中心を原点に、高さ160へ拡大する（Quaternius Stylized Nature MegaKit の Rock_Medium_1）。
rv = (rv - np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])) * (160.0 / (hi[1] - lo[1]))
export_tkm(OUT / 'FallingRock.tkm', [('CanyonStrata.dds', rv, np.tile(cell(2, 0), (len(rv), 1)), rf)], flat_shading=True)
# 印：地面に置く平らな円（半径1。ゲーム側で大きさを変える）。谷底と同じ暗い色。
n = 32
disc_p = np.array([[0, 0, 0]] + [[math.cos(2 * math.pi * i / n), 0, math.sin(2 * math.pi * i / n)] for i in range(n)], float)
disc_t = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
export_tkm(OUT / 'RockWarning.tkm', [('CanyonStrata.dds', disc_p, np.tile(cell(0, 3), (n + 1, 1)), disc_t)], flat_shading=True)

# ---------------------------------------------------------------- ゲーム側へ渡す配置（C++のヘッダー）
RETURN = [(0, 0, -250), (100, 0, 2600), (2900, 0, 2700), (2700, 0, 5950), (2700, 0, 8200),
          (2510, round(slope_height(9820), 1), 9820), (2650, 600, 12100)]
START = (0, 0, -300)
def v3(p):
    return f'Vector3({p[0]:.1f}f, {p[1]:.1f}f, {p[2]:.1f}f)'
lines = ['#pragma once',
         '// 自動生成：Assets/modelData/Floor/Canyon/Tools/build_canyon.py が書き出す。手で書きかえないこと。',
         '// 新エリア「崩れる道の谷」の配置。座標は谷の原点から見た値（Stage.cppのCanyonOffsetを足して使う）。',
         'namespace CanyonLayout',
         '{',
         '    // 崩れるブロックの上面の中心。',
         f'    const Vector3 CrumblingBlocks[] = {{']
lines += [f'        {v3(p)},' for p in crumbling]
lines += ['    };',
          f'    constexpr int CrumblingBlockCount = {len(crumbling)};',
          '    // 落ちたときに戻る地点（台地の上。進む順）。',
          '    const Vector3 ReturnPoints[] = {']
lines += [f'        {v3(p)},' for p in RETURN]
lines += ['    };',
          f'    constexpr int ReturnPointCount = {len(RETURN)};',
          '    // 強い風の範囲。',
          '    struct Wind { Vector3 center; Vector3 halfSize; Vector3 direction; float strength; float phase; };',
          '    const Wind Winds[] = {']
lines += [f"        {{ {v3(w['center'])}, {v3(w['half'])}, {v3(w['dir'])}, {w['strength']:.1f}f, {w['phase']:.1f}f }}," for w in WINDS]
lines += ['    };',
          '    // 落ちてくる岩（地面の位置、最初の待ち時間）。',
          '    struct Rock { Vector3 groundPosition; float startDelay; };',
          '    const Rock Rocks[] = {']
lines += [f'        {{ {v3(p)}, {d:.1f}f }},' for p, d in ROCKS]
lines += ['    };',
          '    // 行き来する足場（2点の上面の中心、片道の時間）。',
          '    struct Platform { Vector3 pointA; Vector3 pointB; float travelTime; };',
          '    const Platform Platforms[] = {']
lines += [f'        {{ {v3(a)}, {v3(b)}, {t:.1f}f }},' for a, b, t in PLATFORMS]
lines += ['    };',
          '    // 試すときのスタート地点。',
          f'    const Vector3 StartPosition = {v3(START)};',
          '}', '']
(OUT / 'CanyonLayout.h').write_text('﻿' + '\r\n'.join(lines), encoding='utf-8')
np.savez(OUT / 'preview.npz', tp=tp, tu=tu, tt=tt, bp=blocks_mesh.arrays()[0], bt=blocks_mesh.arrays()[2])
print('terrain', info_t, 'blocks', info_b, 'collision', info_c, 'crumbling', len(crumbling))
