"""新しいステージ「風見の丘と古い見張り塔」（長い版）の生成スクリプト（AI制作）。Python + numpyだけで動く。

カービィのディスカバリーを参考に「カメラを先に決め、カメラに映る範囲だけを遊べる場所にする」作り方。
  ・エリアごとにカメラの向き（どちらから撮るか）を決める。
  ・地形は「ジオラマ」：カメラがいる側は崖で下がり、奥と遠い左右だけが高くなる。
    だからカメラと鳥の間に地形が入らない。
  ・歩ける範囲は見えない壁で囲む。壁は崖の縁にあるので、プレイヤーには見えない。
  ・小物（木・草・岩）は、置いたあとにカメラと鳥の間に入っていないかを調べ、入ったものは置かない。

使い方:
    python build_stage2.py <Nature MegaKitのフォルダ> <出力フォルダ> <建物の素材フォルダ(obj/ と tex/)>

ゲーム座標: Yが高さ。前のステージの部品（モデルの書き出し・素材の読み込み）は build_stage.py を使う。
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from collections import Counter

sys.path.insert(0, str(Path(__file__).parent))
import build_stage as bs  # noqa: E402
from build_stage import MeshBuilder, box_mesh, export_tkm, read_tkm, StructureBuilder, MultiProp  # noqa: E402

# 地面の色（2026/12/14）：前の森（巨大な森）のあとに続くので、明るい黄緑から、少し深い森の緑と土の色に寄せる。
bs.GRASS = (104, 150, 56)
bs.GRASS_DARK = (80, 122, 50)
bs.DIRT = (150, 124, 80)
# 崖の岩（2026/12/14）：苔の模様の岩のテクスチャはやめて、シンプルな単色にする（ユーザーの要望）。
bs.ROCK = (134, 130, 118)
bs.ROCK_DARK = (122, 118, 108)
ROCK_FLAT = (128, 124, 113, 255)   # 飾りの岩・台の側面に使う単色（Q_Rocks.dds をこの色だけにする）

# ---------------------------------------------------------------------------
# 0. 建物の素材の追加（村の家・屋根）
# ---------------------------------------------------------------------------
bs.BUILD_MATERIALS.update({'MI_RoundTiles': 'B_RoundTiles.png', 'MI_Brick': 'B_Brick.png',
                           'MI_WoodTrim_Wear': 'B_WoodTrim.png', 'MI_MetalOrnaments': 'B_Metal.png'})
bs.BUILD_TEXTURES.update({'B_RoundTiles.png': ('T_RoundTiles_BaseColor.png', 1024),
                          'B_Brick.png': ('T_Brick_BaseColor.png', 1024)})

# ---------------------------------------------------------------------------
# 1. レイアウト
# ---------------------------------------------------------------------------
# カメラの向き：floorの'cam'に「床からカメラへ向かう水平な向き」を入れる。
#   (0,-1)=カメラは手前(-Z)にいる。'orbit'=周りから回り込む（全方向が手前）。'island'=空に浮く島（全方向が手前）。
# 'rise'：カメラの反対側（奥・遠い左右）の崖の高さ。
H_VILLAGE = 420.0     # 村と塔の庭の高さ
H_SKY = 1020.0        # 空の庭（最後の闘技場）の高さ＝塔の屋上

H_VALLEY = -210.0   # 森の谷の床の高さ
# 森の谷を横切る小川（落ちると戻る）。bottomは川底の高さ
STREAM = dict(x0=-1100, x1=1100, z0=4100, z1=4400, bottom=-600.0)
FLOORS = [
    # A1 岩の谷間（後ろから）。両わきが高い岩の壁の細い道
    # 森の出口から入ってくる道（2026/12/14 追加。巨大な森のあとにこのステージをつなぐ）
    dict(kind='path', name='entry', points=[(0, 0, -3200), (0, 0, -300)], w=600, cam=(0, -1), rise=1000),
    dict(kind='ellipse', name='start', center=(0, 0, 0), rx=750, rz=600, cam=(0, -1), rise=1000),
    dict(kind='path', name='canyon', points=[(0, 0, 400), (0, 0, 1500)], w=520, cam=(0, -1), rise=1000),
    # 谷へ下りる坂（210下がる）
    dict(kind='path', name='descent', points=[(0, 0, 1500), (0, H_VALLEY, 2300)], w=520, cam=(0, -1), rise=900),
    # A2 森の谷（少し高い所から見下ろす）。小川で2つに分かれ、奥の岸から丸い台を登って上の段へ
    dict(kind='rect', name='valley', box=(-1100, 1100, 2300, STREAM['z0']), y=H_VALLEY, cam=(0, -1), rise=700, zone=1300),
    dict(kind='rect', name='bank', box=(-1100, 1100, STREAM['z1'], 5750), y=H_VALLEY, cam=(0, -1), rise=700, zone=300),
    # 上の段から段々の坂へ続く道
    dict(kind='path', name='upper', points=[(0, 0, 5700), (0, 0, 6900)], w=600, cam=(0, -1), rise=800),
    # A3 段々の坂（手前から横に見る。左から右へ進む）。段は箱（TERRACES）で作る
    dict(kind='rect', name='terrace', box=(-350, 4790, 6400, 7400), y=0, cam=(0, -1), rise=700),
    # A4 村の広場（後ろから。戦闘）
    dict(kind='ellipse', name='village', center=(5700, H_VILLAGE, 7200), rx=1100, rz=1000, cam=(0, -1), rise=300),
    # A5 村の裏通りと屋根の上（後ろから）。左の家並みは平らな屋上で、木箱から登って上を走れる
    dict(kind='path', name='neck', points=[(5700, H_VILLAGE, 8000), (5700, H_VILLAGE, 8800)], w=600, cam=(0, -1), rise=500),
    dict(kind='rect', name='backstreet', box=(4600, 6900, 8700, 10500), y=H_VILLAGE, cam=(0, -1), rise=500),
    # A6 谷の橋（右から横に見る。手前から奥へ進む）
    dict(kind='path', name='bridge_in', points=[(5700, H_VILLAGE, 10400), (5700, H_VILLAGE, 11550)], w=600, cam=(1, 0), rise=800),
    dict(kind='path', name='bridge_out', points=[(5700, H_VILLAGE, 12450), (5700, H_VILLAGE, 13300)], w=600, cam=(1, 0), rise=800),
    # A7 崖の尾根道（手前から横に見る）。手前は深い谷で壁がない。落ちると手前の地点に戻される。
    # 風で敵を谷へ吹き飛ばせる
    dict(kind='path', name='ridge', points=[(5700, H_VILLAGE, 13300), (6400, H_VILLAGE, 13600), (10200, H_VILLAGE, 13600)],
         w=420, cam=(0, -1), rise=800, drop=1400),
    dict(kind='ellipse', name='ridge_a', center=(7300, H_VILLAGE, 13600), rx=450, rz=300, cam=(0, -1), rise=800, drop=1400),
    dict(kind='ellipse', name='ridge_b', center=(8800, H_VILLAGE, 13620), rx=450, rz=300, cam=(0, -1), rise=800, drop=1400),
    # A8 遺跡の回廊（右から横に見る）。奥の遺跡の上にアーチャー。出口に壁（主ルートの戦闘）
    dict(kind='path', name='corridor', points=[(10000, H_VILLAGE, 13600), (10000, H_VILLAGE, 17700)], w=800, cam=(1, 0), rise=800),
    # A9 見張り塔の庭（回り込み）
    dict(kind='ellipse', name='yard', center=(10000, H_VILLAGE, 18800), rx=1250, rz=1150, cam='orbit', rise=0, zone=1500),
    # A10 岩の柱渡り（後ろから）。塔の屋上から橋を渡り、谷から立つ岩の柱をジャンプで渡る
    dict(kind='ellipse', name='pillar1', center=(10000, H_SKY, 21250), rx=380, rz=320, cam='island', rise=0, zone=900, drop=1400, drop_scale=60),
    dict(kind='ellipse', name='pillar2', center=(10450, H_SKY, 22000), rx=340, rz=300, cam='island', rise=0, zone=900, drop=1400, drop_scale=60),
    dict(kind='ellipse', name='pillar3', center=(9900, H_SKY, 22750), rx=360, rz=300, cam='island', rise=0, zone=900, drop=1400, drop_scale=60),
    dict(kind='ellipse', name='pillar4', center=(10250, H_SKY, 23500), rx=340, rz=300, cam='island', rise=0, zone=900, drop=1400, drop_scale=60),
    # A11 空の庭（後ろから。最後の戦闘）
    dict(kind='ellipse', name='sky', center=(10000, H_SKY, 25000), rx=1300, rz=1150, cam='island', rise=0, zone=3000, drop=650),
]
WALKABLE = FLOORS

# 壁を作らない（落ちられる）範囲。この中で床でない所は「何もない空中」。落ちると戻る地点へ戻す。
FALL_BOXES = [
    (STREAM['x0'], STREAM['x1'], STREAM['z0'] - 60, STREAM['z1'] + 60),   # 森の谷の小川（岸の縁の壁を作らないよう少し広く）
    (6250, 9620, 12650, 13460),     # 尾根道の手前の谷
    (8300, 11700, 20000, 23920),    # 岩の柱のまわり（空の庭の手前の縁まで）
]

# 壊せる岩（ボムで壊す）。(底の中心, (幅, 高さ, 奥行き), 向き)。Stage.cppでBreakableRockとして置く
BREAKABLE_ROCKS = []   # 使わない（ボムで壊す岩のギミックはなし）

# 森の谷の台（地形と同じ草と岩の見た目。上に乗れる）。cylは丸い台、rectは長方形の段
MESAS = [
    dict(kind='cyl', center=(-560, 4950), r=190, top=H_VALLEY + 70),
    dict(kind='cyl', center=(-230, 5150), r=190, top=H_VALLEY + 140),
    dict(kind='cyl', center=(600, 5000), r=170, top=H_VALLEY + 70),
    dict(kind='cyl', center=(640, 5170), r=160, top=H_VALLEY + 140),
    dict(kind='rect', box=(-1100, 1100, 5340, 5760), top=0.0),
]

# 段々の坂の段：(x0, x1, z0, z1, 上面の高さ, 種類)。ジャンプで届くのは約120なので、差は70。
_TZ = 3500
TERRACES = [
    (1300, 1500, 3150 + _TZ, 3650 + _TZ, 70, 'step'),
    (1500, 2500, 2880 + _TZ, 3920 + _TZ, 140, 'tier'),
    (2300, 2500, 3150 + _TZ, 3650 + _TZ, 210, 'step'),
    (2500, 3500, 2880 + _TZ, 3920 + _TZ, 280, 'tier'),
    (3300, 3500, 3150 + _TZ, 3650 + _TZ, 350, 'step'),
    (3500, 4850, 2880 + _TZ, 3920 + _TZ, 420, 'tier'),
]
H_ROOF = H_VILLAGE + 210.0   # 裏通りの平らな屋上の高さ
LEDGES = [
    # 小川にかかる丸太の橋（飛び越えてもよい）
    dict(name='log_bridge', box=(-110, 110, STREAM['z0'] - 40, STREAM['z1'] + 40), top=H_VALLEY, style='log'),
    # 村の見張り台（アーチャーが乗る）と、登る段差
    dict(name='deck_l', box=(4750, 5250, 7750, 8060), top=H_VILLAGE + 140, style='deck'),
    dict(name='deck_r', box=(6150, 6650, 7750, 8060), top=H_VILLAGE + 140, style='deck'),
    dict(name='step_l', box=(5250, 5420, 7800, 8000), top=H_VILLAGE + 70, style='crate'),
    dict(name='step_r', box=(5980, 6150, 7800, 8000), top=H_VILLAGE + 70, style='crate'),
    # 裏通りの屋上（家並み）と、登る木箱（入口側と出口側）
    dict(name='roof', box=(4650, 5200, 8900, 10300), top=H_ROOF, style='roof'),
    dict(name='roof_s1', box=(5370, 5540, 9000, 9200), top=H_VILLAGE + 70, style='crate'),
    dict(name='roof_s2', box=(5200, 5370, 9000, 9200), top=H_VILLAGE + 140, style='crate'),
    dict(name='roof_e2', box=(5200, 5370, 10050, 10250), top=H_VILLAGE + 140, style='crate'),
    dict(name='roof_e1', box=(5370, 5540, 10050, 10250), top=H_VILLAGE + 70, style='crate'),
    # 遺跡の回廊：奥（-X側）の遺跡の上にアーチャー。手前に石の段
    dict(name='ruin_1', box=(9600, 9850, 14500, 14950), top=H_VILLAGE + 140, style='ruin'),
    dict(name='ruin_2', box=(9600, 9850, 15600, 16050), top=H_VILLAGE + 140, style='ruin'),
    dict(name='ruin_3', box=(9600, 9850, 16700, 17150), top=H_VILLAGE + 140, style='ruin'),
    dict(name='ruin_s1', box=(9850, 10000, 14650, 14800), top=H_VILLAGE + 70, style='block'),
    dict(name='ruin_s2', box=(9850, 10000, 15750, 15900), top=H_VILLAGE + 70, style='block'),
    dict(name='ruin_s3', box=(9850, 10000, 16850, 17000), top=H_VILLAGE + 70, style='block'),
    # 空の庭の奥の遺跡（アーチャー）と段差
    dict(name='sky_l', box=(8800, 9200, 25050, 25750), top=H_SKY + 140, style='ruin'),
    dict(name='sky_r', box=(10800, 11200, 25050, 25750), top=H_SKY + 140, style='ruin'),
    dict(name='sky_b', box=(9550, 10450, 25800, 26050), top=H_SKY + 140, style='ruin'),
    dict(name='sky_step_l', box=(9200, 9380, 25300, 25500), top=H_SKY + 70, style='block'),
    dict(name='sky_step_r', box=(10620, 10800, 25300, 25500), top=H_SKY + 70, style='block'),
]
# 村の家（中には入れない）。(x0, x1, z0, z1, 当たり判定の箱を作るか)
HOUSES = [(4050, 4650, 7800, 8400, False), (7050, 7650, 6400, 7000, False), (7100, 7700, 7300, 7900, False),
          (6350, 6850, 8950, 9450, True), (6350, 6850, 9750, 10250, True)]

# 谷（橋の下）。この範囲の地面はGORGE_Yまで落ちる。カメラ（右側）は谷の上の空中にいる
GORGE = dict(x0=4100, x1=8200, z0=11450, z1=12550)
GORGE_Y = H_VILLAGE - 1500.0
BRIDGE = dict(x=5700, z0=11240, z1=12760, w=480, top=H_VILLAGE, thickness=40.0)

# 見張り塔。足場は前のステージと同じ並び（60ずつ高くなる）
TOWER = dict(center=(10000, 18800), core_half=320)
TOWER_TOP = H_SKY
_old = [(2720, 3120, 21080, 21440, 60), (2720, 3120, 21440, 21800, 120), (2720, 3120, 21800, 22160, 180),
        (2720, 3120, 22160, 22520, 240), (2400, 2720, 22120, 22520, 300), (2080, 2400, 22120, 22520, 360),
        (1680, 2080, 22120, 22520, 420), (1680, 2080, 21800, 22120, 480), (1680, 2080, 21480, 21800, 540),
        (1680, 2080, 21080, 21480, 600)]
TOWER_PLATFORMS = [(a + 7600, b + 7600, c - 3000, d - 3000, h + H_VILLAGE) for a, b, c, d, h in _old]
# 塔の屋上から1本目の岩の柱へ渡る橋
TOWER_BRIDGE = dict(x=10000, z0=19080, z1=20980, w=440, top=H_SKY, thickness=40.0)

# 戦闘。main=Trueは壁で道をふさぐ（主ルート）。主ルートは並び順にクリアする。C++のStage.cppへそのまま写す
BATTLES = [
    dict(name='village', main=True,
         entry=((5700, H_VILLAGE, 7200), (1050, 600, 950)),
         gate=((5700, H_VILLAGE, 8250), 800, 0),
         focus=((5700, H_VILLAGE + 900, 6400), (5700, H_VILLAGE + 150, 7800)),
         spawns=[((5000, H_VILLAGE + 143, 7900), 'GoblinArcher'), ((6400, H_VILLAGE + 143, 7900), 'GoblinArcher'),
                 ((5350, H_VILLAGE + 3, 6900), 'Mushroom'), ((6050, H_VILLAGE + 3, 6900), 'Mushroom'),
                 ((5700, H_VILLAGE + 3, 7300), 'Mushroom'), ((5250, H_VILLAGE + 3, 7450), 'Mushroom'),
                 ((6200, H_VILLAGE + 3, 7450), 'Plant')]),
    dict(name='corridor', main=True,
         entry=((10000, H_VILLAGE, 15900), (450, 700, 1800)),
         gate=((10000, H_VILLAGE, 17600), 900, 0),
         focus=((11500, H_VILLAGE + 1000, 16900), (10000, H_VILLAGE + 150, 17900)),
         spawns=[((9725, H_VILLAGE + 143, 14725), 'GoblinArcher'), ((9725, H_VILLAGE + 143, 15825), 'GoblinArcher'),
                 ((9725, H_VILLAGE + 143, 16925), 'GoblinArcher'),
                 ((10150, H_VILLAGE + 3, 15200), 'Mushroom'), ((10100, H_VILLAGE + 3, 16300), 'Mushroom'),
                 ((10200, H_VILLAGE + 3, 17250), 'Mushroom'), ((10250, H_VILLAGE + 3, 15800), 'Plant')]),
    dict(name='sky', main=True,
         entry=((10000, H_SKY, 25000), (1250, 700, 1050)),
         gate=((10000, H_SKY, 23930), 700, 0),
         focus=((10000, H_SKY + 1000, 24050), (10000, H_SKY + 150, 25450)),
         spawns=[((9000, H_SKY + 143, 25350), 'GoblinArcher'), ((11000, H_SKY + 143, 25350), 'GoblinArcher'),
                 ((9750, H_SKY + 143, 25920), 'GoblinArcher'), ((10250, H_SKY + 143, 25920), 'GoblinArcher'),
                 ((9700, H_SKY + 3, 24750), 'Mushroom'), ((10300, H_SKY + 3, 24750), 'Mushroom'),
                 ((10000, H_SKY + 3, 25200), 'Plant'),
                 ((9500, H_SKY + 450, 25250), 'Bat'), ((10500, H_SKY + 450, 25250), 'Bat')]),
    dict(name='meadow', main=False,
         entry=((0, H_VALLEY, 3200), (1050, 600, 850)),
         spawns=[((-300, H_VALLEY + 3, 3200), 'Mushroom'), ((300, H_VALLEY + 3, 3350), 'Mushroom'), ((0, H_VALLEY + 3, 3650), 'Mushroom')]),
    dict(name='bank', main=False,
         entry=((0, H_VALLEY, 5050), (1050, 600, 650)),
         spawns=[((-500, 3, 5550), 'Mushroom'), ((450, 3, 5550), 'Mushroom'), ((0, H_VALLEY + 3, 4750), 'Plant')]),
    dict(name='terrace', main=False,
         entry=((2700, 0, 6900), (1500, 900, 520)),
         spawns=[((1900, 143, 6750), 'Mushroom'), ((2150, 143, 7100), 'Mushroom'),
                 ((3000, 283, 6800), 'Mushroom'), ((4000, 423, 7050), 'Plant')]),
    dict(name='backstreet', main=False,
         entry=((5750, H_VILLAGE, 9600), (1150, 700, 900)),
         spawns=[((4900, H_ROOF + 3, 9350), 'GoblinArcher'), ((4900, H_ROOF + 3, 10000), 'GoblinArcher'),
                 ((5900, H_VILLAGE + 3, 9200), 'Mushroom'), ((6100, H_VILLAGE + 3, 9800), 'Mushroom'),
                 ((5700, H_VILLAGE + 3, 10250), 'Mushroom')]),
    dict(name='bridge', main=False,
         entry=((5700, H_VILLAGE, 11900), (700, 900, 700)),
         spawns=[((5450, H_VILLAGE + 420, 11700), 'Bat'), ((5950, H_VILLAGE + 450, 12200), 'Bat')]),
    dict(name='ridge', main=False,
         entry=((8000, H_VILLAGE, 13600), (1900, 700, 380)),
         spawns=[((7300, H_VILLAGE + 3, 13600), 'Mushroom'), ((7900, H_VILLAGE + 3, 13600), 'Mushroom'),
                 ((8800, H_VILLAGE + 3, 13620), 'Mushroom'),
                 ((8300, H_VILLAGE + 450, 13500), 'Bat'), ((9300, H_VILLAGE + 450, 13550), 'Bat')]),
    dict(name='tower', main=False,
         entry=((10000, H_VILLAGE, 18800), (1250, 1000, 1150)),
         spawns=[((10520, H_VILLAGE + 243, 19340), 'Mushroom'), ((9480, H_VILLAGE + 423, 19320), 'Mushroom'),
                 ((10000, H_SKY + 3, 18650), 'GoblinArcher'),
                 ((9450, H_VILLAGE + 450, 18000), 'Bat')]),
    dict(name='pillars', main=False,
         entry=((10100, H_SKY, 22400), (700, 700, 1300)),
         spawns=[((10300, H_SKY + 380, 21700), 'Bat'), ((9800, H_SKY + 380, 23100), 'Bat')]),
]
RETURN_POINTS = [(0, 0, -300), (0, H_VALLEY, 2700), (0, H_VALLEY, 4700), (0, 0, 6300), (900, 0, 6900), (4100, 420, 6900), (5700, H_VILLAGE, 8500),
                 (5700, H_VILLAGE, 10600), (5700, H_VILLAGE, 13000), (7300, H_VILLAGE, 13600), (8800, H_VILLAGE, 13620),
                 (10000, H_VILLAGE, 14100), (10000, H_SKY, 18800), (10000, H_SKY, 21250), (10450, H_SKY, 22000),
                 (9900, H_SKY, 22750), (10250, H_SKY, 23500), (10000, H_SKY, 24300)]
GOAL = (10000, H_SKY, 25650)

# カメラの区間。yaw：カメラが向く水平な向き（0で+Z、90で+X）。pitch：見下ろす角度。dist：注視点からの距離。
# target：プレイヤーから注視点へのずらし量。ahead：カメラの向きへ注視点を進める量。
CAMERAS = [
    dict(name='岩の谷間', start=(0, 0, -700), end=(0, 0, 1500), yaw=0, pitch=26, dist=1500, target=(0, 120, 0), ahead=250),
    # 森の谷：高めから見下ろし、小川のすき間と台の高さが分かるようにする
    dict(name='森の谷と小川', start=(0, H_VALLEY, 1800), end=(0, 0, 6300), yaw=0, pitch=36, dist=1750, target=(0, 120, 0), ahead=300),
    dict(name='段々の坂（横から）', start=(0, 0, 6900), end=(4500, 0, 6900), yaw=0, pitch=22, dist=1750, target=(250, 120, 0), ahead=0),
    dict(name='村の広場', start=(5700, H_VILLAGE, 6400), end=(5700, H_VILLAGE, 8100), yaw=0, pitch=32, dist=1750, target=(0, 120, 0), ahead=300),
    dict(name='裏通りと屋根の上', start=(5700, H_VILLAGE, 8500), end=(5700, H_VILLAGE, 10300), yaw=0, pitch=34, dist=1750, target=(0, 120, 0), ahead=250),
    dict(name='谷の橋（横から）', start=(5700, H_VILLAGE, 10600), end=(5700, H_VILLAGE, 13200), yaw=-90, pitch=18, dist=1500, target=(0, 120, 250), ahead=0),
    dict(name='崖の尾根道（横から）', start=(6200, H_VILLAGE, 13600), end=(9700, H_VILLAGE, 13600), yaw=0, pitch=22, dist=1650, target=(250, 120, 0), ahead=0),
    dict(name='遺跡の回廊（横から）', start=(10000, H_VILLAGE, 14000), end=(10000, H_VILLAGE, 17500), yaw=-90, pitch=20, dist=1600, target=(0, 120, 250), ahead=0),
    dict(name='見張り塔（回り込み）', start=(10000, H_VILLAGE, 17800), end=(10000, H_VILLAGE, 19900), yaw=0, pitch=28, dist=1500, target=(0, 120, 0), ahead=200,
         orbit=dict(center=(10000, 0, 18800), distance=850, height=420, top_height=TOWER_TOP - 30)),
    dict(name='岩の柱渡り', start=(10000, H_SKY, 21000), end=(10000, H_SKY, 23600), yaw=0, pitch=34, dist=1600, target=(0, 120, 0), ahead=250),
    dict(name='空の庭', start=(10000, H_SKY, 24000), end=(10000, H_SKY, 26300), yaw=0, pitch=30, dist=1850, target=(0, 120, 0), ahead=300),
]

GRID_X = (-3800.0, 14000.0)
GRID_Z = (-2600.0, 28000.0)
GRID_STEP = 40.0          # 地形の網の細かさ。崖の縁がのこぎりの歯のようにならないよう細かくする
DROP_DEPTH = 320.0         # カメラ側の崖の深さ（カメラと鳥の線より下にあれば十分なので浅くする）
CAMERA_ZONE = 2300.0       # カメラ側をどこまで低くしておくか（カメラの水平距離＋余裕）
TERRAIN_KEEP = 3800.0      # 床からこれより遠い地形はカメラに映らないので作らない
PROP_CHUNK_COUNT = 6


def camera_offset(cam):
    y = math.radians(cam['yaw']); p = math.radians(cam['pitch'])
    h = cam['dist'] * math.cos(p)
    return (-math.sin(y) * h, cam['dist'] * math.sin(p), -math.cos(y) * h)


# ---------------------------------------------------------------------------
# 2. 床と地形の高さ
# ---------------------------------------------------------------------------

def floor_query(floor, x, z):
    """床の端からの符号付き距離（内側が負）、床の高さ、外向きの向き(ox,oz)、道の範囲の内側か。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    if floor['kind'] == 'ellipse':
        cx, cy, cz = floor['center']
        dx = (x - cx) / floor['rx']; dz = (z - cz) / floor['rz']
        r = np.sqrt(dx * dx + dz * dz)
        dist = (r - 1.0) * min(floor['rx'], floor['rz'])
        ox, oz = x - cx, z - cz
        n = np.maximum(np.hypot(ox, oz), 1e-6)
        return dist, np.full_like(x, float(cy)), ox / n, oz / n, np.ones_like(x, dtype=bool)
    if floor['kind'] == 'rect':
        x0, x1, z0, z1 = floor['box']
        px = np.clip(x, x0, x1); pz = np.clip(z, z0, z1)
        outside = np.hypot(x - px, z - pz)
        inside = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))
        dist = np.where(outside > 0, outside, -inside)
        n = np.maximum(outside, 1e-6)
        within = (x >= x0) & (x <= x1)
        return dist, np.full_like(x, float(floor['y'])), (x - px) / n, (z - pz) / n, within
    pts = floor['points']
    best = np.full_like(x, np.inf); best_y = np.zeros_like(x)
    bo_x = np.zeros_like(x); bo_z = np.zeros_like(x); within = np.zeros_like(x, dtype=bool)
    for (ax, ay, az), (bx, by, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az
        length2 = vx * vx + vz * vz
        t_raw = ((x - ax) * vx + (z - az) * vz) / length2
        t = np.clip(t_raw, 0.0, 1.0)
        px, pz = ax + t * vx, az + t * vz
        d = np.hypot(x - px, z - pz)
        closer = d < best
        n = np.maximum(d, 1e-6)
        best = np.where(closer, d, best)
        best_y = np.where(closer, ay + t * (by - ay), best_y)
        bo_x = np.where(closer, (x - px) / n, bo_x); bo_z = np.where(closer, (z - pz) / n, bo_z)
        within = np.where(closer, (t_raw >= 0) & (t_raw <= 1), within)
    return best - floor['w'] / 2.0, best_y, bo_x, bo_z, within


def walk_info(x, z):
    """一番近い床までの距離と、床の高さ。床の内側では、内側の床のうち一番低い高さ。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    res = [floor_query(f, x, z) for f in WALKABLE]
    dists = np.stack([r[0] for r in res]); heights = np.stack([r[1] for r in res])
    nearest = dists.min(axis=0)
    weights = np.exp(-np.clip((dists - nearest) / 120.0, 0, 50))
    inside = dists <= 0
    inside_any = inside.any(axis=0)
    inside_height = np.where(inside, heights, np.inf).min(axis=0)
    blended = (heights * weights).sum(axis=0) / weights.sum(axis=0)
    return nearest, np.where(inside_any, inside_height, blended)


def terrain_height(x, z):
    """ジオラマの地形。床の外側は、カメラ側なら崖で下がり、そうでなければ崖で上がる。
    網が大きいとメモリが足りなくなるので、行ごとに分けて計算する。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    if x.ndim == 2 and x.shape[0] > 64:
        return np.concatenate([_terrain_height(x[i:i + 64], z[i:i + 64]) for i in range(0, x.shape[0], 64)])
    return _terrain_height(x, z)


def _terrain_height(x, z):
    nearest, floor_height = walk_info(x, z)
    # まず一番近い床の「奥側・横」の崖（上がる）
    res = [floor_query(f, x, z) for f in WALKABLE]
    dists = np.stack([r[0] for r in res])
    idx = dists.argmin(axis=0)
    rise_amount = np.array([f['rise'] for f in WALKABLE])[idx]
    outside = np.maximum(nearest, 0.0)
    rise = rise_amount * (1.0 - np.exp(-outside / 260.0))
    shoulder = np.minimum(1.0, outside / 1500.0) * (140 * np.sin(x / 1700 + z / 3100) + 90 * np.cos(z / 2300 - x / 2900))
    y = floor_height + rise + np.where(rise_amount > 0, shoulder, 0.0)
    # カメラ側：どれかの床の「カメラ側の範囲」に入っていたら、その床より下へ崖で落とす（一番低いものを使う）
    low = np.full_like(x, np.inf)
    for f, (d, fy, ox, oz, within) in zip(WALKABLE, res):
        cam = f['cam']
        if cam in ('orbit', 'island'):
            facing = np.ones_like(x)
        else:
            facing = ox * cam[0] + oz * cam[1]
            facing = np.where(within, facing, 0.0)   # 道の端（先端）の外は、カメラ側にしない
        # 範囲の広さ・崖の深さ・急さは床ごとに変えられる（尾根道や岩の柱は深く急な谷にする）
        zone_len = f.get('zone', CAMERA_ZONE)
        depth = f.get('drop', DROP_DEPTH)
        scale = f.get('drop_scale', 260.0)
        zone = (d > 0) & (d < zone_len) & (facing > 0.45)
        # 崖の縁から、急な斜面で下がる（垂直の壁にはしない）
        drop = fy - depth * (1.0 - np.exp(-np.maximum(d, 0) / scale))
        # 崖の下は少しだけうねる谷底
        drop += np.minimum(1.0, np.maximum(d, 0) / 1200.0) * (60 * np.sin(x / 900 + z / 1300))
        low = np.where(zone, np.minimum(low, drop), low)
    # 床の内側は下げない（ほかのエリアのカメラ側の範囲に入っていても、床はそのままの高さ）
    low = np.where(nearest > 0, low, np.inf)
    y = np.minimum(y, low)
    # 谷：縁から内側へ進むほど深くなる急な斜面
    inside_x = np.minimum(x - GORGE['x0'], GORGE['x1'] - x)
    inside_z = np.minimum(z - GORGE['z0'], GORGE['z1'] - z)
    inside = np.minimum(inside_x, inside_z)
    gorge_y = np.maximum(GORGE_Y, np.minimum(y, H_VILLAGE) - 2.6 * inside)
    y = np.where(inside > 0, gorge_y, y)
    # 森の谷の小川：縁から内側へ急に下がる溝
    S_ = STREAM
    s_inside = np.minimum(np.minimum(x - S_['x0'], S_['x1'] - x), np.minimum(z - S_['z0'], S_['z1'] - z))
    stream_y = np.maximum(S_['bottom'], H_VALLEY - 3.0 * np.maximum(np.minimum(z - S_['z0'], S_['z1'] - z), 0))
    y = np.where((s_inside > -10) & (x > S_['x0'] - 400) & (x < S_['x1'] + 400) & (z > S_['z0']) & (z < S_['z1']),
                 np.minimum(y, stream_y), y)
    return y


def in_fall_box(x, z):
    """落ちられる範囲（FALL_BOXES）の中か。"""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    r = np.zeros(x.shape, dtype=bool)
    for x0, x1, z0, z1 in FALL_BOXES:
        r |= (x > x0) & (x < x1) & (z > z0) & (z < z1)
    return r


def dirt_amount(x, z):
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    amount = np.zeros_like(x)
    for f in WALKABLE:
        d, *_ = floor_query(f, x, z)
        if f['kind'] == 'rect':
            continue
        if f['kind'] == 'path':
            amount = np.maximum(amount, np.clip(-(d + f['w'] * 0.34) / 110.0, 0, 1))
        else:
            amount = np.maximum(amount, np.clip(-(d + min(f['rx'], f['rz']) * 0.55) / 220.0, 0, 1) * 0.85)
    return amount


def walk_info_big(x, z):
    """walk_infoを行ごとに分けて計算する（大きな網用）。"""
    parts = [walk_info(x[i:i + 64], z[i:i + 64]) for i in range(0, x.shape[0], 64)]
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])


def smooth_outside(gx, gz, gy, passes=4):
    """床の外側（崖や斜面）だけを、まわりの高さとならしてなめらかにする。床の高さは変えない。
    網の目と崖の縁の向きがずれて、のこぎりの歯のようなギザギザになるのを消すため。"""
    nearest, _ = walk_info_big(gx, gz)
    # 床から60以上離れた所だけ動かす。床のすぐ外は床の高さのまま（当たり判定の壁と見た目を合わせる）
    weight = np.clip((nearest - 60.0) / 120.0, 0.0, 1.0)
    in_gorge = (gx > GORGE['x0'] - 60) & (gx < GORGE['x1'] + 60) & (gz > GORGE['z0'] - 60) & (gz < GORGE['z1'] + 60)
    # 谷の壁も軽くならす（縁のギザギザを消す）。橋の下の深い所は形を保つため弱めにする
    weight = np.where(in_gorge, weight * 0.7, weight)
    y = gy.copy()
    for _ in range(passes):
        p = np.pad(y, 1, mode='edge')
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * p[1:-1, 1:-1]) / 6.0
        y = y + (avg - y) * weight
    return y


# ---------------------------------------------------------------------------
# 3. 当たり判定（平らな床＋見えない壁＋箱）
# ---------------------------------------------------------------------------
WALL_HEIGHT = 1600.0
WALL_DEPTH = 60.0


def build_collision(xs, zs):
    col = MeshBuilder(); uv0 = (0.5, 0.5)
    cx = (xs[:-1] + xs[1:]) / 2; cz = (zs[:-1] + zs[1:]) / 2
    gcx, gcz = np.meshgrid(cx, cz)
    d, _ = walk_info_big(gcx, gcz)
    _, corner_h = walk_info_big(*np.meshgrid(xs, zs))
    in_gorge = (gcx > GORGE['x0']) & (gcx < GORGE['x1']) & (gcz > GORGE['z0']) & (gcz < GORGE['z1'])
    on_bridge = (np.abs(gcx - BRIDGE['x']) < BRIDGE['w'] / 2) & (gcz > BRIDGE['z0']) & (gcz < BRIDGE['z1'])
    # 1=床、2=橋（床は橋の箱）、3=谷、4=落ちられる空中（壁を作らない）、0=崖
    kind = np.zeros(gcx.shape, dtype=int)
    kind[in_fall_box(gcx, gcz)] = 4
    kind[(d <= -40.0) & ~in_gorge] = 1
    kind[in_gorge] = 3
    kind[on_bridge] = 2
    tb = TOWER_BRIDGE
    on_tb = (np.abs(gcx - tb['x']) < tb['w'] / 2) & (gcz > tb['z0']) & (gcz < tb['z1'])
    kind[on_tb & (kind != 1)] = 2
    bridge_top = np.where(on_tb, tb['top'], BRIDGE['top'])
    nz, nx = kind.shape
    for j in range(nz):
        for i in range(nx):
            if kind[j, i] != 1:
                continue
            x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]
            h = corner_h[j:j + 2, i:i + 2]
            col.add([(x0, h[0, 0], z0), (x1, h[0, 1], z0), (x1, h[1, 1], z1), (x0, h[1, 0], z1)], [uv0] * 4, [(0, 3, 2), (0, 2, 1)])
    col.add(*box_mesh(GORGE['x0'], GORGE_Y - 40, GORGE['z0'], GORGE['x1'], GORGE_Y, GORGE['z1'], uv0))

    def wall(p0, p1, y0, y1):
        (ax, az), (bx, bz) = p0, p1
        # 塔の橋（高さ1020）の下を通る壁は、橋の裏より下で止める（2026/12/14）。
        # 止めないと、塔の庭のふちの壁（高さ2020まで）が橋の上に突き出て、見えない壁になる。
        if (max(ax, bx) > tb['x'] - tb['w'] / 2 - 40 and min(ax, bx) < tb['x'] + tb['w'] / 2 + 40
                and tb['z0'] < (az + bz) / 2 < tb['z1']):
            y1 = min(y1, tb['top'] - tb['thickness'] - 5.0)
        col.add([(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], [uv0] * 4, [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)])

    def needs_wall(a, b, floor_y=None, top=None):
        if (a == 1 and b in (0, 3)) or (b == 1 and a in (0, 3)):
            return True
        if {a, b} == {1, 2} and floor_y is not None:
            return abs(top - floor_y) > 100.0
        return False

    for j in range(nz):
        for i in range(nx):
            a = kind[j, i]
            if i + 1 < nx and needs_wall(a, kind[j, i + 1], corner_h[j, i + 1], bridge_top[j, i + 1 if kind[j, i + 1] == 2 else i]):
                x = xs[i + 1]; y = corner_h[j:j + 2, i + 1]
                wall((x, zs[j]), (x, zs[j + 1]), y.min() - WALL_DEPTH, y.max() + WALL_HEIGHT)
            if j + 1 < nz and needs_wall(a, kind[j + 1, i], corner_h[j + 1, i], bridge_top[j + 1 if kind[j + 1, i] == 2 else j, i]):
                z = zs[j + 1]; y = corner_h[j + 1, i:i + 2]
                wall((xs[i], z), (xs[i + 1], z), y.min() - WALL_DEPTH, y.max() + WALL_HEIGHT)
    return col


# ---------------------------------------------------------------------------
# 4. 建物（素材パックの部品だけで組む。当たり判定の箱と外形を合わせる）
# ---------------------------------------------------------------------------

def floor_y_at(x, z):
    return float(walk_info(np.array([x]), np.array([z]))[1][0])


def build_terraces(B, collision, rng):
    """段々の坂：石垣の段と、上り口の石段。"""
    for x0, x1, z0, z1, top, kind in TERRACES:
        base = top - 70 if kind == 'step' else top - 140
        base = max(-20.0, base - 20)
        if kind == 'tier':
            B.wall_ring(x0, x1, z0, z1, -20.0, top - 4)
            B.corners(x0, x1, z0, z1, -20.0, top - 3)
            B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, top)
        else:
            # 上り口の段差：木箱を2つ並べる（上面＝当たり判定の高さ）
            mid = (z0 + z1) / 2
            B.put('Crate_Wooden', (x0, base, z0, x1, top, mid), 0)
            B.put('Crate_Wooden', (x0, base, mid, x1, top, z1), 1)
        collision.add(*box_mesh(x0, -40.0, z0, x1, top, z1, (0.5, 0.5)))
    # 段の奥の縁につたと木箱
    for x0, x1, z0, z1, top, kind in TERRACES:
        if kind != 'tier':
            continue
        for _ in range(2):
            vx = rng.uniform(x0 + 80, x1 - 200)
            B.put('Prop_Vine1', (vx, max(0.0, top - 260), z0 - 4, vx + 140, top + 5, z0 - 1), 0, double_sided=True)
        bx = rng.uniform(x0 + 120, x1 - 120)
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (bx - 35, top, z1 - 110, bx + 35, top + 80, z1 - 40), rng.randrange(4))


def build_ledges(B, collision, rng):
    for ledge in LEDGES:
        x0, x1, z0, z1 = ledge['box']; top = ledge['top']
        fy = floor_y_at((x0 + x1) / 2, (z0 + z1) / 2)
        style = ledge['style']
        if style == 'crate':
            mid = (x0 + x1) / 2
            B.put('Crate_Wooden', (x0, fy - 5, z0, mid, top, z1), 0)
            B.put('Crate_Wooden', (mid, fy - 5, z0, x1, top, z1), 1)
        elif style == 'block':
            mid = (z0 + z1) / 2
            B.put('Crate_Wooden', (x0, fy - 5, z0, x1, top, mid), 0)
            B.put('Crate_Wooden', (x0, fy - 5, mid, x1, top, z1), 1)
        elif style == 'log':
            # 丸太の橋：木の板と、両端の支え
            B.tiles('Floor_WoodDark', x0, x1, z0, z1, top, tile=200.0, thickness=20.0)
            for zz in (z0 + 60, z1 - 60):
                B.put('Prop_Support', (x0 - 10, top - 300, zz - 15, x0 + 10, top, zz + 15), 0)
                B.put('Prop_Support', (x1 - 10, top - 300, zz - 15, x1 + 10, top, zz + 15), 0)
            collision.add(*box_mesh(x0, top - 20, z0, x1, top, z1, (0.5, 0.5)))
            continue
        elif style == 'roof':
            build_flat_houses(B, x0, x1, z0, z1, fy - 10, top, rng)
        else:
            B.wall_ring(x0, x1, z0, z1, fy - 20, top - 4)
            B.corners(x0, x1, z0, z1, fy - 20, top - 3)
            if style == 'deck':
                B.tiles('Floor_WoodDark', x0, x1, z0, z1, top)
                B.put('Banner_1', (x0 + 20, top, z1 - 70, x0 + 80, top + 300, z1 - 10), 1)
                cx = rng.uniform(x0 + 80, x1 - 80)
                B.put('Barrel', (cx - 32, top, z1 - 90, cx + 32, top + 80, z1 - 26), rng.randrange(4))
            else:
                B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, top)
                for _ in range(2):
                    vx = rng.uniform(x0 + 40, x1 - 160)
                    B.put('Prop_Vine1', (vx, top - 240, z0 - 4, vx + 120, top + 5, z0 - 1), 0, double_sided=True)
        collision.add(*box_mesh(x0, fy - 40.0, z0, x1, top, z1, (0.5, 0.5)))


def build_flat_houses(B, x0, x1, z0, z1, base, top, rng):
    """裏通りの家並み：平屋の家を3軒つなげ、平らな屋上（木の床）を上を走れる道にする。
    当たり判定はbuild_ledgesで外形の箱を1つ作る。"""
    n = 3
    for k in range(n):
        za = z0 + (z1 - z0) * k / n; zb = z0 + (z1 - z0) * (k + 1) / n
        h = top - base
        # 通り側（東）の壁は、扉と窓を交互に。ほかの面は窓と普通の壁
        segs = max(1, int(round((zb - za) / 200)))
        for i in range(segs):
            a = za + (zb - za) * i / segs; b = za + (zb - za) * (i + 1) / segs
            east = 'Wall_Plaster_Door_Round' if i == segs // 2 else rng.choice(['Wall_Plaster_Window_Wide_Round', 'Wall_Plaster_Straight'])
            B.put(east, (x1 - 30, base, a, x1, top - 3, b), 1)
            B.put(rng.choice(['Wall_Plaster_Straight', 'Wall_Plaster_Window_Thin_Round']), (x0, base, a, x0 + 30, top - 3, b), 3)
        segs = max(1, int(round((x1 - x0) / 200)))
        for i in range(segs):
            a = x0 + (x1 - x0) * i / segs; b = x0 + (x1 - x0) * (i + 1) / segs
            if k == 0:
                B.put('Wall_Plaster_Straight', (a, base, za, b, top - 3, za + 30), 2)
            if k == n - 1:
                B.put('Wall_Plaster_Straight', (a, base, zb - 30, b, top - 3, zb), 0)
        B.corners(x0, x1, za, zb, base, top + 20, size=40.0)
        # 屋上：木の床と、外側（西）の柵、煙突
        B.tiles('Floor_WoodDark', x0, x1, za, zb, top)
        for i in range(2):
            a = za + (zb - za) * i / 2; b = za + (zb - za) * (i + 1) / 2
            B.put('Prop_WoodenFence_Single', (x0 + 4, top, a, x0 + 16, top + 80, b), 1)
        cz = za + (zb - za) * rng.uniform(0.3, 0.7)
        B.put('Prop_Chimney', (x0 + 40, top, cz - 40, x0 + 120, top + 260, cz + 40), 0)
    # 屋上の小物（樽・木箱）。アーチャーの立つ所はあけておく
    for z in (z0 + 120, z1 - 140):
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (x0 + 60, top, z - 35, x0 + 130, top + 80, z + 35), rng.randrange(4))


def build_house(B, x0, x1, z0, z1, base, rng, door_side='s'):
    """村の家：しっくいの壁2段と、丸瓦の屋根、煙突。中には入れない（当たり判定の箱でふさぐ）。"""
    wall_h = 280.0
    # 壁：窓の部品と普通の部品を混ぜる
    def side(ax, az, bx, bz, outward, n):
        for i in range(n):
            a = i / n; b = (i + 1) / n
            name = rng.choice(['Wall_Plaster_Straight', 'Wall_Plaster_Window_Wide_Round', 'Wall_Plaster_Window_Thin_Round'])
            if outward == 's' and i == n // 2:
                name = 'Wall_Plaster_Door_Round'
            for r in range(2):
                y0 = base + r * wall_h; y1 = y0 + wall_h
                if r == 1 and name == 'Wall_Plaster_Door_Round':
                    name = 'Wall_Plaster_Window_Wide_Round'
                if outward in ('s', 'n'):
                    zz = az if outward == 's' else az - 30
                    B.put(name, (ax + (bx - ax) * a, y0, zz, ax + (bx - ax) * b, y1, zz + 30), 2 if outward == 's' else 0)
                else:
                    xx = ax if outward == 'w' else ax - 30
                    B.put(name, (xx, y0, az + (bz - az) * a, xx + 30, y1, az + (bz - az) * b), 3 if outward == 'w' else 1)
    nx = max(1, int(round((x1 - x0) / 200))); nz = max(1, int(round((z1 - z0) / 200)))
    side(x0, z0, x1, z0, 's', nx); side(x0, z1, x1, z1, 'n', nx)
    side(x0, z0, x0, z1, 'w', nz); side(x1, z0, x1, z1, 'e', nz)
    B.corners(x0, x1, z0, z1, base, base + 2 * wall_h, size=40.0)
    top = base + 2 * wall_h
    B.put('Roof_RoundTiles_6x8', (x0 - 40, top - 10, z0 - 40, x1 + 40, top + 330, z1 + 40), 0 if (x1 - x0) < (z1 - z0) else 1)
    cxp = x0 + (x1 - x0) * 0.7
    B.put('Prop_Chimney', (cxp - 40, top + 120, z0 + 120, cxp + 40, top + 420, z0 + 200), 0)


def build_tower(B, collision, rng):
    cx, cz = TOWER['center']; h = TOWER['core_half']
    x0, x1, z0, z1 = cx - h, cx + h, cz - h, cz + h
    B.wall_ring(x0, x1, z0, z1, H_VILLAGE - 20.0, TOWER_TOP - 4)
    B.corners(x0, x1, z0, z1, H_VILLAGE - 20.0, TOWER_TOP + 30)
    B.tiles('Floor_UnevenBrick', x0, x1, z0, z1, TOWER_TOP)
    collision.add(*box_mesh(x0, H_VILLAGE - 40.0, z0, x1, TOWER_TOP, z1, (0.5, 0.5)))
    # 屋上の柵（北＝橋の出口を除く）
    for i in range(3):
        a = x0 + (x1 - x0) * i / 3; b = x0 + (x1 - x0) * (i + 1) / 3
        B.put('Prop_WoodenFence_Single', (a, TOWER_TOP, z0 + 4, b, TOWER_TOP + 80, z0 + 16), 0)
        a = z0 + (z1 - z0) * i / 3; b = z0 + (z1 - z0) * (i + 1) / 3
        B.put('Prop_WoodenFence_Single', (x1 - 16, TOWER_TOP, a, x1 - 4, TOWER_TOP + 80, b), 1)
    for vx0, vz0, vx1, vz1, turns in [(x1 + 2, cz - 150, x1 + 6, cz + 30, 1), (cx - 60, z0 - 6, cx + 120, z0 - 2, 0)]:
        B.put('Prop_Vine1', (vx0, TOWER_TOP - 320, vz0, vx1, TOWER_TOP + 5, vz1), turns, double_sided=True)
    B.put('Banner_1', (x1 - 90, TOWER_TOP, z0 + 30, x1 - 30, TOWER_TOP + 320, z0 + 90), 3)
    outer = (min(p[0] for p in TOWER_PLATFORMS), max(p[1] for p in TOWER_PLATFORMS),
             min(p[2] for p in TOWER_PLATFORMS), max(p[3] for p in TOWER_PLATFORMS))
    for k, (px0, px1, pz0, pz1, top) in enumerate(TOWER_PLATFORMS):
        B.wall_ring(px0, px1, pz0, pz1, H_VILLAGE - 20.0, top - 4)
        B.tiles('Floor_WoodDark', px0, px1, pz0, pz1, top)
        collision.add(*box_mesh(px0, H_VILLAGE - 40.0, pz0, px1, top, pz1, (0.5, 0.5)))
        for ccx, ccz in [(px0, pz0), (px1, pz0), (px0, pz1), (px1, pz1)]:
            if ccx in (outer[0], outer[1]) and ccz in (outer[2], outer[3]):
                ax = ccx if ccx == outer[0] else ccx - 70
                az = ccz if ccz == outer[2] else ccz - 70
                B.put('Corner_ExteriorWide_Brick', (ax, H_VILLAGE - 20.0, az, ax + 70, top - 3, az + 70))
    # 橋
    tb = TOWER_BRIDGE; bx, bw, top = tb['x'], tb['w'], tb['top']
    B.tiles('Floor_WoodDark', bx - bw / 2, bx + bw / 2, tb['z0'], tb['z1'], top + 1.5, tile=240.0, thickness=6.0)
    B.put('Floor_WoodDark', (bx - bw / 2, top - tb['thickness'], tb['z0'], bx + bw / 2, top - tb['thickness'] + 4, tb['z1']), 0)
    collision.add(*box_mesh(bx - bw / 2, top - tb['thickness'], tb['z0'], bx + bw / 2, top + 0.5, tb['z1'], (0.5, 0.5)))
    n = int(round((tb['z1'] - tb['z0']) / 200))
    for s in (-1, 1):
        fx = bx + s * (bw / 2 - 14)
        collision.add(*box_mesh(fx - 14, top, tb['z0'], fx + 14, top + 95, tb['z1'], (0.5, 0.5)))
        for i in range(n):
            za = tb['z0'] + (tb['z1'] - tb['z0']) * i / n; zb = tb['z0'] + (tb['z1'] - tb['z0']) * (i + 1) / n
            B.put('Prop_WoodenFence_Single', (fx - 7, top, za, fx + 7, top + 95, zb), 1)
        for zz in np.arange(tb['z0'] + 300, tb['z1'] - 100, 500):
            B.put('Prop_Support', (fx - 15, top - 300, zz - 60, fx + 15, top - 8, zz + 60), 0)


def build_bridge(B, collision):
    bx, bw, top = BRIDGE['x'], BRIDGE['w'], BRIDGE['top']
    B.tiles('Floor_WoodDark', bx - bw / 2, bx + bw / 2, BRIDGE['z0'], BRIDGE['z1'], top + 1.5, tile=240.0, thickness=6.0)
    B.put('Floor_WoodDark', (bx - bw / 2, top - BRIDGE['thickness'], BRIDGE['z0'], bx + bw / 2, top - BRIDGE['thickness'] + 4, BRIDGE['z1']), 0)
    collision.add(*box_mesh(bx - bw / 2, top - BRIDGE['thickness'], BRIDGE['z0'], bx + bw / 2, top + 0.5, BRIDGE['z1'], (0.5, 0.5)))
    n = int(round((BRIDGE['z1'] - BRIDGE['z0']) / 200))
    for s in (-1, 1):
        fx = bx + s * (bw / 2 - 14)
        collision.add(*box_mesh(fx - 14, top, BRIDGE['z0'], fx + 14, top + 95, BRIDGE['z1'], (0.5, 0.5)))
        for i in range(n):
            za = BRIDGE['z0'] + (BRIDGE['z1'] - BRIDGE['z0']) * i / n; zb = BRIDGE['z0'] + (BRIDGE['z1'] - BRIDGE['z0']) * (i + 1) / n
            B.put('Prop_WoodenFence_Single', (fx - 7, top, za, fx + 7, top + 95, zb), 1)
        for zz in np.arange(BRIDGE['z0'] + 120, BRIDGE['z1'], 300):
            B.put('Prop_Support', (fx - 15, top - 300, zz - 60, fx + 15, top - 8, zz + 60), 0)


def build_bridge_dress(B, rng):
    """谷の橋の飾り：谷底から橋を支えるレンガの柱、両端の門柱と灯り、旗。"""
    bx, top = BRIDGE['x'], BRIDGE['top']
    for z in (BRIDGE['z0'] + 410.0, BRIDGE['z0'] + 810.0, BRIDGE['z0'] + 1160.0):
        for s in (-1, 1):
            x = bx + s * 190
            y = GORGE_Y - 40.0
            # 柱は300ずつ積む（1本の部品を引き伸ばすと模様がぼやけるため）
            while y < top - BRIDGE['thickness'] - 1:
                y1 = min(top - BRIDGE['thickness'], y + 300.0)
                B.put('Corner_ExteriorWide_Brick', (x - 45, y, z - 45, x + 45, y1, z + 45), rng.randrange(4))
                y = y1
    for z in (BRIDGE['z0'] + 30, BRIDGE['z1'] - 30):
        for s in (-1, 1):
            x = bx + s * 285
            B.put('Corner_ExteriorWide_Brick', (x - 40, top - 30, z - 40, x + 40, top + 230, z + 40), rng.randrange(4))
            B.put('Lantern_Wall', (x - 25, top + 230, z - 25, x + 25, top + 330, z + 25), 0 if s < 0 else 2)
    # 手前（村側）の門柱に旗
    B.put('Banner_2', (bx - 330, top + 20, BRIDGE['z0'] - 10, bx - 250, top + 330, BRIDGE['z0'] + 10), 1)
    B.put('Banner_2', (bx + 250, top + 20, BRIDGE['z0'] - 10, bx + 330, top + 330, BRIDGE['z0'] + 10), 1)


def build_structures(B, collision, rng):
    build_terraces(B, collision, rng)
    build_bridge_dress(B, rng)
    build_ledges(B, collision, rng)
    build_bridge(B, collision)
    build_tower(B, collision, rng)
    # 村の家（中には入れない）。地面の高さに合わせる。裏通りの家は床の中にあるので当たり判定の箱も作る
    for x0, x1, z0, z1, solid in HOUSES:
        base = float(terrain_height(np.array([(x0 + x1) / 2]), np.array([(z0 + z1) / 2]))[0])
        if solid:
            base = H_VILLAGE
            collision.add(*box_mesh(x0, H_VILLAGE - 40, z0, x1, H_VILLAGE + 900, z1, (0.5, 0.5)))
        build_house(B, x0, x1, z0, z1, base - 10, rng)
    # 広場の小物
    for x, z in [(5000, 6450), (6450, 6450), (6650, 7200)]:
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (x - 35, H_VILLAGE, z - 35, x + 35, H_VILLAGE + 80, z + 35), rng.randrange(4))
    B.put('Prop_Wagon', (6550, H_VILLAGE, 7550, 6800, H_VILLAGE + 170, 7900), 1)
    collision.add(*box_mesh(6550, H_VILLAGE - 20, 7550, 6800, H_VILLAGE + 170, 7900, (0.5, 0.5)))
    # 裏通り：家の前の樽・木箱・荷車、灯り
    for x, z in [(6200, 9000), (6250, 9600), (6200, 10350)]:
        B.put(rng.choice(['Barrel', 'Crate_Wooden']), (x - 35, H_VILLAGE, z - 35, x + 35, H_VILLAGE + 80, z + 35), rng.randrange(4))
        collision.add(*box_mesh(x - 35, H_VILLAGE - 20, z - 35, x + 35, H_VILLAGE + 80, z + 35, (0.5, 0.5)))
    for z in (9500.0, 9700.0):
        B.put('Lantern_Wall', (6330, H_VILLAGE + 260, z - 25, 6350, H_VILLAGE + 360, z + 25), 3)
    # 遺跡の回廊：奥（-X）は自然な斜面のまま（木・岩・茂みは小物の配置で置く）。
    # 遺跡はアーチャーが乗る足場（LEDGESのruin_1〜3）だけにして、人工物を並べすぎない。
    for z in (14200.0, 17550.0):   # 回廊の両端の灯り
        B.put('Torch_Metal', (10380, H_VILLAGE, z - 20, 10420, H_VILLAGE + 180, z + 20), 0)
    # 尾根道：道ばたの杭とロープ（手前の谷側の目印）
    for x in np.arange(6700.0, 9800.0, 450.0):
        if abs(x - 7300) < 500 or abs(x - 8800) < 500:
            continue
        B.put('Prop_Support', (x - 12, H_VILLAGE - 40, 13405, x + 12, H_VILLAGE + 90, 13430), 0)
    # 空の庭の遮蔽物（角柱）
    for x, z, h in [(9300, 24650, 260), (10700, 24650, 220)]:
        B.put('Corner_ExteriorWide_Brick', (x - 63, H_SKY - 10, z - 63, x + 63, H_SKY + h, z + 63), rng.randrange(4))
        collision.add(*box_mesh(x - 63, H_SKY - 40, z - 63, x + 63, H_SKY + h, z + 63, (0.5, 0.5)))
    # 岩の柱の上：小さな石の床の目印（どこに着地すればよいかを見せる）
    for f in FLOORS:
        if f['name'].startswith('pillar'):
            cx, cy, cz = f['center']
            B.tiles('Floor_UnevenBrick', cx - 160, cx + 160, cz - 140, cz + 140, cy + 2, tile=160.0, thickness=4.0)


# ---------------------------------------------------------------------------
# 5. カメラの位置（小物を置いてよいかの確認に使う）
# ---------------------------------------------------------------------------

def nearest_camera(p):
    best = None; bd = 1e18
    for i, c in enumerate(CAMERAS):
        s = np.array(c['start'], float); e = np.array(c['end'], float)
        d = (e - s) * [1, 0, 1]; t = np.clip(((p - s) * [1, 0, 1]) @ d / (d @ d), 0, 1)
        dist = np.linalg.norm(((p - (s + d * t)) * [1, 0, 1]))
        if dist < bd:
            bd = dist; best = i
    return best


def eye_for(p):
    cam = CAMERAS[nearest_camera(p)]
    off = np.array(camera_offset(cam))
    if 'orbit' in cam and p[1] < cam['orbit']['top_height']:
        o = p - np.array(cam['orbit']['center'], float); o[1] = 0
        if np.linalg.norm(o) > 1:
            o /= np.linalg.norm(o); off = o * cam['orbit']['distance'] + np.array([0, cam['orbit']['height'], 0])
    f = -off.copy(); f[1] = 0; f /= max(np.linalg.norm(f), 1e-6)
    tgt = p + np.array(cam['target'], float) + f * cam['ahead']
    return tgt + off, tgt


# ---------------------------------------------------------------------------
# 6. 組み立て
# ---------------------------------------------------------------------------

def build(source, output, building_source):
    output.mkdir(parents=True, exist_ok=True)
    bs.BUILDING_SOURCE = str(building_source)
    rng = random.Random(1213)

    xs = set(np.arange(GRID_X[0], GRID_X[1] + 1, GRID_STEP).tolist())
    zs = set(np.arange(GRID_Z[0], GRID_Z[1] + 1, GRID_STEP).tolist())
    for v in (GORGE['x0'], GORGE['x1']):
        xs |= {v - 30.0, v + 30.0}
    for v in (GORGE['z0'], GORGE['z1']):
        zs |= {v - 30.0, v + 30.0}
    xs -= {float(GORGE['x0']), float(GORGE['x1'])}; zs -= {float(GORGE['z0']), float(GORGE['z1'])}
    xs = np.array(sorted(xs)); zs = np.array(sorted(zs))
    gx, gz = np.meshgrid(xs, zs)
    gy = terrain_height(gx, gz)
    gy = smooth_outside(gx, gz, gy)
    dirt = dirt_amount(gx, gz)
    dydx = np.gradient(gy, xs, axis=1); dydz = np.gradient(gy, zs, axis=0)
    ny = 1.0 / np.sqrt(1 + dydx ** 2 + dydz ** 2)
    steep = np.clip((0.92 - ny) / 0.5, 0, 1); steep = steep * steep * (3 - 2 * steep)
    u = (steep * 255 + 0.5) / 256
    v = 0.125 + 0.25 * dirt
    nz, nx = gx.shape
    # 2026/12/14：床のふち（崖の上のへり・崖の下のはじまり）が、網の目（40ごと）に沿った
    # 「カクカク」の階段になっていた。床のすぐ外の頂点を、床の輪郭の上へ横に寄せ、高さを床に合わせる。
    # こうすると、へりの線が床の形（円や斜めの線）どおりのなめらかな線になる。
    lip_d, lip_h = walk_info_big(gx, gz)
    gdx = np.gradient(lip_d, xs, axis=1); gdz = np.gradient(lip_d, zs, axis=0)
    gl = np.hypot(gdx, gdz) + 1e-9
    # 床から1.5マス（60）以内の外の頂点は、すべて輪郭の上へ寄せる。
    # 隣り合う頂点の距離の差は1マスの対角（約57）より小さいので、こうすると「床の中の頂点」と「下がった頂点」が
    # 直接つながる三角形がなくなり、へりが輪郭からへこまない（へりの線＝輪郭の上の頂点を結んだ線になる）。
    lip = (lip_d > 0) & (lip_d < GRID_STEP * 1.5) & (np.abs(gy - lip_h) > 25)
    px = np.where(lip, gx - lip_d * gdx / (gl * gl), gx)
    pz = np.where(lip, gz - lip_d * gdz / (gl * gl), gz)
    py = np.where(lip, lip_h, gy)
    positions = np.stack([px, py, pz], axis=-1).reshape(-1, 3)
    # へりの頂点と床の中の頂点は平らなので、草の色にする（傾きの色が入ると、へりに灰色のまだらが出る）
    on_floor = (lip_d < GRID_STEP * 1.5) & (np.abs(py - lip_h) < 5)
    uv_raw = np.stack([u, v], axis=-1).reshape(-1, 2)   # 崖の面で使う（へりの頂点も岩の色）
    u = np.where(on_floor, 0.5 / 256, u)
    uvs = np.stack([u, v], axis=-1).reshape(-1, 2)
    idx = np.arange(nx * nz).reshape(nz, nx)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    tris = np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)])
    n = np.cross(positions[tris[:, 1]] - positions[tris[:, 0]], positions[tris[:, 2]] - positions[tris[:, 0]])
    flat = np.abs(n[:, 1]) > 1e-6
    if (n[flat, 1] < 0).mean() > 0.5:
        tris = tris[:, [0, 2, 1]]
    # 床から遠すぎてカメラに映らない地形は作らない（頂点の数を減らす）
    near_v, _ = walk_info_big(gx, gz)
    near_v = near_v.ravel()
    keep = near_v[tris].min(axis=1) < TERRAIN_KEEP
    tris = tris[keep]
    # 急な面（崖）は、岩のテクスチャを場所に合わせて繰り返し貼る。
    # 面の向きに合わせて、横から見た座標（XかZ）と高さからUVを決める（引き伸ばしの縞を出さない）。
    # 2026/12/14：面1枚ごとの向きで決めると、崖のふちが「のこぎりの歯」のようにギザギザになり、
    # 岩の模様の向きも面ごとに変わって継ぎ目だらけになった。
    # そこで、高さを少しぼかした地形の傾き（頂点ごと）を使い、3つの頂点の平均で「崖か」「模様の向き」を決める。
    def box_blur(a, r):
        k = 2 * r + 1
        p = np.pad(a, r, mode='edge')
        c = np.cumsum(np.cumsum(p, 0), 1)
        c = np.pad(c, ((1, 0), (1, 0)))
        return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    gys = box_blur(gy, 3)
    sdx = np.gradient(gys, xs, axis=1); sdz = np.gradient(gys, zs, axis=0)
    sl = np.sqrt(1 + sdx ** 2 + sdz ** 2)
    vn = np.stack([-sdx / sl, 1 / sl, -sdz / sl], axis=-1).reshape(-1, 3)   # 頂点ごとの、なめらかな法線
    fnorm = vn[tris].mean(axis=1)
    # 崖かどうか：ぼかした傾きが急な所に加えて、面そのものが急な所も崖にする
    # （小さな台や柱のへりは、ぼかすと平らに見えて草の色の縞になってしまうため）
    fa = np.cross(positions[tris[:, 1]] - positions[tris[:, 0]], positions[tris[:, 2]] - positions[tris[:, 0]])
    fa_y = np.abs(fa[:, 1]) / np.maximum(np.linalg.norm(fa, axis=1), 1e-9)
    fa_len = np.linalg.norm(fa, axis=1)
    fa_y = np.where(fa_len > 1e-3, fa_y, 1.0)   # へりに寄せてつぶれた三角形は平らあつかい
    # ただし、面そのものが平ら（傾き約25度より水平）なら草にする（小さな柱の上面のふちが岩のまだらにならないように）
    steep_tri = ((fnorm[:, 1] < 0.6) | (fa_y < 0.5)) & (fa_y < 0.9)
    rock_tris = tris[steep_tri]
    rp = positions[rock_tris].reshape(-1, 3)
    # 模様の向き：面そのものが急なら、その面の向きで決める（柱の側面などが縦の縞に引き伸ばされないように）
    fa_n = fa / np.maximum(np.linalg.norm(fa, axis=1, keepdims=True), 1e-9)
    uv_n = np.where((fa_y < 0.5)[:, None], fa_n, fnorm)
    rn = np.repeat(uv_n[steep_tri], 3, axis=0)
    side_axis = np.where(np.abs(rn[:, 0]) > np.abs(rn[:, 2]), rp[:, 2], rp[:, 0])
    rock_uv = np.stack([side_axis / 420.0, -rp[:, 1] / 420.0], axis=1)
    rock_mesh = (rp, rock_uv, np.arange(len(rp)).reshape(-1, 3))
    flat_tris = tris[~steep_tri]
    # 2026/12/14：崖を別の部品（岩のテクスチャ）にすると、草との境目が三角形ごとのギザギザになった。
    # 崖も草と同じ地形のテクスチャで描き、頂点ごとの傾き（u）で草の色→岩の単色へなめらかに変える。
    # 2026/12/14：色の決め方。
    # ・草→岩の色は、ぼかした地形の傾き（頂点ごと）で決める。面ごとの「崖か」で決めると、斜面で三角形が
    #   1枚おきに草・岩になり、光の当たり方でギザギザ模様に見えたため。
    # ・床のへり（床の輪郭の上の頂点）に触れる崖の面だけは頂点を別に持ち、岩の色にする。
    #   へりの線で草と岩がはっきり分かれ、岩の柱の側面が下の草の色とまじって緑っぽくならない。
    st_s = np.clip((0.92 - vn[:, 1]) / 0.5, 0, 1); st_s = st_s * st_s * (3 - 2 * st_s)
    u_s = (st_s * 255 + 0.5) / 256
    on_floor_v = on_floor.ravel()
    uvs = uvs.copy()
    uvs[:, 0] = np.where(on_floor_v, uvs[:, 0], u_s)
    dup = steep_tri & on_floor_v[tris].any(axis=1)
    st_idx = tris[dup].reshape(-1)
    n0 = len(positions)
    positions = np.concatenate([positions, positions[st_idx]])
    st_uv = uvs[st_idx].copy()
    st_uv[:, 0] = np.maximum(u_s[st_idx], 0.8)
    uvs = np.concatenate([uvs, st_uv])
    flat_tris = np.concatenate([tris[~dup], n0 + np.arange(len(st_idx)).reshape(-1, 3)])
    rock_mesh = (np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 3), dtype=int))
    terrain = (positions, uvs, flat_tris)

    collision = build_collision(xs, zs)
    # 森の谷の台（見た目は地形に入れる。当たり判定はここで足す）
    mesa_grass, mesa_rock = build_mesas(collision)
    structures = StructureBuilder(Path(building_source) / 'obj')
    build_structures(structures, collision, rng)

    # --- 自然の小物：まず候補を全部作り、あとでカメラの邪魔になるものを外す ---
    props = {name: MultiProp(source / (name + '.obj'), mapping, double_sided=not ('Tree' in name or 'Pine' in name))
             for name, mapping in bs.QUAT_PROPS.items()}
    candidates = []   # (name, x, y, z, height, angle, role, solid)
    important = [s[0] for b in BATTLES for s in b['spawns']] + list(RETURN_POINTS) + [GOAL] + [r[0] for r in BREAKABLE_ROCKS]

    def ground(x, z):
        return float(terrain_height(np.array([x]), np.array([z]))[0])

    def nearest_floor(x, z):
        return float(walk_info(np.array([x]), np.array([z]))[0][0])

    def near_important(x, z, r):
        return any(math.hypot(x - p[0], z - p[2]) < r for p in important)

    def in_gorge(x, z, m=0):
        return GORGE['x0'] - m <= x <= GORGE['x1'] + m and GORGE['z0'] - m <= z <= GORGE['z1'] + m

    def near_structure(x, z, m):
        boxes = [(t[0], t[1], t[2], t[3]) for t in TERRACES] + [l['box'] for l in LEDGES]
        boxes += [(p[0], p[1], p[2], p[3]) for p in TOWER_PLATFORMS]
        boxes += [(BRIDGE['x'] - 300, BRIDGE['x'] + 300, BRIDGE['z0'], BRIDGE['z1']),
                  (TOWER_BRIDGE['x'] - 300, TOWER_BRIDGE['x'] + 300, TOWER_BRIDGE['z0'], TOWER_BRIDGE['z1'])]
        boxes += [(h[0] - 50, h[1] + 50, h[2] - 50, h[3] + 50) for h in HOUSES]
        boxes += [(r[0][0] - r[1][0] / 2 - 150, r[0][0] + r[1][0] / 2 + 150, r[0][2] - 350, r[0][2] + 350) for r in BREAKABLE_ROCKS]
        boxes += [(9400, 9650, 13900, 17600), (6550, 6800, 7550, 7900)]
        return any(b[0] - m < x < b[1] + m and b[2] - m < z < b[3] + m for b in boxes)

    def add(name, x, y, z, h, role, solid=False):
        candidates.append((name, x, y, z, h, rng.random() * math.tau, role, solid))

    # 奥と横の崖の上の森（上がっている所だけ）
    # 松は葉の色がゲームの中でおかしく見えたので使わない
    # 木はステージで一番頂点が多い（レイトレの負担になる）ので、数を抑え、軽い種類（_5・_3）だけを使う。
    # 目印の大きな木（landmark）にだけ、重いCommonTree_1を使う。
    trees = ['CommonTree_5', 'CommonTree_5', 'CommonTree_3']
    count = 0; tries = 0
    while count < 170 and tries < 60000:
        tries += 1
        x = rng.uniform(GRID_X[0] + 200, GRID_X[1] - 200); z = rng.uniform(GRID_Z[0] + 200, GRID_Z[1] - 200)
        dd = nearest_floor(x, z)
        if dd < 380 or dd > 2600 or in_gorge(x, z, 200) or near_structure(x, z, 200) or in_fall_box(x, z):
            continue
        y = ground(x, z)
        _, fh = walk_info(np.array([x]), np.array([z]))
        fh = float(fh[0])
        hgt = rng.uniform(600, 1000)
        if y < fh - 200:
            # 崖の下の谷底：木のてっぺんが床より低い所だけ（上から見下ろす森になる）
            hgt = min(hgt, fh - y - 120)
            if hgt < 300:
                continue
        add(rng.choice(trees), x, y - 10, z, hgt, 'forest')
        count += 1
    # 床の縁の茂み・シダ・草花（カメラ側の縁にも置くが、あとの確認で邪魔なものは外れる）
    count = 0; tries = 0
    while count < 700 and tries < 60000:
        tries += 1
        x = rng.uniform(GRID_X[0], GRID_X[1]); z = rng.uniform(GRID_Z[0], GRID_Z[1])
        dd = nearest_floor(x, z)
        if not (-70 < dd < 70) or in_gorge(x, z, 80) or near_important(x, z, 240) or near_structure(x, z, 90):
            continue
        y = ground(x, z)
        _, fh = walk_info(np.array([x]), np.array([z]))
        if abs(y - float(fh[0])) > 60:
            continue
        r = rng.random()
        if r < 0.22:
            add(rng.choice(['Bush_Common', 'Bush_Common', 'Bush_Common_Flowers']), x, y - 5, z, rng.uniform(110, 180), 'edge_bush')
        elif r < 0.48:
            add('Fern_1', x, y - 2, z, rng.uniform(70, 110), 'edge_fern')
        elif r < 0.62:
            add('Flower_3_Group', x, y, z, rng.uniform(45, 70), 'edge_flower')
        else:
            add(rng.choice(['Grass_Common_Tall', 'Grass_Wispy_Short', 'Grass_Common_Short']), x, y, z, rng.uniform(45, 85), 'edge_grass')
        count += 1
    # 広場の中の草花（低いもの）
    for f in WALKABLE:
        if f['kind'] != 'ellipse':
            continue
        cx, cy, cz = f['center']
        for _ in range(int(f['rx'] * f['rz'] / 60000)):
            ang = rng.random() * math.tau; rr = math.sqrt(rng.random()) * 0.92
            x = cx + math.cos(ang) * f['rx'] * rr; z = cz + math.sin(ang) * f['rz'] * rr
            if dirt_amount(np.array([x]), np.array([z]))[0] > 0.3 or near_important(x, z, 200) or near_structure(x, z, 60):
                continue
            k = rng.random(); y = floor_y_at(x, z)
            if k < 0.6:
                add(rng.choice(['Grass_Common_Short', 'Grass_Wispy_Short']), x, y, z, rng.uniform(35, 60), 'clearing_grass')
            elif k < 0.8:
                add('Clover_1', x, y, z, rng.uniform(20, 35), 'clearing_clover')
            else:
                add('Flower_3_Group', x, y, z, rng.uniform(35, 55), 'clearing_flower')
    # 草原の目印の木（奥の両わき）と、村の木
    for x, z, name in [(-1250, 3000, 'CommonTree_1'), (1300, 2500, 'TwistedTree_1'), (7300, 8500, 'CommonTree_1'),
                       (-700, 4700, 'TwistedTree_1'), (-2050, 5400, 'CommonTree_1'), (900, 5300, 'CommonTree_1'),
                       (8300, 17900, 'TwistedTree_1'), (11400, 19700, 'CommonTree_1'), (7200, 14300, 'TwistedTree_1')]:
        add(name, x, ground(x, z) - 10, z, rng.uniform(620, 760), 'landmark_tree', solid=True)
    # 遺跡の回廊の奥の斜面：石垣の上に木と岩を並べ、丘のふくらみをやわらげる（カメラは手前（+X）なので邪魔にならない）
    for z in np.arange(14150.0, 17500.0, 560.0):
        x = rng.uniform(9000, 9350); zz = z + rng.uniform(-120, 120)
        add(rng.choice(['CommonTree_5', 'CommonTree_3']), x, ground(x, zz) - 10, zz, rng.uniform(650, 850), 'ruin_tree')
        x = rng.uniform(9380, 9440); zz = z + 280 + rng.uniform(-80, 80)
        add(rng.choice(['Rock_Medium_1', 'Rock_Medium_2']), x, ground(x, zz) - 20, zz, rng.uniform(140, 220), 'ruin_rock')
        x = rng.uniform(9200, 9420); zz = z + rng.uniform(150, 400)
        add('Bush_Common', x, ground(x, zz) - 10, zz, rng.uniform(120, 180), 'ruin_bush')
    # はじまりの草原〜森の抜け道：道の両わきに大きな丸い岩をかたまりで並べ、根もとにシダ・茂み・花を茂らせる
    # （岩の谷間を進むジャングルの入口のような見た目）。カメラをさえぎる物は、あとの確認で外れる。
    opening = [f for f in FLOORS if f['name'] in ('start', 'canyon', 'descent')]

    def edge_points(f, step):
        """床の縁の点と外向きの向きを、stepおきに返す。"""
        out = []
        if f['kind'] == 'ellipse':
            cx, cy, cz = f['center']
            n = max(8, int(2 * math.pi * max(f['rx'], f['rz']) / step))
            for k in range(n):
                t = 2 * math.pi * k / n
                ox, oz = math.cos(t) / f['rx'], math.sin(t) / f['rz']
                l = math.hypot(ox, oz)
                out.append((cx + f['rx'] * math.cos(t), cz + f['rz'] * math.sin(t), ox / l, oz / l))
        elif f['kind'] == 'path':
            pts = f['points']
            for (ax, ay, az), (bx, by, bz) in zip(pts[:-1], pts[1:]):
                L = math.hypot(bx - ax, bz - az); dx, dz = (bx - ax) / L, (bz - az) / L
                for k in range(int(L / step) + 1):
                    px, pz = ax + dx * k * step, az + dz * k * step
                    for sgn in (1, -1):
                        ox, oz = -dz * sgn, dx * sgn
                        out.append((px + ox * f['w'] / 2, pz + oz * f['w'] / 2, ox, oz))
        return out

    boulder_names = ['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']
    for f in opening:
        fh = f['center'][1] if 'center' in f else max(p[1] for p in f['points'])
        for ex, ez, ox, oz in edge_points(f, 300.0):
            if rng.random() < 0.15:
                continue   # ところどころ途切れさせる
            name = rng.choice(boulder_names)
            h = rng.uniform(260, 620)
            fx, fz = props[name].footprint
            half = 0.5 * max(fx, fz) * h
            d = half * rng.uniform(1.1, 1.35) + 50
            x = ex + ox * d + rng.uniform(-60, 60); z = ez + oz * d + rng.uniform(-60, 60)
            # 歩ける所にはみ出さない・カメラ側の崖の下には置かない・敵や戻る地点の近くは避ける
            if nearest_floor(x, z) < half * 0.7 or near_important(x, z, half + 120):
                continue
            gy = ground(x, z)
            if gy < fh - 380:
                continue
            if gy < fh - 60:
                # 道より低い所（カメラ側の谷）では、てっぺんが道より上に出るよう大きくする
                h = min(900.0, max(h, (fh + 220 - gy) / 0.78))
            add(name, x, gy - h * 0.22, z, h, 'boulder')
            # 根もとの草花
            for _ in range(3):
                a = rng.uniform(0, math.tau); r = half * rng.uniform(0.9, 1.4)
                px, pz = x + math.cos(a) * r, z + math.sin(a) * r
                if nearest_floor(px, pz) < 20 or near_important(px, pz, 80):
                    continue
                kind = rng.choice(['Fern_1', 'Fern_1', 'Bush_Common', 'Flower_3_Group', 'Grass_Common_Tall'])
                hh = {'Fern_1': (110, 170), 'Bush_Common': (130, 200), 'Flower_3_Group': (50, 80), 'Grass_Common_Tall': (60, 100)}[kind]
                add(kind, px, ground(px, pz) - 5, pz, rng.uniform(*hh), 'boulder_plant')
    # キノコ（草原の縁）
    for _ in range(10):
        x = rng.uniform(-900, 900); z = rng.uniform(1500, 2800)
        dd = nearest_floor(x, z)
        if -160 < dd < 10 and not near_important(x, z, 200):
            add('Mushroom_Common', x, ground(x, z), z, rng.uniform(40, 80), 'mushroom')
    # 谷の飾り：壁ぎわに大きな岩を並べて、崖の縞を隠す。谷底には岩・枯れ木・茂み・草
    for zside in (GORGE['z0'] + 80, GORGE['z1'] - 80):
        # カメラは谷の右（Xの正）にいるので、岩は橋の向こう側（左）の壁にだけ並べる。手前をふさがないため
        x = GORGE['x0'] + 150
        while x < BRIDGE['x'] - 420:
            z = zside + rng.uniform(-40, 40)
            for k in range(2):  # 上下2段（崖の中ほどと、下の方）
                depth = rng.uniform(250, 650) + k * 500
                y = H_VILLAGE - depth
                add(rng.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x + rng.uniform(-80, 80), y, z,
                    rng.uniform(260, 460), 'gorge_wall_rock')
            x += rng.uniform(300, 480)
    for _ in range(40):
        x = rng.uniform(GORGE['x0'] + 200, BRIDGE['x'] - 300); z = rng.uniform(GORGE['z0'] + 250, GORGE['z1'] - 250)
        y = ground(x, z)
        r = rng.random()
        if r < 0.2:
            add('DeadTree_1', x, y - 20, z, rng.uniform(450, 750), 'gorge_tree')
        elif r < 0.45:
            add(rng.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3']), x, y - 30, z, rng.uniform(150, 380), 'gorge_rock')
        elif r < 0.75:
            add(rng.choice(['Bush_Common', 'Fern_1']), x, y - 5, z, rng.uniform(100, 180), 'gorge_bush')
        else:
            add(rng.choice(['Grass_Common_Tall', 'Grass_Wispy_Short']), x, y, z, rng.uniform(60, 100), 'gorge_grass')

    # --- 2026/12/14 見た目の作り直し：崖のふもとの岩 ---
    # 最初は崖一面を大きな岩で覆ったが、「無理に石を詰め込んだ感じ」になったのでやめた。
    # 崖のふもと（崖の下の平らな所）にだけ、小さめの岩を間をあけて置き、崖と地面の境目を自然に見せる。
    cliff_count = 0; tries = 0
    occupied = set()
    while cliff_count < 140 and tries < 40000:
        tries += 1
        x = rng.uniform(GRID_X[0] + 200, GRID_X[1] - 200); z = rng.uniform(GRID_Z[0] + 200, GRID_Z[1] - 200)
        cell = (int(x // 900), int(z // 900))
        if cell in occupied or near_structure(x, z, 200):
            continue
        dd = nearest_floor(x, z)
        if dd < 400 or dd > 3000:
            continue
        y = ground(x, z)
        # 200先の地面のどれかが200以上高ければ「崖のふもと」。その向きへ寄せて置く
        up = None
        for dx, dz in ((200, 0), (-200, 0), (0, 200), (0, -200)):
            if ground(x + dx, z + dz) > y + 200:
                up = (dx, dz); break
        if up is None:
            continue
        name = rng.choice(boulder_names)
        h = rng.uniform(200, 420)
        fx, fz = props[name].footprint
        half = 0.5 * max(fx, fz) * h
        if near_important(x, z, half + 200):
            continue
        add(name, x + up[0] * 0.3, y - h * 0.3, z + up[1] * 0.3, h, 'cliff_rock')
        occupied.add(cell)
        cliff_count += 1

    # --- 2026/12/14 見た目の作り直し：低い所（崖の下の谷底・カメラ側のくぼ地）と、丘の上の飾り ---
    # 森から続くステージなので、巨大な森と同じ部品（大きなシダ・背の高い草・キノコ・岩・茂み）を、かたまりで置く。
    def flat_enough(x, z, y):
        return all(abs(ground(x + dx, z + dz) - y) < 70 for dx, dz in ((90, 0), (-90, 0), (0, 90), (0, -90)))

    def cluster(x, y, z, scale, role):
        r = rng.random()
        if r < 0.15:
            name = rng.choice(boulder_names); h = rng.uniform(140, 320) * scale
            add(name, x, y - h * 0.25, z, h, role + '_rock')
        elif r < 0.52:
            add('Fern_1', x, y - 5, z, rng.uniform(260, 480) * scale, role + '_fern')
        elif r < 0.72:
            add('Grass_Common_Tall', x, y, z, rng.uniform(200, 420) * scale, role + '_grass')
        elif r < 0.86:
            add(rng.choice(['Bush_Common', 'Bush_Common_Flowers']), x, y - 10, z, rng.uniform(160, 280) * scale, role + '_bush')
        else:
            add('Mushroom_Common', x, y, z, rng.uniform(140, 320) * scale, role + '_mushroom')
        # まわりの小さな草花
        for _ in range(2):
            a = rng.uniform(0, math.tau); rr = rng.uniform(120, 300) * scale
            px, pz = x + math.cos(a) * rr, z + math.sin(a) * rr
            k = rng.random()
            sub = 'Grass_Common_Short' if k < 0.35 else 'Clover_1' if k < 0.6 else 'Flower_3_Group' if k < 0.8 else 'Plant_7'
            add(sub, px, ground(px, pz) - 3, pz, rng.uniform(60, 130) * scale, role + '_small')

    low_count = 0; high_count = 0; tries = 0
    while (low_count < 230 or high_count < 150) and tries < 80000:
        tries += 1
        x = rng.uniform(GRID_X[0] + 200, GRID_X[1] - 200); z = rng.uniform(GRID_Z[0] + 200, GRID_Z[1] - 200)
        dd = nearest_floor(x, z)
        if dd < 300 or dd > 3200 or near_structure(x, z, 150) or near_important(x, z, 300):
            continue
        y = ground(x, z)
        _, fh = walk_info(np.array([x]), np.array([z]))
        fh = float(fh[0])
        if y < fh - 250 and low_count < 230:
            if not flat_enough(x, z, y):
                continue
            cluster(x, y, z, 1.0, 'low')
            low_count += 1
        elif y > fh + 250 and high_count < 150 and dd < 2600:
            if not flat_enough(x, z, y):
                continue
            cluster(x, y, z, 0.8, 'high')
            high_count += 1

    # --- カメラの邪魔にならないかの確認 ---
    # 候補ごとの三角形を作り、歩ける場所（150ごと）から見たカメラ→鳥の線に当たる候補は外す。
    cand_tris = []
    for ci, (name, x, y, z, h, ang, role, solid) in enumerate(candidates):
        parts = props[name].transformed((x, y, z), h, ang)
        cand_tris.append(np.concatenate([pos[tri] for _, pos, _, tri in parts]))
    owner = np.concatenate([np.full(len(t), i) for i, t in enumerate(cand_tris)])
    T = np.concatenate(cand_tris)
    V0 = T[:, 0]; E1 = T[:, 1] - V0; E2 = T[:, 2] - V0; MN = T.min(1); MX = T.max(1)

    def hits(a, b2):
        dvec = b2 - a; L = np.linalg.norm(dvec); lo = np.minimum(a, b2) - 1; hi = np.maximum(a, b2) + 1
        sel = np.nonzero(np.all((MX >= lo) & (MN <= hi), axis=1))[0]
        if not len(sel):
            return sel
        v0 = V0[sel]; e1 = E1[sel]; e2 = E2[sel]
        p = np.cross(dvec, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = a - v0
        uu = (tv * p).sum(1) * inv; q = np.cross(tv, e1); vv = (q * dvec).sum(1) * inv; tt = (e2 * q).sum(1) * inv
        return sel[ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 0) & (tt < 1 - 30 / L)]

    samples = walk_samples()
    blocked = set()
    for p in samples:
        eye, _ = eye_for(p)
        for dp in ([0, 40, 0], [0, 90, 0], [45, 60, 0], [-45, 60, 0], [0, 60, 45], [0, 60, -45]):
            for ti in hits(eye, p + dp):
                blocked.add(int(owner[ti]))
    kept = [c for i, c in enumerate(candidates) if i not in blocked]

    forest = {}
    placements = []
    # 飾りの岩は、地形のモデル（崖の岩と同じ材質）に入れる。
    # 木と同じモデルに入れると、ゲームの中で白とオレンジのまだらに見えたため（崖の岩は正しく見える）。
    deco_rocks = MeshBuilder()
    for name, x, y, z, h, ang, role, solid in kept:
        if name.startswith('Rock_Medium'):
            for texture, pos, uv, tri in props[name].transformed((x, y, z), h, ang):
                deco_rocks.add(pos, uv, tri)
            placements.append(dict(asset=name, position=[round(x, 1), round(y, 1), round(z, 1)], height=round(h, 1), role=role))
            continue
        # 木や草花は、1本まるごと、立っている位置のタイルに入れる（途中で切ると陰影に継ぎ目が出る）
        key = tile_key(x, z)
        for texture, pos, uv, tri in props[name].transformed((x, y, z), h, ang):
            forest.setdefault((key, texture), MeshBuilder()).add(pos, uv, tri)
        placements.append(dict(asset=name, position=[round(x, 1), round(y, 1), round(z, 1)], height=round(h, 1), role=role))
        if solid:
            collision.add(*box_mesh(x - 25, y - 20, z - 25, x + 25, y + h * 0.45, z + 25, (0.5, 0.5)))

    # --- 書き出し ---
    report = dict(candidates=len(candidates), removed_for_camera=len(blocked), samples=len(samples),
                  removed_roles=dict(Counter(candidates[i][6] for i in blocked)))
    t_pos, t_uv, t_tri = terrain
    # 地形は別のファイルにして、エンジンに法線をなめらかにならしてもらう（flat_shading=False）。
    # 角ばった陰影が消えて、崖のガタガタ感が減る。建物は角をはっきりさせたいので、別のファイルのまま。
    # 地形は1つのファイル。エンジンに法線をなめらかにならしてもらう（flat_shading=False）。
    # 分けるとタイルの境目で陰影に継ぎ目が出るので分けない。
    # 崖の岩と飾りの岩をひとまとめにする（同じテクスチャの1つの部品）
    d_pos, d_uv, d_tri = deco_rocks.arrays()
    r_pos, r_uv, r_tri = rock_mesh
    def merge(*meshes):
        ps, us, ts, n = [], [], [], 0
        for p, u, t in meshes:
            ps.append(p); us.append(u); ts.append(t + n); n += len(p)
        return np.concatenate(ps), np.concatenate(us), np.concatenate(ts)
    all_rock = merge((r_pos, r_uv, r_tri), (d_pos, d_uv, d_tri), mesa_rock)
    all_grass = merge((t_pos, t_uv, t_tri), mesa_grass)
    report['terrain'] = export_tkm(output / 'DiscoveryStageTerrain.tkm',
                                   [('TerrainSurface.dds', *all_grass), ('Q_Rocks.dds', *all_rock)], flat_shading=False)
    # 建物・段・橋は1つのファイル（ゲーム側でレイトレーシングに登録し、陰影・映り込みに使う）。
    report['render'] = export_tkm(output / 'DiscoveryStage.tkm',
                                  [(texture, *structures.meshes[texture].arrays()) for texture in sorted(structures.meshes)],
                                  flat_shading=True)
    # 木や草花は数が多いので、横・奥TILE_SIZEごとの「タイル」に分けて書き出す（ゲーム側でレイトレに登録しない）。
    # エンジンはモデル1つ単位で「画面に入っているか」を調べるので、分けると映らない部分を描かずに済む。
    cells = {}
    for (key, texture) in sorted(forest):
        cells.setdefault(key, []).append((texture, *forest[(key, texture)].arrays()))
    report['tiles'] = {'Props': []}
    for k, key in enumerate(sorted(cells, key=lambda q: (q[1], q[0]))):
        gs = cells[key]
        allp = np.concatenate([g[1] for g in gs])
        bounds = (float(allp[:, 0].min()), float(allp[:, 0].max()), float(allp[:, 2].min()), float(allp[:, 2].max()))
        info = export_tkm(output / f'DiscoveryStageProps_{k}.tkm', gs, flat_shading=True)
        report['tiles']['Props'].append(dict(bounds=bounds, vertices=info['vertices']))
    for name in sorted(structures.meshes):
        src_png, size = bs.BUILD_TEXTURES[name]
        bs.prepare_texture(Path(building_source) / 'tex' / src_png, output / name.replace('.png', '.dds'), size)
    used = sorted({texture for _, texture in forest} | {'Q_Rocks.png'})
    for name in used:
        src_png, size, recolor = bs.QUAT_TEXTURES[name]
        bs.prepare_texture(source / 'Textures' / src_png, output / name.replace('.png', '.dds'), size, recolor)
    c_pos, c_uv, c_tri = collision.arrays()
    report['collision'] = export_tkm(output / 'DiscoveryStageCollision.tkm', [('DiscoveryPalette.dds', c_pos, c_uv, c_tri)])
    bs.write_dds(output / 'TerrainSurface.dds', 256, 4, bs.terrain_texture_rows())
    # 飾りの岩・台の側面の岩も、苔の模様なしの単色にする
    # 4x4の小さな画像だとゲームの起動時に DirectX の例外が出たので、元の岩のテクスチャと同じ形式
    # （256x256・ミップマップ付き）にする
    from PIL import Image
    bs.write_dds_mips(output / 'Q_Rocks.dds', Image.new('RGBA', (256, 256), ROCK_FLAT))
    bs.write_dds(output / 'DiscoveryPalette.dds', 16, 16, bs.palette_rows())

    # 読み直して、空の部品がないこと・インデックスが範囲内であることを確かめる
    for f in sorted(output.glob('*.tkm')):
        for texs, verts, ids in read_tkm(f):
            assert len(ids) > 0, f'{f.name}に空の部品がある'
            assert ids.min() >= 0 and ids.max() < len(verts), f'{f.name}の番号が範囲外'
    report['placements'] = len(placements)
    layout = dict(floors=FLOORS, terraces=TERRACES, ledges=LEDGES, gorge=GORGE, bridge=BRIDGE, tower=TOWER,
                  tower_platforms=TOWER_PLATFORMS, tower_bridge=TOWER_BRIDGE, battles=BATTLES,
                  return_points=RETURN_POINTS, goal=GOAL, cameras=CAMERAS, placements=placements, report=report,
                  breakable_rocks=BREAKABLE_ROCKS, fall_boxes=FALL_BOXES, houses=HOUSES)
    (output / 'DiscoveryStageLayout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


TILE_SIZE = 4000.0


def in_mesa(m, x, z):
    if m['kind'] == 'cyl':
        return math.hypot(x - m['center'][0], z - m['center'][1]) <= m['r']
    x0, x1, z0, z1 = m['box']
    return x0 <= x <= x1 and z0 <= z <= z1


def mesa_outline(m, seg=32):
    """台の外形（上から見た多角形の頂点、反時計回り）。
    2026/12/14：円は32角形に（なめらかに）、四角は角を半径80で丸める（直角の角が作り物っぽいため）。"""
    if m['kind'] == 'cyl':
        cx, cz = m['center']
        return [(cx + m['r'] * math.cos(2 * math.pi * k / seg), cz + m['r'] * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    x0, x1, z0, z1 = m['box']
    rc = 80.0
    pts = []
    for (ccx, ccz, a0) in ((x0 + rc, z0 + rc, 180), (x1 - rc, z0 + rc, 270), (x1 - rc, z1 - rc, 0), (x0 + rc, z1 - rc, 90)):
        for j in range(7):
            a = math.radians(a0 + 90 * j / 6)
            pts.append((ccx + rc * math.cos(a), ccz + rc * math.sin(a)))
    return pts


def build_mesas(collision):
    """森の谷の台。見た目は地形と同じ草（上面）と岩（側面）。当たり判定は上面と側面。
    2026/12/14：上面のへりを丸める（半径 FILLET の四分円を5段）。丸めは外側へふくらむので、歩ける上面の広さは変わらない。
    戻り値：(草の部品, 岩の部品) それぞれ (頂点, UV, 三角形)。"""
    grass = MeshBuilder(); rock = MeshBuilder()
    for m in MESAS:
        poly = mesa_outline(m)
        top = m['top']; base = H_VALLEY - 80.0
        n = len(poly)
        cx = sum(p[0] for p in poly) / n; cz = sum(p[1] for p in poly) / n
        # 当たり判定：上面と、まっすぐな側面（今までどおり）
        pos = [(cx, top, cz)] + [(px, top, pz) for px, pz in poly]
        tris = [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)]
        collision.add(pos, [(0.5, 0.5)] * len(pos), tris)
        for k in range(n):
            (ax, az), (bx, bz) = poly[k], poly[(k + 1) % n]
            quad = [(ax, base, az), (bx, base, bz), (bx, top, bz), (ax, top, az)]
            collision.add(quad, [(0.5, 0.5)] * 4, [(0, 2, 1), (0, 3, 2), (0, 1, 2), (0, 2, 3)])
        # 頂点ごとの外向きの向き（両どなりの辺の外向きの平均）
        outs = []
        for k in range(n):
            (px0, pz0), (px1, pz1), (px2, pz2) = poly[k - 1], poly[k], poly[(k + 1) % n]
            e1 = (pz1 - pz0, -(px1 - px0)); e2 = (pz2 - pz1, -(px2 - px1))   # 反時計回りの辺の外向き（右側）
            l1 = math.hypot(*e1) or 1; l2 = math.hypot(*e2) or 1
            ox, oz = e1[0] / l1 + e2[0] / l2, e1[1] / l1 + e2[1] / l2
            lo = math.hypot(ox, oz) or 1
            ox, oz = ox / lo, oz / lo
            # 向きが中心から外になるようにそろえる
            if (px1 - cx) * ox + (pz1 - cz) * oz < 0: ox, oz = -ox, -oz
            outs.append((ox, oz))
        fil = min(35.0, (top - base) / 3.0)
        rings = 5
        # 見た目：上面の扇形と丸めたへりを、頂点を共有して1つにする（陰影がなめらかにつながる）
        vpos = [(cx, top, cz)]; vuv = [(0.002, 0.125)]
        for i in range(rings + 1):
            ang = (math.pi / 2) * i / rings
            o = fil * math.sin(ang); dy = fil * (1 - math.cos(ang))
            u = 0.002 if i <= 2 else min(0.998, 0.35 + 0.65 * (i - 2) / (rings - 2))   # 上半分は草、下は岩の色へ
            for k in range(n):
                vpos.append((poly[k][0] + outs[k][0] * o, top - dy, poly[k][1] + outs[k][1] * o)); vuv.append((u, 0.125))
        idx = lambda i, k: 1 + i * n + (k % n)
        vt = [(0, idx(0, k + 1), idx(0, k)) for k in range(n)]
        for i in range(rings):
            for k in range(n):
                ai, bi, ao, bo = idx(i, k), idx(i, k + 1), idx(i + 1, k), idx(i + 1, k + 1)
                vt += [(ao, bi, bo), (ao, ai, bi)]
        grass.add(vpos, vuv, vt)
        # 側面：丸めたへりの下から、谷の床の下まで。岩（単色）
        wtop = top - fil
        ring = [(poly[k][0] + outs[k][0] * fil, poly[k][1] + outs[k][1] * fil) for k in range(n)]
        for k in range(n):
            (ax, az), (bx, bz) = ring[k], ring[(k + 1) % n]
            L = math.hypot(bx - ax, bz - az)
            u0 = (ax + az) / 420.0
            quad = [(ax, base, az), (bx, base, bz), (bx, wtop, bz), (ax, wtop, az)]
            uv = [(u0, -base / 420.0), (u0 + L / 420.0, -base / 420.0), (u0 + L / 420.0, -wtop / 420.0), (u0, -wtop / 420.0)]
            rock.add(quad, uv, [(0, 2, 1), (0, 3, 2)])
    return grass.arrays(), rock.arrays()


def split_tiles(groups):
    """メッシュの組（テクスチャ, 頂点, UV, 三角形）を、三角形の中心がどのタイルにあるかで分ける。
    戻り値：{タイルの番号(横, 奥): そのタイルの組の一覧}。空のタイルは作らない。"""
    cells = {}
    for texture, pos, uv, tri in groups:
        if len(tri) == 0:
            continue
        c = pos[tri].mean(axis=1)
        ix = np.floor((c[:, 0] - GRID_X[0]) / TILE_SIZE).astype(int)
        iz = np.floor((c[:, 2] - GRID_Z[0]) / TILE_SIZE).astype(int)
        for key in set(zip(ix.tolist(), iz.tolist())):
            sel = tri[(ix == key[0]) & (iz == key[1])]
            used_v = np.unique(sel)
            remap = np.full(len(pos), -1, dtype=np.int64); remap[used_v] = np.arange(len(used_v))
            cells.setdefault(key, []).append((texture, pos[used_v], uv[used_v], remap[sel]))
    return cells


def tile_key(x, z):
    """位置(x, z)が入るタイルの番号(横, 奥)。split_tilesと同じ区切り方。"""
    return (int(np.floor((x - GRID_X[0]) / TILE_SIZE)), int(np.floor((z - GRID_Z[0]) / TILE_SIZE)))


def walk_samples(step=150.0):
    """歩ける場所（床・段・足場・橋の上）を一定間隔で並べる。カメラの確認に使う。"""
    xs = np.arange(GRID_X[0], GRID_X[1], step); zs = np.arange(GRID_Z[0], GRID_Z[1], step)
    gx, gz = np.meshgrid(xs, zs)
    d, fy = walk_info_big(gx, gz)
    ok = (d <= -40) & ~((gx > GORGE['x0']) & (gx < GORGE['x1']) & (gz > GORGE['z0']) & (gz < GORGE['z1']))
    pts = []
    for x, z, y in zip(gx[ok], gz[ok], fy[ok]):
        y = float(y)
        for x0, x1, z0, z1, top, kind in TERRACES:
            if x0 <= x <= x1 and z0 <= z <= z1:
                y = max(y, top)
        for l in LEDGES:
            x0, x1, z0, z1 = l['box']
            if x0 <= x <= x1 and z0 <= z <= z1:
                y = max(y, l['top'])
        for m in MESAS:
            if in_mesa(m, x, z):
                y = max(y, m['top'])
        pts.append(np.array([x, y, z]))
    for z in np.arange(STREAM['z0'], STREAM['z1'], step):
        pts.append(np.array([0.0, H_VALLEY, z]))
    for z in np.arange(BRIDGE['z0'], BRIDGE['z1'], step):
        pts.append(np.array([BRIDGE['x'], BRIDGE['top'], z]))
    for z in np.arange(TOWER_BRIDGE['z0'], TOWER_BRIDGE['z1'], step):
        pts.append(np.array([TOWER_BRIDGE['x'], TOWER_BRIDGE['top'], z]))
    for a, b, c, d, h in TOWER_PLATFORMS:
        pts.append(np.array([(a + b) / 2, h, (c + d) / 2]))
    return pts


if __name__ == '__main__':
    rep = build(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    print(json.dumps(rep, indent=1, ensure_ascii=False))
