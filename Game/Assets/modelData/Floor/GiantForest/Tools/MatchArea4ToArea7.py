"""AI制作（12/17）：森の5・6エリアを外して、4エリア目の終わり（z=16500）を7エリア目の始まり（z=20500）へ
じかにつなぐ（ゲームでは1〜4エリアを +4000 ずらして置く。Stage.cpp の ForestShiftZ）。
道の部分（高さ480）は同じ高さだが、左右の斜面は最大74ずれているので、4エリア目の端の頂点（z=16500）の高さを、
7エリア目の端（z=20500）の同じXの高さに合わせる（見た目と当たり判定の両方）。X・Zと、ほかの頂点は動かさない。
python MatchArea4ToArea7.py <GiantForestフォルダ> <出力フォルダ>
"""
import sys, struct, json
from pathlib import Path
import numpy as np
src = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
# 元（合わせる前）のモデル。すでに合わせたモデルに重ねてかけても、結果は同じ（高さを7エリア目にそろえるだけ）。

def parts(data):
    pos = 4; res = []
    for _ in range(struct.unpack_from('<H', data, 2)[0]):
        nm, nv, isz = struct.unpack_from('<IIB', data, pos); pos += 12
        for m in range(nm):
            for _ in range(5):
                s = struct.unpack_from('<I', data, pos)[0]; pos += 4
                if s: pos += s + 1
        vpos = pos; pos += nv * 56
        for m in range(nm):
            nt = struct.unpack_from('<I', data, pos)[0]; pos += 4 + nt * 3 * isz
        res.append((vpos, nv))
    assert pos == len(data)
    return res

def edge_profile(data, z):
    pts = []
    for vpos, nv in parts(data):
        v = np.frombuffer(data, '<f4', nv * 14, vpos).reshape(nv, 14)[:, :3]
        pts.append(v[np.abs(v[:, 2] - z) < 0.5])
    p = np.concatenate(pts); p = p[np.argsort(p[:, 0])]
    _, i = np.unique(np.round(p[:, 0], 2), return_index=True)
    return p[i]

report = {}
for suffix in ['', 'Collision']:
    target = (src / f'GiantForest_Area7{suffix}.tkm').read_bytes()
    prof = edge_profile(target, 20500.0)
    data = bytearray((src / f'GiantForest_Area4{suffix}.tkm').read_bytes())
    moved = 0; maxd = 0.0
    for vpos, nv in parts(bytes(data)):
        v = np.frombuffer(bytes(data), '<f4', nv * 14, vpos).reshape(nv, 14).copy()
        m = np.abs(v[:, 2] - 16500.0) < 0.5
        if not m.any(): continue
        newy = np.interp(v[m, 0], prof[:, 0], prof[:, 1])
        d = newy - v[m, 1]
        sel = np.abs(d) > 0.01
        # 道の上（高さ480の平らな所）は動かさない。草の壁などの小物の頂点（地面より高い所）も動かさない。
        sel &= np.abs(v[m, 1] - np.interp(v[m, 0], prof[:, 0], prof[:, 1])) < 120
        sel &= np.abs(v[m, 0]) >= 2000.0   # ずれているのは左右の斜面（|x| ≥ 2000）だけ。道の横の壁や小物は動かさない
        idx = np.flatnonzero(m)[sel]
        v[idx, 1] = newy[sel]
        moved += len(idx); maxd = max(maxd, float(np.abs(d[sel]).max()) if sel.any() else 0.0)
        data[vpos:vpos + nv * 56] = v.astype('<f4').tobytes()
    (out / f'GiantForest_Area4{suffix}.tkm').write_bytes(bytes(data))
    report[f'GiantForest_Area4{suffix}.tkm'] = dict(moved_vertices=moved, max_change=round(maxd, 2))
(out / 'MatchArea4ToArea7Report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(report)
