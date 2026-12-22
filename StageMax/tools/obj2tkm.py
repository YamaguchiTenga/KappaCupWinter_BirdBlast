"""AI制作：3ds Max で書き出した OBJ（Y-up、Flip YZ あり）を、ゲームの tkm に変換する。
使い方：python obj2tkm.py <入力.obj> <出力.tkm> [--flat] [--textures 出力先フォルダ]
- マテリアルごとに部品を分ける。テクスチャは MTL の map_Kd の PNG を DDS にして、tkm と同じフォルダに置く。
- 面が四角以上なら三角形に分ける。頂点の法線はゲームのエンジンが計算し直すので使わない。
"""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'Game', 'Assets', 'modelData', 'Floor', 'SkyHillStage', 'Tools'))
import numpy as np
import build_stage as bs

def win_to_local(p):
    # C:\my\... を、この環境の場所に読み替える（Windows の 3ds Max が書いたパス）
    p = p.strip().replace('\\', '/')
    m = re.match(r'^[A-Za-z]:/my/(.*)$', p)
    if m:
        return os.path.join(os.path.expanduser('~'), 'mnt', 'my', m.group(1))
    return p

def read_mtl(path):
    tex = {}
    cur = None
    if not os.path.exists(path):
        return tex
    for line in open(path, encoding='utf-8', errors='replace'):
        s = line.strip().split(None, 1)
        if not s: continue
        if s[0] == 'newmtl': cur = s[1].strip()
        elif s[0] == 'map_Kd' and cur: tex[cur] = win_to_local(s[1])
    return tex

def read_obj(path):
    V = []; T = []; N = []; groups = {}; cur = 'default'
    for line in open(path, encoding='utf-8', errors='replace'):
        if line.startswith('v '):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vn '):
            N.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '):
            p = line.split(); T.append([float(p[1]), 1.0 - float(p[2])])
        elif line.startswith('usemtl'):
            cur = line.split(None, 1)[1].strip()
        elif line.startswith('f '):
            idx = []; nrm = []
            for tok in line.split()[1:]:
                a = tok.split('/')
                vi = int(a[0]); ti = int(a[1]) if len(a) > 1 and a[1] else 0
                idx.append((vi - 1 if vi > 0 else len(V) + vi, (ti - 1 if ti > 0 else len(T) + ti) if ti else -1))
                if len(a) > 2 and a[2]:
                    ni = int(a[2]); nrm.append(N[ni - 1 if ni > 0 else len(N) + ni])
            g = groups.setdefault(cur, [])
            for k in range(1, len(idx) - 1):
                tri = (idx[0], idx[k], idx[k + 1])
                # 面の表裏をそろえる：Max が書いた法線（vn）と、頂点の並び順から出る向きが逆なら、並びを入れ替える。
                # 素材の中には鏡写し（マイナスの拡大）で置かれた物があり、そのままだと裏返しになって消えるため。
                if len(nrm) == len(idx):
                    p0, p1, p2 = (V[tri[j][0]] for j in range(3))
                    e1 = [p1[j] - p0[j] for j in range(3)]; e2 = [p2[j] - p0[j] for j in range(3)]
                    cr = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
                    ns = [nrm[0][j] + nrm[k][j] + nrm[k + 1][j] for j in range(3)]
                    if cr[0]*ns[0] + cr[1]*ns[1] + cr[2]*ns[2] < 0:
                        tri = (tri[0], tri[2], tri[1])
                g.append(tri)
    return np.array(V, float), np.array(T, float) if T else np.zeros((1, 2)), groups

# 裏面も表示する（両面にする）マテリアル。草・シダ・花・木の葉は1枚の板でできている
DOUBLE_SIDED = {'Grass', 'Leaves', 'Flowers', 'Leaves_NormalTree', 'Leaves_TwistedTree',
                # 石とキノコも両面にする：素材の一部に面の向きがそろっていない所があり、穴が開いて透けて見えたため
                'PathRocks', 'Rocks', 'Mushrooms'}

def main():
    args = sys.argv[1:]
    src, dst = args[0], args[1]
    flat = '--flat' in args
    tag = args[args.index('--tag') + 1] if '--tag' in args else None
    out_dir = os.path.dirname(os.path.abspath(dst))
    mtl = read_mtl(os.path.splitext(src)[0] + '.mtl')
    V, T, groups = read_obj(src)
    out = []
    for name, faces in groups.items():
        # (位置の番号, UVの番号) の組で頂点を作り直す
        key = {}; pos = []; uv = []; tri = []
        if name in DOUBLE_SIDED:
            # 草や葉は1枚の板なので、裏から見ても消えないように裏向きの面も足す（頂点は別にして、法線が打ち消し合わないようにする）
            faces = list(faces) + [tuple((vi, ti, 'back') for vi, ti in (f[0], f[2], f[1])) for f in faces]
        for f in faces:
            t = []
            for v in f:
                vi, ti = v[0], v[1]
                k = v
                if k not in key:
                    key[k] = len(pos); pos.append(V[vi]); uv.append(T[ti] if ti >= 0 else (0.0, 0.0))
                t.append(key[k])
            tri.append(t)
        png = mtl.get(name)
        # テクスチャのない部品（見えない壁など）にも名前を入れる。空の名前は tkm の並びが崩れて読めなくなるため
        tex_name = (os.path.splitext(os.path.basename(png))[0] + '.dds') if png else 'ForestFloor.dds'
        if png and os.path.exists(png):
            dds = os.path.join(out_dir, tex_name)
            if not os.path.exists(dds):
                bs.prepare_texture(png, dds, 1024)
        pos = np.array(pos, float); tri = np.array(tri)
        if name in DOUBLE_SIDED:
            # 裏向きの面を、裏の向きへ少し（1.5）ずらす。表と裏が同じ位置に重なると、
            # 影やレイトレーシングで面どうしがぶつかり、地面に白い筋が出ることがあるため。
            back = np.array([len(k) == 3 for k in key.keys()])
            n = np.zeros_like(pos)
            a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
            fn = np.cross(b - a, c - a)
            for j in range(3): np.add.at(n, tri[:, j], fn)
            ln = np.linalg.norm(n, axis=1, keepdims=True)
            n = np.where(ln > 1e-9, n / np.maximum(ln, 1e-9), 0.0)
            pos[back] += n[back] * 1.5
        uv = np.array(uv, float)
        # UV を整数ぶんだけずらして 0 の近くにする（見た目は同じ。大きな値を避ける）
        uv = uv - np.floor(uv.min(axis=0))
        if tag and tex_name == 'ForestFloor.dds':
            # 地面のテクスチャをエリアごとの別名にする（エリア1以外の地面が白っぽく出た問題の切り分け）
            import shutil
            new_name = 'ForestFloor_%s.dds' % tag
            tex_src = os.path.join(out_dir, tex_name); tex_dst = os.path.join(out_dir, new_name)
            shutil.copyfile(tex_src, tex_dst)
            tex_name = new_name
        out.append((tex_name, pos, uv, tri))
        print(name, len(pos), 'verts', len(tri), 'tris', tex_name)
    info = bs.export_tkm(dst, out, flat_shading=flat)
    print('written', dst, info)

main()
