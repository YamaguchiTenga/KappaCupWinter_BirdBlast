"""新しいステージ「風見の丘と古い見張り塔」の生成スクリプト（AI制作）。Python + numpyだけで動く。

カービィのディスカバリーを参考に「カメラを先に決め、カメラに映る範囲だけを遊べる場所にする」作り方。
  ・エリアごとにカメラの向き（どちらから撮るか）を決める。
  ・地形は「ジオラマ」：カメラがいる側は崖で下がり、奥と遠い左右だけが高くなる。
    だからカメラと鳥の間に地形が入らない。
  ・歩ける範囲は見えない壁で囲む。壁は崖の縁にあるので、プレイヤーには見えない。
  ・小物（木・草・岩）は、置いたあとにカメラと鳥の間に入っていないかを調べ、入ったものは置かない。

使い方:
    python build_stage2.py <Nature MegaKitのフォルダ> <出力フォルダ> <建物の素材フォルダ(obj/ と tex/)>

ゲーム座標: Yが高さ。前のステージの部品（モデルの書き出し・素材の読み込み）は build_stage.py を使う。
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import build_stage as bs  # noqa: E402
from build_stage import MeshBuilder, box_mesh, export_tkm, read_tkm, StructureBuilder, MultiProp  # noqa: E402

# ---------------------------------------------------------------------------
# 0. 建物の素材の追加（村の家・屋根）
# ---------------------------------------------------------------------------
bs.BUILD_MATERIALS.update({'MI_RoundTiles': 'B_RoundTiles.png', 'MI_Brick': 'B_Brick.png',
                           'MI_WoodTrim_Wear': 'B_WoodTrim.png', 'MI_MetalOrnaments': 'B_Metal.png'})
bs.BUILD_TEXTURES.update({'B_RoundTiles.png': ('T_RoundTiles_BaseColor.png', 1024),
                          'B_Brick.png': ('T_Brick_BaseColor.png', 1024)})

# ---------------------------------------------------------------------------
# 1. レイアウト
# ---------------------------------------------------------------------------
# カメラの向き：floorの'cam'に「床からカメラへ向かう水平な向き」を入れる。
#   (0,-1)=カメラは手前(-Z)にいる。'orbit'=周りから回り込む（全方向が手前）。'island'=空に浮く島（全方向が手前）。
# 'rise'：カメラの反対側（奥・遠い左右）の崖の高さ。
H_VILLAGE = 420.0     # 村と塔の庭の高さ
H_SKY = 1020.0        # 空の庭（最後の闘技場）の高さ＝塔の屋上

FLOORS = [
    # A1 はじまりの草原（後ろから）
    dict(kind='ellipse', name='start', center=(0, 0, 0), rx=800, rz=650, cam=(0, -1), rise=850),
    dict(kind='path', name='p1', points=[(0, 0, 400), (0, 0, 3400)], w=700, cam=(0, -1), rise=850),
    dict(kind='ellipse', name='meadow', center=(0, 0, 2050), rx=1000, rz=700, cam=(0, -1), rise=850),
    # A2 段々の坂（手前から横に見る。左から右へ進む）。段は箱（TERRACES）で作る
    # 長方形の床（角が丸くならないので、村の広場との境目にすき間ができない）
    dict(kind='rect', name='terrace', box=(-350, 4790, 2900, 3900), y=0, cam=(0, -1), rise=700),
    # A3 村の広場（後ろから。戦闘）
    dict(kind='ellipse', name='village', center=(5700, H_VILLAGE, 3700), rx=1100, rz=1000, cam=(0, -1), rise=300),
    # A4 谷の橋（右から横に見る。左から右へ進む）
    dict(kind='path', name='bridge_in', points=[(5700, H_VILLAGE, 4600), (5700, H_VILLAGE, 5750)], w=600, cam=(1, 0), rise=800),
    dict(kind='path', name='bridge_out', points=[(5700, H_VILLAGE, 6650), (5700, H_VILLAGE, 7750)], w=600, cam=(1, 0), rise=800),
    # A5 見張り塔の庭（回り込み）
    dict(kind='ellipse', name='yard', center=(5700, H_VILLAGE, 8900), rx=1250, rz=1150, cam='orbit', rise=0),
    # A6 空の庭（後ろから。最後の戦闘）
    dict(kind='ellipse', name='sky', center=(5700, H_SKY, 11950), rx=1300, rz=1150, cam='island', rise=0),
]
WALKABLE = FLOORS

# 段々の坂の段：(x0, x1, z0, z1, 上面の高さ, 種類)。ジャンプで届くのは約83なので、差は70。
TERRACES = [
    (1300, 1500, 3150, 3650, 70, 'step'),
    (1500, 2500, 2880, 3920, 140, 'tier'),
    (2300, 2500, 3150, 3650, 210, 'step'),
    (2500, 3500, 2880, 3920, 280, 'tier'),
    (3300, 3500, 3150, 3650, 350, 'step'),
    (3500, 4850, 2880, 3920, 420, 'tier'),
]
# 村の見張り台（アーチャーが乗る）と、登る段差
LEDGES = [
    dict(name='deck_l', box=(4750, 5250, 4250, 4560), top=H_VILLAGE + 140, style='deck'),
    dict(name='deck_r', box=(6150, 6650, 4250, 4560), top=H_VILLAGE + 140, style='deck'),
    dict(name='step_l', box=(5250, 5420, 4300, 4500), top=H_VILLAGE + 70, style='crate'),
    dict(name='step_r', box=(5980, 6150, 4300, 4500), top=H_VILLAGE + 70, style='crate'),
    # 空の庭の奥の遺跡（アーチャー）と段差
    dict(name='sky_l', box=(4500, 4900, 12000, 12700), top=H_SKY + 140, style='ruin'),
    dict(name='sky_r', box=(6500, 6900, 12000, 12700), top=H_SKY + 140, style='ruin'),
    dict(name='sky_b', box=(5250, 6150, 12750, 13000), top=H_SKY + 140, style='ruin'),
    dict(name='sky_step_l', box=(4900, 5080, 12250, 12450), top=H_SKY + 70, style='block'),
    dict(name='sky_step_r', box=(6320, 6500, 12250, 12450), top=H_SKY + 70, style='block'),
]

# 谷（橋の下）。この範囲の地面はGORGE_Yまで落ちる。カメラ（右側）は谷の上の空中にいる
GORGE = dict(x0=4100, x1=8200, z0=5650, z1=6750)
GORGE_Y = H_VILLAGE - 1500.0
BRIDGE = dict(x=5700, z0=5440, z1=6960, w=480, top=H_VILLAGE, thickness=40.0)

# 見張り塔。足場は前のステージと同じ並び（60ずつ高くなる）
TOWER = dict(center=(5700, 8900), core_half=320)
TOWER_TOP = H_SKY
_old = [(2720, 3120, 21080, 21440, 60), (2720, 3120, 21440, 21800, 120), (2720, 3120, 21800, 22160, 180),
        (2720, 3120, 22160, 22520, 240), (2400, 2720, 22120, 22520, 300), (2080, 2400, 22120, 22520, 360),
        (1680, 2080, 22120, 22520, 420), (1680, 2080, 21800, 22120, 480), (1680, 2080, 21480, 21800, 540),
        (1680, 2080, 21080, 21480, 600)]
TOWER_PLATFORMS = [(a + 3300, b + 3300, c - 12900, d - 12900, h + H_VILLAGE) for a, b, c, d, h in _old]
# 塔の屋上から空の庭へ渡る橋
TOWER_BRIDGE = dict(x=5700, z0=9180, z1=10900, w=440, top=H_SKY, thickness=40.0)

# 戦闘。main=Trueは壁で道をふさぐ（主ルート）。C++のStage.cppへそのまま写す
BATTLES = [
    dict(name='village', main=True,
         entry=((5700, H_VILLAGE, 3700), (1050, 600, 950)),
         gate=((5700, H_VILLAGE, 4750), 800, 0),
         focus=((5700, H_VILLAGE + 900, 2900), (5700, H_VILLAGE + 150, 4300)),
         spawns=[((5000, H_VILLAGE + 143, 4400), 'GoblinArcher'), ((6400, H_VILLAGE + 143, 4400), 'GoblinArcher'),
                 ((5350, H_VILLAGE + 3, 3400), 'Mushroom'), ((6050, H_VILLAGE + 3, 3400), 'Mushroom'),
                 ((5700, H_VILLAGE + 3, 3800), 'Mushroom'), ((5250, H_VILLAGE + 3, 3950), 'Mushroom'),
                 ((6200, H_VILLAGE + 3, 3950), 'Plant')]),
    dict(name='sky', main=True,
         entry=((5700, H_SKY, 11950), (1250, 700, 1050)),
         gate=((5700, H_SKY, 10880), 700, 0),
         focus=((5700, H_SKY + 1000, 11000), (5700, H_SKY + 150, 12400)),
         spawns=[((4700, H_SKY + 143, 12300), 'GoblinArcher'), ((6700, H_SKY + 143, 12300), 'GoblinArcher'),
                 ((5450, H_SKY + 143, 12870), 'GoblinArcher'), ((5950, H_SKY + 143, 12870), 'GoblinArcher'),
                 ((5400, H_SKY + 3, 11700), 'Mushroom'), ((6000, H_SKY + 3, 11700), 'Mushroom'),
                 ((5700, H_SKY + 3, 12150), 'Plant'),
                 ((5200, H_SKY + 450, 12200), 'Bat'), ((6200, H_SKY + 450, 12200), 'Bat')]),
    dict(name='meadow', main=False,
         entry=((0, 0, 2050), (950, 600, 650)),
         spawns=[((-300, 3, 2250), 'Mushroom'), ((300, 3, 2350), 'Mushroom'), ((0, 3, 2550), 'Mushroom')]),
    dict(name='terrace', main=False,
         entry=((2700, 0, 3400), (1500, 900, 520)),
         spawns=[((1900, 143, 3250), 'Mushroom'), ((2150, 143, 3600), 'Mushroom'),
                 ((3000, 283, 3300), 'Mushroom'), ((4000, 423, 3550), 'Plant')]),
    dict(name='bridge', main=False,
         entry=((5700, H_VILLAGE, 6100), (700, 900, 700)),
         spawns=[((5450, H_VILLAGE + 420, 5900), 'Bat'), ((5950, H_VILLAGE + 450, 6400), 'Bat')]),
    dict(name='tower', main=False,
         entry=((5700, H_VILLAGE, 8900), (1250, 1000, 1150)),
         spawns=[((6220, H_VILLAGE + 243, 9440), 'Mushroom'), ((5180, H_VILLAGE + 423, 9420), 'Mushroom'),
                 ((5700, H_SKY + 3, 8750), 'GoblinArcher'),
                 ((5150, H_VILLAGE + 450, 8100), 'Bat')]),
]
RETURN_POINTS = [(0, 0, -300), (0, 0, 2700), (900, 0, 3400), (4100, 420, 3400), (5700, H_VILLAGE, 5000),
                 (5700, H_VILLAGE, 7300), (5700, H_VILLAGE, 7900), (5700, H_SKY, 10500)]
GOAL = (5700, H_SKY, 12600)

# カメラの区間。yaw：カメラが向く水平な向き（0で+Z、90で+X）。pitch：見下ろす角度。dist：注視点からの距離。
# target：プレイヤーから注視点へのずらし量。ahead：カメラの向きへ注視点を進める量。
CAMERAS = [
    dict(name='はじまりの草原', start=(0, 0, -700), end=(0, 0, 2900), yaw=0, pitch=24, dist=1500, target=(0, 120, 0), ahead=250),
    dict(name='段々の坂（横から）', start=(0, 0, 3400), end=(4500, 0, 3400), yaw=0, pitch=22, dist=1750, target=(250, 120, 0), ahead=0),
    dict(name='村の広場', start=(5700, H_VILLAGE, 2900), end=(5700, H_VILLAGE, 4600), yaw=0, pitch=32, dist=1750, target=(0, 120, 0), ahead=300),
    dict(name='谷の橋（横から）', start=(5700, H_VILLAGE, 4800), end=(5700, H_VILLAGE, 7600), yaw=-90, pitch=18, dist=1500, target=(0, 120, 250), ahead=0),
    dict(name='見張り塔（回り込み）', start=(5700, H_VILLAGE, 7800), end=(5700, H_VILLAGE, 10000), yaw=0, pitch=28, dist=1500, target=(0, 120, 0), ahead=200,
         orbit=dict(center=(5700, 0, 8900), distance=850, height=420, top_height=TOWER_TOP - 30)),
    dict(name='空の庭', start=(5700, H_SKY, 10300), end=(5700, H_SKY, 13000), yaw=0, pitch=30, dist=1850, target=(0, 120, 0), ahead=300),
]

GRID_X = (-3400.0, 11000.0)
GRID_Z = (-2600.0, 15800.0)
GRID_STEP = 40.0          # 地形の網の細かさ。崖の縁がのこぎりの歯のようにならないよう細かくする
DROP_DEPTH = 320.0         # カメラ側の崖の深さ（カメラと鳥の線より下にあれば十分なので浅くする）
CAMERA_ZONE = 2300.0       # カメラ側をどこまで低くしておくか（カメラの水平距離＋余裕）
PROP_CHUNK_COUNT = 4


def camera_offset(cam):
    y = math.radians(cam['yaw']); p = math.radians(cam['pitch'])
    h = cam['dist'] * math.cos(p)
    return (-math.sin(y) * h, cam['dist'] * math.sin(p), -math.cos(y) * h)


# ---------------------------------------------------------------------------
# 2. 床と地形の高さ
# ---------------------------------------------------------------------------

def floor_query(floor, x, z):
    """床の端からの符号付き距離（内側が負）、床の高さ、外向きの向き(ox,oz)、道の範囲の内側か。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    if floor['kind'] == 'ellipse':
        cx, cy, cz = floor['center']
        dx = (x - cx) / floor['rx']; dz = (z - cz) / floor['rz']
        r = np.sqrt(dx * dx + dz * dz)
        dist = (r - 1.0) * min(floor['rx'], floor['rz'])
        ox, oz = x - cx, z - cz
        n = np.maximum(np.hypot(ox, oz), 1e-6)
        return dist, np.full_like(x, float(cy)), ox / n, oz / n, np.ones_like(x, dtype=bool)
    if floor['kind'] == 'rect':
        x0, x1, z0, z1 = floor['box']
        px = np.clip(x, x0, x1); pz = np.clip(z, z0, z1)
        outside = np.hypot(x - px, z - pz)
        inside = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))
        dist = np.where(outside > 0, outside, -inside)
        n = np.maximum(outside, 1e-6)
        within = (x >= x0) & (x <= x1)
        return dist, np.full_like(x, float(floor['y'])), (x - px) / n, (z - pz) / n, within
    pts = floor['points']
    best = np.full_like(x, np.inf); best_y = np.zeros_like(x)
    bo_x = np.zeros_like(x); bo_z = np.zeros_like(x); within = np.zeros_like(x, dtype=bool)
    for (ax, ay, az), (bx, by, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az
        length2 = vx * vx + vz * vz
        t_raw = ((x - ax) * vx + (z - az) * vz) / length2
        t = np.clip(t_raw, 0.0, 1.0)
        px, pz = ax + t * vx, az + t * vz
        d = np.hypot(x - px, z - pz)
        closer = d < best
        n = np.maximum(d, 1e-6)
        best = np.where(closer, d, best)
        best_y = np.where(closer, ay + t * (by - ay), best_y)
        bo_x = np.where(closer, (x - px) / n, bo_x); bo_z = np.where(closer, (z - pz) / n, bo_z)
        within = np.where(closer, (t_raw >= 0) & (t_raw <= 1), within)
    return best - floor['w'] / 2.0, best_y, bo_x, bo_z, within


def walk_info(x, z):
    """一番近い床までの距離と、床の高さ。床の内側では、内側の床のうち一番低い高さ。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    res = [floor_query(f, x, z) for f in WALKABLE]
    dists = np.stack([r[0] for r in res]); heights = np.stack([r[1] for r in res])
    nearest = dists.min(axis=0)
    weights = np.exp(-np.clip((dists - nearest) / 120.0, 0, 50))
    inside = dists <= 0
    inside_any = inside.any(axis=0)
    inside_height = np.where(inside, heights, np.inf).min(axis=0)
    blended = (heights * weights).sum(axis=0) / weights.sum(axis=0)
    return nearest, np.where(inside_any, inside_height, blended)


def terrain_height(x, z):
    """ジオラマの地形。床の外側は、カメラ側なら崖で下がり、そうでなければ崖で上がる。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    nearest, floor_height = walk_info(x, z)
    # まず一番近い床の「奥側・横」の崖（上がる）
    res = [floor_query(f, x, z) for f in WALKABLE]
    dists = np.stack([r[0] for r in res])
    idx = dists.argmin(axis=0)
    rise_amount = np.array([f['rise'] for f in WALKABLE])[idx]
    outside = np.maximum(nearest, 0.0)
    rise = rise_amount * (1.0 - np.exp(-outside / 260.0))
    shoulder = np.minimum(1.0, outside / 1500.0) * (140 * np.sin(x / 1700 + z / 3100) + 90 * np.cos(z / 2300 - x / 2900))
    y = floor_height + rise + np.where(rise_amount > 0, shoulder, 0.0)
    # カメラ側：どれかの床の「カメラ側の範囲」に入っていたら、その床より下へ崖で落とす（一番低いものを使う）
    low = np.full_like(x, np.inf)
    for f, (d, fy, ox, oz, within) in zip(WALKABLE, res):
        cam = f['cam']
        if cam in ('orbit', 'island'):
            facing = np.ones_like(x)
        else:
            facing = ox * cam[0] + oz * cam[1]
            facing = np.where(within, facing, 0.0)   # 道の端（先端）の外は、カメラ側にしない
        # 塔の庭と空の庭は、まわりを広く低くして、遠くまで見晴らせるようにする
        zone_len = {'orbit': 2600.0, 'island': 3000.0}.get(cam, CAMERA_ZONE) if isinstance(cam, str) else CAMERA_ZONE
        depth = 650.0 if cam == 'island' else DROP_DEPTH
        zone = (d > 0) & (d < zone_len) & (facing > 0.45)
        # 崖の縁から、急な斜面で下がる（垂直の壁にはしない）
        drop = fy - depth * (1.0 - np.exp(-np.maximum(d, 0) / 260.0))
        # 崖の下は少しだけうねる谷底
        drop += np.minimum(1.0, np.maximum(d, 0) / 1200.0) * (60 * np.sin(x / 900 + z / 1300))
        low = np.where(zone, np.minimum(low, drop), low)
    # 床の内側は下げない（ほかのエリアのカメラ側の範囲に入っていても、床はそのままの高さ）
    low = np.where(nearest > 0, low, np.inf)
    y = np.minimum(y, low)
    # 空の庭は高い岩山：まわりの谷底は庭の高さから大きく下げる
    # 谷：縁から内側へ進むほど深くなる急な斜面
    inside_x = np.minimum(x - GORGE['x0'], GORGE['x1'] - x)
    inside_z = np.minimum(z - GORGE['z0'], GORGE['z1'] - z)
    inside = np.minimum(inside_x, inside_z)
    gorge_y = np.maximum(GORGE_Y, np.minimum(y, H_VILLAGE) - 2.6 * inside)
    y = np.where(inside > 0, gorge_y, y)
    return y


def dirt_amount(x, z):
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    amount = np.zeros_like(x)
    for f in WALKABLE:
        d, *_ = floor_query(f, x, z)
        if f['kind'] == 'rect':
            continue
        if f['kind'] == 'path':
            amount = np.maximum(amount, np.clip(-(d + f['w'] * 0.34) / 110.0, 0, 1))
        else:
            amount = np.maximum(amount, np.clip(-(d + min(f['rx'], f['rz']) * 0.55) / 220.0, 0, 1) * 0.85)
    return amount


def smooth_outside(gx, gz, gy, passes=4):
    """床の外側（崖や斜面）だけを、まわりの高さとならしてなめらかにする。床の高さは変えない。
    網の目と崖の縁の向きがずれて、のこぎりの歯のようなギザギザになるのを消すため。"""
    nearest, _ = walk_info(gx, gz)
    # 床から60以上離れた所だけ動かす。床のすぐ外は床の高さのまま（当たり判定の壁と見た目を合わせる）
    weight = np.clip((nearest - 60.0) / 120.0, 0.0, 1.0)
    in_gorge = (gx > GORGE['x0'] - 60) & (gx < GORGE['x1'] + 60) & (gz > GORGE['z0'] - 60) & (gz < GORGE['z1'] + 60)
    # 谷の壁も軽くならす（縁のギザギザを消す）。橋の下の深い所は形を保つため弱めにする
    weight = np.where(in_gorge, weight * 0.7, weight)
    y = gy.copy()
    for _ in range(passes):
        p = np.pad(y, 1, mode='edge')
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * p[1:-1, 1:-1]) / 6.0
        y = y + (avg - y) * weight
    return y


# ---------------------------------------------------------------------------
# 3. 当たり判定（平らな床＋見えない壁＋箱）
# ---------------------------------------------------------------------------
WALL_HEIGHT = 1600.0
WALL_DEPTH = 60.0


def build_collision(xs, zs):
    col = MeshBuilder(); uv0 = (0.5, 0.5)
    cx = (xs[:-1] + xs[1:]) / 2; cz = (zs[:-1] + zs[1:]) / 2
    gcx, gcz = np.meshgrid(cx, cz)
    d, _ = walk_info(gcx, gcz)
    _, corner_h = walk_info(*np.meshgrid(xs, zs))
    in_gorge = (gcx > GORGE['x0']) & (gcx < GORGE['x1']) & (gcz > GORGE['z0']) & (gcz < GORGE['z1'])
    on_bridge = (np.abs(gcx - BRIDGE['x']) < BRIDGE['w'] / 2) & (gcz > BRIDGE['z0']) & (gcz < BRIDGE['z1'])
    # 1=床、2=橋（床は橋の箱）、3=谷、0=崖
    kind = np.zeros(gcx.shape, dtype=int)
    kind[(d <= -40.0) & ~in_gorge] = 1
    kind[in_gorge] = 3
    kind[on_bridge] = 2
    tb = TOWER_BRIDGE
    on_tb = (np.abs(gcx - tb['x']) < tb['w'] / 2) & (gcz > tb['z0']) & (gcz < tb['z1'])
    kind[on_tb & (kind != 1)] = 2
    bridge_top = np.where(on_tb, tb['top'], BRIDGE['top'])
    nz, nx = kind.shape
    for j in range(nz):
        for i in range(nx):
            if kind[j, i] != 1:
                continue
            x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]
            h = corner_h[j:j + 2, i:i + 2]
            col.add([(x0, h[0, 0], z0), (x1, h[0, 1], z0), (x1, h[1, 1], z1), (x0, h[1, 0], z1)], [uv0] * 4, [(0, 3, 2), (0, 2, 1)])
    col.add(*box_mesh(GORGE['x0'], GORGE_Y - 40, GORGE['z0'], GORGE['x1'], GORGE_Y, GORGE['z1'], uv0))

    def wall(p0, p1, y0, y1):
        (ax, az), (bx, bz) = p0, p1
        col.add([(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], [uv0] * 4, [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)])

    def needs_wall(a, b, floor_y=None, top=None):
        if (a == 1 and b in (0, 3)) or (b == 1 and a in (0, 3)):
            return True
        if {a, b} == {1, 2} and floor_y is not None:
            return abs(top - floor_y) > 100.0
        return False

    for j in range(nz):
        for i in range(nx):
            a = kind[j, i]
            if i + 1 < nx and needs_wall(a, kind[j, i + 1], corner_h[j, i + 1], bridge_top[j, i + 1 if kind[j, i + 1] == 2 else i]):
                x = xs[i + 1]; y = corner_h[j:j + 2, i + 1]
                wall((x, zs[j]), (x, zs[j + 1]), y.min() - WALL_DEPTH, y.max() + WALL_HEIGHT)
            if j + 1 < nz and needs_wall(a, kind[j + 1, i], corner_h[j + 1, i], bridge_top[j + 1 if kind[j + 1, i] == 2 else j, i]):
                z = zs[j + 1]; y = corner_h[j + 1, i:i + 2]
                wall((xs[i], z), (xs[i + 1], z), y.min() - WALL_DEPTH, y.max() + WALL_HEIGHT)
    return col


# ---------------------------------------------------------------------------
# 4. 建物（素材パックの部品だけで組む。当たり判定の箱と外形を合わせる）
# ---------------------------------------------------------------------------

def floor_y_at(x, z):
    return float(walk_info(np.array([x]), np.array([z]))[1][0])


def build_terraces(B, collision, rng):
    """段々の坂：石垣の段と、上り口の石段。"""
    for x0, x1, z0, z1, top, kind in TERRACES:
        base = top - 70 if kind == 'step' else top - 140
        base = max(-20.0, base - 20)
        if kind == 'tier':
            B.wall_ring(x0, x1, z0, z1, -20.0, top - 4)
            B.corners(x0, x1, z0, z1, -20.0, top - 3)
            B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, top)
        else:
            # 上り口の段差：木箱を2つ並べる（上面＝当たり判定の高さ）
            mid = (z0 + z1) / 2
            B.put('Crate_Wooden', (x0, base, z0, x1, top, mid), 0)
            B.put('Crate_Wooden', (x0, base, mid, x1, top, z1), 1)
        collision.add(*box_mesh(x0, -40.0, z0, x1, top, z1, (0.5, 0.5)))
    # 段の奥の縁につたと木箱
    for x0, x1, z0, z1, top, kind in TERRACES:
        if kind != 'tier':
            continue
        for _ in range(2):
            vx = rng.uniform(x0 + 80, x1 - 200)
            B.put('Prop_Vine1', (vx, max(0.0, top - 260), z0 - 4, vx + 140, top + 5, z0 - 1), 0, double_sided=True)
        bx = rng.uniform(x0 + 120, x1 - 120)
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (bx - 35, top, z1 - 110, bx + 35, top + 80, z1 - 40), rng.randrange(4))


def build_ledges(B, collision, rng):
    for ledge in LEDGES:
        x0, x1, z0, z1 = ledge['box']; top = ledge['top']
        fy = floor_y_at((x0 + x1) / 2, (z0 + z1) / 2)
        style = ledge['style']
        if style == 'crate':
            mid = (x0 + x1) / 2
            B.put('Crate_Wooden', (x0, fy - 5, z0, mid, top, z1), 0)
            B.put('Crate_Wooden', (mid, fy - 5, z0, x1, top, z1), 1)
        elif style == 'block':
            mid = (z0 + z1) / 2
            B.put('Crate_Wooden', (x0, fy - 5, z0, x1, top, mid), 0)
            B.put('Crate_Wooden', (x0, fy - 5, mid, x1, top, z1), 1)
        else:
            B.wall_ring(x0, x1, z0, z1, fy - 20, top - 4)
            B.corners(x0, x1, z0, z1, fy - 20, top - 3)
            if style == 'deck':
                B.tiles('Floor_WoodDark', x0, x1, z0, z1, top)
                B.put('Banner_1', (x0 + 20, top, z1 - 70, x0 + 80, top + 300, z1 - 10), 1)
                cx = rng.uniform(x0 + 80, x1 - 80)
                B.put('Barrel', (cx - 32, top, z1 - 90, cx + 32, top + 80, z1 - 26), rng.randrange(4))
            else:
                B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, top)
                for _ in range(2):
                    vx = rng.uniform(x0 + 40, x1 - 160)
                    B.put('Prop_Vine1', (vx, top - 240, z0 - 4, vx + 120, top + 5, z0 - 1), 0, double_sided=True)
        collision.add(*box_mesh(x0, fy - 40.0, z0, x1, top, z1, (0.5, 0.5)))


def build_house(B, x0, x1, z0, z1, base, rng, door_side='s'):
    """村の家：しっくいの壁2段と、丸瓦の屋根、煙突。中には入れない（当たり判定の箱でふさぐ）。"""
    wall_h = 280.0
    # 壁：窓の部品と普通の部品を混ぜる
    def side(ax, az, bx, bz, outward, n):
        for i in range(n):
            a = i / n; b = (i + 1) / n
            name = rng.choice(['Wall_Plaster_Straight', 'Wall_Plaster_Window_Wide_Round', 'Wall_Plaster_Window_Thin_Round'])
            if outward == 's' and i == n // 2:
                name = 'Wall_Plaster_Door_Round'
            for r in range(2):
                y0 = base + r * wall_h; y1 = y0 + wall_h
                if r == 1 and name == 'Wall_Plaster_Door_Round':
                    name = 'Wall_Plaster_Window_Wide_Round'
                if outward in ('s', 'n'):
                    zz = az if outward == 's' else az - 30
                    B.put(name, (ax + (bx - ax) * a, y0, zz, ax + (bx - ax) * b, y1, zz + 30), 2 if outward == 's' else 0)
                else:
                    xx = ax if outward == 'w' else ax - 30
                    B.put(name, (xx, y0, az + (bz - az) * a, xx + 30, y1, az + (bz - az) * b), 3 if outward == 'w' else 1)
    nx = max(1, int(round((x1 - x0) / 200))); nz = max(1, int(round((z1 - z0) / 200)))
    side(x0, z0, x1, z0, 's', nx); side(x0, z1, x1, z1, 'n', nx)
    side(x0, z0, x0, z1, 'w', nz); side(x1, z0, x1, z1, 'e', nz)
    B.corners(x0, x1, z0, z1, base, base + 2 * wall_h, size=40.0)
    top = base + 2 * wall_h
    B.put('Roof_RoundTiles_6x8', (x0 - 40, top - 10, z0 - 40, x1 + 40, top + 330, z1 + 40), 0 if (x1 - x0) < (z1 - z0) else 1)
    cxp = x0 + (x1 - x0) * 0.7
    B.put('Prop_Chimney', (cxp - 40, top + 120, z0 + 120, cxp + 40, top + 420, z0 + 200), 0)


def build_tower(B, collision, rng):
    cx, cz = TOWER['center']; h = TOWER['core_half']
    x0, x1, z0, z1 = cx - h, cx + h, cz - h, cz + h
    B.wall_ring(x0, x1, z0, z1, H_VILLAGE - 20.0, TOWER_TOP - 4)
    B.corners(x0, x1, z0, z1, H_VILLAGE - 20.0, TOWER_TOP + 30)
    B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, TOWER_TOP)
    collision.add(*box_mesh(x0, H_VILLAGE - 40.0, z0, x1, TOWER_TOP, z1, (0.5, 0.5)))
    # 屋上の柵（北＝橋の出口を除く）
    for i in range(3):
        a = x0 + (x1 - x0) * i / 3; b = x0 + (x1 - x0) * (i + 1) / 3
        B.put('Prop_WoodenFence_Single', (a, TOWER_TOP, z0 + 4, b, TOWER_TOP + 80, z0 + 16), 0)
        a = z0 + (z1 - z0) * i / 3; b = z0 + (z1 - z0) * (i + 1) / 3
        B.put('Prop_WoodenFence_Single', (x1 - 16, TOWER_TOP, a, x1 - 4, TOWER_TOP + 80, b), 1)
    for vx0, vz0, vx1, vz1, turns in [(x1 + 2, cz - 150, x1 + 6, cz + 30, 1), (cx - 60, z0 - 6, cx + 120, z0 - 2, 0)]:
        B.put('Prop_Vine1', (vx0, TOWER_TOP - 320, vz0, vx1, TOWER_TOP + 5, vz1), turns, double_sided=True)
    B.put('Banner_1', (x1 - 90, TOWER_TOP, z0 + 30, x1 - 30, TOWER_TOP + 320, z0 + 90), 3)
    outer = (min(p[0] for p in TOWER_PLATFORMS), max(p[1] for p in TOWER_PLATFORMS),
             min(p[2] for p in TOWER_PLATFORMS), max(p[3] for p in TOWER_PLATFORMS))
    for k, (px0, px1, pz0, pz1, top) in enumerate(TOWER_PLATFORMS):
        B.wall_ring(px0, px1, pz0, pz1, H_VILLAGE - 20.0, top - 4)
        B.tiles('Floor_WoodDark', px0, px1, pz0, pz1, top)
        collision.add(*box_mesh(px0, H_VILLAGE - 40.0, pz0, px1, top, pz1, (0.5, 0.5)))
        for ccx, ccz in [(px0, pz0), (px1, pz0), (px0, pz1), (px1, pz1)]:
            if ccx in (outer[0], outer[1]) and ccz in (outer[2], outer[3]):
                ax = ccx if ccx == outer[0] else ccx - 70
                az = ccz if ccz == outer[2] else ccz - 70
                B.put('Corner_ExteriorWide_Brick', (ax, H_VILLAGE - 20.0, az, ax + 70, top - 3, az + 70))
    # 橋
    tb = TOWER_BRIDGE; bx, bw, top = tb['x'], tb['w'], tb['top']
    B.tiles('Floor_WoodDark', bx - bw / 2, bx + bw / 2, tb['z0'], tb['z1'], top + 1.5, tile=240.0, thickness=6.0)
    B.put('Floor_WoodDark', (bx - bw / 2, top - tb['thickness'], tb['z0'], bx + bw / 2, top - tb['thickness'] + 4, tb['z1']), 0)
    collision.add(*box_mesh(bx - bw / 2, top - tb['thickness'], tb['z0'], bx + bw / 2, top + 0.5, tb['z1'], (0.5, 0.5)))
    n = int(round((tb['z1'] - tb['z0']) / 200))
    for s in (-1, 1):
        fx = bx + s * (bw / 2 - 14)
        collision.add(*box_mesh(fx - 14, top, tb['z0'], fx + 14, top + 95, tb['z1'], (0.5, 0.5)))
        for i in range(n):
            za = tb['z0'] + (tb['z1'] - tb['z0']) * i / n; zb = tb['z0'] + (tb['z1'] - tb['z0']) * (i + 1) / n
            B.put('Prop_WoodenFence_Single', (fx - 7, top, za, fx + 7, top + 95, zb), 1)
        for zz in np.arange(tb['z0'] + 300, tb['z1'] - 100, 500):
            B.put('Prop_Support', (fx - 15, top - 300, zz - 60, fx + 15, top - 8, zz + 60), 0)


def build_bridge(B, collision):
    bx, bw, top = BRIDGE['x'], BRIDGE['w'], BRIDGE['top']
    B.tiles('Floor_WoodDark', bx - bw / 2, bx + bw / 2, BRIDGE['z0'], BRIDGE['z1'], top + 1.5, tile=240.0, thickness=6.0)
    B.put('Floor_WoodDark', (bx - bw / 2, top - BRIDGE['thickness'], BRIDGE['z0'], bx + bw / 2, top - BRIDGE['thickness'] + 4, BRIDGE['z1']), 0)
    collision.add(*box_mesh(bx - bw / 2, top - BRIDGE['thickness'], BRIDGE['z0'], bx + bw / 2, top + 0.5, BRIDGE['z1'], (0.5, 0.5)))
    n = int(round((BRIDGE['z1'] - BRIDGE['z0']) / 200))
    for s in (-1, 1):
        fx = bx + s * (bw / 2 - 14)
        collision.add(*box_mesh(fx - 14, top, BRIDGE['z0'], fx + 14, top + 95, BRIDGE['z1'], (0.5, 0.5)))
        for i in range(n):
            za = BRIDGE['z0'] + (BRIDGE['z1'] - BRIDGE['z0']) * i / n; zb = BRIDGE['z0'] + (BRIDGE['z1'] - BRIDGE['z0']) * (i + 1) / n
            B.put('Prop_WoodenFence_Single', (fx - 7, top, za, fx + 7, top + 95, zb), 1)
        for zz in np.arange(BRIDGE['z0'] + 120, BRIDGE['z1'], 300):
            B.put('Prop_Support', (fx - 15, top - 300, zz - 60, fx + 15, top - 8, zz + 60), 0)


def build_bridge_dress(B, rng):
    """谷の橋の飾り：谷底から橋を支えるレンガの柱、両端の門柱と灯り、旗。"""
    bx, top = BRIDGE['x'], BRIDGE['top']
    for z in (5850.0, 6250.0, 6600.0):
        for s in (-1, 1):
            x = bx + s * 190
            y = GORGE_Y - 40.0
            # 柱は300ずつ積む（1本の部品を引き伸ばすと模様がぼやけるため）
            while y < top - BRIDGE['thickness'] - 1:
                y1 = min(top - BRIDGE['thickness'], y + 300.0)
                B.put('Corner_ExteriorWide_Brick', (x - 45, y, z - 45, x + 45, y1, z + 45), rng.randrange(4))
                y = y1
    for z in (BRIDGE['z0'] + 30, BRIDGE['z1'] - 30):
        for s in (-1, 1):
            x = bx + s * 285
            B.put('Corner_ExteriorWide_Brick', (x - 40, top - 30, z - 40, x + 40, top + 230, z + 40), rng.randrange(4))
            B.put('Lantern_Wall', (x - 25, top + 230, z - 25, x + 25, top + 330, z + 25), 0 if s < 0 else 2)
    # 手前（村側）の門柱に旗
    B.put('Banner_2', (bx - 330, top + 20, BRIDGE['z0'] - 10, bx - 250, top + 330, BRIDGE['z0'] + 10), 1)
    B.put('Banner_2', (bx + 250, top + 20, BRIDGE['z0'] - 10, bx + 330, top + 330, BRIDGE['z0'] + 10), 1)


def build_structures(B, collision, rng):
    build_terraces(B, collision, rng)
    build_bridge_dress(B, rng)
    build_ledges(B, collision, rng)
    build_bridge(B, collision)
    build_tower(B, collision, rng)
    # 村の家：広場の左右と奥の左（カメラ側ではない所）。地面の高さに合わせる
    houses = [(4050, 4650, 4300, 4900), (7050, 7650, 2900, 3500), (7100, 7700, 3800, 4400)]
    for x0, x1, z0, z1 in houses:
        base = float(terrain_height(np.array([(x0 + x1) / 2]), np.array([(z0 + z1) / 2]))[0])
        build_house(B, x0, x1, z0, z1, base - 10, rng)
    # 広場の小物
    for x, z in [(5000, 2950), (6450, 2950), (6650, 3700)]:
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (x - 35, H_VILLAGE, z - 35, x + 35, H_VILLAGE + 80, z + 35), rng.randrange(4))
    B.put('Prop_Wagon', (6550, H_VILLAGE, 4050, 6800, H_VILLAGE + 170, 4400), 1)
    collision.add(*box_mesh(6550, H_VILLAGE - 20, 4050, 6800, H_VILLAGE + 170, 4400, (0.5, 0.5)))
    # 空の庭の遮蔽物（角柱）
    for x, z, h in [(5000, 11600, 260), (6400, 11600, 220)]:
        B.put('Corner_ExteriorWide_Brick', (x - 63, H_SKY - 10, z - 63, x + 63, H_SKY + h, z + 63), rng.randrange(4))
        collision.add(*box_mesh(x - 63, H_SKY - 40, z - 63, x + 63, H_SKY + h, z + 63, (0.5, 0.5)))


# ---------------------------------------------------------------------------
# 5. カメラの位置（小物を置いてよいかの確認に使う）
# ---------------------------------------------------------------------------

def nearest_camera(p):
    best = None; bd = 1e18
    for i, c in enumerate(CAMERAS):
        s = np.array(c['start'], float); e = np.array(c['end'], float)
        d = (e - s) * [1, 0, 1]; t = np.clip(((p - s) * [1, 0, 1]) @ d / (d @ d), 0, 1)
        dist = np.linalg.norm(((p - (s + d * t)) * [1, 0, 1]))
        if dist < bd:
            bd = dist; best = i
    return best


def eye_for(p):
    cam = CAMERAS[nearest_camera(p)]
    off = np.array(camera_offset(cam))
    if 'orbit' in cam and p[1] < cam['orbit']['top_height']:
        o = p - np.array(cam['orbit']['center'], float); o[1] = 0
        if np.linalg.norm(o) > 1:
            o /= np.linalg.norm(o); off = o * cam['orbit']['distance'] + np.array([0, cam['orbit']['height'], 0])
    f = -off.copy(); f[1] = 0; f /= max(np.linalg.norm(f), 1e-6)
    tgt = p + np.array(cam['target'], float) + f * cam['ahead']
    return tgt + off, tgt


# ---------------------------------------------------------------------------
# 6. 組み立て
# ---------------------------------------------------------------------------

def build(source, output, building_source):
    output.mkdir(parents=True, exist_ok=True)
    bs.BUILDING_SOURCE = str(building_source)
    rng = random.Random(1213)

    xs = set(np.arange(GRID_X[0], GRID_X[1] + 1, GRID_STEP).tolist())
    zs = set(np.arange(GRID_Z[0], GRID_Z[1] + 1, GRID_STEP).tolist())
    for v in (GORGE['x0'], GORGE['x1']):
        xs |= {v - 30.0, v + 30.0}
    for v in (GORGE['z0'], GORGE['z1']):
        zs |= {v - 30.0, v + 30.0}
    xs -= {float(GORGE['x0']), float(GORGE['x1'])}; zs -= {float(GORGE['z0']), float(GORGE['z1'])}
    xs = np.array(sorted(xs)); zs = np.array(sorted(zs))
    gx, gz = np.meshgrid(xs, zs)
    gy = terrain_height(gx, gz)
    gy = smooth_outside(gx, gz, gy)
    dirt = dirt_amount(gx, gz)
    dydx = np.gradient(gy, xs, axis=1); dydz = np.gradient(gy, zs, axis=0)
    ny = 1.0 / np.sqrt(1 + dydx ** 2 + dydz ** 2)
    steep = np.clip((0.92 - ny) / 0.5, 0, 1); steep = steep * steep * (3 - 2 * steep)
    u = (steep * 255 + 0.5) / 256
    v = 0.125 + 0.25 * dirt
    nz, nx = gx.shape
    positions = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)
    uvs = np.stack([u, v], axis=-1).reshape(-1, 2)
    idx = np.arange(nx * nz).reshape(nz, nx)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    tris = np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)])
    n = np.cross(positions[tris[:, 1]] - positions[tris[:, 0]], positions[tris[:, 2]] - positions[tris[:, 0]])
    flat = np.abs(n[:, 1]) > 1e-6
    if (n[flat, 1] < 0).mean() > 0.5:
        tris = tris[:, [0, 2, 1]]
    # 急な面（崖）は、岩のテクスチャを場所に合わせて繰り返し貼る。
    # 面の向きに合わせて、横から見た座標（XかZ）と高さからUVを決める（引き伸ばしの縞を出さない）。
    P0 = positions[tris[:, 0]]; P1 = positions[tris[:, 1]]; P2 = positions[tris[:, 2]]
    fnorm = np.cross(P1 - P0, P2 - P0)
    fnorm /= np.maximum(np.linalg.norm(fnorm, axis=1, keepdims=True), 1e-9)
    steep_tri = fnorm[:, 1] < 0.55
    rock_tris = tris[steep_tri]
    rp = positions[rock_tris].reshape(-1, 3)
    rn = np.repeat(fnorm[steep_tri], 3, axis=0)
    side_axis = np.where(np.abs(rn[:, 0]) > np.abs(rn[:, 2]), rp[:, 2], rp[:, 0])
    rock_uv = np.stack([side_axis / 420.0, -rp[:, 1] / 420.0], axis=1)
    rock_mesh = (rp, rock_uv, np.arange(len(rp)).reshape(-1, 3))
    flat_tris = tris[~steep_tri]
    terrain = (positions, uvs, flat_tris)

    collision = build_collision(xs, zs)
    structures = StructureBuilder(Path(building_source) / 'obj')
    build_structures(structures, collision, rng)

    # --- 自然の小物：まず候補を全部作り、あとでカメラの邪魔になるものを外す ---
    props = {name: MultiProp(source / (name + '.obj'), mapping, double_sided=not ('Tree' in name or 'Pine' in name))
             for name, mapping in bs.QUAT_PROPS.items()}
    candidates = []   # (name, x, y, z, height, angle, role, solid)
    important = [s[0] for b in BATTLES for s in b['spawns']] + list(RETURN_POINTS) + [GOAL]

    def ground(x, z):
        return float(terrain_height(np.array([x]), np.array([z]))[0])

    def nearest_floor(x, z):
        return float(walk_info(np.array([x]), np.array([z]))[0][0])

    def near_important(x, z, r):
        return any(math.hypot(x - p[0], z - p[2]) < r for p in important)

    def in_gorge(x, z, m=0):
        return GORGE['x0'] - m <= x <= GORGE['x1'] + m and GORGE['z0'] - m <= z <= GORGE['z1'] + m

    def near_structure(x, z, m):
        boxes = [(t[0], t[1], t[2], t[3]) for t in TERRACES] + [l['box'] for l in LEDGES]
        boxes += [(p[0], p[1], p[2], p[3]) for p in TOWER_PLATFORMS]
        boxes += [(BRIDGE['x'] - 300, BRIDGE['x'] + 300, BRIDGE['z0'], BRIDGE['z1']),
                  (TOWER_BRIDGE['x'] - 300, TOWER_BRIDGE['x'] + 300, TOWER_BRIDGE['z0'], TOWER_BRIDGE['z1'])]
        boxes += [(4000, 4700, 4250, 4950), (7000, 7700, 2850, 4450)]
        return any(b[0] - m < x < b[1] + m and b[2] - m < z < b[3] + m for b in boxes)

    def add(name, x, y, z, h, role, solid=False):
        candidates.append((name, x, y, z, h, rng.random() * math.tau, role, solid))

    # 奥と横の崖の上の森（上がっている所だけ）
    # 松は葉の色がゲームの中でおかしく見えたので使わない
    trees = ['CommonTree_5', 'CommonTree_5', 'CommonTree_3', 'CommonTree_1', 'CommonTree_3']
    count = 0; tries = 0
    while count < 220 and tries < 20000:
        tries += 1
        x = rng.uniform(GRID_X[0] + 200, GRID_X[1] - 200); z = rng.uniform(GRID_Z[0] + 200, GRID_Z[1] - 200)
        dd = nearest_floor(x, z)
        if dd < 380 or dd > 2600 or in_gorge(x, z, 200) or near_structure(x, z, 200):
            continue
        y = ground(x, z)
        _, fh = walk_info(np.array([x]), np.array([z]))
        fh = float(fh[0])
        hgt = rng.uniform(600, 1000)
        if y < fh - 200:
            # 崖の下の谷底：木のてっぺんが床より低い所だけ（上から見下ろす森になる）
            hgt = min(hgt, fh - y - 120)
            if hgt < 300:
                continue
        add(rng.choice(trees), x, y - 10, z, hgt, 'forest')
        count += 1
    # 床の縁の茂み・シダ・草花（カメラ側の縁にも置くが、あとの確認で邪魔なものは外れる）
    count = 0; tries = 0
    while count < 330 and tries < 20000:
        tries += 1
        x = rng.uniform(GRID_X[0], GRID_X[1]); z = rng.uniform(GRID_Z[0], GRID_Z[1])
        dd = nearest_floor(x, z)
        if not (-70 < dd < 70) or in_gorge(x, z, 80) or near_important(x, z, 240) or near_structure(x, z, 90):
            continue
        y = ground(x, z)
        _, fh = walk_info(np.array([x]), np.array([z]))
        if abs(y - float(fh[0])) > 60:
            continue
        r = rng.random()
        if r < 0.22:
            add(rng.choice(['Bush_Common', 'Bush_Common', 'Bush_Common_Flowers']), x, y - 5, z, rng.uniform(110, 180), 'edge_bush')
        elif r < 0.48:
            add('Fern_1', x, y - 2, z, rng.uniform(70, 110), 'edge_fern')
        elif r < 0.62:
            add('Flower_3_Group', x, y, z, rng.uniform(45, 70), 'edge_flower')
        else:
            add(rng.choice(['Grass_Common_Tall', 'Grass_Wispy_Short', 'Grass_Common_Short']), x, y, z, rng.uniform(45, 85), 'edge_grass')
        count += 1
    # 広場の中の草花（低いもの）
    for f in WALKABLE:
        if f['kind'] != 'ellipse':
            continue
        cx, cy, cz = f['center']
        for _ in range(int(f['rx'] * f['rz'] / 60000)):
            ang = rng.random() * math.tau; rr = math.sqrt(rng.random()) * 0.92
            x = cx + math.cos(ang) * f['rx'] * rr; z = cz + math.sin(ang) * f['rz'] * rr
            if dirt_amount(np.array([x]), np.array([z]))[0] > 0.3 or near_important(x, z, 200) or near_structure(x, z, 60):
                continue
            k = rng.random(); y = floor_y_at(x, z)
            if k < 0.6:
                add(rng.choice(['Grass_Common_Short', 'Grass_Wispy_Short']), x, y, z, rng.uniform(35, 60), 'clearing_grass')
            elif k < 0.8:
                add('Clover_1', x, y, z, rng.uniform(20, 35), 'clearing_clover')
            else:
                add('Flower_3_Group', x, y, z, rng.uniform(35, 55), 'clearing_flower')
    # 草原の目印の木（奥の両わき）と、村の木
    for x, z, name in [(-1250, 3000, 'CommonTree_1'), (1300, 2500, 'TwistedTree_1'), (7300, 5000, 'CommonTree_1'),
                       (4300, 8000, 'TwistedTree_1'), (7100, 9900, 'CommonTree_1')]:
        add(name, x, ground(x, z) - 10, z, rng.uniform(620, 760), 'landmark_tree', solid=True)
    # キノコ（草原の縁）
    for _ in range(10):
        x = rng.uniform(-900, 900); z = rng.uniform(1500, 2800)
        dd = nearest_floor(x, z)
        if -160 < dd < 10 and not near_important(x, z, 200):
            add('Mushroom_Common', x, ground(x, z), z, rng.uniform(40, 80), 'mushroom')
    # 谷の飾り：壁ぎわに大きな岩を並べて、崖の縞を隠す。谷底には岩・枯れ木・茂み・草
    for zside in (GORGE['z0'] + 80, GORGE['z1'] - 80):
        # カメラは谷の右（Xの正）にいるので、岩は橋の向こう側（左）の壁にだけ並べる。手前をふさがないため
        x = GORGE['x0'] + 150
        while x < BRIDGE['x'] - 420:
            z = zside + rng.uniform(-40, 40)
            for k in range(2):  # 上下2段（崖の中ほどと、下の方）
                depth = rng.uniform(250, 650) + k * 500
                y = H_VILLAGE - depth
                add(rng.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x + rng.uniform(-80, 80), y, z,
                    rng.uniform(260, 460), 'gorge_wall_rock')
            x += rng.uniform(300, 480)
    for _ in range(40):
        x = rng.uniform(GORGE['x0'] + 200, BRIDGE['x'] - 300); z = rng.uniform(GORGE['z0'] + 250, GORGE['z1'] - 250)
        y = ground(x, z)
        r = rng.random()
        if r < 0.2:
            add('DeadTree_1', x, y - 20, z, rng.uniform(450, 750), 'gorge_tree')
        elif r < 0.45:
            add(rng.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, y - 30, z, rng.uniform(150, 380), 'gorge_rock')
        elif r < 0.75:
            add(rng.choice(['Bush_Common', 'Fern_1']), x, y - 5, z, rng.uniform(100, 180), 'gorge_bush')
        else:
            add(rng.choice(['Grass_Common_Tall', 'Grass_Wispy_Short']), x, y, z, rng.uniform(60, 100), 'gorge_grass')

    # --- カメラの邪魔にならないかの確認 ---
    # 候補ごとの三角形を作り、歩ける場所（150ごと）から見たカメラ→鳥の線に当たる候補は外す。
    cand_tris = []
    for ci, (name, x, y, z, h, ang, role, solid) in enumerate(candidates):
        parts = props[name].transformed((x, y, z), h, ang)
        cand_tris.append(np.concatenate([pos[tri] for _, pos, _, tri in parts]))
    owner = np.concatenate([np.full(len(t), i) for i, t in enumerate(cand_tris)])
    T = np.concatenate(cand_tris)
    V0 = T[:, 0]; E1 = T[:, 1] - V0; E2 = T[:, 2] - V0; MN = T.min(1); MX = T.max(1)

    def hits(a, b2):
        dvec = b2 - a; L = np.linalg.norm(dvec); lo = np.minimum(a, b2) - 1; hi = np.maximum(a, b2) + 1
        sel = np.nonzero(np.all((MX >= lo) & (MN <= hi), axis=1))[0]
        if not len(sel):
            return sel
        v0 = V0[sel]; e1 = E1[sel]; e2 = E2[sel]
        p = np.cross(dvec, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = a - v0
        uu = (tv * p).sum(1) * inv; q = np.cross(tv, e1); vv = (q * dvec).sum(1) * inv; tt = (e2 * q).sum(1) * inv
        return sel[ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 0) & (tt < 1 - 30 / L)]

    samples = walk_samples()
    blocked = set()
    for p in samples:
        eye, _ = eye_for(p)
        for dp in ([0, 40, 0], [0, 90, 0], [45, 60, 0], [-45, 60, 0], [0, 60, 45], [0, 60, -45]):
            for ti in hits(eye, p + dp):
                blocked.add(int(owner[ti]))
    kept = [c for i, c in enumerate(candidates) if i not in blocked]

    forest = {}
    placements = []
    for name, x, y, z, h, ang, role, solid in kept:
        for texture, pos, uv, tri in props[name].transformed((x, y, z), h, ang):
            forest.setdefault(texture, MeshBuilder()).add(pos, uv, tri)
        placements.append(dict(asset=name, position=[round(x, 1), round(y, 1), round(z, 1)], height=round(h, 1), role=role))
        if solid:
            collision.add(*box_mesh(x - 25, y - 20, z - 25, x + 25, y + h * 0.45, z + 25, (0.5, 0.5)))

    # --- 書き出し ---
    report = dict(candidates=len(candidates), removed_for_camera=len(blocked), samples=len(samples))
    t_pos, t_uv, t_tri = terrain
    # 地形は別のファイルにして、エンジンに法線をなめらかにならしてもらう（flat_shading=False）。
    # 角ばった陰影が消えて、崖のガタガタ感が減る。建物は角をはっきりさせたいので、別のファイルのまま。
    report['terrain'] = export_tkm(output / 'DiscoveryStageTerrain.tkm',
                                   [('TerrainSurface.dds', t_pos, t_uv, t_tri), ('Q_Rocks.dds', *rock_mesh)], flat_shading=False)
    groups = []
    for texture in sorted(structures.meshes):
        groups.append((texture, *structures.meshes[texture].arrays()))
    report['render'] = export_tkm(output / 'DiscoveryStage.tkm', groups, flat_shading=True)
    for name in sorted(structures.meshes):
        src_png, size = bs.BUILD_TEXTURES[name]
        bs.prepare_texture(Path(building_source) / 'tex' / src_png, output / name.replace('.png', '.dds'), size)
    report['props'] = []
    for chunk in range(PROP_CHUNK_COUNT):
        z0 = GRID_Z[0] + (GRID_Z[1] - GRID_Z[0]) * chunk / PROP_CHUNK_COUNT
        z1 = GRID_Z[0] + (GRID_Z[1] - GRID_Z[0]) * (chunk + 1) / PROP_CHUNK_COUNT
        chunk_groups = []
        for texture in sorted(forest):
            pos, uv, tri = forest[texture].arrays()
            cz_ = pos[tri].mean(axis=1)[:, 2]
            keep = tri[(cz_ >= z0) & (cz_ < z1)]
            if len(keep) == 0:
                continue
            used_v = np.unique(keep)
            remap = np.full(len(pos), -1, dtype=np.int64); remap[used_v] = np.arange(len(used_v))
            chunk_groups.append((texture, pos[used_v], uv[used_v], remap[keep]))
        assert chunk_groups, f'区画{chunk}に小物がない（空のファイルはエンジンで読めない）'
        report['props'].append(export_tkm(output / f'DiscoveryStageProps_{chunk}.tkm', chunk_groups, flat_shading=True))
    used = sorted(set(forest) | {'Q_Rocks.png'})
    for name in used:
        src_png, size, recolor = bs.QUAT_TEXTURES[name]
        bs.prepare_texture(source / 'Textures' / src_png, output / name.replace('.png', '.dds'), size, recolor)
    c_pos, c_uv, c_tri = collision.arrays()
    report['collision'] = export_tkm(output / 'DiscoveryStageCollision.tkm', [('DiscoveryPalette.dds', c_pos, c_uv, c_tri)])
    bs.write_dds(output / 'TerrainSurface.dds', 256, 4, bs.terrain_texture_rows())
    bs.write_dds(output / 'DiscoveryPalette.dds', 16, 16, bs.palette_rows())

    # 読み直して、空の部品がないこと・インデックスが範囲内であることを確かめる
    for f in sorted(output.glob('*.tkm')):
        for texs, verts, ids in read_tkm(f):
            assert len(ids) > 0, f'{f.name}に空の部品がある'
            assert ids.min() >= 0 and ids.max() < len(verts), f'{f.name}の番号が範囲外'
    report['placements'] = len(placements)
    layout = dict(floors=FLOORS, terraces=TERRACES, ledges=LEDGES, gorge=GORGE, bridge=BRIDGE, tower=TOWER,
                  tower_platforms=TOWER_PLATFORMS, tower_bridge=TOWER_BRIDGE, battles=BATTLES,
                  return_points=RETURN_POINTS, goal=GOAL, cameras=CAMERAS, placements=placements, report=report,
                  breakable_rocks=[])
    (output / 'DiscoveryStageLayout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def walk_samples(step=150.0):
    """歩ける場所（床・段・足場・橋の上）を一定間隔で並べる。カメラの確認に使う。"""
    pts = []
    for x in np.arange(GRID_X[0], GRID_X[1], step):
        for z in np.arange(GRID_Z[0], GRID_Z[1], step):
            d, fy = walk_info(np.array([x]), np.array([z]))
            if d[0] > -40 or (GORGE['x0'] < x < GORGE['x1'] and GORGE['z0'] < z < GORGE['z1']):
                continue
            y = float(fy[0])
            for x0, x1, z0, z1, top, kind in TERRACES:
                if x0 <= x <= x1 and z0 <= z <= z1:
                    y = max(y, top)
            for l in LEDGES:
                x0, x1, z0, z1 = l['box']
                if x0 <= x <= x1 and z0 <= z <= z1:
                    y = max(y, l['top'])
            pts.append(np.array([x, y, z]))
    for z in np.arange(BRIDGE['z0'], BRIDGE['z1'], step):
        pts.append(np.array([BRIDGE['x'], BRIDGE['top'], z]))
    for z in np.arange(TOWER_BRIDGE['z0'], TOWER_BRIDGE['z1'], step):
        pts.append(np.array([TOWER_BRIDGE['x'], TOWER_BRIDGE['top'], z]))
    for a, b, c, d, h in TOWER_PLATFORMS:
        pts.append(np.array([(a + b) / 2, h, (c + d) / 2]))
    return pts


if __name__ == '__main__':
    rep = build(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    print(json.dumps(rep, indent=1, ensure_ascii=False))
