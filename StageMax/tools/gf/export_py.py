"""AI制作：エリアの見た目の OBJ を、3ds Max を使わずに design.py から作る。
3ds Max の OBJ 書き出しがときどき止まるため。中身は Max で作るものと同じ（棚の部品・枝を落とした幹・地形）。
OBJ の座標は Max の書き出しと同じ（ゲームの座標）。法線（vn）も書くので、obj2tkm.py の面の向きの直しがそのまま効く。"""
import sys, os, numpy as np
import design as d, terrain
from geo import Inst
MTL = {}
_cache = {}
def load_full(name):
    """棚の部品の OBJ（高さ1000）を、面ごとのマテリアル・UV・法線つきで読む。"""
    if name in _cache: return _cache[name]
    V = []; T = []; N = []; faces = []; cur = 'ForestFloor'
    for l in open(f'lib/{name}.obj', errors='ignore'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): T.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('vn '): N.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('usemtl'): cur = l.split()[1]
        elif l.startswith('f '):
            faces.append((cur, [tuple(int(a) - 1 for a in tok.split('/')) for tok in l.split()[1:]]))
    for l in open(f'lib/{name}.mtl', errors='ignore'):
        p = l.strip().split(None, 1)
        if p and p[0] == 'newmtl': m = p[1]
        elif p and p[0] == 'map_Kd': MTL[m] = p[1]
    r = (np.array(V) / 1000.0, np.array(T), np.array(N), faces); _cache[name] = r; return r
def transform(R, t, V, N):
    Vm = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) @ R + t
    Nm = np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1) @ np.linalg.inv(R).T
    G = np.stack([Vm[:, 0], Vm[:, 2], -Vm[:, 1]], 1)
    GN = np.stack([Nm[:, 0], Nm[:, 2], -Nm[:, 1]], 1); GN /= np.linalg.norm(GN, axis=1, keepdims=True) + 1e-12
    return G, GN
def write_area(area, path):
    out_v = []; out_t = []; out_n = []; groups = {}
    def add(name, R, t, face_ok=None):
        V, T, N, faces = load_full(name)
        G, GN = transform(R, t, V, N)
        bv, bt, bn = len(out_v), len(out_t), len(out_n)
        out_v.extend(G.tolist()); out_t.extend(T.tolist()); out_n.extend(GN.tolist())
        fi = 0
        for m, f in faces:
            ok = True
            if face_ok is not None:
                ok = face_ok(f)
            if ok: groups.setdefault(m, []).append([(a + bv, b + bt, c + bn) for a, b, c in f])
    for a, inst in d.INSTS:
        if a == area: add(inst.name, inst.R, inst.t)
    V0 = load_full('DeadTree_1')[0]
    cut = lambda f: all(V0[i][1] <= d.LOG_CUT for i, _, _ in f)
    for a, nm, R, t in d.LOGS + getattr(d, 'DECOR_LOGS', []):
        if a == area: add('DeadTree_1', R, t, cut)
    for a, z0, z1, col in d.TERRAIN:
        if a != area: continue
        G, F = terrain.grid(z0, z1)
        bv, bt, bn = len(out_v), len(out_t), len(out_n)
        out_v.extend(G.tolist()); out_t.extend(np.stack([G[:, 0] / 600.0, -G[:, 2] / 600.0], 1).tolist()); out_n.append([0, 1, 0])
        MTL.setdefault('ForestFloor', r'C:\my\Obaka\03\03_Shooting2\StageMax\textures\ForestFloor.png')
        for tri in F:
            p = G[tri]; n = np.cross(p[1] - p[0], p[2] - p[0])
            if n[1] < 0: tri = tri[[0, 2, 1]]
            groups.setdefault('ForestFloor', []).append([(i + bv, i + bt, bn) for i in tri])
    if not groups: return 0
    base = os.path.splitext(os.path.basename(path))[0]
    with open(os.path.splitext(path)[0] + '.mtl', 'w') as f:
        for m in groups:
            f.write('newmtl %s\n\tmap_Kd %s\n' % (m, MTL.get(m, MTL.get('ForestFloor', ''))))
    with open(path, 'w') as f:
        f.write('# AI制作：export_py.py\nmtllib %s.mtl\n' % base)
        for v in out_v: f.write('v %.4f %.4f %.4f\n' % tuple(v))
        for t in out_t: f.write('vt %.5f %.5f\n' % tuple(t[:2]))
        for n in out_n: f.write('vn %.4f %.4f %.4f\n' % tuple(n))
        for m, fl in groups.items():
            f.write('usemtl %s\n' % m)
            for face in fl: f.write('f ' + ' '.join('%d/%d/%d' % (a + 1, b + 1, c + 1) for a, b, c in face) + '\n')
    return sum(len(x) for x in groups.values())
if __name__ == '__main__':
    out = sys.argv[1]; areas = [int(x) for x in sys.argv[2:]]
    for a in areas:
        n = write_area(a, f'{out}/GiantForest_Area{a}.obj'); print(a, n, 'faces')
