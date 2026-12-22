"""AI制作：巨大な森ステージの道筋（エリア2〜10）。ゲーム座標（x右, y上, z前）で書く。
ここから 3ds Max 用のスクリプト（置く・当たり判定・書き出し）と、Stage.cpp の戦闘・カメラのデータを作る。
"""
import numpy as np
from geo import *

rng = np.random.default_rng(11)
INSTS = []      # (エリア番号, Inst)
GROUNDS = []    # (エリア, x0,x1,z0,z1,y, 凸凹の強さ, 当たり判定あり)
WALLS = []      # (エリア, x0,x1,y0,y1,z0,z1)  見えない壁や床の箱（当たり判定だけ）
LOGS = []       # (エリア, 名前, R, t)  枝を落とした DeadTree の幹

def put(area, name, pos, h, yaw=0.0, sx=1.0, collide=False):
    i = place(name, pos, h, yaw, sx, collide); INSTS.append((area, i)); return i

def put_top(area, name, x, z, top, h, yaw=0.0, collide=True):
    """上面の真ん中が (x, top, z) に来るように置く（岩や石の足場用）。"""
    i = place(name, (0, 0, 0), h, yaw)
    G, F, _ = i.verts_game()
    # 上面のいちばん高い所を探す
    k = np.argmax(G[:, 1]); cx, cy, cz = G[k]
    i = place(name, (x - cx, top - cy, z - cz), h, yaw, collide=collide)
    INSTS.append((area, i)); return i

def wall(area, x0, x1, z0, z1, y0=-300, y1=1700):
    WALLS.append((area, x0, x1, y0, y1, z0, z1))

import terrain
def ground(*a, **k):
    pass    # 地面は terrain.py（ステージ全体でつながった地形）で作るので、ここでは何もしない
def gy(x, z):
    """その場所の地面の高さ。"""
    return float(terrain.height(np.array([x]), np.array([z]))[0])
# 地形の区切り（エリア, z0, z1, 当たり判定あり）。エリア8（枝の下の森）は当たり判定なし（落ちた敵が落ち続けて消えるように）
TERRAIN = [(a, z0, z1, a not in (8, 16)) for (a, z0, z1) in terrain.AREA_Z]

def grass_wall(area, side, z0, z1, x_in, y=0, hmin=900, hmax=1400):
    """道の片側に巨大な草の壁を並べる（エリア1と同じ作り方）。"""
    z = z0
    while z < z1:
        x = side * rng.uniform(x_in, x_in + 300)
        put(area, 'Grass_Common_Tall', (x, gy(x, z), z), rng.uniform(hmin, hmax), rng.uniform(0, 360))
        if rng.random() < 0.3:
            x2 = side * rng.uniform(x_in + 350, x_in + 650); z2 = z + rng.uniform(-100, 100)
            put(area, 'Fern_1', (x2, gy(x2, z2), z2), rng.uniform(500, 750), rng.uniform(0, 360))
        if rng.random() < 0.25:
            x3 = side * rng.uniform(x_in - 150, x_in)
            put(area, 'Grass_Wispy_Tall', (x3, gy(x3, z), z), rng.uniform(500, 800), rng.uniform(0, 360))
        z += rng.uniform(220, 320)

def low_cover(area, side, z0, z1, x_in, y=0):
    """カメラの側に置く低い草（クローバー・小さなシダ）。カメラから道が見えるように高さを抑える。"""
    z = z0
    while z < z1:
        nm = rng.choice(['Clover_1', 'Clover_2', 'Fern_1'])
        h = {'Clover_1': 300, 'Clover_2': 320, 'Fern_1': 260}[nm]
        x = side * rng.uniform(x_in, x_in + 400)
        put(area, nm, (x, gy(x, z), z), h * rng.uniform(0.8, 1.1), rng.uniform(0, 360))
        z += rng.uniform(300, 450)

# ---------------------------------------------------------------------------
# エリア2：倒木の橋（谷 z 7100〜9900 を、枝を落とした巨大な枯れ木の幹で渡る）
# ---------------------------------------------------------------------------
LOG_L, LOG_CUT, LOG_BETA = 9000.0, 0.34, 10.0     # 幹の太さ：根元の直径およそ900
def log_inst(pos, yaw=0.0):
    R = np.diag([LOG_L] * 3) @ rotX(90 - LOG_BETA) @ rotZ(yaw)
    return Inst('DeadTree_1', R, game_to_max(pos))
def log_faces():
    V, F, lab = lib('DeadTree_1'); base = lab[np.argmin(V[:, 1])]
    return (lab[F[:, 0]] == base) & (V[F].max(axis=1)[:, 1] <= LOG_CUT)
LOG_MASK = log_faces()

def add_log(area, name, pos, yaw=0.0, step=150, drop=110.0, guard_start=None):
    """幹を置く。当たり判定は幹の形そのもの（Max で幹のコピーを COL_ にする）。
    両わきの見えない柵は、幹の上面が真ん中より drop 以上低くなる所（丸い幹の肩）に置く。
    yaw：0 なら z+ へ、90 なら x+ へ、-90 なら x- へ伸びる（この3つだけ）。
    返す tops：(進む向きの座標, 横の中心, 上面の高さ, 横の端0, 横の端1)。yaw 0 なら (z, x, ...)、±90 なら (x, z, ...)。"""
    inst = log_inst(pos, yaw)
    LOGS.append((area, name, inst.R, inst.t))
    G, F, _ = inst.verts_game(); F = F[LOG_MASK]
    P = G[np.unique(F)]
    along_x = abs(yaw) > 45
    ia, ib = (0, 2) if along_x else (2, 0)          # 進む向きの軸、横の軸
    sgn = 1 if (not along_x or yaw > 0) else -1
    lo, hi = P[:, ia].min(), P[:, ia].max()
    ss = np.arange(lo + 150, hi - 250, step) if sgn > 0 else np.arange(hi - 150, lo + 250, -step)
    tops = []
    for s_ in ss:
        cs = np.arange(P[:, ib].min(), P[:, ib].max(), 10)
        val = []
        for c in cs:
            x, z = (s_, c) if along_x else (c, s_)
            t = ray_top(G, F, x, z)
            if t is not None: val.append((c, t))
        tmax = max(t for _, t in val)
        ok = [c for c, t in val if t > tmax - drop]
        c0, c1 = min(ok), max(ok)
        tops.append((s_, (c0 + c1) / 2.0, tmax, c0, c1))
        a0, a1 = s_ - step / 2 - 10, s_ + step / 2 + 10
        # 入口手前の地面へ柵が張り出さないよう、指定した位置より手前では柵を作らない。
        # 上面の記録は残すため、倒木の幅・配置や岸の開口部は変わらない。
        if guard_start is not None and a0 < guard_start:
            continue
        # 両わきの見えない柵（幹の肩の上。上面から高さ400まで。ジャンプしても越えられない）
        for e0, e1 in ((c0 - 30, c0), (c1, c1 + 30)):
            if along_x: WALLS.append((area, a0, a1, tmax - 250, tmax + 400, e0, e1))
            else: WALLS.append((area, e0, e1, tmax - 250, tmax + 400, a0, a1))
    return inst, tops

def log_cx(tops, z):
    """倒木の上面の真ん中の x（z にいちばん近い区切りのもの）。"""
    return min(tops, key=lambda t: abs(t[0] - z))[1]

def log_edges(tops, z):
    """倒木の歩ける幅の左右の端 x（z にいちばん近い区切りのもの）。"""
    t = min(tops, key=lambda t: abs(t[0] - z)); return t[3], t[4]

# 幹の向き：yaw 0 で根元が手前、z+ に伸びる。根元を手前の岸（z≈6800）に埋めて、上面が y≈0 になるように下げる
_tmp, _tops = None, None
probe = log_inst((0, 0, 0)); G, F, _ = probe.verts_game(); F = F[LOG_MASK]
LOG_TOP = ray_top(G, F, -500, 1500)
LOG_POS = (330.0, -LOG_TOP - 95.0, 6650.0)
log2, LOG2_TOPS = add_log(2, 'A2_Log', LOG_POS, guard_start=6950.0)

# 手前の岸（エリア1の地面の続き）と、谷の底、向こう岸
ground(2, -1900, 1900, 6700, 7120, 0)
ground(2, -4200, 4200, 7000, 10000, -1400, noise=60, col=False)     # 谷の底（落ちたら戻すので当たり判定なし）
wall(2, -1100, -950, 6700, 7120); wall(2, 950, 1100, 6700, 7120)     # 手前の岸の横の壁（エリア1の壁の続き）
# 手前の岸のふち：倒木の上（柵の間）以外からは谷へ下りられないようにする
_l, _r = log_edges(LOG2_TOPS, 7100)
wall(2, -1100, _l, 7100, 7140); wall(2, _r, 1100, 7100, 7140)
# 岸のふち：大きな岩で谷の切り口を隠す（倒木の所はあける）
# カメラは右（x+）の横から映すので、右側には高い物を置かない
for x in [-1700, -1250]:
    put(2, 'Rock_Medium_1', (x, gy(x, 7150) - 60, 7150), rng.uniform(500, 700), rng.uniform(0, 360))
    put(2, 'Rock_Medium_2', (x, gy(x, 9950) - 60, 9950), rng.uniform(500, 700), rng.uniform(0, 360))
# 谷の底のシダや草（下を見たときの奥行き）
for k in range(40):
    x = rng.uniform(-2400, 2600); z = rng.uniform(7000, 9950)
    near = abs(x - 150) < 900          # 倒木の近くは低い草だけ
    nm = rng.choice(['Clover_1', 'Clover_2', 'Plant_7_Big', 'Fern_1'] if near else ['Fern_1', 'Grass_Common_Tall', 'Grass_Wispy_Tall', 'Mushroom_Common', 'Clover_2'])
    h = {'Fern_1': 450, 'Grass_Common_Tall': 1100, 'Grass_Wispy_Tall': 800, 'Plant_7_Big': 120, 'Clover_1': 260, 'Clover_2': 300, 'Mushroom_Common': 500}[nm]
    put(2, nm, (x, gy(x, z), z), h * rng.uniform(0.8, 1.2), rng.uniform(0, 360))
grass_wall(2, -1, 6700, 10000, 2000); grass_wall(2, 1, 6700, 10000, 2300)
# 谷の両わきの巨大な木（谷の深さと大きさを見せる）
put(2, 'CommonTree_3', (-3200, 0, 8200), 13000, 40)
put(2, 'CommonTree_1', (3400, 0, 9100), 14000, 200)
# 倒木を渡った先のCommonTree_5は、浮いて見えて視界も遮るため外した（2026/12/17）。

# ---------------------------------------------------------------------------
# エリア3：根っこの広場（戦闘1）。z 9900〜13200、y 0
# ---------------------------------------------------------------------------
ground(3, -1900, 1900, 9880, 13300, 0)
wall(3, -1450, -1300, 8950, 13300, -400, 2000); wall(3, 1300, 1450, 8950, 13300, -400, 2000)   # 倒木を渡った先から広場の横の壁
# 向こう岸のふち：倒木の上（柵の間）の所だけあける
_z = LOG2_TOPS[-1][0] - 60
_l, _r = log_edges(LOG2_TOPS, _z)
wall(2, -1450, _l, _z - 20, _z + 20); wall(2, _r, 1450, _z - 20, _z + 20)
grass_wall(3, -1, 10000, 13300, 1300); grass_wall(3, 1, 10000, 13300, 1300)
# 倒木を渡った先の左の巨大なCommonTree_1（-2700, 11300）は、根が通路へ張り出して邪魔なので外した（2026/12/17）。
# put(3, 'CommonTree_1', (-2700, 0, 11300), 15000, 30)
put(3, 'CommonTree_3', (2900, 0, 12600), 14000, 260)
# 左側の大きな岩（-1150, 10700）も、通路へ張り出して視界を遮るため外した（2026/12/17）。
# 右側の大きな岩（1150, 11600）はユーザーの要望で外した
put(3, 'Clover_2', (-900, 0, 11800), 650, 20); put(3, 'Clover_1', (1000, 0, 10600), 600, 200)
# アーチャーの乗る石：小石を大きくすると薄い板のように見えるので、角ばった石を地面に半分うめて上だけ出す
A3_ROCK_L = put_top(3, 'Pebble_Square_2', -800, 12500, 140, 260, 15)
A3_ROCK_R = put_top(3, 'Pebble_Square_2', 800, 12500, 140, 260, 200)
put(3, 'Petal_3', (200, 2, 11000), 20, 40, 3.0); put(3, 'Petal_1', (-300, 2, 12200), 25, 100, 3.0)

# ---------------------------------------------------------------------------
# エリア4：キノコの段々。石→巨大キノコの傘→上の台地（y 480）
# ---------------------------------------------------------------------------
ZC = 14700.0
ground(4, -1900, 1900, 13280, 15100, 0)
ground(4, -1900, 1900, 15000, 16500, 480)
wall(4, -1450, -1300, 13280, 16500, -300, 2200); wall(4, 1300, 1450, 13280, 16500, -300, 2200)
put_top(4, 'Pebble_Square_2', -50, ZC - 1400, 90, 90, 0)
put_top(4, 'Pebble_Square_2', 160, ZC - 1080, 170, 170, 10)
put_top(4, 'Pebble_Square_2', -180, ZC - 720, 250, 250, -8)
put(4, 'Mushroom_Common', (0, 0, ZC), 500, 0, collide=True)
# 台地の前の崖（台地の床の手前の面）：岩を並べて隠す
for x in np.arange(-1500, 1600, 380):
    if abs(x) < 450: continue
    put(4, rng.choice(['Rock_Medium_1', 'Rock_Medium_2']), (x, -60, 15050), rng.uniform(600, 760), rng.uniform(0, 360))
wall(4, -1300, -450, 15000, 15080, -300, 480); wall(4, 450, 1300, 15000, 15080, -300, 480)
# 左は巨大な草の壁。右はカメラ（横から）の側なので、低い草（高さ350以下）だけにする
grass_wall(4, -1, 13300, 15000, 1250); grass_wall(4, -1, 15100, 16500, 1250, y=480)
low_cover(4, 1, 13300, 15000, 1300); low_cover(4, 1, 15100, 16500, 1300, y=480)
put(4, 'CommonTree_5', (2600, 0, 14200), 12000, 10)
put(4, 'TwistedTree_1', (-2600, 0, 15600), 9000, 300)

# ---------------------------------------------------------------------------
# エリア5：岩の飛び石（台地の高さ y 480 のまま、落ちられる谷を岩で渡る）
# ---------------------------------------------------------------------------
GAP5 = (16500, 18300)
# 岩の飛び石の両わきの壁（台地や向こう岸から、くぼ地のまわりを回って外へ出られないように）
wall(5, -1600, -1450, 16400, 18400, -400, 2400); wall(5, 1450, 1600, 16400, 18400, -400, 2400)
ground(5, -3500, 3500, 16400, 18400, -250, noise=50, col=False)
for (x, z, nm) in [(80, 16820, 'Rock_Medium_1'), (-120, 17420, 'Rock_Medium_2'), (100, 18000, 'Rock_Medium_1')]:
    put_top(5, nm, x, z, 485, 740, rng.uniform(0, 40))
for k in range(18):
    x = rng.uniform(-3200, 3200); z = rng.uniform(16500, 18300)
    if abs(x) < 700: x += np.sign(x) * 900
    nm = rng.choice(['Fern_1', 'Grass_Common_Tall', 'Clover_2', 'Mushroom_Common'])
    h = {'Fern_1': 900, 'Grass_Common_Tall': 1500, 'Clover_2': 900, 'Mushroom_Common': 900}[nm]
    put(5, nm, (x, gy(x, z), z), h * rng.uniform(0.8, 1.2), rng.uniform(0, 360))
put(5, 'CommonTree_1', (-2800, 0, 17300), 14000, 100)
put(5, 'CommonTree_3', (2900, 0, 16800), 13000, 330)

# ---------------------------------------------------------------------------
# エリア6：大樹の根元（戦闘2）。y 480、z 18300〜20500。奥に巨大な木の幹
# ---------------------------------------------------------------------------
import pickle
TRUNK = (0.0, 480.0, 22800.0)
ground(6, -2200, 2200, 18280, 20600, 480)
wall(6, -1600, -1450, 18280, 20500, 0, 2400); wall(6, 1450, 1600, 18280, 20500, 0, 2400)
grass_wall(6, -1, 18400, 20500, 1450, y=480); grass_wall(6, 1, 18400, 20500, 1450, y=480)
A6_ROCKS = [put_top(6, 'Pebble_Square_2', -950, 19900, 620, 260, 30),
            put_top(6, 'Pebble_Square_2', 950, 19900, 620, 260, 190),
            put_top(6, 'Pebble_Square_2', 0, 20250, 620, 260, 0)]
put(6, 'Clover_2', (-800, 480, 18900), 700, 40); put(6, 'Plant_7_Big', (900, 480, 18700), 160, 10)
# 大樹の根元の広場の奥の大きな木は、森の出口の道をふさぐので外した（2026/12/14）

# ---------------------------------------------------------------------------
# エリア7：森の出口（2026/12/14 作り直し）。大樹の根元の広場から、ゆるい下り坂で地面（y 0）へ下り、
# そのまま前のステージ「風見の丘」のスタートの裏の入口へつながる。
# 出口へ近づくほど草を低くして、「森を抜けた」感じを出す。
# ---------------------------------------------------------------------------
EXIT_Z1 = 23600.0
wall(7, -1450, -1300, 20500, EXIT_Z1, -400, 2400); wall(7, 1300, 1450, 20500, EXIT_Z1, -400, 2400)
wall(7, -2600, -1300, 20500, 20580, -400, 2400); wall(7, 1300, 2600, 20500, 20580, -400, 2400)
# 出口の先は風見の丘の「岩の谷間」の細い道（幅560、x ±280）。森の道（幅2600）を段々にせばめて、その道へ入れる。
# （段の角には岩を置いて、見えない壁にならないようにする）
for _k, (_xin, _za) in enumerate([(1000, 22900), (700, 23150), (450, 23350), (280, 23500)]):
    wall(7, -1450, -_xin, _za, EXIT_Z1, -400, 2400); wall(7, _xin, 1450, _za, EXIT_Z1, -400, 2400)
# 草の壁：出口へ向かって低くなる
for side in (-1, 1):
    z = 20600.0
    while z < EXIT_Z1:
        t = (z - 20600.0) / (EXIT_Z1 - 20600.0)
        hmax = 1400 - 1000 * t
        x = side * rng.uniform(1300, 1600)
        put(7, 'Grass_Common_Tall', (x, gy(x, z), z), rng.uniform(hmax * 0.7, hmax), rng.uniform(0, 360))
        if rng.random() < 0.35:
            x2 = side * rng.uniform(1650, 2000)
            put(7, 'Fern_1', (x2, gy(x2, z), z), rng.uniform(300, 600) * (1 - 0.5 * t), rng.uniform(0, 360))
        z += rng.uniform(220, 320)
# 出口の両わきに巨大な木（森の門）
put(7, 'CommonTree_1', (-2700, 0, 21600), 15000, 40)
put(7, 'CommonTree_3', (2800, 0, 22300), 14000, 220)
put(7, 'Rock_Medium_1', (-1150, gy(-1150, 22000) - 40, 22000), 500, 20)
# （右の岩 (1150, 23000) は、出口をせばめる所の岩と重なるので外した）
# せばめる壁の角の岩（見えない壁の目印）
for _sd in (-1, 1):
    for _x, _z, _h in [(1050, 22950, 520), (760, 23200, 560), (520, 23400, 600), (360, 23560, 640)]:
        _nm = 'Rock_Medium_1' if (_z // 50) % 2 else 'Rock_Medium_2'; _yw = rng.uniform(0, 360)
        # 岩の内側の端が、壁の内側（道の端）に合うように横へずらす（道の中へはみ出さない）
        _G = place(_nm, (0, 0, 0), _h, _yw).verts_game()[0]
        _xin = {22950: 1000, 23200: 700, 23400: 450, 23560: 280}[_z]
        _dx = (_xin + 10 - _G[:, 0].min()) if _sd > 0 else (-_xin - 10 - _G[:, 0].max())
        # 奥行きは、その段の壁の始まり（za）から前へ置く（手前の、まだ広い所へはみ出さない）
        _za = {22950: 22900, 23200: 23150, 23400: 23350, 23560: 23500}[_z]
        _dz = _za + 10 - _G[:, 2].min()
        put(7, _nm, (_dx, -60, _dz), _h, _yw)
CYLS = []

# ---------------------------------------------------------------------------
# 道の中の背の高い飾りを取り除く（戦闘中に視界をさえぎらないように。ユーザーの要望 2026/12/14）
# 「遊ぶ範囲」の中にあって、高さが200より高い飾り（足場ではないもの）は置かない。
# 低い物（平たい石・花びら・低い草）と、道の外（壁の外や壁ぎわ）の物はそのまま。
# ---------------------------------------------------------------------------
def _play_zone(area, x, z):
    if area == 2:            # 倒木のまわり（くぼ地の中も、カメラから鳥のすぐ横に見えるので）
        return abs(x - 150) < 1300 and 6700 < z < 10000
    if area == 3: return abs(x) < 1050
    if area == 4: return abs(x) < 1050
    if area == 5: return abs(x) < 1450
    if area == 6: return abs(x) < 1200
    if area == 7: return abs(x) < 1150 and z < 22850   # 出口のせばまる所の岩は残す
    if area == 10: return False
    return False
_kept = []
REMOVED = []
for _a, _i in INSTS:
    _h = abs(_i.R[2, 2])
    _p = max_to_game(_i.t)
    if (not _i.collide) and _h > 200 and _i.name not in ('CommonTree_1', 'CommonTree_3', 'CommonTree_5', 'TwistedTree_1') and not (_a == 4 and _i.name.startswith('Rock_')) and _play_zone(_a, _p[0], _p[2]):
        REMOVED.append((_a, _i.name, round(_h)))
        continue
    _kept.append((_a, _i))
INSTS[:] = _kept
