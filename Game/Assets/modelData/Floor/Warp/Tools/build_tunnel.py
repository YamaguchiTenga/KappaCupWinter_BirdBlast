# 丘の終わりの「木のトンネル」のモデルを作る。くぐると荒野の谷へワープする（ゲーム側：Stage・AreaWarp）。
# 原点＝トンネルの入口の真ん中の地面。トンネルは奥（Z+）へ向かって伸びる。
# 木と茂みは Quaternius Stylized Nature MegaKit（風見の丘と同じ素材・同じテクスチャ）。
# 奥には暗い色の板を置き、木の葉が上で重なって「暗いトンネルの口」に見えるようにする。
import sys, math, random
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/work/stage')
import build_stage as bs  # noqa: E402
from build_stage import MeshBuilder, MultiProp, box_mesh, export_tkm, write_dds_mips  # noqa: E402

SRC = Path('/home/claude/work/quat')
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'out'
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(5)
props = {n: MultiProp(SRC / (n + '.obj'), bs.QUAT_PROPS[n], double_sided=('Bush' in n))
         for n in ['CommonTree_1', 'CommonTree_3', 'CommonTree_5', 'Bush_Common']}
meshes = {}
def put(name, x, z, h, ang, y=0.0, scale=None):
    for tex, pos, uv, tri in props[name].transformed((x, y, z), h, ang, scale):
        meshes.setdefault(tex, MeshBuilder()).add(pos, uv, tri)

LENGTH = 560.0
# 木：通路の左右に3本ずつ。少し内側に傾けたように見えるよう、高さと横の広がりを変えて、上で葉が重なるようにする。
for k, z in enumerate([40, 280, 520]):
    for side in (-1, 1):
        name = ['CommonTree_1', 'CommonTree_3', 'CommonTree_5'][(k + (side > 0)) % 3]
        h = rng.uniform(760, 880)
        put(name, side * rng.uniform(250, 280), z + rng.uniform(-30, 30), h, rng.uniform(0, 6.28),
            scale=(h * 1.35, h, h * 1.35))
# 茂み：木の根元のすき間と、トンネルの奥のまわりをふさぐ。
for z in [-40, 160, 400, 600]:
    for side in (-1, 1):
        h = rng.uniform(200, 260)
        put("Bush_Common", side * rng.uniform(370, 410), z, h, rng.uniform(0, 6.28), scale=(h * 1.6, h, h * 1.6))
for x in [-260, 0, 260]:
    h = rng.uniform(280, 330)
    put('Bush_Common', x, LENGTH + 120, h, rng.uniform(0, 6.28), scale=(h * 1.8, h, h * 1.8))
# 頭上の茂み（葉の天井）。木の葉のすき間を埋めて、入口を暗く見せる。
for z in [120, 320, 520]:
    h = rng.uniform(230, 270)
    put('Bush_Common', rng.uniform(-40, 40), z, h, rng.uniform(0, 6.28), y=430.0, scale=(h * 2.4, h, h * 2.0))

# 奥の暗い板（トンネルの先が見えないように）。色の表の1マスだけ使う。
pal = Image.new('RGBA', (256, 256), (20, 26, 18, 255))
write_dds_mips(OUT / 'WarpTunnelDark.dds', pal)
dark = MeshBuilder()
uv = (0.5, 0.5)
p, u, t = box_mesh(-260, 0, LENGTH - 10, 260, 520, LENGTH + 10, uv)
dark.add(p, u, t)
# 地面の暗い帯（トンネルの中の影。入るほど暗くなるように見せる）
p, u, t = box_mesh(-230, -2, 200, 230, 1.5, LENGTH, uv)
dark.add(p, u, t)

groups = [(t_, *m.arrays()) for t_, m in sorted(meshes.items())] + [('WarpTunnelDark.dds', *dark.arrays())]
info = export_tkm(OUT / 'WarpTunnel.tkm', groups, flat_shading=True)
# 当たり判定：左右の壁（木の幹と茂みの列）と、奥の壁。通路の中は歩ける。
col = MeshBuilder()
for x0, x1 in [(-420, -215), (215, 420)]:
    col.add(*box_mesh(x0, 0, -60, x1, 500, LENGTH + 60, uv))
col.add(*box_mesh(-420, 0, LENGTH, 420, 500, LENGTH + 200, uv))
export_tkm(OUT / 'WarpTunnelCollision.tkm', [('WarpTunnelDark.dds', *col.arrays())])
np.savez(OUT / 'preview.npz', groups=np.array([0]))
import pickle; pickle.dump(groups, open(OUT / 'groups.pkl', 'wb'))
print(info, sorted(meshes))
