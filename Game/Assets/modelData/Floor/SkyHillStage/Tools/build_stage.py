"""ディスカバリー風ステージの生成スクリプト（AI制作）。Blender不要、Python + numpyだけで動く。

使い方:
    python build_stage.py <KayKitのobjとforest_texture.pngがあるフォルダ> <出力フォルダ>

ゲーム座標: Yが高さ、+Zが進行方向。tkmにはゲーム座標をそのまま書き込む。
三角形は「(v1-v0)×(v2-v0)の右手系の外積が表側を向く」順で書く
（既存のForestTrail.tkmで、保存された法線と一致することを確認済み）。

配置（床・壁・敵・カメラ）はLAYOUTに集約している。数値を変えたら再実行し、
出力されるStageLayout.txtの内容をStage.cpp・FixedCameraController.cppへ反映する。
"""
import json
import math
import random
import struct
import sys
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# 1. レイアウト（ゲーム座標）
# ---------------------------------------------------------------------------
# 床の種類
#   ellipse : 楕円の広場。center=(x,y,z)、rx/rzは半径。
#   path    : 折れ線の道。points=[(x,y,z),...]、wは道幅。高さは折れ線に沿って補間。
#   ledge   : 広場の中の高台。center=(x,y,z)、sx/szは幅と奥行き。周りは急な崖になる。
FLOORS = [
    # 1. スタートの草原
    dict(kind='ellipse', name='start', center=(0, 0, -300), rx=900, rz=800),
    dict(kind='path', name='p1', points=[(0, 0, 300), (0, 0, 2400)], w=520),
    # 2. 森の道（キノコ。壁なし）
    dict(kind='ellipse', name='forest', center=(0, 0, 3000), rx=1000, rz=750),
    dict(kind='path', name='p2', points=[(0, 0, 3600), (500, 0, 4400), (1600, 0, 5000)], w=520),
    # 3. 崖下の広場（左右の高台にアーチャー。壁あり）
    dict(kind='ellipse', name='cliff_arena', center=(1800, 0, 6200), rx=1400, rz=1100),
    dict(kind='ledge', name='cliff_ledge_l', center=(620, 140, 6250), sx=380, sz=1000, style='deck'),
    dict(kind='ledge', name='cliff_ledge_r', center=(2980, 140, 6250), sx=380, sz=1000, style='deck'),
    # 高台へ登るための段差（高さ70。ジャンプで届く高さは約83）
    dict(kind='ledge', name='cliff_step_l', center=(910, 70, 6600), sx=200, sz=240, style='crate'),
    dict(kind='ledge', name='cliff_step_r', center=(2690, 70, 5850), sx=200, sz=240, style='crate'),
    # 4. 岩の道（ボムで壊す岩。脇に寄り道）
    dict(kind='path', name='p3', points=[(1800, 0, 7200), (1800, 0, 10400)], w=600),
    dict(kind='path', name='pocket_path', points=[(2050, 0, 9900), (2400, 0, 9900)], w=320),
    dict(kind='ellipse', name='pocket', center=(2750, 0, 9900), rx=450, rz=420),
    # 5. 谷の橋（コウモリ）
    dict(kind='path', name='p5', points=[(1800, 0, 10400), (1300, 0, 11050), (600, 0, 11350)], w=560),
    dict(kind='path', name='bridge_line', points=[(600, 0, 11350), (600, 0, 13650)], w=520),
    # 6. 胞子の窪地（植物。低い場所）
    dict(kind='path', name='p6', points=[(600, 0, 13650), (600, 0, 14000), (600, -250, 14620)], w=560),
    dict(kind='ellipse', name='hollow', center=(600, -250, 15500), rx=1150, rz=900),
    dict(kind='path', name='p7', points=[(600, -250, 16300), (900, -250, 16650), (1600, 0, 17250), (2400, 0, 17650)], w=560),
    # 7. 大広場（混合戦。壁あり）
    dict(kind='ellipse', name='plaza', center=(2400, 0, 18900), rx=1700, rz=1300),
    dict(kind='ledge', name='plaza_ledge_l', center=(1050, 140, 19750), sx=520, sz=420, style='ruin'),
    dict(kind='ledge', name='plaza_ledge_r', center=(3750, 140, 19750), sx=520, sz=420, style='ruin'),
    dict(kind='ledge', name='plaza_step_l', center=(1410, 70, 19850), sx=200, sz=220, style='block'),
    dict(kind='ledge', name='plaza_step_r', center=(3390, 70, 19850), sx=200, sz=220, style='block'),
    # 8. ボスの前（休憩）
    # 8. 塔を登る：中庭の真ん中に遺跡の塔。外周のらせん状の足場を登り、屋上から橋で闘技場へ渡る
    dict(kind='path', name='p8', points=[(2400, 0, 20100), (2550, 0, 20500), (2650, 0, 20800)], w=560),
    dict(kind='ellipse', name='tower_yard', center=(2400, 0, 21800), rx=1350, rz=1300),
    # 9. ボスの闘技場（周りに高台。壁あり）
    # 9. ボスの闘技場は塔の屋上と同じ高さ（600）。周りに高台（高さ1050）
    dict(kind='ellipse', name='boss_arena', center=(2400, 600, 24900), rx=1600, rz=1500),
    dict(kind='ledge', name='boss_ledge_l', center=(1000, 1050, 25300), sx=460, sz=900, style='ruin'),
    dict(kind='ledge', name='boss_ledge_b', center=(2400, 1050, 26200), sx=1100, sz=420, style='ruin'),
    dict(kind='ledge', name='boss_ledge_r', center=(3800, 1050, 25300), sx=460, sz=900, style='ruin'),
]

# 高台へ登る坂。startが高台側（高い方）、endが広場の床側（低い方）。wは坂の幅。
# 狙うのが苦手な人でも、近づいて戦えるようにする。
RAMPS = []

# 遺跡の塔。center＝(x, z)。
# 外周の足場：ring_inner〜ring_outerの幅で、start_angle（度、+X方向が0、+Z方向が90）から
# sector_deg度ずつsectors個並べる。k番目の足場の高さはstep×(k+1)。ジャンプで届く高さは約83なので、stepは60。
# 四角い塔：Medieval Villageの部品（2m単位のマス目）で組みやすいよう、真上から見て正方形にする。
# core_half：塔の幅の半分。足場は塔の外側を、南東→北→西の順に反時計回りで並び、60ずつ高くなる。
TOWER = dict(center=(2400, 21800), core_half=320)
TOWER_TOP = 600.0  # 塔の屋上の高さ
# 足場：(x0, x1, z0, z1, 上面の高さ)。ジャンプで届く高さは約83なので、隣どうしの差は60。
# 東側（南→北）、北側（東→西）、西側（北→南）の順。最後の600は南西の見晴らし台で、540の足場から屋上へ上がる
TOWER_PLATFORMS = [
    (2720, 3120, 21080, 21440, 60), (2720, 3120, 21440, 21800, 120), (2720, 3120, 21800, 22160, 180),
    (2720, 3120, 22160, 22520, 240),
    (2400, 2720, 22120, 22520, 300), (2080, 2400, 22120, 22520, 360), (1680, 2080, 22120, 22520, 420),
    (1680, 2080, 21800, 22120, 480), (1680, 2080, 21480, 21800, 540), (1680, 2080, 21080, 21480, 600),
]
# 塔の屋上から闘技場へ渡る橋（Z方向）。崖の部分は地形を切り欠いて通す。
TOWER_BRIDGE = dict(x=2400, z0=22080, z1=23520, w=440, top=600.0, thickness=40.0)

# 橋の下の谷。この範囲の地面はGORGE_Yまで落ちる。
GORGE = dict(x0=-900, x1=3700, z0=11850, z1=13150)
GORGE_Y = -1500.0
# 谷の壁の急さ。内側へ1進むごとに何下がるか。
GORGE_WALL_STEEPNESS = 2.6
BRIDGE = dict(x=600, z0=11750, z1=13250, w=480, top=0.0, thickness=40.0)

# 外側の崖の高さと、立ち上がりの急さ（小さいほど急）。
CLIFF_RISE = 950.0
CLIFF_SCALE = 170.0

# 壊せる岩。scaleは(幅, 高さ, 奥行き)。C++側のBreakableRockに同じ値を渡す。
BREAKABLE_ROCKS = [
    dict(name='road_block', position=(1800, 0, 9300), scale=(900, 420, 420), rotation_y=0),
    dict(name='pocket_block', position=(2250, 0, 9900), scale=(320, 300, 540), rotation_y=0),
]

# 戦闘エリア。main=Trueは壁で道をふさぐ（主ルート）。
#   entry: 戦闘開始の範囲（中心, 半分の大きさ）
#   gate : 壁の位置・幅・Y回転（度）
BATTLES = [
    dict(name='forest', main=False,
         entry=((0, 0, 3000), (1000, 600, 750)),
         spawns=[((-300, 3, 3200), 'Mushroom'), ((250, 3, 3350), 'Mushroom'), ((0, 3, 3550), 'Mushroom')]),
    dict(name='cliff_arena', main=True,
         entry=((1800, 0, 6300), (1250, 600, 950)),
         gate=((1800, 0, 7330), 1100, 0),
         focus=((1800, 950, 6300), (1800, 250, 7400)),
         spawns=[((620, 143, 5950), 'GoblinArcher'), ((620, 143, 6550), 'GoblinArcher'),
                 ((2980, 143, 6450), 'GoblinArcher'),
                 ((1500, 3, 6500), 'Mushroom'), ((2100, 3, 6650), 'Mushroom'), ((1800, 3, 6850), 'Mushroom')]),
    dict(name='rock_road', main=False,
         entry=((1800, 0, 8400), (450, 600, 600)),
         spawns=[((1650, 3, 8800), 'Mushroom'), ((1950, 3, 8900), 'Mushroom')]),
    dict(name='pocket', main=False,
         entry=((2750, 0, 9900), (420, 600, 400)),
         spawns=[((2650, 3, 9750), 'Mushroom'), ((2900, 3, 9900), 'Mushroom'), ((2700, 3, 10100), 'Plant')]),
    dict(name='bridge', main=False,
         entry=((600, 0, 11700), (700, 800, 450)),
         spawns=[((300, 420, 12300), 'Bat'), ((900, 450, 12750), 'Bat'), ((600, 400, 13200), 'Bat')]),
    dict(name='hollow', main=False,
         entry=((600, -250, 15400), (1100, 600, 850)),
         spawns=[((150, -247, 15900), 'Plant'), ((1100, -247, 15150), 'Plant'),
                 ((500, -247, 15450), 'Mushroom'), ((850, -247, 15950), 'Mushroom')]),
    dict(name='plaza', main=True,
         entry=((2400, 0, 18900), (1600, 600, 1150)),
         gate=((2400, 0, 20230), 1100, 0),
         focus=((2400, 1050, 19300), (2400, 250, 20300)),
         spawns=[((1000, 143, 19700), 'GoblinArcher'), ((3800, 143, 19700), 'GoblinArcher'),
                 ((2000, 3, 18600), 'Mushroom'), ((2400, 3, 18600), 'Mushroom'), ((2800, 3, 18600), 'Mushroom'),
                 ((2000, 3, 19000), 'Mushroom'), ((2400, 3, 19000), 'Mushroom'), ((2800, 3, 19000), 'Mushroom'),
                 ((2200, 3, 19400), 'Mushroom'), ((2600, 3, 19400), 'Mushroom'),
                 ((1700, 3, 19300), 'Plant'),
                 ((2000, 420, 19500), 'Bat'), ((2900, 420, 19500), 'Bat')]),
    dict(name='boss', main=True,
         entry=((2400, 600, 24900), (1350, 600, 1000)),
         gate=((2400, 600, 23430), 1100, 0),
         focus=((2400, 1800, 23900), (2400, 700, 25500)),
         spawns=[((1000, 1053, 25100), 'GoblinArcher'), ((3800, 1053, 25100), 'GoblinArcher'),
                 ((2100, 1053, 26200), 'GoblinArcher'), ((2700, 1053, 26200), 'GoblinArcher'),
                 ((2100, 603, 24800), 'Mushroom'), ((2700, 603, 24800), 'Mushroom'),
                 ((2400, 603, 25200), 'Plant'),
                 ((1900, 1050, 25400), 'Bat'), ((2900, 1050, 25400), 'Bat')]),
    # 8：塔を登る。足場の上にキノコ、屋上にアーチャー、塔の周りにコウモリ。素通り（登るだけ）もできる
    dict(name='tower', main=False,
         entry=((2400, 0, 21800), (1300, 900, 1250)),
         spawns=[((2920, 243, 22340), 'Mushroom'), ((1880, 423, 22320), 'Mushroom'),
                 ((2400, 603, 21650), 'GoblinArcher'),
                 ((1900, 450, 21000), 'Bat'), ((2950, 700, 21650), 'Bat')]),
]

# 落下時に戻る地点（進行順）。
RETURN_POINTS = [(0, 0, -650), (0, 0, 3000), (1800, 0, 7600), (1800, 0, 10700), (600, 0, 11400),
                 (600, -250, 14900), (2400, 0, 17750), (2650, 0, 20800), (2400, 600, 21800), (2400, 600, 23800)]
GOAL = (2400, 600, 25500)

# 固定カメラの区間。start→endの線分に一番近い区間の設定を使う。
#   offset: 注視点からカメラへのずらし量 / target: プレイヤーから注視点へのずらし量
CAMERAS = [
    dict(name='スタート〜森の道', start=(0, 0, -1100), end=(0, 0, 3600), offset=(0, 650, -1300), target=(0, 150, 0)),
    dict(name='右へ曲がる道', start=(0, 0, 3600), end=(1600, 0, 5000), offset=(-300, 700, -1300), target=(0, 150, 0)),
    dict(name='崖下の広場', start=(1800, 0, 5200), end=(1800, 0, 7300), offset=(0, 1000, -1500), target=(0, 150, 200)),
    dict(name='岩の道', start=(1800, 0, 7300), end=(1800, 0, 10350), offset=(0, 1150, -950), target=(0, 100, 150)),
    dict(name='橋への道', start=(1800, 0, 10400), end=(600, 0, 11350), offset=(-200, 800, -1200), target=(0, 150, 0)),
    dict(name='谷の橋（横から）', start=(600, 0, 11450), end=(600, 0, 13600), offset=(1500, 600, -250), target=(0, 100, 0)),
    dict(name='胞子の窪地（見下ろし）', start=(600, 0, 13700), end=(600, -250, 16250), offset=(0, 1500, -650), target=(0, 100, 150)),
    dict(name='大広場への坂', start=(600, -250, 16300), end=(2400, 0, 17650), offset=(-300, 800, -1200), target=(0, 150, 0)),
    dict(name='大広場（高めの引き）', start=(2400, 0, 17700), end=(2400, 0, 20150), offset=(0, 1300, -1600), target=(0, 150, 200)),
    # 塔の周りでは、塔の中心からプレイヤーへの水平な向きにカメラを置き、塔の方を向かせる（回り込み）。
    # offsetは回り込みに入る前後の補間で使う仮の値。実際の位置はorbitの値から毎フレーム計算する
    dict(name='塔を登る（回り込み）', start=(2400, 0, 20200), end=(2400, 0, 22900), offset=(0, 650, -1300), target=(0, 150, 0),
         orbit=dict(center=(2400, 0, 21800), distance=650, height=550, top_height=570)),
    dict(name='ボスの闘技場', start=(2400, 600, 23400), end=(2400, 600, 26300), offset=(0, 1400, -1700), target=(0, 150, 250)),
]

# 建造物の素材のフォルダ（objと、texフォルダに画像）。コマンドラインの3つ目の引数で変えられる。
BUILDING_SOURCE = '/home/claude/work/build'

# 木や草花のモデルを分ける区画の数（Z方向）。Stage.cppのPropChunkCountと同じにする。
PROP_CHUNK_COUNT = 6

# 地形グリッドの範囲と間隔。
GRID_X = (-3400.0, 6800.0)
GRID_Z = (-2400.0, 28000.0)
GRID_STEP = 80.0

# ---------------------------------------------------------------------------
# 2. 床と地形の高さ
# ---------------------------------------------------------------------------

def floor_query(floor, x, z):
    """床の端からの符号付き距離（内側が負）と、その位置での床の高さを返す。x,zはnumpy配列。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    if floor['kind'] == 'ellipse':
        cx, cy, cz = floor['center']
        dx = (x - cx) / floor['rx']
        dz = (z - cz) / floor['rz']
        r = np.sqrt(dx * dx + dz * dz)
        dist = (r - 1.0) * min(floor['rx'], floor['rz'])
        return dist, np.full_like(x, float(cy))
    if floor['kind'] == 'path':
        pts = floor['points']
        best = np.full_like(x, np.inf)
        best_y = np.zeros_like(x)
        for (ax, ay, az), (bx, by, bz) in zip(pts[:-1], pts[1:]):
            vx, vz = bx - ax, bz - az
            length2 = vx * vx + vz * vz
            t = np.clip(((x - ax) * vx + (z - az) * vz) / length2, 0.0, 1.0)
            px, pz = ax + t * vx, az + t * vz
            d = np.hypot(x - px, z - pz)
            y = ay + t * (by - ay)
            closer = d < best
            best = np.where(closer, d, best)
            best_y = np.where(closer, y, best_y)
        return best - floor['w'] / 2.0, best_y
    raise ValueError(floor['kind'])


def ledge_distance(ledge, x, z):
    """高台の長方形（角は丸める）の外側への距離。内側は0。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    cx, cy, cz = ledge['center']
    hx, hz = ledge['sx'] / 2.0, ledge['sz'] / 2.0
    corner = 60.0
    qx = np.maximum(np.abs(x - cx) - (hx - corner), 0.0)
    qz = np.maximum(np.abs(z - cz) - (hz - corner), 0.0)
    return np.maximum(np.hypot(qx, qz) - corner, 0.0)


def ramp_query(ramp, x, z):
    """坂の端からの距離（内側は負）と、坂の上での高さ。坂の両端の外側は高さが続かないよう遠くにする。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    (ax, ay, az), (bx, by, bz) = ramp['start'], ramp['end']
    vx, vz = bx - ax, bz - az
    length = math.hypot(vx, vz)
    ux, uz = vx / length, vz / length
    along = (x - ax) * ux + (z - az) * uz          # 坂の向きに沿った距離（0=高い側、length=低い側）
    across = np.abs(-(x - ax) * uz + (z - az) * ux)  # 坂の中心線からの横の距離
    t = np.clip(along / length, 0.0, 1.0)
    height = ay + (by - ay) * t
    outside_along = np.maximum(np.maximum(-along, along - length), 0.0)
    dist = np.maximum(across - ramp['w'] / 2.0, outside_along)
    return dist, height


WALKABLE = [f for f in FLOORS if f['kind'] in ('ellipse', 'path')]
LEDGES = [f for f in FLOORS if f['kind'] == 'ledge']


def walk_info(x, z):
    """一番近い床までの距離と、床の高さ（近い床どうしの重み付き平均）。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    results = [floor_query(f, x, z) for f in WALKABLE]
    dists = np.stack([r[0] for r in results])
    heights = np.stack([r[1] for r in results])
    nearest = dists.min(axis=0)
    # 近い床ほど重く。床の境目で高さが段にならないようにする。
    weights = np.exp(-np.clip((dists - nearest) / 120.0, 0, 50))
    inside = dists <= 0
    # 床の内側にいる場合は、内側の床だけで高さを決める（高さが一番低いものを採用）。
    inside_any = inside.any(axis=0)
    inside_height = np.where(inside, heights, np.inf).min(axis=0)
    blended = (heights * weights).sum(axis=0) / weights.sum(axis=0)
    floor_height = np.where(inside_any, inside_height, blended)
    return nearest, floor_height


def terrain_height(x, z):
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    nearest, floor_height = walk_info(x, z)
    outside = np.maximum(nearest, 0.0)
    rise = CLIFF_RISE * (1.0 - np.exp(-outside / CLIFF_SCALE))
    # 崖の上はなだらかにうねらせる（床から離れるほど強く）。
    shoulder = np.minimum(1.0, outside / 1500.0) * (160 * np.sin(x / 1700 + z / 3100) + 110 * np.cos(z / 2300 - x / 2900))
    y = floor_height + rise + shoulder
    for ramp in RAMPS:
        d, ry = ramp_query(ramp, x, z)
        y = np.maximum(y, ry - 7.0 * np.maximum(d, 0.0))
    # 塔から闘技場への橋が通る所は、崖を橋の下まで切り欠く
    tb = TOWER_BRIDGE
    in_notch = (np.abs(x - tb['x']) < tb['w'] / 2 + 70) & (z > tb['z0']) & (z < tb['z1']) & (nearest > 0)
    y = np.where(in_notch, np.minimum(y, tb['top'] - 50.0), y)
    # 谷：縁から内側へ進むほど深くなる急な斜面（垂直の板にしない）。
    inside_x = np.minimum(x - GORGE['x0'], GORGE['x1'] - x)
    inside_z = np.minimum(z - GORGE['z0'], GORGE['z1'] - z)
    inside = np.minimum(inside_x, inside_z)
    in_gorge = inside > 0
    gorge_y = np.maximum(GORGE_Y, y - GORGE_WALL_STEEPNESS * inside)
    y = np.where(in_gorge, gorge_y, y)
    return y


def dirt_amount(x, z):
    """道の中央ほど1。広場は中央に土の部分を作る。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    amount = np.zeros_like(x)
    for f in WALKABLE:
        d, _ = floor_query(f, x, z)
        if f['kind'] == 'path':
            # 道の端から内側へ、幅の3割分は草を残す
            inner = d + f['w'] * 0.32
            amount = np.maximum(amount, np.clip(-inner / 110.0, 0, 1))
        else:
            # 広場は半径の5割くらいの内側を土にする
            inner = d + min(f['rx'], f['rz']) * 0.55
            amount = np.maximum(amount, np.clip(-inner / 220.0, 0, 1) * 0.85)
    for ramp in RAMPS:
        d, _ = ramp_query(ramp, x, z)
        amount = np.maximum(amount, np.clip(-(d + ramp['w'] * 0.15) / 50.0, 0, 1))
    return amount


# ---------------------------------------------------------------------------
# 3. メッシュをためる入れ物
# ---------------------------------------------------------------------------
class MeshBuilder:
    def __init__(self):
        self.positions = []  # (n,3)
        self.uvs = []        # (n,2) tkmの向き（上が0）
        self.triangles = []  # (m,3) 表側が右手系の外積の向き
        self.count = 0

    def add(self, positions, uvs, triangles):
        positions = np.asarray(positions, dtype=np.float64)
        uvs = np.asarray(uvs, dtype=np.float64)
        triangles = np.asarray(triangles, dtype=np.int64)
        assert positions.shape[0] == uvs.shape[0]
        self.positions.append(positions)
        self.uvs.append(uvs)
        self.triangles.append(triangles + self.count)
        self.count += positions.shape[0]

    def arrays(self):
        if not self.positions:
            return np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 3), dtype=np.int64)
        return np.concatenate(self.positions), np.concatenate(self.uvs), np.concatenate(self.triangles)


def box_mesh(x0, y0, z0, x1, y1, z1, uv):
    """軸に沿った箱。外向きが表。"""
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
         (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    quads = [(4, 7, 6, 5),  # 上 (+y)
             (0, 1, 2, 3),  # 下 (-y)
             (0, 4, 5, 1),  # -z
             (2, 6, 7, 3),  # +z
             (1, 5, 6, 2),  # +x
             (3, 7, 4, 0)]  # -x
    positions, uvs, tris = [], [], []
    for q in quads:
        base = len(positions)
        for i in q:
            positions.append(p[i]); uvs.append(uv)
        tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    pos = np.array(positions, dtype=np.float64)
    tri = np.array(tris)
    # 外積の向きが外側になっているか確認し、逆なら入れ替える。
    center = pos.mean(axis=0)
    for i, (a, b, c) in enumerate(tri):
        n = np.cross(pos[b] - pos[a], pos[c] - pos[a])
        if np.dot(n, (pos[a] + pos[b] + pos[c]) / 3 - center) < 0:
            tri[i] = (a, c, b)
    return pos, np.array(uvs), tri


# ---------------------------------------------------------------------------
# 4. テクスチャ（DDS）
# ---------------------------------------------------------------------------

def write_dds(path, width, height, rgba_rows):
    header = bytearray(128)
    header[:4] = b'DDS '
    struct.pack_into('<7I', header, 4, 124, 0x100f, height, width, width * 4, 0, 0)
    struct.pack_into('<8I', header, 76, 32, 0x41, 0, 32, 0xff, 0xff00, 0xff0000, 0xff000000)
    struct.pack_into('<I', header, 108, 0x1000)
    data = bytearray()
    for row in rgba_rows:
        for px in row:
            data.extend(px)
    assert len(data) == width * height * 4
    Path(path).write_bytes(bytes(header) + bytes(data))


# 色はQuaternius Stylized Nature MegaKitの見本画像に合わせる（明るい黄緑の草、黄土色の道、緑がかった灰色の岩）
GRASS = (128, 176, 62)
GRASS_DARK = (96, 146, 58)
DIRT = (200, 176, 112)
ROCK = (150, 152, 128)
ROCK_DARK = (118, 122, 102)


def lerp_colour(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


def terrain_texture_rows():
    """256x4。u=傾き（0平ら→1崖）、行0=草、行1=土。"""
    rows = []
    for base in (GRASS, DIRT, GRASS_DARK, GRASS):
        row = []
        for i in range(256):
            u = i / 255
            if u < 0.45:
                c = lerp_colour(base, base, 0)
            elif u < 0.75:
                c = lerp_colour(base, ROCK, (u - 0.45) / 0.30)
            else:
                c = lerp_colour(ROCK, ROCK_DARK, (u - 0.75) / 0.25)
            row.append(c)
        rows.append(row)
    return rows


# 16x16の色見本。4x4マスごとに1色。
PALETTE = [(150, 104, 62), (112, 78, 48), (196, 160, 106), (112, 106, 98),
           (148, 141, 128), (196, 64, 52), (240, 220, 160), (80, 60, 40),
           (112, 150, 78), (150, 124, 98), (63, 163, 179), (230, 200, 90),
           (180, 173, 156), (60, 60, 60), (180, 140, 90), (100, 80, 60)]
WOOD, WOOD_DARK, WOOD_LIGHT = 0, 1, 2
ROPE = 14


def palette_rows():
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            c = PALETTE[(y // 4) * 4 + x // 4]
            row.append((*c, 255))
        rows.append(row)
    return rows


def palette_uv(index):
    # tkmのUV（上が0）。マスの中心を指す。
    return ((index % 4 + 0.5) / 4, (index // 4 + 0.5) / 4)


# ---------------------------------------------------------------------------
# 5. KayKitのobj読み込み
# ---------------------------------------------------------------------------
class Prop:
    def __init__(self, path):
        vs, vts, faces = [], [], []
        for line in Path(path).read_text().splitlines():
            parts = line.split()
            if not parts:
                continue
            if parts[0] == 'v':
                vs.append(tuple(map(float, parts[1:4])))
            elif parts[0] == 'vt':
                vts.append(tuple(map(float, parts[1:3])))
            elif parts[0] == 'f':
                corners = []
                for c in parts[1:]:
                    ids = c.split('/')
                    corners.append((int(ids[0]) - 1, int(ids[1]) - 1))
                for i in range(1, len(corners) - 1):
                    faces.append((corners[0], corners[i], corners[i + 1]))
        key_to_index = {}
        positions, uvs, tris = [], [], []
        for face in faces:
            tri = []
            for vi, ti in face:
                key = (vi, ti)
                if key not in key_to_index:
                    key_to_index[key] = len(positions)
                    positions.append(vs[vi])
                    u, v = vts[ti]
                    uvs.append((u, 1.0 - v))
                tri.append(key_to_index[key])
            tris.append(tri)
        pos = np.array(positions)
        low, high = pos.min(axis=0), pos.max(axis=0)
        height = high[1] - low[1]
        pivot = np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
        self.positions = (pos - pivot) / height  # 高さ1、底の中心が原点
        self.uvs = np.array(uvs)
        self.triangles = np.array(tris)
        self.footprint = ((high[0] - low[0]) / height, (high[2] - low[2]) / height)

    def transformed(self, position, height, angle, scale_xyz=None):
        s = np.array(scale_xyz, dtype=np.float64) if scale_xyz is not None else np.array([height] * 3, dtype=np.float64)
        p = self.positions * s
        c, si = math.cos(angle), math.sin(angle)
        x = p[:, 0] * c + p[:, 2] * si
        z = -p[:, 0] * si + p[:, 2] * c
        out = np.stack([x, p[:, 1], z], axis=1) + np.array(position, dtype=np.float64)
        return out, self.uvs, self.triangles


# ---------------------------------------------------------------------------
# 5.5 Quaternius Stylized Nature MegaKit（複数マテリアルのobj）
# ---------------------------------------------------------------------------
# 葉のテクスチャ（*_C.png）は形だけを表す単色の型紙で、配布元では専用のシェーダーで色を付けている。
# K2Engineの標準シェーダーではそのまま単色になるので、用途ごとに色とグラデーションを焼き込んだ画像を作る。
# 葉や花は透明部分があり、エンジンのG-Buffer描画（アルファ0.2未満を捨てる）でくり抜かれる。
LEAF_MATERIALS = {'Leaves_NormalTree', 'Leaves_Pine', 'Leaves_TwistedTree', 'Leaves', 'Flowers', 'Grass'}


class MultiProp:
    """マテリアルごとに三角形を分けて持つ部品。高さ1・底の中心が原点に正規化する。"""

    def __init__(self, obj_path, material_textures, double_sided=True):
        vs, vts, groups = [], [], {}
        current = None
        for line in Path(obj_path).read_text().splitlines():
            parts = line.split()
            if not parts:
                continue
            if parts[0] == 'v':
                vs.append(tuple(map(float, parts[1:4])))
            elif parts[0] == 'vt':
                vts.append(tuple(map(float, parts[1:3])))
            elif parts[0] == 'usemtl':
                current = parts[1]
                groups.setdefault(current, [])
            elif parts[0] == 'f':
                corners = []
                for c in parts[1:]:
                    ids = c.split('/')
                    corners.append((int(ids[0]) - 1, int(ids[1]) - 1 if len(ids) > 1 and ids[1] else 0))
                for i in range(1, len(corners) - 1):
                    groups.setdefault(current, []).append((corners[0], corners[i], corners[i + 1]))
        allpos = np.array(vs)
        low, high = allpos.min(axis=0), allpos.max(axis=0)
        height = high[1] - low[1]
        pivot = np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
        self.footprint = ((high[0] - low[0]) / height, (high[2] - low[2]) / height)
        self.parts = []
        for material, faces in groups.items():
            key_to_index, positions, uvs, tris = {}, [], [], []
            for face in faces:
                tri = []
                for vi, ti in face:
                    key = (vi, ti)
                    if key not in key_to_index:
                        key_to_index[key] = len(positions)
                        positions.append(vs[vi])
                        u, v = vts[ti] if vts else (0.5, 0.5)
                        uvs.append((u, 1.0 - v))
                    tri.append(key_to_index[key])
                tris.append(tri)
            pos = (np.array(positions) - pivot) / height
            uv = np.array(uvs)
            tri = np.array(tris)
            if double_sided and material in LEAF_MATERIALS:
                # 葉は板1枚なので、裏からも見えるよう裏向きの三角形を別の頂点で足す。
                # 木の樹冠は外側からしか見えず、頂点が倍になって重いので足さない
                n = len(pos)
                pos = np.concatenate([pos, pos]); uv = np.concatenate([uv, uv])
                tri = np.concatenate([tri, tri[:, [0, 2, 1]] + n])
            self.parts.append((material_textures.get(material, material + '.png'), pos, uv, tri))

    def transformed(self, position, height, angle, scale_xyz=None):
        s = np.array(scale_xyz, dtype=np.float64) if scale_xyz is not None else np.array([height] * 3, dtype=np.float64)
        c, si = math.cos(angle), math.sin(angle)
        out = []
        for texture, pos, uv, tri in self.parts:
            p = pos * s
            x = p[:, 0] * c + p[:, 2] * si
            z = -p[:, 0] * si + p[:, 2] * c
            out.append((texture, np.stack([x, p[:, 1], z], axis=1) + np.array(position, dtype=np.float64), uv, tri))
        return out


def write_dds_mips(path, image):
    """RGBA画像を、ミップマップ付きの非圧縮DDSで書き出す（遠くでも葉がちらつきにくい）。"""
    from PIL import Image
    w, h = image.size
    levels = [image]
    while w > 1 or h > 1:
        w, h = max(1, w // 2), max(1, h // 2)
        levels.append(levels[-1].resize((w, h), Image.BOX))
    header = bytearray(128)
    header[:4] = b'DDS '
    # flags: CAPS|HEIGHT|WIDTH|PITCH|PIXELFORMAT|MIPMAPCOUNT
    struct.pack_into('<7I', header, 4, 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000 | 0x20000, image.size[1], image.size[0], image.size[0] * 4, 0, len(levels))
    struct.pack_into('<8I', header, 76, 32, 0x41, 0, 32, 0xff, 0xff00, 0xff0000, 0xff000000)
    struct.pack_into('<I', header, 108, 0x1000 | 0x8 | 0x400000)
    data = b''.join(level.tobytes() for level in levels)
    Path(path).write_bytes(bytes(header) + data)


def prepare_texture(source_png, output_dds, max_size, recolor=None):
    """pngを読み、透明部分の色をにじませないよう整えて、必要なら色を焼き込み、DDSにする。"""
    from PIL import Image
    image = Image.open(source_png).convert('RGBA')
    if max(image.size) > max_size:
        scale = max_size / max(image.size)
        image = image.resize((max(1, int(image.size[0] * scale)), max(1, int(image.size[1] * scale))), Image.LANCZOS)
    a = np.asarray(image).astype(np.float64)
    alpha = a[:, :, 3]
    opaque = alpha > 128
    if recolor is not None:
        dark, light = np.array(recolor[0], float), np.array(recolor[1], float)
        h, w = alpha.shape
        # 下（vが大きい）ほど暗く、上ほど明るく。さらに形の中心ほど少し暗くして立体感を出す
        yy = np.linspace(1.0, 0.0, h)[:, None] * np.ones((1, w))
        from scipy.ndimage import distance_transform_edt
        edge = distance_transform_edt(opaque)
        edge = np.clip(edge / max(edge.max(), 1) * 3.0, 0, 1)
        t = np.clip(0.25 + 0.55 * yy + 0.35 * (1 - edge), 0, 1)
        colour = dark[None, None, :] * (1 - t[..., None]) + light[None, None, :] * t[..., None]
        a[:, :, :3] = np.where(opaque[..., None], colour, a[:, :, :3])
    if (~opaque).any() and opaque.any():
        # 透明部分の色は、不透明部分の平均色にする（縮小したとき縁がピンクにならないように）
        a[~opaque, :3] = a[opaque, :3].mean(axis=0)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    write_dds_mips(output_dds, out)


# 用途ごとのテクスチャ。キー＝tkmに書く名前（エンジンは拡張子をddsに替えて読む）
#   (元のpng, 最大サイズ, 焼き込む色(暗い, 明るい) または None)
QUAT_TEXTURES = {
    'Q_Bark.png': ('Bark_NormalTree.png', 512, None),
    'Q_BarkTwisted.png': ('Bark_TwistedTree.png', 512, None),
    'Q_BarkDead.png': ('Bark_DeadTree.png', 512, None),
    'Q_LeavesTree.png': ('Leaves_NormalTree_C.png', 512, ((58, 120, 30), (176, 222, 84))),
    'Q_LeavesPine.png': ('Leaf_Pine_C.png', 512, ((34, 84, 40), (106, 166, 70))),
    'Q_LeavesAutumn.png': ('Leaves_TwistedTree_C.png', 512, ((196, 64, 28), (255, 170, 60))),
    'Q_LeavesBush.png': ('Leaves_TwistedTree_C.png', 512, ((46, 112, 36), (140, 200, 70))),
    'Q_Leaves.png': ('Leaves.png', 1024, None),
    'Q_Flowers.png': ('Flowers.png', 512, None),
    'Q_Grass.png': ('Grass.png', 256, None),
    'Q_Mushrooms.png': ('Mushrooms.png', 512, None),
    'Q_Rocks.png': ('Rocks_Diffuse.png', 1024, None),
    'Q_PathRocks.png': ('PathRocks_Diffuse.png', 512, None),
}

# 部品ごとに、マテリアル→テクスチャの対応
QUAT_PROPS = {
    'CommonTree_3': {'Bark_NormalTree': 'Q_Bark.png', 'Leaves_NormalTree': 'Q_LeavesTree.png'},
    'CommonTree_5': {'Bark_NormalTree': 'Q_Bark.png', 'Leaves_NormalTree': 'Q_LeavesTree.png'},
    'CommonTree_1': {'Bark_NormalTree': 'Q_Bark.png', 'Leaves_NormalTree': 'Q_LeavesTree.png'},
    'Pine_5': {'Bark_NormalTree': 'Q_Bark.png', 'Leaves_Pine': 'Q_LeavesPine.png'},
    'Pine_1': {'Bark_NormalTree': 'Q_Bark.png', 'Leaves_Pine': 'Q_LeavesPine.png'},
    'TwistedTree_1': {'Bark_TwistedTree': 'Q_BarkTwisted.png', 'Leaves_TwistedTree': 'Q_LeavesAutumn.png'},
    'DeadTree_1': {'Bark_DeadTree': 'Q_BarkDead.png'},
    'Bush_Common': {'Leaves_TwistedTree': 'Q_LeavesBush.png'},
    'Bush_Common_Flowers': {'Leaves_NormalTree': 'Q_LeavesBush.png', 'Flowers': 'Q_Flowers.png'},
    'Grass_Common_Short': {'Grass': 'Q_Grass.png'},
    'Grass_Common_Tall': {'Grass': 'Q_Grass.png'},
    'Grass_Wispy_Short': {'Grass': 'Q_Grass.png'},
    'Fern_1': {'Leaves': 'Q_Leaves.png'},
    'Flower_3_Group': {'Flowers': 'Q_Flowers.png', 'Leaves': 'Q_Leaves.png'},
    'Plant_7': {'Leaves': 'Q_Leaves.png'},
    'Clover_1': {'Leaves': 'Q_Leaves.png'},
    'Mushroom_Common': {'Mushrooms': 'Q_Mushrooms.png'},
    'Rock_Medium_1': {'Rocks': 'Q_Rocks.png'},
    'Rock_Medium_2': {'Rocks': 'Q_Rocks.png'},
    'Rock_Medium_3': {'Rocks': 'Q_Rocks.png'},
    'Pebble_Round_1': {'PathRocks': 'Q_PathRocks.png'},
    'Pebble_Square_2': {'PathRocks': 'Q_PathRocks.png'},
    'RockPath_Round_Small_1': {'PathRocks': 'Q_PathRocks.png'},
}


# ---------------------------------------------------------------------------
# 6. tkmの書き出し
# ---------------------------------------------------------------------------

def export_tkm(path, groups, flat_shading=False):
    """groups: [(テクスチャ名, positions, uvs, triangles), ...]。頂点が多いと複数のメッシュに分ける。"""
    parts = []
    for texture, positions, uvs, triangles in groups:
        if len(triangles) == 0:
            continue
        # 6万頂点を超えないように三角形を分ける（16bitインデックス）
        start = 0
        while start < len(triangles):
            used = {}
            chunk = []
            i = start
            while i < len(triangles):
                tri = triangles[i]
                new = sum(1 for v in tri if v not in used)
                if len(used) + new > 60000:
                    break
                for v in tri:
                    if v not in used:
                        used[v] = len(used)
                chunk.append([used[v] for v in tri])
                i += 1
            order = np.empty(len(used), dtype=np.int64)
            for old, new_index in used.items():
                order[new_index] = old
            parts.append((texture, positions[order], uvs[order], np.array(chunk)))
            start = i
    # flat_shading=Trueにすると、エンジンが「同じ位置の頂点どうしの法線をならす」処理を飛ばす。
    # 裏表の葉（同じ位置に逆向きの面）の法線が打ち消し合って暗くなるのを防ぐため。
    out = [struct.pack('<BBH', 100, 1 if flat_shading else 0, len(parts))]
    total_v = total_t = 0
    for texture, pos, uv, tri in parts:
        out.append(struct.pack('<IIB3x', 1, len(pos), 2))
        name = texture.encode('ascii')
        out += [struct.pack('<I', len(name)), name + b'\0', bytes(16)]
        # 保存する法線は使われない（エンジンが計算し直す）が、念のため面の法線を入れる
        normals = np.zeros_like(pos)
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        fn = np.cross(b - a, c - a)
        for k in range(3):
            np.add.at(normals, tri[:, k], fn)
        lengths = np.linalg.norm(normals, axis=1, keepdims=True)
        normals = np.where(lengths > 0, normals / np.maximum(lengths, 1e-9), np.array([0, 1, 0]))
        vertex = np.zeros(len(pos), dtype=np.dtype([('p', '<f4', 3), ('n', '<f4', 3), ('uv', '<f4', 2), ('w', '<f4', 4), ('i', '<i2', 4)]))
        vertex['p'] = pos
        vertex['n'] = normals
        vertex['uv'] = uv
        vertex['i'] = -1
        assert np.isfinite(pos).all() and np.isfinite(uv).all()
        out.append(vertex.tobytes())
        out.append(struct.pack('<I', len(tri)))
        out.append((tri.astype('<u2') + 1).astype('<u2').tobytes())
        total_v += len(pos)
        total_t += len(tri)
    Path(path).write_bytes(b''.join(out))
    return dict(parts=len(parts), vertices=total_v, triangles=total_t, bytes=Path(path).stat().st_size)


def read_tkm(path):
    """書き出したtkmを読み直して検証する。"""
    d = Path(path).read_bytes()
    _, _, parts = struct.unpack_from('<BBH', d, 0)
    off = 4
    result = []
    for _ in range(parts):
        nm, nv, isz = struct.unpack_from('<IIB', d, off); off += 12
        texs = []
        for _m in range(nm):
            for _s in range(5):
                l = struct.unpack_from('<I', d, off)[0]; off += 4
                if l:
                    texs.append(d[off:off + l].decode()); off += l + 1
        verts = np.frombuffer(d, dtype='<f4', count=nv * 14, offset=off).reshape(nv, 14).copy(); off += nv * 56
        for _m in range(nm):
            n = struct.unpack_from('<I', d, off)[0]; off += 4
            ids = np.frombuffer(d, dtype='<u2' if isz == 2 else '<u4', count=n * 3, offset=off).reshape(n, 3) - 1
            off += n * 3 * isz
        result.append((texs, verts, ids))
    assert off == len(d), (off, len(d))
    return result


# ---------------------------------------------------------------------------
# 6.5 単純な当たり判定
# ---------------------------------------------------------------------------
# 見た目の地形は斜面だらけだが、当たり判定は「平らな床＋まっすぐな見えない壁＋箱」にする。
# キャラクターコントローラーが急な斜面で壁抜けやガタつきを起こすのを防ぐため。
WALL_HEIGHT = 400.0     # 見えない壁の高さ（床から上）
WALL_DEPTH = 60.0       # 壁の下端を床より下げる量（すき間を作らない）


def build_simple_collision(xs, zs):
    col = MeshBuilder()
    uv0 = (0.5, 0.5)
    cx = (xs[:-1] + xs[1:]) / 2
    cz = (zs[:-1] + zs[1:]) / 2
    gcx, gcz = np.meshgrid(cx, cz)
    d, _ = walk_info(gcx, gcz)
    _, corner_h = walk_info(*np.meshgrid(xs, zs))
    in_gorge = (gcx > GORGE['x0']) & (gcx < GORGE['x1']) & (gcz > GORGE['z0']) & (gcz < GORGE['z1'])
    on_bridge = in_gorge & (np.abs(gcx - BRIDGE['x']) < BRIDGE['w'] / 2) & (gcz > BRIDGE['z0']) & (gcz < BRIDGE['z1'])
    # マスの種類：1=歩ける床、2=橋の上（床は橋の箱が受け持つ）、3=谷（落ちる）、0=崖
    # 歩ける床は「マスの中心が床の端から40以上内側」にして、マス全体が見た目の平らな床に収まるようにする。
    kind = np.zeros(gcx.shape, dtype=int)
    kind[(d <= -40.0) & ~in_gorge] = 1
    kind[in_gorge] = 3
    kind[on_bridge] = 2
    # 塔から闘技場への橋の下の崖も「橋」扱い（崖の見えない壁で橋がふさがれないように）
    tb = TOWER_BRIDGE
    on_tower_bridge = (np.abs(gcx - tb['x']) < tb['w'] / 2) & (gcz > tb['z0']) & (gcz < tb['z1'])
    kind[on_tower_bridge & (kind == 0)] = 2
    # 橋マスの橋の高さ（床マスとの間に壁が要るかの判断に使う）
    bridge_top = np.where(on_tower_bridge, tb['top'], BRIDGE['top'])
    nz, nx = kind.shape

    # 床：歩けるマスごとに四角形（道の坂は角の高さで緩い平面になる）
    for j in range(nz):
        for i in range(nx):
            if kind[j, i] != 1:
                continue
            x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]
            h = corner_h[j:j + 2, i:i + 2]
            pts = [(x0, h[0, 0], z0), (x1, h[0, 1], z0), (x1, h[1, 1], z1), (x0, h[1, 0], z1)]
            col.add(pts, [uv0] * 4, [(0, 3, 2), (0, 2, 1)])
    # 谷底（落ちた敵や弾の受け止め用）
    col.add(*box_mesh(GORGE['x0'], GORGE_Y - 40, GORGE['z0'], GORGE['x1'], GORGE_Y, GORGE['z1'], uv0))

    def wall(p0, p1, y0, y1):
        # 2点を結ぶ垂直の四角形。表裏の両方に三角形を置き、どちらから当たっても止まるようにする。
        (ax, az), (bx, bz) = p0, p1
        pts = [(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)]
        col.add(pts, [uv0] * 4, [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)])

    def needs_wall(a, b, floor_y=None, top=None):
        # 歩ける床と、崖・谷の境目に壁を立てる。橋と谷（手すりがある）の間には立てない。
        # 橋と床の間は、高さがほぼ同じなら立てない（橋の入口）。高さが違えば立てる（中庭の上を通る橋）。
        if (a == 1 and b in (0, 3)) or (b == 1 and a in (0, 3)):
            return True
        if {a, b} == {1, 2} and floor_y is not None:
            return abs(top - floor_y) > 100.0
        return False

    for j in range(nz):
        for i in range(nx):
            a = kind[j, i]
            # 右隣（+X）との境目
            if i + 1 < nx and needs_wall(a, kind[j, i + 1], corner_h[j, i + 1], bridge_top[j, i + 1 if kind[j, i + 1] == 2 else i]):
                x = xs[i + 1]
                y = corner_h[j:j + 2, i + 1]
                wall((x, zs[j]), (x, zs[j + 1]), y.min() - WALL_DEPTH, y.max() + WALL_HEIGHT)
            # 奥隣（+Z）との境目
            if j + 1 < nz and needs_wall(a, kind[j + 1, i], corner_h[j + 1, i], bridge_top[j + 1 if kind[j + 1, i] == 2 else j, i]):
                z = zs[j + 1]
                y = corner_h[j + 1, i:i + 2]
                wall((xs[i], z), (xs[i + 1], z), y.min() - WALL_DEPTH, y.max() + WALL_HEIGHT)

    # 高台と段差：側面がまっすぐな箱
    for ledge in LEDGES:
        lx, ly, lz = ledge['center']
        floor_y = float(walk_info(np.array([lx]), np.array([lz]))[1][0])
        col.add(*box_mesh(lx - ledge['sx'] / 2, floor_y - WALL_DEPTH, lz - ledge['sz'] / 2,
                          lx + ledge['sx'] / 2, ly, lz + ledge['sz'] / 2, uv0))
    return col


# ---------------------------------------------------------------------------
# 6.7 建造物（見た目）
# ---------------------------------------------------------------------------
STONE_DARK, STONE, STONE_LIGHT, MOSS = 3, 4, 12, 8


def add_box(mesh, x0, y0, z0, x1, y1, z1, colour):
    mesh.add(*box_mesh(min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1), palette_uv(colour)))


def build_deck(mesh, x0, x1, z0, z1, floor_y, top, rng):
    """ゴブリンの見張り台：板張りの床、柱、梁、旗。上面＝top。"""
    along_z = (z1 - z0) >= (x1 - x0)
    # 床板（長い方向に対して直角に並べる）
    length = (z1 - z0) if along_z else (x1 - x0)
    count = max(3, int(length / 70))
    for i in range(count):
        a = i / count; b = (i + 1) / count
        colour = WOOD if i % 3 else WOOD_LIGHT
        if along_z:
            add_box(mesh, x0, top - 14, z0 + length * a + 2, x1, top, z0 + length * b - 2, colour)
        else:
            add_box(mesh, x0 + length * a + 2, top - 14, z0, x0 + length * b - 2, top, z1, colour)
    # 床の下の梁（外周）
    add_box(mesh, x0, top - 40, z0, x1, top - 14, z0 + 24, WOOD_DARK)
    add_box(mesh, x0, top - 40, z1 - 24, x1, top - 14, z1, WOOD_DARK)
    add_box(mesh, x0, top - 40, z0, x0 + 24, top - 14, z1, WOOD_DARK)
    add_box(mesh, x1 - 24, top - 40, z0, x1, top - 14, z1, WOOD_DARK)
    # 柱（四隅と、長い辺に沿って等間隔）。床の下を少し空けて、見張り台らしくする
    posts = []
    for t in np.linspace(0, 1, max(2, int(length / 220) + 1)):
        if along_z:
            z = z0 + 18 + (z1 - z0 - 36) * t
            posts += [(x0 + 18, z), (x1 - 18, z)]
        else:
            x = x0 + 18 + (x1 - x0 - 36) * t
            posts += [(x, z0 + 18), (x, z1 - 18)]
    for px, pz in posts:
        add_box(mesh, px - 16, floor_y - 20, pz - 16, px + 16, top - 14, pz + 16, WOOD_DARK)
    # 下側のすき間をふさぐ板（見えない判定の箱の中身を、柵の板で隠す）
    for zz in (z0 + 2, z1 - 2):
        for i in range(6):
            y = floor_y + 10 + i * (top - 60 - floor_y) / 6
            add_box(mesh, x0 + 6, y, zz - 4, x1 - 6, y + 12, zz + 4, WOOD)
    for xx in (x0 + 2, x1 - 2):
        for i in range(6):
            y = floor_y + 10 + i * (top - 60 - floor_y) / 6
            add_box(mesh, xx - 4, y, z0 + 6, xx + 4, y + 12, z1 - 6, WOOD)
    # 旗（奥の角）。赤い布はゴブリンの陣地の目印
    fx, fz = (x0 + 20, z1 - 20) if along_z else (x1 - 20, z1 - 20)
    add_box(mesh, fx - 8, top, fz - 8, fx + 8, top + 320, fz + 8, WOOD_DARK)
    # 布は広場の中央側（+X側か-X側）へ向けてなびかせる
    toward = 1 if fx < 1800 or (2400 > fx > 1800) else -1
    add_box(mesh, fx, top + 200, fz - 3, fx + toward * 130, top + 310, fz + 3, 5)
    # 床の上の木箱（飾り。人の通り道は空ける）
    for _ in range(2):
        cx = rng.uniform(x0 + 50, x1 - 50); cz = rng.uniform(z0 + 50, z1 - 50)
        add_box(mesh, cx - 28, top, cz - 28, cx + 28, top + 50, cz + 28, WOOD_LIGHT)


def build_crate(mesh, x0, x1, z0, z1, floor_y, top):
    """木箱の段差：明るい板と、縁の濃い枠。"""
    add_box(mesh, x0 + 4, floor_y - 10, z0 + 4, x1 - 4, top - 4, z1 - 4, WOOD_LIGHT)
    f = 12
    # 上面の枠と、角の柱
    add_box(mesh, x0, top - f, z0, x1, top, z0 + f, WOOD_DARK)
    add_box(mesh, x0, top - f, z1 - f, x1, top, z1, WOOD_DARK)
    add_box(mesh, x0, top - f, z0, x0 + f, top, z1, WOOD_DARK)
    add_box(mesh, x1 - f, top - f, z0, x1, top, z1, WOOD_DARK)
    add_box(mesh, x0 + f, top - 6, z0 + f, x1 - f, top, z1 - f, WOOD)
    for cx, cz in [(x0, z0), (x1 - f, z0), (x0, z1 - f), (x1 - f, z1 - f)]:
        add_box(mesh, cx, floor_y - 10, cz, cx + f, top, cz + f, WOOD_DARK)


def build_ruin(mesh, x0, x1, z0, z1, floor_y, top, rng, pillars=True):
    """石の遺跡の台：石を何段か積み、段ごとに少しずらす。上は苔むした石畳。"""
    course = 46.0
    y = floor_y - 20
    i = 0
    while y < top - 1:
        y1 = min(top, y + course)
        inset = 0 if i % 2 == 0 else 5
        colour = STONE if i % 2 == 0 else STONE_DARK
        # 1段を何個かの石に分ける（目地を作る）
        nx = max(1, int((x1 - x0) / 170)); nz = max(1, int((z1 - z0) / 170))
        off = 0.5 if i % 2 else 0.0
        for k in range(nx):
            a = x0 + (x1 - x0) * k / nx; b = x0 + (x1 - x0) * (k + 1) / nx
            add_box(mesh, a + 3, y, z0 - inset * 0, b - 3, y1 - 3, z0 + 30, colour if (k + i) % 3 else STONE_LIGHT)
            add_box(mesh, a + 3, y, z1 - 30, b - 3, y1 - 3, z1, colour if (k + i + 1) % 3 else STONE_LIGHT)
        for k in range(nz):
            a = z0 + (z1 - z0) * k / nz; b = z0 + (z1 - z0) * (k + 1) / nz
            add_box(mesh, x0, y, a + 3, x0 + 30, y1 - 3, b - 3, colour if (k + i) % 3 else STONE_LIGHT)
            add_box(mesh, x1 - 30, y, a + 3, x1, y1 - 3, b - 3, colour if (k + i + 2) % 3 else STONE_LIGHT)
        # 中身（目地のすき間から見えないように）
        add_box(mesh, x0 + 20, y, z0 + 20, x1 - 20, y1, z1 - 20, STONE_DARK)
        y = y1; i += 1
    # 上面の石畳と苔
    add_box(mesh, x0, top - 6, z0, x1, top, z1, STONE_LIGHT)
    for _ in range(int((x1 - x0) * (z1 - z0) / 40000) + 1):
        cx = rng.uniform(x0 + 40, x1 - 40); cz = rng.uniform(z0 + 40, z1 - 40); r = rng.uniform(30, 70)
        add_box(mesh, max(x0, cx - r), top, max(z0, cz - r), min(x1, cx + r), top + 1.5, min(z1, cz + r), MOSS)
    if pillars:
        # 角に折れた柱を1〜2本（上に立つ敵の邪魔にならない外側の角）
        for cx, cz in [(x0 + 35, z1 - 35), (x1 - 35, z1 - 35)][: rng.choice([1, 2])]:
            build_pillar(mesh, cx, cz, top, rng.uniform(120, 260), 30, rng)


def build_block(mesh, x0, x1, z0, z1, floor_y, top):
    """崩れて落ちた大きな石の塊。"""
    add_box(mesh, x0, floor_y - 10, z0, x1, top, z1, STONE)
    add_box(mesh, x0 + 6, top - 4, z0 + 6, x1 - 6, top, z1 - 6, STONE_LIGHT)
    add_box(mesh, x0 - 2, floor_y - 10, z0 + 20, x0 + 10, top - 20, z1 - 20, STONE_DARK)
    add_box(mesh, x1 - 10, floor_y - 10, z0 + 20, x1 + 2, top - 20, z1 - 20, STONE_DARK)


def build_pillar(mesh, x, z, base_y, height, radius, rng):
    """四角い石の柱。何個かの石を積み、上は折れたように少し斜めにずらす。"""
    add_box(mesh, x - radius - 8, base_y - 10, z - radius - 8, x + radius + 8, base_y + 20, z + radius + 8, STONE_DARK)
    y = base_y + 20
    k = 0
    while y < base_y + height:
        h = min(70, base_y + height - y)
        dx = rng.uniform(-3, 3) if y > base_y + height - 80 else 0
        add_box(mesh, x - radius + dx, y, z - radius, x + radius + dx, y + h - 2, z + radius, STONE if k % 2 else STONE_LIGHT)
        y += h; k += 1


def build_arch(mesh, x, z, half_width, floor_y, height, along_x, rng):
    """道をまたぐ石のアーチ。柱は道の外（見えない壁の外側）に立てる。"""
    for side in (-1, 1):
        px, pz = (x + side * half_width, z) if not along_x else (x, z + side * half_width)
        build_pillar(mesh, px, pz, floor_y, height, 45, rng)
    if not along_x:
        add_box(mesh, x - half_width - 60, floor_y + height, z - 55, x + half_width + 60, floor_y + height + 70, z + 55, STONE_LIGHT)
        add_box(mesh, x - half_width - 40, floor_y + height + 70, z - 45, x + half_width + 40, floor_y + height + 100, z + 45, STONE)
    else:
        add_box(mesh, x - 55, floor_y + height, z - half_width - 60, x + 55, floor_y + height + 70, z + half_width + 60, STONE_LIGHT)


# ---------------------------------------------------------------------------
# 6.8 建造物（Quaternius Medieval Village MegaKit / Fantasy Props MegaKit）
# ---------------------------------------------------------------------------
# 部品はメートル単位（1＝1m）。ゲームでは1m＝約100。
# 当たり判定の箱にぴったり合わせるため、部品の外形（バウンディングボックス）を目標の箱に合わせて拡大縮小する。
BUILD_MATERIALS = {
    'MI_WoodTrim': 'B_WoodTrim.png', 'MI_UnevenBrick': 'B_UnevenBrick.png', 'MI_Plaster': 'B_Plaster.png',
    'MI_RockTrim': 'B_RockTrim.png', 'MI_Vine': 'B_Vine.png', 'MI_Trim_Furniture': 'B_Furniture.png',
    'MI_Trim_Metal': 'B_Metal.png', 'MI_Banner': 'B_Cloth.png',
}
BUILD_TEXTURES = {
    'B_WoodTrim.png': ('T_WoodTrim_BaseColor.png', 1024), 'B_UnevenBrick.png': ('T_UnevenBrick_BaseColor.png', 1024),
    'B_Plaster.png': ('T_Plaster_BaseColor.png', 512), 'B_RockTrim.png': ('T_RockTrim_BaseColor.png', 1024),
    'B_Vine.png': ('T_VineLeaf.png', 512), 'B_Furniture.png': ('T_Trim_Furniture_BaseColor.png', 1024),
    'B_Metal.png': ('T_Trim_Metal_BaseColor.png', 512), 'B_Cloth.png': ('T_Trim_Cloth_BaseColor.png', 512),
}
# 壁の部品（Wall_UnevenBrick_Straight）の表側の向き。部品のローカル座標で、表がZの+か-か。
WALL_FRONT_SIGN = 1


class RawProp:
    """大きさを正規化しない部品。マテリアルごとの三角形と、外形（最小・最大）を持つ。"""

    def __init__(self, obj_path, double_sided=False):
        mp = MultiProp(obj_path, {m: t for m, t in BUILD_MATERIALS.items()}, double_sided=double_sided)
        # MultiPropは高さ1に正規化しているので、元の大きさに戻す
        vs = [tuple(map(float, l.split()[1:4])) for l in Path(obj_path).read_text().splitlines() if l.startswith('v ')]
        allpos = np.array(vs)
        low, high = allpos.min(axis=0), allpos.max(axis=0)
        height = high[1] - low[1]
        pivot = np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
        self.parts = [(t, pos * height + pivot, uv, tri) for t, pos, uv, tri in mp.parts]

    def fit(self, box, quarter_turns=0):
        """Y軸回りに90度×quarter_turns回してから、外形がbox=(x0,y0,z0,x1,y1,z1)にぴったり収まるよう拡大縮小する。"""
        x0, y0, z0, x1, y1, z1 = box
        rotated = []
        for t, pos, uv, tri in self.parts:
            p = pos.copy()
            for _ in range(quarter_turns % 4):
                p = np.stack([p[:, 2], p[:, 1], -p[:, 0]], axis=1)
            rotated.append((t, p, uv, tri))
        allp = np.concatenate([p for _, p, _, _ in rotated])
        low, high = allp.min(axis=0), allp.max(axis=0)
        size = np.maximum(high - low, 1e-6)
        target_low = np.array([x0, y0, z0]); target_size = np.array([x1 - x0, y1 - y0, z1 - z0])
        out = []
        for t, p, uv, tri in rotated:
            q = (p - low) / size * target_size + target_low
            # 拡大率の符号で面の向きが裏返ることはない（すべて正の拡大）ので三角形の順はそのまま
            out.append((t, q, uv, tri))
        return out


class StructureBuilder:
    def __init__(self, source):
        self.props = {}
        self.source = source
        self.meshes = {}

    def prop(self, name, double_sided=False):
        if name not in self.props:
            self.props[name] = RawProp(self.source / (name + '.obj'), double_sided)
        return self.props[name]

    def put(self, name, box, quarter_turns=0, double_sided=False):
        for t, pos, uv, tri in self.prop(name, double_sided).fit(box, quarter_turns):
            self.meshes.setdefault(t, MeshBuilder()).add(pos, uv, tri)

    # --- 部品の組み合わせ ---
    def wall_ring(self, x0, x1, z0, z1, y0, y1, thickness=34.0, segment=200.0):
        """長方形の外周に石の壁を並べる。壁の外側の面が、長方形の外形とぴったり重なる。"""
        # 各辺：（始点, 終点, 外向き） 外向きの方向に表を向ける
        edges = [((x0, z0), (x1, z0), (0, -1)), ((x0, z1), (x1, z1), (0, 1)),
                 ((x0, z0), (x0, z1), (-1, 0)), ((x1, z0), (x1, z1), (1, 0))]
        # 高い壁は、部品を縦に何段か積む（1段の高さはおよそ3m＝300）。引き伸ばしで模様がぼやけないように
        rows = max(1, int(round((y1 - y0) / 300.0)))
        for (ax, az), (bx, bz), (ox, oz) in edges:
            length = math.hypot(bx - ax, bz - az)
            n = max(1, int(round(length / segment)))
            for i, r in [(i, r) for i in range(n) for r in range(rows)]:
                a = i / n; b = (i + 1) / n
                ry0 = y0 + (y1 - y0) * r / rows; ry1 = y0 + (y1 - y0) * (r + 1) / rows
                if oz != 0:
                    # Z方向に外を向く辺。部品のZ+が表なので、外向きが-Zなら半回転
                    turns = 0 if oz * WALL_FRONT_SIGN > 0 else 2
                    zz0 = az if oz < 0 else az - thickness
                    self.put('Wall_UnevenBrick_Straight', (ax + (bx - ax) * a, ry0, zz0, ax + (bx - ax) * b, ry1, zz0 + thickness), turns)
                else:
                    # X方向に外を向く辺。部品を90度回すと、Z+がX+（またはX-）を向く
                    turns = 1 if ox * WALL_FRONT_SIGN > 0 else 3
                    xx0 = ax if ox < 0 else ax - thickness
                    self.put('Wall_UnevenBrick_Straight', (xx0, ry0, az + (bz - az) * a, xx0 + thickness, ry1, az + (bz - az) * b), turns)

    def tiles(self, name, x0, x1, z0, z1, top, tile=200.0, thickness=3.0):
        nx = max(1, int(round((x1 - x0) / tile))); nz = max(1, int(round((z1 - z0) / tile)))
        for i in range(nx):
            for j in range(nz):
                self.put(name, (x0 + (x1 - x0) * i / nx, top - thickness, z0 + (z1 - z0) * j / nz,
                                x0 + (x1 - x0) * (i + 1) / nx, top, z0 + (z1 - z0) * (j + 1) / nz), (i + j) % 4)

    def corners(self, x0, x1, z0, z1, y0, y1, size=70.0):
        for cx, cz in [(x0, z0), (x1, z0), (x0, z1), (x1, z1)]:
            sx = 1 if cx == x0 else -1; sz = 1 if cz == z0 else -1
            self.put('Corner_ExteriorWide_Brick', (min(cx, cx + sx * size), y0, min(cz, cz + sz * size),
                                                  max(cx, cx + sx * size), y1, max(cz, cz + sz * size)))


def add_face(mesh, pts, uvs, outward):
    """四角形（または三角形）を、表がoutwardの向きになるように三角形2枚で加える。"""
    pts = np.array(pts, dtype=np.float64)
    tris = [(0, 1, 2)] if len(pts) == 3 else [(0, 1, 2), (0, 2, 3)]
    fixed = []
    for a, b, c in tris:
        n = np.cross(pts[b] - pts[a], pts[c] - pts[a])
        fixed.append((a, b, c) if np.dot(n, outward) >= 0 else (a, c, b))
    mesh.add(pts, uvs, fixed)


def build_tower(builder, collision, rng):
    """遺跡の塔：四角い塔と、外周に階段状に並ぶ四角い足場。すべてMedieval Villageの部品で組む。
    当たり判定は塔と足場それぞれの箱。"""
    cx, cz = TOWER['center']
    h = TOWER['core_half']
    x0, x1, z0, z1 = cx - h, cx + h, cz - h, cz + h
    # 塔：石の壁を2段積み、四隅に角柱、屋上は石畳。北側（橋の出口）以外の縁に柵
    builder.wall_ring(x0, x1, z0, z1, -20.0, TOWER_TOP - 4)
    builder.corners(x0, x1, z0, z1, -20.0, TOWER_TOP + 30)
    builder.tiles('Floor_UnevenBrick', x0, x1, z0, z1, TOWER_TOP)
    collision.add(*box_mesh(x0, -40.0, z0, x1, TOWER_TOP, z1, (0.5, 0.5)))
    n = 3
    for i in range(n):
        a = x0 + (x1 - x0) * i / n; b = x0 + (x1 - x0) * (i + 1) / n
        builder.put('Prop_WoodenFence_Single', (a, TOWER_TOP, z0 + 4, b, TOWER_TOP + 80, z0 + 16), 0)
        a = z0 + (z1 - z0) * i / n; b = z0 + (z1 - z0) * (i + 1) / n
        builder.put('Prop_WoodenFence_Single', (x1 - 16, TOWER_TOP, a, x1 - 4, TOWER_TOP + 80, b), 1)
    # 塔の壁のつた（東・南・西の面）
    for vx0, vz0, vx1, vz1, turns in [(x1 + 2, cz - 150, x1 + 6, cz + 30, 1), (cx - 60, z0 - 6, cx + 120, z0 - 2, 0),
                                      (x0 - 6, cz + 60, x0 - 2, cz + 240, 1)]:
        builder.put('Prop_Vine1', (vx0, TOWER_TOP - 320, vz0, vx1, TOWER_TOP + 5, vz1), turns, double_sided=True)
    # 屋上の旗（南東の角）
    builder.put('Banner_1', (x1 - 90, TOWER_TOP, z0 + 30, x1 - 30, TOWER_TOP + 320, z0 + 90), 3)

    # 足場：石の壁の土台に木の床板。外側の角だけ角柱を立てる
    outer = (min(p[0] for p in TOWER_PLATFORMS), max(p[1] for p in TOWER_PLATFORMS),
             min(p[2] for p in TOWER_PLATFORMS), max(p[3] for p in TOWER_PLATFORMS))
    for k, (px0, px1, pz0, pz1, top) in enumerate(TOWER_PLATFORMS):
        builder.wall_ring(px0, px1, pz0, pz1, -20.0, top - 4)
        builder.tiles('Floor_WoodDark', px0, px1, pz0, pz1, top)
        collision.add(*box_mesh(px0, -40.0, pz0, px1, top, pz1, (0.5, 0.5)))
        for ccx, ccz in [(px0, pz0), (px1, pz0), (px0, pz1), (px1, pz1)]:
            if ccx in (outer[0], outer[1]) and ccz in (outer[2], outer[3]):
                ax = ccx if ccx == outer[0] else ccx - 70
                az = ccz if ccz == outer[2] else ccz - 70
                builder.put('Corner_ExteriorWide_Brick', (ax, -20.0, az, ax + 70, top - 3, az + 70))
        # ところどころに樽や木箱（通り道をふさがないよう、外側の隅に小さく）
        if k in (2, 6):
            bx_ = px1 - 60 if px1 == outer[1] else px0 + 60
            bz_ = (pz0 + pz1) / 2
            builder.put('Barrel', (bx_ - 30, top, bz_ - 30, bx_ + 30, top + 75, bz_ + 30), rng.randrange(4))
    # 南西の見晴らし台に木箱
    builder.put('Crate_Wooden', (1700, TOWER_TOP, 21100, 1780, TOWER_TOP + 75, 21180), 1)

    # 屋上から闘技場への橋：木の床板と両側の柵。当たり判定は床の箱と手すり
    tb = TOWER_BRIDGE
    bx, bw, top = tb['x'], tb['w'], tb['top']
    builder.tiles('Floor_WoodDark', bx - bw / 2, bx + bw / 2, tb['z0'], tb['z1'], top + 1.5, tile=240.0, thickness=6.0)
    palette_like = builder.meshes.setdefault('B_WoodTrim.png', MeshBuilder())
    add_face(palette_like, [(bx - bw / 2, top - tb['thickness'], tb['z0']), (bx + bw / 2, top - tb['thickness'], tb['z0']),
                           (bx + bw / 2, top - tb['thickness'], tb['z1']), (bx - bw / 2, top - tb['thickness'], tb['z1'])],
             [(0.1, 0.5)] * 4, (0, -1, 0))
    collision.add(*box_mesh(bx - bw / 2, top - tb['thickness'], tb['z0'], bx + bw / 2, top + 0.5, tb['z1'], (0.5, 0.5)))
    n = int(round((tb['z1'] - tb['z0']) / 200))
    for side in (-1, 1):
        fx = bx + side * (bw / 2 - 14)
        collision.add(*box_mesh(fx - 14, top, tb['z0'], fx + 14, top + 95, tb['z1'], (0.5, 0.5)))
        for i in range(n):
            za = tb['z0'] + (tb['z1'] - tb['z0']) * i / n
            zb = tb['z0'] + (tb['z1'] - tb['z0']) * (i + 1) / n
            builder.put('Prop_WoodenFence_Single', (fx - 7, top, za, fx + 7, top + 95, zb), 1)


def build_structures(builder, collision, rng):
    """高台・段差・アーチ・柱・橋の見た目を、Quaternius素材で組み立てる。当たり判定の箱は変えない。"""
    B = builder
    for ledge in LEDGES:
        lx, ly, lz = ledge['center']
        floor_y = float(walk_info(np.array([lx]), np.array([lz]))[1][0])
        x0, x1 = lx - ledge['sx'] / 2, lx + ledge['sx'] / 2
        z0, z1 = lz - ledge['sz'] / 2, lz + ledge['sz'] / 2
        style = ledge.get('style', 'ruin')
        if style == 'crate':
            # 木箱を2つ並べた段差（上面＝当たり判定の高さ）
            if (x1 - x0) >= (z1 - z0):
                mid = (x0 + x1) / 2
                B.put('Crate_Wooden', (x0, floor_y - 5, z0, mid, ly, z1), 0)
                B.put('Crate_Wooden', (mid, floor_y - 5, z0, x1, ly, z1), 1)
            else:
                mid = (z0 + z1) / 2
                B.put('Crate_Wooden', (x0, floor_y - 5, z0, x1, ly, mid), 0)
                B.put('Crate_Wooden', (x0, floor_y - 5, mid, x1, ly, z1), 3)
            continue
        # 土台：石の壁で囲い、四隅に石の角柱。上面は床の板（見張り台）か石畳（遺跡）
        B.wall_ring(x0, x1, z0, z1, floor_y - 20, ly - 4)
        B.corners(x0, x1, z0, z1, floor_y - 20, ly - 3)
        if style == 'deck':
            B.tiles('Floor_WoodDark', x0, x1, z0, z1, ly)
            # 崖側（外側）の縁に柵、奥の角に旗、上に樽と木箱
            # 崖側＝広場の中心（X=1800）から遠い方の辺
            wall_side_x = x0 if lx < 1800 else x1
            n = max(1, int(round((z1 - z0) / 200)))
            for i in range(n):
                za = z0 + (z1 - z0) * i / n; zb = z0 + (z1 - z0) * (i + 1) / n
                fx = wall_side_x + (8 if wall_side_x == x0 else -20)
                B.put('Prop_WoodenFence_Single', (fx, ly, za, fx + 12, ly + 80, zb), 1)
            bx_ = wall_side_x + (60 if wall_side_x == x0 else -60)
            B.put('Banner_1', (bx_ - 30, ly, z1 - 80, bx_ + 30, ly + 300, z1 - 20), 1 if wall_side_x == x0 else 3)
            for k in range(2):
                cx = rng.uniform(x0 + 70, x1 - 70); cz = rng.uniform(z0 + 120, z1 - 160)
                if k == 0:
                    B.put('Barrel', (cx - 32, ly, cz - 32, cx + 32, ly + 80, cz + 32), rng.randrange(4))
                else:
                    B.put('Crate_Wooden', (cx - 38, ly, cz - 38, cx + 38, ly + 70, cz + 38), rng.randrange(4))
        else:
            B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, ly)
            # つたを外側の壁に垂らす（裏表）
            for _ in range(max(1, int((x1 - x0 + z1 - z0) / 400))):
                side = rng.randrange(4)
                if side < 2:
                    vx = rng.uniform(x0 + 60, x1 - 120); vz = z0 - 4 if side == 0 else z1 + 2
                    B.put('Prop_Vine1', (vx, max(floor_y, ly - 260), vz, vx + 120, ly + 5, vz + 2), 0, double_sided=True)
                else:
                    vz = rng.uniform(z0 + 60, z1 - 120); vx = x0 - 4 if side == 2 else x1 + 2
                    B.put('Prop_Vine1', (vx, max(floor_y, ly - 260), vz, vx + 2, ly + 5, vz + 120), 1, double_sided=True)
            # 崩れたレンガ（根元に少し）
            for _ in range(4):
                bxp = rng.uniform(x0 - 60, x1 + 60); bzp = rng.choice([z0 - 50, z1 + 50])
                B.put(rng.choice(['Prop_Brick1', 'Prop_Brick3']), (bxp - 18, floor_y - 2, bzp - 12, bxp + 18, floor_y + 18, bzp + 12), rng.randrange(4))
    # 道をまたぐ木のアーチ：森の入口、ボスの闘技場の入口（大広場の手前はカメラの視線をさえぎるので置かない）
    for x, y, z in [(0, 0.0, 2350), (2400, 600.0, 23560)]:
        B.put('Wall_Arch', (x - 400, y, z - 12, x + 400, y + 450.0, z + 12), 0)
    # 石の角柱（大広場と闘技場の遮蔽物。当たり判定あり）。高さhは床からの高さ
    for x, z, h in [(1700, 18400, 260), (3100, 18400, 200), (1500, 24600, 300), (3300, 24600, 240)]:
        base = float(walk_info(np.array([x]), np.array([z]))[1][0])
        B.put('Corner_ExteriorWide_Brick', (x - 63, base - 10, z - 63, x + 63, base + h, z + 63), rng.randrange(4))
        collision.add(*box_mesh(x - 63, base - 40, z - 63, x + 63, base + h, z + 63, (0.5, 0.5)))
    # 遺跡の塔
    build_tower(B, collision, rng)
    # 橋：木の床板、両側の柵、支柱（当たり判定は従来の箱）
    bx, bw, top = BRIDGE['x'], BRIDGE['w'], BRIDGE['top']
    B.tiles('Floor_WoodDark', bx - bw / 2, bx + bw / 2, BRIDGE['z0'], BRIDGE['z1'], top + 1.5, tile=240.0, thickness=6.0)
    n = int(round((BRIDGE['z1'] - BRIDGE['z0']) / 200))
    for side in (-1, 1):
        fx = bx + side * (bw / 2 - 14)
        for i in range(n):
            za = BRIDGE['z0'] + (BRIDGE['z1'] - BRIDGE['z0']) * i / n
            zb = BRIDGE['z0'] + (BRIDGE['z1'] - BRIDGE['z0']) * (i + 1) / n
            B.put('Prop_WoodenFence_Single', (fx - 7, top, za, fx + 7, top + 95, zb), 1)
        for zz in np.arange(BRIDGE['z0'] + 120, BRIDGE['z1'], 300):
            B.put('Prop_Support', (fx - 15, top - 300, zz - 60, fx + 15, top - 8, zz + 60), 0)
    # 戦闘エリアの入口付近の小物（樽・木箱）
    for x, z in [(-560, 3450), (560, 2650), (2200, 17950), (3150, 20900)]:
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (x - 35, 0, z - 35, x + 35, 80, z + 35), rng.randrange(4))


def add_structures(mesh, collision, rng):
    for ledge in LEDGES:
        lx, ly, lz = ledge['center']
        floor_y = float(walk_info(np.array([lx]), np.array([lz]))[1][0])
        x0, x1 = lx - ledge['sx'] / 2, lx + ledge['sx'] / 2
        z0, z1 = lz - ledge['sz'] / 2, lz + ledge['sz'] / 2
        style = ledge.get('style', 'ruin')
        if style == 'deck':
            build_deck(mesh, x0, x1, z0, z1, floor_y, ly, rng)
        elif style == 'crate':
            build_crate(mesh, x0, x1, z0, z1, floor_y, ly)
        elif style == 'block':
            build_block(mesh, x0, x1, z0, z1, floor_y, ly)
        else:
            build_ruin(mesh, x0, x1, z0, z1, floor_y, ly, rng)
    # 道をまたぐアーチ：森の入口、ボスの闘技場の入口（大広場の手前はカメラの視線をさえぎるので置かない）
    for x, z in [(0, 2350), (2400, 22950)]:
        build_arch(mesh, x, z, 330, 0.0, 430, False, rng)
    # 遺跡の柱（大広場と闘技場の遮蔽物。当たり判定あり）
    for x, z, h in [(1700, 18400, 260), (3100, 18400, 200), (1500, 24000, 300), (3300, 24000, 240)]:
        build_pillar(mesh, x, z, 0.0, h, 55, rng)
        collision.add(*box_mesh(x - 63, -40, z - 63, x + 63, h, z + 63, (0.5, 0.5)))
    # 崩れた柱のかけら（飾り。当たり判定なし、低いので邪魔にならない）
    for x, z in [(2000, 18000), (2850, 19650), (1900, 23600), (2950, 23700), (-500, 3300), (400, 2700)]:
        a = rng.uniform(0, 1)
        add_box(mesh, x - 40, -5, z - 25, x + 40, 30, z + 25, STONE if a > 0.5 else STONE_DARK)


# ---------------------------------------------------------------------------
# 7. 組み立て
# ---------------------------------------------------------------------------

def build(source, output):
    output.mkdir(parents=True, exist_ok=True)
    rng = random.Random(1209)

    # --- 地形グリッド ---
    xs = set(np.arange(GRID_X[0], GRID_X[1] + 1, GRID_STEP).tolist())
    zs = set(np.arange(GRID_Z[0], GRID_Z[1] + 1, GRID_STEP).tolist())
    # 谷の縁は、ほぼ垂直な面になるよう境目の両側に線を足す
    for v in (GORGE['x0'], GORGE['x1']):
        xs |= {v - 30.0, v + 30.0}
    for v in (GORGE['z0'], GORGE['z1']):
        zs |= {v - 30.0, v + 30.0}
    # 境目そのものの線は取り除き、内側と外側の線だけで急な面を作る
    xs -= {float(GORGE['x0']), float(GORGE['x1'])}
    zs -= {float(GORGE['z0']), float(GORGE['z1'])}
    xs = np.array(sorted(xs)); zs = np.array(sorted(zs))
    gx, gz = np.meshgrid(xs, zs)
    gy = terrain_height(gx, gz)
    dirt = dirt_amount(gx, gz)

    # 傾き（法線のy成分）からUVを決める
    dydx = np.gradient(gy, xs, axis=1)
    dydz = np.gradient(gy, zs, axis=0)
    ny = 1.0 / np.sqrt(1 + dydx ** 2 + dydz ** 2)
    steep = np.clip((0.92 - ny) / 0.5, 0, 1)
    steep = steep * steep * (3 - 2 * steep)
    u = (steep * 255 + 0.5) / 256
    v = 0.125 + 0.25 * dirt
    # 窪地は少し暗い草にする（行2の方向へ寄せる）
    hollow = FLOORS[[f['name'] for f in FLOORS].index('hollow')]
    hd, _ = floor_query(hollow, gx, gz)
    v = np.where((hd < 0) & (dirt < 0.5), 0.125 + 0.5 * np.clip(-hd / 200, 0, 1), v)

    nz, nx = gx.shape
    positions = np.stack([gx, gy, gz], axis=-1).reshape(-1, 3)
    uvs = np.stack([u, v], axis=-1).reshape(-1, 2)
    idx = np.arange(nx * nz).reshape(nz, nx)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    # 上から見て表になる順（+y向きの外積）: (a, d, c), (a, c, b)
    tris = np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)])
    # 向きの確認
    p = positions
    n = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    flat = np.abs(n[:, 1]) > 1e-6
    if (n[flat, 1] < 0).mean() > 0.5:
        tris = tris[:, [0, 2, 1]]
    terrain = (positions, uvs, tris)

    collision = build_simple_collision(xs, zs)

    # --- 橋 ---
    palette_mesh = MeshBuilder()
    bx, bw = BRIDGE['x'], BRIDGE['w']
    top, th = BRIDGE['top'], BRIDGE['thickness']
    # 床は1枚の箱で当たり判定にする（見た目はbuild_structuresで木の床板を並べる）
    palette_mesh.add(*box_mesh(bx - bw / 2, top - th, BRIDGE['z0'], bx + bw / 2, top - 2, BRIDGE['z1'], palette_uv(WOOD_DARK)))
    collision.add(*box_mesh(bx - bw / 2, top - th, BRIDGE['z0'], bx + bw / 2, top + 0.5, BRIDGE['z1'], (0.5, 0.5)))
    # 手すりと柱（手すりの高さはジャンプで越えられない95）
    for side in (-1, 1):
        rx = bx + side * (bw / 2 - 12)
        collision.add(*box_mesh(rx - 14, top, BRIDGE['z0'], rx + 14, top + 95, BRIDGE['z1'], (0.5, 0.5)))
    # 高台・段差・アーチ・柱・橋の見た目：Quaternius素材の建造物。
    # 上面の高さと外形は、当たり判定の箱とぴったり同じにする。
    structures = StructureBuilder(Path(BUILDING_SOURCE) / 'obj')
    build_structures(structures, collision, rng)

    # --- 戦闘エリアの目印（入口の旗）と休憩所の焚き火は省略。ゴールは既存のGoalItemを使う ---

    # --- Quaternius Stylized Nature MegaKitの部品 ---
    props = {name: MultiProp(source / (name + '.obj'), mapping, double_sided=not ('Tree' in name or 'Pine' in name))
             for name, mapping in QUAT_PROPS.items()}
    forest = {}  # テクスチャ名 → MeshBuilder
    placements = []

    important = [s[0] for battle in BATTLES for s in battle['spawns']] + list(RETURN_POINTS) + [GOAL]
    important += [r['position'] for r in BREAKABLE_ROCKS]

    def near_important(x, z, radius):
        return any(math.hypot(x - p[0], z - p[2]) < radius for p in important)

    def near_ledge(x, z, margin):
        return any(abs(x - l['center'][0]) < l['sx'] / 2 + margin and abs(z - l['center'][2]) < l['sz'] / 2 + margin for l in LEDGES)

    def ground(x, z):
        return float(terrain_height(np.array([x]), np.array([z]))[0])

    def slope(x, z, step=60):
        y = ground(x, z)
        return max(abs(ground(x + step, z) - y), abs(ground(x, z + step) - y)) / step

    def nearest_floor(x, z):
        d, _ = walk_info(np.array([x]), np.array([z]))
        return float(d[0])

    def in_gorge(x, z, margin=0):
        return GORGE['x0'] - margin <= x <= GORGE['x1'] + margin and GORGE['z0'] - margin <= z <= GORGE['z1'] + margin

    def place(name, x, y, z, height, angle=None, role='decor', solid=False, scale_xyz=None):
        if angle is None:
            angle = rng.random() * math.tau
        for texture, pos, uv, tri in props[name].transformed((x, y, z), height, angle, scale_xyz):
            forest.setdefault(texture, MeshBuilder()).add(pos, uv, tri)
        placements.append(dict(asset=name, position=[round(x, 1), round(y, 1), round(z, 1)], height=round(height, 1), role=role))
        if solid:
            if 'Tree' in name or 'Pine' in name:
                # 幹だけ。葉はカメラや弾を遮らない
                collision.add(*box_mesh(x - 25, y - 20, z - 25, x + 25, y + height * 0.45, z + 25, (0.5, 0.5)))
            else:
                fx, fz = props[name].footprint
                hx, hz = fx * height * 0.36, fz * height * 0.36
                collision.add(*box_mesh(x - hx, y - 20, z - hz, x + hx, y + height * 0.8, z + hz, (0.5, 0.5)))

    # 崖の上の森：床に近い崖の上ほど密に（カメラに映る範囲）。遠くは間引く
    tree_names = ['Pine_5', 'Pine_5', 'CommonTree_5', 'CommonTree_5', 'CommonTree_3']
    attempts = 0
    tree_count = 0
    while tree_count < 150 and attempts < 12000:
        attempts += 1
        x = rng.uniform(GRID_X[0] + 200, GRID_X[1] - 200)
        z = rng.uniform(GRID_Z[0] + 200, GRID_Z[1] - 200)
        d = nearest_floor(x, z)
        if d < 420 or d > 1300 or in_gorge(x, z, 150):
            continue
        if d > 850 and rng.random() < 0.6:
            continue
        if slope(x, z) > 0.55:
            continue
        y = ground(x, z)
        h = rng.uniform(650, 1000)
        place(rng.choice(tree_names), x, y - 10, z, h, role='forest')
        tree_count += 1

    # 崖のふもと：茂み・シダ・花・草を床の縁に沿って
    edge_count = 0
    attempts = 0
    while edge_count < 260 and attempts < 15000:
        attempts += 1
        x = rng.uniform(GRID_X[0], GRID_X[1])
        z = rng.uniform(GRID_Z[0], GRID_Z[1])
        d = nearest_floor(x, z)
        if not (-70 < d < 60) or in_gorge(x, z, 60) or near_important(x, z, 240) or near_ledge(x, z, 80):
            continue
        if any(math.hypot(x - g[0][0], z - g[0][2]) < 650 for b in BATTLES if 'gate' in b for g in [b['gate']]):
            continue
        y = ground(x, z)
        r = rng.random()
        if r < 0.22:
            place(rng.choice(['Bush_Common', 'Bush_Common', 'Bush_Common_Flowers']), x, y - 5, z, rng.uniform(110, 190), role='edge_bush')
        elif r < 0.5:
            place('Fern_1', x, y - 2, z, rng.uniform(70, 120), role='edge_fern')
        elif r < 0.62:
            place('Flower_3_Group', x, y, z, rng.uniform(45, 70), role='edge_flower')
        else:
            place(rng.choice(['Grass_Common_Tall', 'Grass_Wispy_Short', 'Grass_Common_Short']), x, y, z, rng.uniform(45, 85), role='edge_grass')
        edge_count += 1

    # 広場の中の草花（まばら。土の部分と敵の出現位置は避ける）
    for f in WALKABLE:
        if f['kind'] != 'ellipse':
            continue
        cx, cy, cz = f['center']
        for _ in range(int(f['rx'] * f['rz'] / 70000)):
            ang = rng.random() * math.tau
            r = math.sqrt(rng.random()) * 0.92
            x = cx + math.cos(ang) * f['rx'] * r
            z = cz + math.sin(ang) * f['rz'] * r
            if dirt_amount(np.array([x]), np.array([z]))[0] > 0.3 or near_important(x, z, 200) or near_ledge(x, z, 40):
                continue
            k = rng.random()
            if k < 0.6:
                place(rng.choice(['Grass_Common_Short', 'Grass_Wispy_Short']), x, ground(x, z), z, rng.uniform(35, 60), role='clearing_grass')
            elif k < 0.8:
                place('Clover_1', x, ground(x, z), z, rng.uniform(20, 35), role='clearing_clover')
            else:
                place('Flower_3_Group', x, ground(x, z), z, rng.uniform(35, 55), role='clearing_flower')

    # 土の道の小石（平たく、当たり判定なし）
    for f in WALKABLE:
        if f['kind'] != 'path':
            continue
        pts = f['points']
        for (ax, ay, az), (bx, by, bz) in zip(pts[:-1], pts[1:]):
            length = math.hypot(bx - ax, bz - az)
            for _ in range(int(length / 260)):
                t = rng.random()
                side = rng.uniform(-0.3, 0.3) * f['w']
                nx, nz = -(bz - az) / length, (bx - ax) / length
                x = ax + (bx - ax) * t + nx * side
                z = az + (bz - az) * t + nz * side
                if in_gorge(x, z, 80) or near_important(x, z, 120):
                    continue
                # 高さで大きさを決める（幅は元の形の比率のまま）。高さ10〜16で、幅はおよそ30〜60になる
                place(rng.choice(['Pebble_Round_1', 'Pebble_Square_2']), x, ground(x, z) - 3, z, rng.uniform(10, 16), role='path_pebble')

    # 窪地と森のキノコ（かわいい目印。当たり判定なし）
    for cx, cz, y0, n in [(600, 15500, -250, 14), (0, 3000, 0, 5), (2750, 9900, 0, 4)]:
        for _ in range(n):
            x = cx + rng.uniform(-900, 900); z = cz + rng.uniform(-700, 700)
            d = nearest_floor(x, z)
            if not (-160 < d < 10) or near_important(x, z, 200):
                continue
            place('Mushroom_Common', x, ground(x, z), z, rng.uniform(40, 80), role='mushroom')

    # 遮蔽物になる岩（当たり判定あり）
    cover = [('Rock_Medium_1', 1350, 0, 6000, 190), ('Rock_Medium_2', 2350, 0, 6350, 170),
             ('Rock_Medium_3', 250, -250, 15250, 250), ('Rock_Medium_1', 1000, -250, 15700, 230),
             ('Rock_Medium_2', 600, -250, 16000, 200)]
    for name, x, y, z, h in cover:
        place(name, x, y - 10, z, h, role='cover_rock', solid=True)

    # 広場の目印になる大きな木（道の脇。紅葉した木を混ぜて色のアクセントにする。当たり判定は幹だけ）
    landmarks = [(-700, 0, 2700, 'TwistedTree_1'), (700, 0, 3300, 'CommonTree_1'), (950, 0, 7000, 'CommonTree_1'),
                 (2650, 0, 7000, 'TwistedTree_1'), (1300, 0, 10900, 'TwistedTree_1'),
                 (1400, 0, 17900, 'CommonTree_1'), (3400, 0, 17900, 'TwistedTree_1'),
                 (1300, 0, 21000, 'TwistedTree_1'), (3500, 0, 22300, 'CommonTree_1')]
    for x, y, z, name in landmarks:
        place(name, x, ground(x, z) - 10, z, rng.uniform(620, 760), role='landmark_tree', solid=True)

    # 谷の底：枯れ木と岩
    for _ in range(14):
        x = rng.uniform(GORGE['x0'] + 200, GORGE['x1'] - 200)
        z = rng.uniform(GORGE['z0'] + 250, GORGE['z1'] - 250)
        if rng.random() < 0.4:
            place('DeadTree_1', x, ground(x, z) - 20, z, rng.uniform(500, 800), role='gorge_tree')
        else:
            place(rng.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, ground(x, z) - 30, z, rng.uniform(200, 450), role='gorge_rock')

    # --- 書き出し ---
    t_pos, t_uv, t_tri = terrain
    p_pos, p_uv, p_tri = palette_mesh.arrays()
    report = {}
    groups = [('TerrainSurface.dds', t_pos, t_uv, t_tri), ('DiscoveryPalette.dds', p_pos, p_uv, p_tri)]
    for texture in sorted(structures.meshes):
        groups.append((texture, *structures.meshes[texture].arrays()))
    report['render'] = export_tkm(output / 'DiscoveryStage.tkm', groups, flat_shading=True)
    for name in sorted(structures.meshes):
        src_png, size = BUILD_TEXTURES[name]
        prepare_texture(Path(BUILDING_SOURCE) / 'tex' / src_png, output / name.replace('.png', '.dds'), size)
    report['building_textures'] = sorted(structures.meshes)
    # 木や草花は、進行方向（Z）に沿った区画ごとに別のtkmにする。
    # 1ファイルを小さく保つためと、エンジンが画面外の区画を描かずに済むようにするため。
    report['props'] = []
    for chunk in range(PROP_CHUNK_COUNT):
        z0 = GRID_Z[0] + (GRID_Z[1] - GRID_Z[0]) * chunk / PROP_CHUNK_COUNT
        z1 = GRID_Z[0] + (GRID_Z[1] - GRID_Z[0]) * (chunk + 1) / PROP_CHUNK_COUNT
        chunk_groups = []
        for texture in sorted(forest):
            pos, uv, tri = forest[texture].arrays()
            centre_z = pos[tri].mean(axis=1)[:, 2]
            keep = tri[(centre_z >= z0) & (centre_z < z1)]
            if len(keep) == 0:
                continue
            used_v = np.unique(keep)
            remap = np.full(len(pos), -1, dtype=np.int64); remap[used_v] = np.arange(len(used_v))
            chunk_groups.append((texture, pos[used_v], uv[used_v], remap[keep]))
        report['props'].append(export_tkm(output / f'DiscoveryStageProps_{chunk}.tkm', chunk_groups, flat_shading=True))
    # 使ったテクスチャをDDSにする
    used = sorted(set(forest) | {'Q_Rocks.png'})
    for name in used:
        src_png, size, recolor = QUAT_TEXTURES[name]
        prepare_texture(source / 'Textures' / src_png, output / name.replace('.png', '.dds'), size, recolor)
    report['textures'] = used
    c_pos, c_uv, c_tri = collision.arrays()
    report['collision'] = export_tkm(output / 'DiscoveryStageCollision.tkm', [('DiscoveryPalette.dds', c_pos, c_uv, c_tri)])

    # 壊せる岩：見た目（高さ1・幅と奥行きも1の箱に収める）と当たり判定（少し小さい箱）
    rock = props['Rock_Medium_3']
    fx, fz = rock.footprint
    rock_groups = [(texture, pos / np.array([fx, 1.0, fz]), uv, tri) for texture, pos, uv, tri in rock.parts]
    report['breakable_rock'] = export_tkm(output / 'BreakableRock.tkm', rock_groups)
    bp, bu, bt = box_mesh(-0.42, 0.0, -0.42, 0.42, 0.95, 0.42, (0.5, 0.5))
    report['breakable_rock_collision'] = export_tkm(output / 'BreakableRockCollision.tkm', [('DiscoveryPalette.dds', bp, bu, bt)])

    write_dds(output / 'TerrainSurface.dds', 256, 4, terrain_texture_rows())
    write_dds(output / 'DiscoveryPalette.dds', 16, 16, palette_rows())

    report['placements'] = len(placements)
    layout = dict(floors=FLOORS, ramps=RAMPS, gorge=GORGE, bridge=BRIDGE, breakable_rocks=BREAKABLE_ROCKS, battles=BATTLES,
                  return_points=RETURN_POINTS, goal=GOAL, cameras=CAMERAS, placements=placements, report=report)
    (output / 'DiscoveryStageLayout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=1), encoding='utf-8')
    return terrain, None, palette_mesh.arrays(), collision.arrays(), placements, report


if __name__ == '__main__':
    src = Path(sys.argv[1])
    out = Path(sys.argv[2])
    if len(sys.argv) > 3:
        BUILDING_SOURCE = sys.argv[3]
    result = build(src, out)
    print(json.dumps(result[-1], indent=1))
