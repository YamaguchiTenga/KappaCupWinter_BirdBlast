"""書き出したtkmを読み直して、確認用の画像を作る（AI制作の確認ツール）。
python preview.py <出力フォルダ> <kaykitフォルダ>
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from build_stage import read_tkm  # noqa: E402

out = Path(sys.argv[1]); kay = Path(sys.argv[2])


def load_dds(path):
    d = Path(path).read_bytes()
    h, w = int.from_bytes(d[12:16], 'little'), int.from_bytes(d[16:20], 'little')
    return np.frombuffer(d[128:128 + w * h * 4], dtype=np.uint8).reshape(h, w, 4) / 255.0


textures = {}
for f in out.glob('*.dds'):
    textures[f.name.lower()] = load_dds(f)


def gather(paths):
    tris, cols = [], []
    for path in paths:
        for texs, verts, ids in read_tkm(path):
            tex = textures[texs[0].lower().rsplit('.', 1)[0] + '.dds']
            p = verts[:, 0:3]; uv = verts[:, 6:8]
            t = p[ids]
            cuv = uv[ids].mean(axis=1)
            h, w = tex.shape[:2]
            px = np.clip((cuv[:, 0] % 1.0) * w, 0, w - 1).astype(int)
            py = np.clip((cuv[:, 1] % 1.0) * h, 0, h - 1).astype(int)
            c = tex[py, px]
            # 透明な部分（葉の型紙の外側）に当たる三角形は描かない
            keep = c[:, 3] > 0.2
            tris.append(t[keep]); cols.append(c[keep, :3])
    return np.concatenate(tris), np.concatenate(cols)


tris, cols = gather([out / 'DiscoveryStage.tkm', out / 'DiscoveryStageTerrain.tkm'] + sorted(out.glob('DiscoveryStageProps_*.tkm')))
layout = json.loads((out / 'DiscoveryStageLayout.json').read_text(encoding='utf-8'))
normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
sun = np.array([0.45, 0.8, 0.35]); sun /= np.linalg.norm(sun)
shade = 0.45 + 0.55 * np.clip(normals @ sun, 0, 1)
shaded = np.clip(cols * shade[:, None], 0, 1)


def render(eye, target, fov_deg, size, filename, title, near=50.0, far=60000.0, clip_box=None, marks=True):
    eye = np.array(eye, float); target = np.array(target, float)
    fwd = target - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)  # 右手系での右
    up = np.cross(right, fwd)
    rel = tris - eye
    x = rel @ right; y = rel @ up; z = rel @ fwd
    sel = (z.min(axis=1) > near) & (z.max(axis=1) < far)
    # 裏面を除く（視線と法線）
    center = tris.mean(axis=1)
    facing = ((eye - center) * normals).sum(axis=1) > 0
    sel &= facing
    if clip_box is not None:
        x0, x1, z0, z1 = clip_box
        sel &= (center[:, 0] > x0) & (center[:, 0] < x1) & (center[:, 2] > z0) & (center[:, 2] < z1)
    f = 1.0 / math.tan(math.radians(fov_deg) / 2)
    sx = -x[sel] / z[sel] * f  # 左右はゲーム画面に合わせて反転（ゲームは左手系の表示）
    sy = y[sel] / z[sel] * f
    depth = z[sel].mean(axis=1)
    order = np.argsort(-depth)
    polys = np.stack([sx, sy], axis=-1)[order]
    aspect = size[0] / size[1]
    keep = (np.abs(polys[:, :, 0]).min(axis=1) < aspect * 1.1) & (np.abs(polys[:, :, 1]).min(axis=1) < 1.1)
    fig = plt.figure(figsize=(size[0] / 100, size[1] / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-aspect, aspect); ax.set_ylim(-1, 1); ax.axis('off')
    fig.patch.set_facecolor((0.62, 0.76, 0.9))
    pc = PolyCollection(polys[keep], facecolors=shaded[sel][order][keep], edgecolors='none', antialiased=False)
    ax.add_collection(pc)
    if marks:
        colors = {'Mushroom': 'red', 'GoblinArcher': 'orange', 'Bat': 'purple', 'Plant': 'magenta'}
        for b in layout['battles']:
            for (p, kind) in b['spawns']:
                r = np.array(p, float) - eye
                zz = r @ fwd
                if zz > near:
                    ax.plot(-(r @ right) / zz * f, (r @ up) / zz * f, 'o', color=colors[kind], ms=4, mec='k', mew=0.5)
    ax.text(-aspect + 0.03, 0.92, title, fontsize=11, color='k', bbox=dict(fc='w', alpha=0.7))
    fig.savefig(out / filename)
    plt.close(fig)


def topdown(filename):
    # 真上からの全体図に、敵・岩・ゲート・カメラ区間を描く
    fig, ax = plt.subplots(figsize=(9, 20), dpi=90)
    c = tris.mean(axis=1)
    sel = normals[:, 1] > 0.05
    order = np.argsort(c[sel, 1])
    polys = tris[sel][:, :, [0, 2]][order]
    ax.add_collection(PolyCollection(polys, facecolors=shaded[sel][order], edgecolors='none'))
    ax.set_xlim(-3400, 6800); ax.set_ylim(-2000, 27500); ax.set_aspect('equal')
    colors = {'Mushroom': 'red', 'GoblinArcher': 'orange', 'Bat': 'purple', 'Plant': 'magenta'}
    for b in layout['battles']:
        for (p, kind) in b['spawns']:
            ax.plot(p[0], p[2], 'o', color=colors[kind], ms=4, mec='k', mew=0.4)
        (cx, cy, cz), (hx, hy, hz) = b['entry']
        ax.add_patch(plt.Rectangle((cx - hx, cz - hz), 2 * hx, 2 * hz, fill=False, ec='white', ls='--', lw=0.8))
        if 'gate' in b:
            (gx, gy, gz), w, rot = b['gate']
            ax.plot([gx - w / 2, gx + w / 2], [gz, gz], color='blue', lw=3)
    for i, p in enumerate(layout['return_points']):
        ax.plot(p[0], p[2], '^', color='yellow', ms=6, mec='k')
    ax.plot(layout['goal'][0], layout['goal'][2], '*', color='gold', ms=16, mec='k')
    for cam in layout['cameras']:
        s, e = cam['start'], cam['end']
        ax.plot([s[0], e[0]], [s[2], e[2]], color='black', lw=0.8, alpha=0.6)
    ax.set_title('DiscoveryStage top view (left/right as seen in game)')
    fig.savefig(out / filename, bbox_inches='tight')
    plt.close(fig)


if __name__ == '__main__':
    topdown('Preview_Top.png')
    render((5200, 6500, -5000), (1500, -300, 9000), 50, (1400, 900), 'Preview_Overview.png', 'Overview (first half)')
    render((-3500, 7000, 30000), (2000, -300, 17000), 50, (1400, 900), 'Preview_Overview2.png', 'Overview (second half, looking back)')
    # ゲームカメラに近い視点
    for i, cam in enumerate(layout['cameras']):
        s = np.array(cam['start'], float); e = np.array(cam['end'], float)
        p = s + (e - s) * 0.45
        tgt = p + np.array(cam['target'], float)
        eye = tgt + np.array(cam['offset'], float)
        render(eye, tgt, 55, (960, 540), f'Preview_Cam{i:02d}.png', f"Camera {i}: {cam['name']}", marks=True)
    print('done')
