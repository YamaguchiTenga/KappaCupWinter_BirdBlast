"""エリア2〜9の当たり判定 OBJ を、Max を使わずに design.py から作る（AI制作）。
中身：
  ・地形（当たり判定ありのエリア）、見えない壁・柵、倒木・枝の幹
  ・collide=True の部品（足場の石・キノコ・サルノコシカケなど）は形そのまま
  ・プレイヤーが歩いて触れられる所にある部品は、自動で当たり判定を付ける
      木：幹と枝（Bark の面）だけ。葉は付けない
      岩・小石・キノコ・サルノコシカケ・枯れ木：形そのまま
      草・シダ・クローバー・花・花びら・茂み：付けない（柔らかい草はすり抜けられる方が自然なため）
「触れられる所」は escape.py の「歩いて行けるマス」と、高い足場の上（エリア7〜9）で決める。"""
import sys, numpy as np
import design as d, terrain, escape
from geo import Inst, lib
SOLID = ('Rock_', 'Pebble_', 'Mushroom_', 'DeadTree_')
TREE = ('CommonTree_', 'TwistedTree_', 'Pine_')
def facemat(name):
    mats = []; cur = ''
    for l in open(f'lib/{name}.obj', errors='ignore'):
        if l.startswith('usemtl'): cur = l.split()[1]
        elif l.startswith('f '): mats += [cur] * (len(l.split()) - 3)
    return np.array(mats)
# 歩いて行けるマス（地面の高さ）
reach = np.zeros(escape.H.shape, bool)
for s in [(0, 0), (0, 10300), (0, 13500), (0, 15400), (0, 18600), (0, 20800)]:
    reach |= escape.flood(*s)
# 高い足場の上（倒木・岩・キノコ・サルノコシカケ・枝・広場）に立てる点
from geo import World
from scipy.spatial import cKDTree
_w = World()
for _a, _i in d.INSTS:
    if _i.collide: _w.add_inst(_i)
for _a, _nm, _R, _t in d.LOGS: _w.add_inst(Inst('DeadTree_1', _R, _t), d.LOG_MASK)
_w.build()
_P = np.concatenate([_w.stand_points(x0, x1, z0, z1, step=80) for (x0, x1, z0, z1) in
                     [(-1000, 1000, 6600, 9300), (-700, 700, 16500, 18300), (-1200, 1200, 13300, 15200)]])
_P = _P[_P[:, 2] > -100]
_tree = cKDTree(_P[:, :2])
def touchable_high(G):
    d_, k = _tree.query(G[:, [0, 2]], distance_upper_bound=150)
    ok = np.isfinite(d_)
    if not ok.any(): return False
    py = _P[k[ok], 2]; gy = G[ok, 1]
    return bool(((gy > py - 20) & (gy < py + 400)).any())
def touchable(G):
    if touchable_high(G): return True
    return touchable_ground(G)
def touchable_ground(G):
    """頂点のうち、歩いて行けるマスの上で、地面から高さ0〜400にあるものがあるか。"""
    j = ((G[:, 0] - escape.xs[0]) / escape.STEP).astype(int); i = ((G[:, 2] - escape.zs[0]) / escape.STEP).astype(int)
    ok = (i >= 0) & (i < reach.shape[0]) & (j >= 0) & (j < reach.shape[1])
    i, j, g = i[ok], j[ok], G[ok]
    m = reach[i, j] & (g[:, 1] > escape.H[i, j] - 20) & (g[:, 1] < escape.H[i, j] + 400)
    return bool(m.any())
def build(area):
    V = []; F = []; added = []
    def add(G, T):
        base = len(V); V.extend(G.tolist()); F.extend((np.asarray(T) + base).tolist())
    for a, z0, z1, col in d.TERRAIN:
        if a == area and col:
            G, T = terrain.grid(z0, z1); add(G, T)
    for a, nm, R, t in d.LOGS:
        if a == area:
            G, T, _ = Inst('DeadTree_1', R, t).verts_game(); add(G, T[d.LOG_MASK])
    for a, x0, x1, y0, y1, z0, z1 in d.WALLS:
        if a != area: continue
        P = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
        add(P, [[2,3,7],[2,7,6],[0,4,5],[0,5,1],[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,2,6],[0,6,4],[1,5,7],[1,7,3]])
    for a, x, z, r, y0, y1 in d.CYLS:
        if a != area: continue
        n = 24; ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
        P = np.concatenate([np.stack([x + r * np.cos(ang), np.full(n, y), z + r * np.sin(ang)], 1) for y in (y0, y1)])
        T = [[k, (k + 1) % n, n + k] for k in range(n)] + [[(k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
        add(P, T)
    for a, inst in d.INSTS:
        if a != area: continue
        G, T, _ = inst.verts_game()
        if inst.collide:
            add(G, T); continue
        if inst.name.startswith(SOLID):
            if touchable(G): add(G, T); added.append(inst.name)
        elif inst.name.startswith(TREE):
            fm = facemat(inst.name); bark = np.array(['Bark' in m for m in fm])
            Tb = T[bark]
            if touchable(G[np.unique(Tb)]): add(G, Tb); added.append(inst.name + '(幹)')
    return np.array(V), np.array(F), added
if __name__ == '__main__':
    out = sys.argv[1]
    for area in ([int(x) for x in sys.argv[2:]] or range(2, 8)):
        V, F, added = build(area)
        with open(f'{out}/GiantForest_Area{area}Collision.obj', 'w') as f:
            f.write('# AI制作：col_all.py\nusemtl ForestFloor\n')
            for v in V: f.write('v %.3f %.3f %.3f\n' % tuple(v))
            f.write('vt 0.5 0.5\n')
            for a, b, c in F: f.write('f %d/1 %d/1 %d/1\n' % (a + 1, b + 1, c + 1))
        print(area, len(V), 'verts', '追加:', ', '.join(added) if added else 'なし')
