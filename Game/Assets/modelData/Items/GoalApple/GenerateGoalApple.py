"""AI制作：ゴール用の赤いリンゴ。外部素材なし。Yが上、原点は実の中央。
python GenerateGoalApple.py <出力フォルダ>
"""
from pathlib import Path
import sys, math, struct, json
import numpy as np

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
palette = [(221, 46, 43, 255), (99, 54, 28, 255),
           (68, 145, 49, 255), (110, 181, 65, 255), (173, 207, 97, 255)]
vertices, faces, face_colors = [], [], []

def tri(points, color):
    p = np.asarray(points, dtype=float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    length = np.linalg.norm(n)
    if length < 1e-7:
        return
    n /= length
    base = len(vertices)
    for q in p:
        vertices.append((*q, *n, (color + .5) / len(palette), .5))
    faces.append([base, base + 1, base + 2])
    face_colors.append(color)

def point(t, a):
    # 上のくぼみと、わずかな5つのふくらみで、球と区別できる形にする。
    radius = 43 * math.sin(t) ** .85 * (1 + .06 * math.cos(t))
    radius *= 1 + .025 * math.cos(5 * a) * math.sin(t)
    y = 42 * math.cos(t) - 8 * math.exp(-(t / .28) ** 2)
    y += 4 * math.exp(-((math.pi - t) / .25) ** 2)
    return np.array([radius * math.cos(a), y, radius * math.sin(a)])

for row in range(24):
    t0, t1 = math.pi * row / 24, math.pi * (row + 1) / 24
    for col in range(40):
        a0, a1 = math.tau * col / 40, math.tau * (col + 1) / 40
        p = [point(t0, a0), point(t1, a0), point(t1, a1), point(t0, a1)]
        for ids in [(0, 1, 2), (0, 2, 3)]:
            q = [p[i] for i in ids]
            if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q)) < 0:
                q.reverse()
            tri(q, 0)

# 上のくぼみから伸びる、少し曲がった茶色の茎。
rings = []
for i in range(5):
    f = i / 4
    center = np.array([6 * f * f, 33 + 26 * f, 0])
    rings.append([center + [2.3 * math.cos(a), 0, 2.3 * math.sin(a)]
                  for a in np.arange(8) * math.tau / 8])
for i in range(4):
    for j in range(8):
        k = (j + 1) % 8
        tri([rings[i][j], rings[i + 1][j], rings[i + 1][k]], 1)
        tri([rings[i][j], rings[i + 1][k], rings[i][k]], 1)
for j in range(8):
    tri([[6, 59, 0], rings[-1][(j + 1) % 8], rings[-1][j]], 1)

# 葉には表裏と中央の折り目を付け、横からも薄い板に見えすぎないようにする。
stem = np.array([4, 52, 0]); tip = np.array([43, 62, -6])
middle = (stem + tip) * .5
front = middle + [0, -2, 12]; back = middle + [0, -2, -12]
ridge = middle + [0, 3, 0]; bottom = middle + [0, -3, 0]
for a, b, color in [(stem, front, 3), (front, tip, 3), (tip, back, 2), (back, stem, 2)]:
    q = [a, b, ridge]
    if np.cross(b - a, ridge - a)[1] < 0:
        q.reverse()
    tri(q, color)
    q = [a, b, bottom]
    if np.cross(b - a, bottom - a)[1] > 0:
        q.reverse()
    tri(q, 2)
tri([stem + [0, .3, 0], ridge + [0, .3, -.6], tip + [0, .3, 0]], 4)
tri([stem + [0, .3, 0], tip + [0, .3, 0], ridge + [0, .3, .6]], 4)

assert np.isfinite(vertices).all() and len(vertices) < 65535
texture = b'GoalApplePalette.dds'
data = bytearray(struct.pack('<BBHIIB3x', 100, 0, 1, 1, len(vertices), 2))
data += struct.pack('<I', len(texture)) + texture + b'\0' + bytes(16)
for v in vertices:
    data += struct.pack('<12f4h', *v, 0, 0, 0, 0, -1, -1, -1, -1)
ids = [i + 1 for f in faces for i in f]
data += struct.pack('<I', len(faces)) + struct.pack('<' + 'H' * len(ids), *ids)
(out / 'GoalApple.tkm').write_bytes(data)
header = bytearray(128); header[:4] = b'DDS '
struct.pack_into('<7I', header, 4, 124, 0x100f, 1, len(palette), len(palette) * 4, 0, 1)
struct.pack_into('<8I', header, 76, 32, 0x41, 0, 32, 255, 65280, 16711680, 4278190080)
struct.pack_into('<I', header, 108, 0x1000)
(out / 'GoalApplePalette.dds').write_bytes(header + bytes(x for c in palette for x in c))
info = dict(ai_created=True, external_assets=False, up_axis='+Y',
            description='Red apple with a brown stem and a folded green leaf, for the goal item.',
            vertices=len(vertices), triangles=len(faces),
            bounds=[np.array(vertices)[:, :3].min(axis=0).tolist(),
                    np.array(vertices)[:, :3].max(axis=0).tolist()])
(out / 'AssetInfo.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
(out / 'PreviewMesh.json').write_text(json.dumps(dict(vertices=vertices, faces=faces,
                                                    face_colors=face_colors, palette=palette)), encoding='utf-8')
print(json.dumps(info))
