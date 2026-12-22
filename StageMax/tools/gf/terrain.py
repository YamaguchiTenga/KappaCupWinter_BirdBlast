"""AI制作：巨大な森の地面（ステージ全体でつながった高さの地形）。
谷や浮いた板をなくすため、地面は1枚につながった高さの地図で作る。道の外側はゆるく上がる土手にする。
高さは「道の区間ごとの床の高さ」と「くぼ地」を合わせて決める。"""
import numpy as np

X0, X1, Z0, Z1 = -4500.0, 6500.0, -1500.0, 23600.0
STEP = 125.0

def smooth(t):
    t = np.clip(t, 0.0, 1.0); return t * t * (3 - 2 * t)

# 道の床の高さ（z ごと）。(z, 高さ) を順に。間はなめらかにつなぐ（段差はくぼ地や岩で隠す）
FLOOR = [(-1500, 0), (14950, 0), (15100, 480), (21000, 480), (22700, 0), (32500, 0)]   # 21000〜22700：森の出口の下り坂
# 道のまんなか x と、平らな幅の半分（この外から土手が上がる）
CENTER = [(-1500, 0, 1700), (10000, 0, 2000), (13200, 0, 1900), (20500, 0, 2200), (23600, 0, 1700)]

def interp(table, z, k):
    zs = np.array([t[0] for t in table], float); vs = np.array([t[k] for t in table], float)
    return np.interp(z, zs, vs)

def floor_y(z):
    z = np.asarray(z, float); y = np.zeros_like(z)
    for (za, ya), (zb, yb) in zip(FLOOR[:-1], FLOOR[1:]):
        m = (z >= za) & (z <= zb)
        y[m] = ya + (yb - ya) * smooth((z[m] - za) / max(zb - za, 1))
    return y

# くぼ地：(x中心, z0, z1, 半幅x, 深さ, ふちのなだらかさ)
DIPS = [
    (100.0, 6950.0, 9150.0, 1900.0, 320.0, 300.0),    # エリア2 倒木の下のくぼ地（浅い。下に空は見えない）
    (0.0, 16550.0, 18250.0, 2600.0, 480.0, 250.0),     # エリア5 岩の飛び石の下の水たまりのくぼ地（台地480から地面0まで）
]

# 前のステージ「風見の丘」とのつなぎ目（森の出口の端 z 23600 ＝ 風見の丘の地形の端 z -2600）。
# 風見の丘の地形の端の1列の高さ（x ごと。seam_profile.json）に、出口の手前からなめらかに近づける。
# つなぎ目のすき間が見えないように、森の地面を少しだけ（SEAM_SINK）低くして、風見の丘の地形の下へ少しもぐらせる。
import json, os
_SEAM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seam_profile.json')))
SEAM_Z0, SEAM_Z1, SEAM_END, SEAM_SINK = 22900.0, 23600.0, 23660.0, 12.0
def seam_y(x):
    return np.interp(x, _SEAM['x'], _SEAM['y']) - SEAM_SINK

def height(x, z):
    x = np.asarray(x, float); z = np.asarray(z, float)
    y = _forest_height(x, z)
    t = smooth((z - SEAM_Z0) / (SEAM_Z1 - SEAM_Z0))
    return y * (1 - t) + seam_y(x) * t

def _forest_height(x, z):
    y = floor_y(z)
    cx = interp(CENTER, z, 1); hw = interp(CENTER, z, 2)
    d = np.abs(x - cx) - hw
    y = y + np.where(d > 0, np.minimum(700.0, d * 0.45), 0.0)       # 土手
    for (dx, za, zb, hx, depth, edge) in DIPS:
        tz = np.minimum(smooth((z - za) / edge), smooth((zb - z) / edge))
        tx = smooth((hx - np.abs(x - dx)) / edge)
        y = y - depth * tz * tx
    return y

AREA_Z = [(1, -1500, 6700), (2, 6700, 10000), (3, 10000, 13200), (4, 13200, 16500), (5, 16500, 18300),
          (6, 18300, 20500), (7, 20500, 23600)]

def grid(z0, z1):
    xs = np.arange(X0, X1 + 1, STEP); zs = np.arange(z0, z1 + 1, STEP)
    if zs[-1] < z1: zs = np.append(zs, z1)
    # 最後の区間は、風見の丘の地形の下へ少しもぐらせる（つなぎ目のすき間をなくす）
    if z1 >= SEAM_Z1: zs = np.append(zs[zs < SEAM_Z1], [SEAM_Z1, SEAM_END])
    gx, gz = np.meshgrid(xs, zs)
    gy = height(gx, gz)
    V = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], 1)
    nx = len(xs); F = []
    for j in range(len(zs) - 1):
        for i in range(nx - 1):
            a = j * nx + i; b = a + 1; c = a + nx; d_ = c + 1
            F.append((a, c, b)); F.append((b, c, d_))
    return V, np.array(F)
