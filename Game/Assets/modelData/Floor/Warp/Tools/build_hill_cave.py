"""AI制作（12/17）：風見の丘の入口の「岩の洞窟の出口」。森の終わりの木のトンネルをくぐると、ここから出てくる。
python build_hill_cave.py <出力フォルダ>
原点＝洞窟の口の真ん中の地面。口は奥（Z+）を向き、洞窟の体は手前（Z−）へ伸びる。ゲームでは
Stage.cpp の HillExitTunnelOrigin = (0, 0, 24400) に回さずに置く。
- 岩は Quaternius Stylized Nature MegaKit の Rock_Medium_1〜3（風見の丘と同じ素材・同じ Q_Rocks.dds）。
  柱2つ（口の左右）＋口の上にわたした岩（まぐさ石）＋洞窟の左右の壁・天井・奥の岩で、短い洞窟にする。
- 奥には暗い板を置いて、洞窟の奥が暗く見えるようにする（木のトンネルと同じ WarpTunnelDark.dds）。
- 当たり判定：左右の壁（通路は左右 ±215 をあける）と奥の壁。後ろ（外した森の所）へは戻れない。
"""
import sys, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'SkyHillStage' / 'Tools'))   # build_stage.py（Floor/SkyHillStage/Tools）
from build_stage import MeshBuilder, MultiProp, box_mesh, export_tkm

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
OUT.mkdir(parents=True, exist_ok=True)
ROCKS = {n: MultiProp(HERE / (n + '.obj'), {'Rocks': 'Q_Rocks.dds'}, double_sided=False) for n in ['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']}
meshes = {}
SIDE_GROUND = -380.0   # 道（高さ0の土手）の左右は、地面が約 −350 まで下がっている
def rock(name, x, y, z, size, ang):
    """size=(幅, 高さ, 奥行き)。底の真ん中が (x, y, z)。
    道の外（|x| ≥ 400）の地面に置く岩は、低い地面まで底を下げ、そのぶん高さを足す（岩の下から奥が見えないように）。"""
    if abs(x) >= 400 and y <= 0:
        size = (size[0], size[1] + (y - SIDE_GROUND), size[2]); y = SIDE_GROUND
    for tex, pos, uv, tri in ROCKS[name].transformed((x, y, z), size[1], ang, size):
        meshes.setdefault(tex, MeshBuilder()).add(pos, uv, tri)

PASSAGE = 215.0   # 通路の半分の幅（木のトンネルと同じ）
# 口の左右の柱
rock('Rock_Medium_1', -480, 0, -90, (540, 640, 460), 0.3)
rock('Rock_Medium_3', 485, 0, -70, (540, 660, 480), 2.6)
# 口の上にわたした岩（まぐさ石）。下の面が高さ370くらい。柱の上に乗っているように少し重ねる
rock('Rock_Medium_2', 0, 370, -140, (1200, 320, 520), 0.08)
# 洞窟の左右の壁と天井
rock('Rock_Medium_2', -500, 0, -470, (580, 720, 620), 1.2)
rock('Rock_Medium_1', 505, 0, -450, (580, 740, 640), 4.0)
rock('Rock_Medium_3', 0, 420, -520, (1150, 400, 820), 0.6)
# 奥の岩（ここで行き止まり）
rock('Rock_Medium_1', 0, 0, -930, (1350, 900, 600), 0.2)
rock('Rock_Medium_3', -340, 0, -780, (520, 560, 420), 1.9)
rock('Rock_Medium_2', 360, 0, -800, (540, 580, 420), 3.3)
# 外側のつなぎ（まわりの崖になじませる）
rock('Rock_Medium_3', -820, 0, -260, (620, 760, 700), 5.0)
rock('Rock_Medium_2', 830, 0, -300, (640, 780, 700), 0.9)
# さらに外側：森を外したので、洞窟の左右のすき間から奥（何もない所）が見えないように、大きな岩でふさぐ
rock('Rock_Medium_1', -1250, -40, -420, (900, 820, 900), 2.2)
rock('Rock_Medium_3', 1260, -40, -440, (920, 840, 900), 4.4)
rock('Rock_Medium_2', -1750, -60, -500, (900, 900, 1000), 0.5)
rock('Rock_Medium_1', 1760, -60, -520, (900, 920, 1000), 3.0)
# 岩の根もとのすき間（岩はまん中がふくらんでいて、下から奥が見える）を、低く平たい岩でふさぐ
for x in (-1900, -1400, -900, 900, 1400, 1900):
    rock('Rock_Medium_3', x, -80, -620 - abs(x) * 0.05, (760, 380, 900), x * 0.003)

groups = [(tex, *m.arrays()) for tex, m in sorted(meshes.items())]
# 奥の暗い板（洞窟の奥が暗く見えるように）。手前を向く1枚の板。
dark = MeshBuilder()
dp = np.array([[-PASSAGE - 40, 0, -680], [PASSAGE + 40, 0, -680], [PASSAGE + 40, 420, -680], [-PASSAGE - 40, 420, -680]], float)
dark.add(dp, np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float), np.array([[0, 2, 1], [0, 3, 2]]))
groups.append(('WarpTunnelDark.dds', *dark.arrays()))
info = export_tkm(OUT / 'HillCaveExit.tkm', groups, flat_shading=True)

col = MeshBuilder()
uv = (0.5, 0.5)
col.add(*box_mesh(-900, -50, -1000, -PASSAGE, 800, 0, uv))
col.add(*box_mesh(PASSAGE, -50, -1000, 900, 800, 0, uv))
col.add(*box_mesh(-900, -50, -1000, 900, 800, -640, uv))
export_tkm(OUT / 'HillCaveExitCollision.tkm', [('Q_Rocks.dds', *col.arrays())])
print(info)
