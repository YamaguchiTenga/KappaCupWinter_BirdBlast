"""AI制作（12/17）：谷のスタートの台地（M1）を、手前（Zの負の向き＝カメラ側）へ引き延ばす。
python build_canyon_start_extension.py <04プロジェクト> <出力フォルダ>
ワープしてすぐはカメラを近づけて映す（FixedCameraController の区間29）。そのとき足もとの手前に地面が見えるよう、
M1の柱の手前半分（Zが負の頂点）を、Z方向にだけ STRETCH 倍に引き延ばす。真ん中（Z=0）より奥は動かさないので、
奥の崩れるブロックとのつながりは変わらない。高さは変えないので、地層の縞もそのまま。
また、カメラのほうへは行けないように、スタートの後ろに見えない壁（当たり判定だけの箱）を置く。
- M1の三角形：CanyonTerrain.tkm / CanyonCollision.tkm の最初の部分の中で、M1の上面の中心(0,0,0)から始まり、
  M2の上面の中心(100,0,2600)の手前で終わる並び（build_canyon.py の mesa の順）。
- すでに引き延ばしてあれば（M1の手前のはしが −1000 より手前にあれば）、何もしない。
注意：引き延ばした所は、風見の丘の崖登りの当たり判定（頂上・奥の崖の柱）と重なる。ワープしたときに
Stage::WarpToCanyon で前のエリアの当たり判定を外しているので、谷にいるあいだはぶつからない。
"""
from pathlib import Path
import sys, struct, json
import numpy as np
r = Path(sys.argv[1]); o = Path(sys.argv[2]); o.mkdir(parents=True, exist_ok=True)
base = r / 'Game/Assets/modelData/Floor/Canyon'
sys.path.insert(0, str(r / 'Game/Assets/modelData/Floor/SkyHillStage/Tools'))
from build_stage import read_tkm, export_tkm, box_mesh

STRETCH = 2.3        # 手前半分を何倍に延ばすか（手前のはし −685 → 約 −1575）
WALL = (-1100.0, -60.0, -560.0, 1100.0, 900.0, -530.0)   # 見えない壁（x0, y0, z0, x1, y1, z1）。スタート (-300, 0, -200) の後ろ
M1_TOP = np.array([0.0, 0.0, 0.0]); M2_TOP = np.array([100.0, 0.0, 2600.0])

def parse(data):
    """tkmを部分ごとに読む（頂点の場所を書きかえるため、バイトの位置も返す）。"""
    pos = 4; parts = []
    for _ in range(struct.unpack_from('<H', data, 2)[0]):
        start = pos; nm, nv, isz = struct.unpack_from('<IIB', data, pos); pos += 12; assert nm == 1
        for _ in range(5):
            n = struct.unpack_from('<I', data, pos)[0]; pos += 4
            if n: pos += n + 1
        vpos = pos; pos += nv * 56
        nt = struct.unpack_from('<I', data, pos)[0]; pos += 4
        ids = np.frombuffer(data, dtype='<u2' if isz == 2 else '<u4', count=nt * 3, offset=pos).reshape(nt, 3).astype(np.int64) - 1
        pos += nt * 3 * isz
        parts.append(dict(start=start, vpos=vpos, nv=nv, ids=ids))
    assert pos == len(data)
    return parts

report = {}
for name in ['CanyonTerrain.tkm', 'CanyonCollision.tkm']:
    data = bytearray((base / name).read_bytes())
    p0 = parse(data)[0]
    verts = np.frombuffer(bytes(data), dtype='<f4', count=p0['nv'] * 14, offset=p0['vpos']).reshape(p0['nv'], 14).copy()
    tri = verts[p0['ids'], :3]
    s = np.flatnonzero(np.isclose(tri, M1_TOP, atol=1e-3).all(2).any(1))
    e = np.flatnonzero(np.isclose(tri, M2_TOP, atol=1e-3).all(2).any(1))
    assert len(s) and len(e) and s[0] < e[0]
    m1 = np.unique(p0['ids'][s[0]:e[0]])
    others = np.unique(np.concatenate([p0['ids'][:s[0]], p0['ids'][e[0]:]]).ravel())
    assert not np.intersect1d(m1, others).size      # M1の頂点は、ほかの物と共有していない
    if verts[m1, 2].min() < -1000:
        report[name] = 'already stretched'
    else:
        front = m1[verts[m1, 2] < 0]
        verts[front, 2] *= STRETCH
        # 頂点の位置だけ書きかえる（法線は横向き・上向きのままでほぼ正しい。陰影もほとんど変わらない）
        data[p0['vpos']:p0['vpos'] + p0['nv'] * 56] = verts.astype('<f4').tobytes()
        report[name] = dict(stretched_vertices=int(len(front)), front_edge=float(verts[m1, 2].min()))
    if name == 'CanyonCollision.tkm':
        x0, y0, z0, x1, y1, z1 = WALL
        has_wall = any(np.isclose(v[:, :3], [x0, y0, z0], atol=1e-3).all(1).any() for _, v, _ in read_tkm(base / name))
        if not has_wall:
            tmp = o / '_wall.tkm'
            export_tkm(tmp, [('CanyonStrata.dds', *box_mesh(x0, y0, z0, x1, y1, z1, (.5, .5)))])
            extra = tmp.read_bytes(); tmp.unlink()
            n_old = struct.unpack_from('<H', data, 2)[0]
            data = bytearray(bytes(data[:2]) + struct.pack('<H', n_old + 1) + bytes(data[4:]) + extra[4:])
            report['wall'] = list(WALL)
    (o / name).write_bytes(bytes(data)); read_tkm(o / name)
(o / 'CanyonStartExtensionReport.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
