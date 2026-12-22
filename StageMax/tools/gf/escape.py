"""地面の上を歩いて行ける範囲を調べ、道の外（壁の外）へ出られる所を見つける（AI制作の確認ツール）。
地形の上を細かいマスに分け、隣のマスへの段差が ±STEP_UP 以内なら歩けるとする（坂も登れる）。
見えない壁（高さ260より高い箱）の上のマスは通れない。スタートから行けるマスのうち、道の外のものを報告する。"""
import numpy as np, sys
import design as d, terrain
from collections import deque
STEP = 50.0; STEP_UP = 60.0
xs = np.arange(terrain.X0, terrain.X1, STEP); zs = np.arange(-1400, 23550, STEP)
GX, GZ = np.meshgrid(xs, zs)
H = terrain.height(GX, GZ)
block = np.zeros(H.shape, bool)
walls = [(x0, x1, y0, y1, z0, z1) for (a, x0, x1, y0, y1, z0, z1) in d.WALLS if y1 - y0 > 260]
# エリア1の壁（Max で作ったもの）：COL_Wall_L/R（x ±950〜1100、z -800〜6800）、後ろ（z -800〜-700）
walls += [(-1100, -950, -100, 1500, -800, 6800), (950, 1100, -100, 1500, -800, 6800), (-1100, 1100, -100, 1500, -800, -700)]
for (x0, x1, y0, y1, z0, z1) in walls:
    m = (GX >= x0 - 25) & (GX <= x1 + 25) & (GZ >= z0 - 25) & (GZ <= z1 + 25) & (H < y1 - 50) & (H > y0 - 300)
    block |= m
# 落ちたら戻される範囲は「行っても戻される」ので、そこから先へは進めないことにする
for (x0, x1, z0, z1, h) in [(-4200, 4200, 7100, 9000, -250), (-3500, 3500, 16520, 18280, 280)]:
    block |= (GX > x0) & (GX < x1) & (GZ > z0) & (GZ < z1) & (H < h)
def flood(sx, sz):
    i = int((sz - zs[0]) / STEP); j = int((sx - xs[0]) / STEP)
    seen = np.zeros(H.shape, bool); q = deque([(i, j)]); seen[i, j] = True
    while q:
        i, j = q.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < H.shape[0] and 0 <= b < H.shape[1] and not seen[a, b] and not block[a, b] and abs(H[a, b] - H[i, j]) <= STEP_UP:
                seen[a, b] = True; q.append((a, b))
    return seen
# 道の内側（ここより外に行けたら「外に出られる」）
def inside(x, z):
    lim = np.full(np.shape(x), 1100.0)
    lim = np.where((z > 6700) & (z < 9900), 1500, lim)
    lim = np.where((z >= 9900) & (z < 18300), 1500, lim)
    lim = np.where((z >= 18300) & (z < 20500), 1650, lim)
    lim = np.where(z >= 20500, 1500, lim)
    return np.abs(x) <= lim
if __name__ == '__main__':
    starts = [(0, 0), (0, 10300), (0, 13500), (0, 15400), (0, 18600), (0, 21500)]   # 道の上の何か所かから調べる
    bad = np.zeros(H.shape, bool)
    for sx, sz in starts:
        r = flood(sx, sz); bad |= r & ~inside(GX, GZ)
    if bad.any():
        zz = GZ[bad]; xx = GX[bad]
        for z0 in np.unique((zz // 500) * 500):
            m = (zz // 500) * 500 == z0
            print('外に出られる: z %d〜%d  x %d〜%d' % (z0, z0 + 500, xx[m].min(), xx[m].max()))
    else:
        print('外に出られる所はなし')

def first_escape(sx, sz):
    """スタートからいちばん近い「外」のマスまでの道のり（最後の数マス）を返す。"""
    ins = inside(GX, GZ)
    i = int((sz - zs[0]) / STEP); j = int((sx - xs[0]) / STEP)
    par = {(i, j): None}; q = deque([(i, j)])
    while q:
        c = q.popleft()
        if not ins[c]:
            path = []
            while c is not None: path.append((GX[c], GZ[c], round(float(H[c])))); c = par[c]
            return path[::-1][-12:]
        a0, b0 = c
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = a0 + di, b0 + dj
            if 0 <= a < H.shape[0] and 0 <= b < H.shape[1] and (a, b) not in par and not block[a, b] and abs(H[a, b] - H[a0, b0]) <= STEP_UP:
                par[(a, b)] = c; q.append((a, b))
    return None
