"""design.py と terrain.py から、ゲームのカメラ位置の見た目を描く（Max を使わない確認用。AI制作）。"""
import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import design as d, terrain
from geo import Inst, lib
import os
COL = {'ForestFloor':'#8a7a5a','Grass':'#5a3','Leaves':'#3a5','Flowers':'#e6a','PathRocks':'#888','Mushrooms':'#fdc','Bark_NormalTree':'#642','Leaves_NormalTree':'#262','Bark_TwistedTree':'#864','Leaves_TwistedTree':'#4a4','Bark_DeadTree':'#a98','Rocks':'#777'}
_mat = {}
def facemat(name):
    if name not in _mat:
        mats = []; cur = 'ForestFloor'
        for l in open(f'lib/{name}.obj', errors='ignore'):
            if l.startswith('usemtl'): cur = l.split()[1]
            elif l.startswith('f '): mats += [cur] * (len(l.split()) - 3)
        _mat[name] = np.array(mats)
    return _mat[name]
def scene():
    out = []
    for a, i in d.INSTS:
        if not os.path.exists(f'lib/{i.name}.obj'): continue
        G, F, _ = i.verts_game(); out.append((G, F, facemat(i.name)))
    for a, nm, R, t in d.LOGS:
        G, F, _ = Inst('DeadTree_1', R, t).verts_game(); out.append((G, F[d.LOG_MASK], facemat('DeadTree_1')[d.LOG_MASK]))
    for a, z0, z1, c in d.TERRAIN:
        V, F = terrain.grid(z0, z1); out.append((V, F, np.array(['ForestFloor'] * len(F))))
    return out
def render(sc, eye, tgt, fn, fov=60):
    eye = np.array(eye, float); f = np.array(tgt, float) - eye; f /= np.linalg.norm(f)
    rt = np.cross([0, 1, 0], f); rt /= np.linalg.norm(rt); up = np.cross(f, rt); s = 1 / np.tan(np.radians(fov / 2))
    L = np.array([0.4, 0.8, -0.3]); L /= np.linalg.norm(L)
    P = []; C = []; D = []
    for G, F, M in sc:
        p = G - eye; x = p @ rt; y = p @ up; z = p @ f
        zz = z[F]; ok = (zz > 30).all(1)
        if not ok.any(): continue
        sx = x[F][ok] / zz[ok] * s; sy = y[F][ok] / zz[ok] * s
        vis = (np.abs(sx).min(1) < 1.9) & (np.abs(sy).min(1) < 1.1) & (zz[ok].mean(1) < 30000)
        if not vis.any(): continue
        tri = G[F[ok][vis]]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        sh = 0.5 + 0.5 * np.abs(n @ L)
        base = np.array([matplotlib.colors.to_rgb(COL.get(m, '#f0f')) for m in M[ok][vis]])
        fog = np.clip(zz[ok][vis].mean(1) / 25000, 0, 0.6)[:, None]
        col = base * sh[:, None] * (1 - fog) + np.array([0.75, 0.87, 0.95]) * fog
        P += list(np.stack([sx[vis], sy[vis]], -1)); D += list(zz[ok][vis].mean(1)); C += list(np.clip(col, 0, 1))
    o = np.argsort(D)[::-1]
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor('#bde')
    ax.add_collection(PolyCollection([P[k] for k in o], facecolors=[C[k] for k in o], edgecolors='none'))
    ax.set_xlim(-16 / 9, 16 / 9); ax.set_ylim(-1, 1); fig.savefig(fn, dpi=40); plt.close(fig)
def rear(p, pitch, dist, ahead=250):
    p = np.array(p, float); h = dist * np.cos(np.radians(pitch))
    eye = p + np.array([0, 120 + dist * np.sin(np.radians(pitch)), -h]); tgt = p + np.array([0, 120, ahead])
    return eye, tgt
if __name__ == '__main__':
    sc = scene()
    VIEWS = {'a1': ((0, 0, 3000), 26, 1500), 'a2': ((-100, 30, 7100), 28, 1500), 'a2b': ((150, 30, 8300), 28, 1500), 'a3': ((0, 0, 11000), 32, 1800),
             'a4': ((0, 0, 13700), 28, 1600), 'a5': ((80, 485, 16820), 30, 1600), 'a6': ((0, 480, 19000), 32, 1800), 'a7': ((581, 1400, 21202), 30, 1700),
             'a8': ((1800, 2630, 23300), 30, 1700), 'a9': ((d.PLAT_C[0], 2600, d.PLAT_C[1] - 900), 32, 1800)}
    for k in (sys.argv[1:] or VIEWS):
        p, pi, di = VIEWS[k]; e, t = rear(p, pi, di); render(sc, e, t, f'/tmp/pv_{k}.png')
        print(k)
