"""AI制作：巨大な森の道筋を決めるための形の計算。
座標の約束：
  ゲーム (x, y, z)：y が上、z が前（進む向き）。
  3ds Max (X, Y, Z)：Z が上。ゲームとの関係は X=x, Y=-z, Z=y。
  棚の部品の OBJ（lib/*.obj）は高さ1000にして書き出したもの。OBJ の座標はゲームの向きと同じ（x, y=上, z=前）。
置き方は Max の行列（行ベクトル：p * R + t）で持つ。Max へはこの行列をそのまま渡す。
"""
import numpy as np
from libgeo import load, comps

_cache = {}
def lib(name):
    if name not in _cache:
        V, F = load(name)
        _cache[name] = (V / 1000.0, F, comps(V, F))   # 高さ1にそろえる
    return _cache[name]

def rotX(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])   # Max の rotateXMatrix（行ベクトル）
def rotY(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
def rotZ(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])

def game_to_max(p):
    p = np.asarray(p, float); return np.array([p[..., 0], -p[..., 2], p[..., 1]]).T if p.ndim > 1 else np.array([p[0], -p[2], p[1]])
def max_to_game(P):
    P = np.asarray(P, float)
    if P.ndim == 1: return np.array([P[0], P[2], -P[1]])
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)

class Inst:
    """棚の部品を1つ置いたもの。R は 3x3（拡大・回転）、t は Max の位置。"""
    def __init__(self, name, R, t, collide=False, tag=''):
        self.name, self.R, self.t, self.collide, self.tag = name, np.asarray(R, float), np.asarray(t, float), collide, tag
    def verts_game(self, mask=None):
        V, F, lab = lib(self.name)
        Vm = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)     # OBJ → Max ローカル
        W = Vm @ self.R + self.t
        return max_to_game(W), F, lab

def place(name, pos, h, yaw=0.0, sx=1.0, collide=False, tag=''):
    """ふつうの置き方：地面に立てる。pos はゲーム座標、h は高さ、yaw は Max の Z 回転（度）。"""
    R = np.diag([h * sx, h * sx, h]) @ rotZ(yaw)
    return Inst(name, R, game_to_max(pos), collide, tag)

def ray_top(G, F, x, z):
    """真上から下へ線を下ろし、いちばん高い面の高さを返す（なければ None）。G はゲーム座標の頂点、F は三角形。"""
    A, B, C = G[F[:, 0]], G[F[:, 1]], G[F[:, 2]]
    # xz 平面での重心座標
    v0 = C[:, [0, 2]] - A[:, [0, 2]]; v1 = B[:, [0, 2]] - A[:, [0, 2]]; v2 = np.array([x, z]) - A[:, [0, 2]]
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    ok = np.abs(den) > 1e-9
    u = np.where(ok, (d11 * d20 - d01 * d21) / np.where(ok, den, 1), -1)
    v = np.where(ok, (d00 * d21 - d01 * d20) / np.where(ok, den, 1), -1)
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1)
    if not hit.any(): return None
    y = A[:, 1] + u * (C[:, 1] - A[:, 1]) + v * (B[:, 1] - A[:, 1])
    return float(y[hit].max())

def all_hits(G, F, x, z):
    """(x,z) を通る縦の線と交わる面の高さを全部（低い順）。上向きの面かどうかも返す。"""
    A, B, C = G[F[:, 0]], G[F[:, 1]], G[F[:, 2]]
    v0 = C[:, [0, 2]] - A[:, [0, 2]]; v1 = B[:, [0, 2]] - A[:, [0, 2]]; v2 = np.array([x, z]) - A[:, [0, 2]]
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    ok = np.abs(den) > 1e-9
    sd = np.where(ok, den, 1)
    u = np.where(ok, (d11 * d20 - d01 * d21) / sd, -1); v = np.where(ok, (d00 * d21 - d01 * d20) / sd, -1)
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1)
    y = A[:, 1] + u * (C[:, 1] - A[:, 1]) + v * (B[:, 1] - A[:, 1])
    n = np.cross(B - A, C - A)[:, 1]
    idx = np.where(hit)[0]
    o = np.argsort(y[idx])
    return y[idx][o], n[idx][o]

class World:
    """歩ける面を集めて、ジャンプで行けるかを調べる。"""
    def __init__(self):
        self.G = []; self.F = []; self.n = 0
    def add_mesh(self, G, F):
        self.G.append(G); self.F.append(F + self.n); self.n += len(G)
    def add_inst(self, inst, faces_mask=None):
        G, F, lab = inst.verts_game()
        if faces_mask is not None: F = F[faces_mask]
        self.add_mesh(G, F)
    def add_box(self, x0, x1, y0, y1, z0, z1):
        P = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
        # 上の面と下の面（2枚ずつ）だけ。横の面は縦の線と交わらないので要らない
        F = np.array([[2, 3, 7], [2, 7, 6], [0, 4, 5], [0, 5, 1]])
        self.add_mesh(P, F)
    def build(self):
        self.GG = np.concatenate(self.G); self.FF = np.concatenate(self.F)
    def stand_points(self, x0, x1, z0, z1, step=40, head=110):
        pts = []
        for x in np.arange(x0, x1, step):
            for z in np.arange(z0, z1, step):
                ys, ns = all_hits(self.GG, self.FF, x, z)
                for k in range(len(ys)):
                    above = ys[k + 1:]
                    above = above[above > ys[k] + 2]
                    if len(above) and above[0] < ys[k] + head: continue
                    # 同じ高さに重なる面は1つに
                    if pts and pts[-1][0] == x and pts[-1][1] == z and abs(pts[-1][2] - ys[k]) < 3: continue
                    pts.append((x, z, ys[k]))
        return np.array(pts)

def reach(pts, start, goal, rise=100, dist=170):
    """start の近くの点から goal の近くの点へ、段差 rise 以下・水平 dist 以下の移動で行けるか。"""
    from collections import deque
    P = pts
    s = np.argmin(np.linalg.norm(P - np.array(start), axis=1)); g = np.argmin(np.linalg.norm(P - np.array(goal), axis=1))
    seen = {s: -1}; q = deque([s])
    xz = P[:, :2]
    while q:
        i = q.popleft()
        if i == g: break
        d = np.linalg.norm(xz - xz[i], axis=1)
        dy = P[:, 2] - P[i, 2]
        nb = np.where((d <= dist) & (dy <= rise) & (dy >= -2000))[0]
        for j in nb:
            if j not in seen: seen[j] = i; q.append(j)
    if g not in seen: 
        best = max(seen, key=lambda k: P[k, 2]); return False, P[best]
    path = []; k = g
    while k != -1: path.append(P[k]); k = seen[k]
    return True, np.array(path[::-1])
