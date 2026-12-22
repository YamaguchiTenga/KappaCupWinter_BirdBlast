# 風見の丘の最後「崖登り」（カービィのディスカバリーの崖登りを参考に作り直したもの）。
# 段になった岩の柱（上面は草、縁は土、側面は灰色の岩の層）を、少しずつ高くなるように並べ、
# 左右に曲がりながら奥へ登っていく。途中に谷（すき間）があり、1か所は木の板の橋で渡る。
# 柱の上には Quaternius の小物（岩・茂み・シダ・花・キノコ・木箱）、縁からはツタが垂れる。
# 登りきった頂上の奥に木のトンネル（ワープの入口。モデルは Warp/WarpTunnel.tkm）がある。
# 座標はワールド座標そのまま（ゲームでは原点に置く）。カメラは手前（Zの負）から見下ろす。
import sys, math, random
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/work/stage')
import build_stage as bs  # noqa: E402
from build_stage import MeshBuilder, MultiProp, box_mesh, export_tkm, write_dds_mips  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'out'
OUT.mkdir(parents=True, exist_ok=True)
QUAT = Path('/home/claude/work/quat'); VILLAGE = Path('/home/claude/work/build2/obj')
rng = random.Random(33)

# ---------------------------------------------------------------- 色の表（ClimbPalette.dds。4×4マス）
# 0〜2：草の緑　3：縁の土　4〜9：岩の層（灰色・土色・苔）　10：谷底の暗い色
COLORS = [(104, 150, 56), (96, 140, 52), (112, 158, 62),          # 草（風見の丘と同じ緑）
          (132, 104, 70),                                          # 縁の土
          (134, 130, 118), (122, 118, 108), (148, 143, 130),       # 岩（風見の丘と同じ灰色）
          (118, 100, 80), (100, 112, 78), (108, 106, 100),         # 土色の層・苔の層・暗い岩
          (40, 44, 38)]
def cell(i):
    return ((i % 4 + 0.5) / 4, (i // 4 + 0.5) / 4)
pal = Image.new('RGBA', (256, 256), (0, 0, 0, 255))
for i, c in enumerate(COLORS):
    pal.paste(c + (255,), ((i % 4) * 64, (i // 4) * 64, (i % 4) * 64 + 64, (i // 4) * 64 + 64))
pal.save(OUT / 'ClimbPalette.png'); write_dds_mips(OUT / 'ClimbPalette.dds', pal)

BOTTOM_Y = -1200.0
# 岩の層（すべての柱で高さをそろえる。カービィの地層のように、横にそろった縞に見せる）
bands = []
y = 3000.0; k = 0
while y > BOTTOM_Y:
    h = rng.uniform(55, 150)
    bands.append((y, max(BOTTOM_Y, y - h), [4, 5, 6, 7, 4, 9, 8, 5, 6][k % 9]))
    y -= h; k += 1

terrain = MeshBuilder()
SEG = 40

def outline(rx, rz, seed, rough=0.09):
    """ごつごつした輪郭。角の丸い四角に、低い周波数のでこぼこと、ところどころの角（面取り）を足す。"""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    pts = []
    for i in range(SEG):
        a = 2 * math.pi * i / SEG; c, s = math.cos(a), math.sin(a)
        rad = (abs(c / rx) ** 3.2 + abs(s / rz) ** 3.2) ** (-1 / 3.2)
        rad *= 1 + rough * (0.6 * math.sin(2 * a + ph[0]) + 0.5 * math.sin(3 * a + ph[1]) + 0.3 * math.sin(5 * a + ph[2]))
        pts.append((c * rad, s * rad))
    pts = np.array(pts)
    # 面取り：いくつかの点を、となりの点を結ぶ線へ寄せて平らな辺を作る（ごつごつした岩らしさ）
    for i in range(0, SEG, r.choice([4, 5])):
        j0, j1 = (i - 1) % SEG, (i + 1) % SEG
        pts[i] = (pts[j0] + pts[j1]) / 2 * 0.97 + pts[i] * 0.03
    return pts

def strip(ra, rb, ua, ub):
    n = len(ra); pos = np.concatenate([ra, rb]); uvs = np.array([ua] * n + [ub] * n)
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [(i, n + j, n + i), (i, j, n + j)]   # 外向きが表
    terrain.add(pos, uvs, tris)

def pillar(cx, cz, rx, rz, top, seed, bottom=BOTTOM_Y):
    """段になった岩の柱。上面は草、縁は土の段（少し外へ張り出す）、側面は層ごとに少し出っ張りを変えた岩。"""
    base = outline(rx, rz, seed)
    r = random.Random(seed * 5 + 3)
    def ring(f, yy, jitter=0.0):
        pts = base * f
        if jitter:
            pts = pts * (1 + np.array([r.uniform(-jitter, jitter) for _ in range(SEG)]))[:, None]
        return np.column_stack([cx + pts[:, 0], np.full(len(pts), yy), cz + pts[:, 1]])
    grass = cell(r.randrange(3)); soil = cell(3)
    rim = ring(0.94, top)
    terrain.add(np.vstack([[cx, top, cz], rim]), np.array([grass] * (SEG + 1)),
                [(0, 1 + (i + 1) % SEG, 1 + i) for i in range(SEG)])
    # 縁：草の端 → 土の縁（少し外へ張り出して、厚みのある「ふち」に見せる）
    lip_top = ring(1.0, top - 6); lip_out = ring(1.04, top - 18); lip_bot = ring(1.01, top - 34)
    strip(rim, lip_top, grass, soil)
    strip(lip_top, lip_out, soil, soil)
    strip(lip_out, lip_bot, soil, soil)
    prev = lip_bot; prev_uv = soil
    for (y0, y1, ci) in bands:
        a = min(y0, top - 34); b = max(y1, bottom)
        if b >= a: continue
        bulge = 1.0 + r.uniform(-0.05, 0.03)
        up = ring(bulge, a); lo = ring(bulge, b + (1.5 if b > bottom else 0.0))
        strip(prev, up, cell(9), cell(9))           # 層の境目の段差（暗い岩）
        strip(up, lo, cell(ci), cell(ci))
        prev = lo; prev_uv = cell(ci)
        if b <= bottom: break
    return dict(cx=cx, cz=cz, rx=rx, rz=rz, top=top, base=base)

# ---------------------------------------------------------------- 道すじ（柱の並び）
# (中心X, 中心Z, 横の半分, 奥の半分, 上面の高さ)。1段 85 ずつ高くなる（ジャンプの高さは約120）。
STEP = 85.0
H0 = 1020.0
PATH = [
    (10760, 52450, 330, 330, H0),               # S1 登り口（空の庭のふちに重ねる。空の庭の見えない壁は、この前だけ消してある）
    (10250, 52700, 250, 200, H0 + STEP * 1),    # S2 左へ
    (9760, 52830, 240, 210, H0 + STEP * 2),     # S3
    (9300, 53000, 260, 220, H0 + STEP * 3),     # S4 ここから木の橋で右の柱へ渡る
    (10450, 53150, 270, 230, H0 + STEP * 4),    # S6 橋を渡った先
    (10930, 53330, 230, 210, H0 + STEP * 5),    # S7 右へ
    (11280, 53560, 240, 250, H0 + STEP * 6),    # S8 奥へ曲がる
    (10880, 53780, 260, 200, H0 + STEP * 7),    # S9 左へ折り返す
    (10380, 53860, 240, 210, H0 + STEP * 8),    # S10
    (9880, 53960, 260, 200, H0 + STEP * 9),     # S11
    (9380, 54060, 240, 230, H0 + STEP * 10),    # S12
    (9080, 54300, 230, 210, H0 + STEP * 11),    # S13 奥へ曲がる
    (9480, 54470, 280, 220, H0 + STEP * 12),    # S14 右へ
    (10250, 54640, 760, 330, H0 + STEP * 13),   # 頂上（木のトンネルがある）
]
pillars = [pillar(cx, cz, rx, rz, top, 600 + i) for i, (cx, cz, rx, rz, top) in enumerate(PATH)]

# 背景の崖（奥と左右。高く、道を囲む）
BACKDROP = [
    (10000, 55250, 2300, 400, 2900.0),   # 奥の高い崖（頂上の後ろ）
    (7900, 54000, 600, 1400, 2500.0),    # 左の崖
    (12300, 53900, 520, 1300, 2350.0),   # 右の崖
    (8500, 53050, 380, 330, 1500.0),     # 左手前の低い柱（谷の中）
    (11800, 52850, 360, 300, 1250.0),    # 右手前の低い柱
    (10100, 53600, 300, 220, 1000.0),    # 道の下の谷に立つ柱（遠くに見える）
]
for i, (cx, cz, rx, rz, top) in enumerate(BACKDROP):
    pillar(cx, cz, rx, rz, top, 800 + i)
# 谷底（暗い色。霧で見えにくくなる）
terrain.add(*box_mesh(7000, BOTTOM_Y - 40, 52300, 13000, BOTTOM_Y, 55700, cell(10)))

# ---------------------------------------------------------------- 小物（Quaternius）
props = {}
def prop(name, src, mapping, double_sided=True):
    if name not in props:
        props[name] = MultiProp(src / (name + '.obj'), mapping, double_sided=double_sided)
    return props[name]
NATURE = {n: bs.QUAT_PROPS[n] for n in ['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3', 'Bush_Common', 'Fern_1',
                                        'Flower_3_Group', 'Grass_Common_Short', 'Mushroom_Common', 'Clover_1']}
deco = {}
def put(name, x, y, z, h, ang, src=QUAT, mapping=None, scale=None):
    p = prop(name, src, mapping if mapping is not None else NATURE[name], double_sided=('Rock' not in name))
    for tex, pos, uv, tri in p.transformed((x, y, z), h, ang, scale):
        deco.setdefault(tex, MeshBuilder()).add(pos, uv, tri)

def edge_point(pl, angle, inset):
    """柱の上面の、ある向きの縁から inset だけ内側の点。"""
    i = int(round(angle / (2 * math.pi) * SEG)) % SEG
    v = pl['base'][i] * (0.94 - inset)
    return pl['cx'] + v[0], pl['cz'] + v[1]

BUILD = bs.BUILD_MATERIALS
for n, pl in enumerate(pillars[:-1]):
    r = random.Random(900 + n)
    # 奥側（Zの正）の縁に、岩・茂み・シダなどを2〜3個（道の真ん中と手前はあける）
    for _ in range(r.randint(2, 3)):
        a = r.uniform(0.25, 0.75) * math.pi        # 奥側の半周
        x, z = edge_point(pl, a, r.uniform(0.05, 0.18))
        kind = r.choice(['Rock_Medium_1', 'Rock_Medium_2', 'Bush_Common', 'Fern_1', 'Grass_Common_Short', 'Mushroom_Common'])
        h = {'Rock_Medium_1': (60, 110), 'Rock_Medium_2': (60, 100), 'Bush_Common': (70, 120), 'Fern_1': (60, 100),
             'Grass_Common_Short': (35, 55), 'Mushroom_Common': (40, 70)}[kind]
        prop_height = r.uniform(*h)
        prop_angle = r.uniform(0, 6.28)
        # ゲート直前の足場では、通り道と重なる判定なしの岩を置かない。
        # 乱数は先に消費し、ほかの小物の位置・大きさ・向きを変えない。
        if n == len(pillars) - 2 and kind.startswith('Rock_'):
            continue
        put(kind, x, pl['top'] - 4, z, prop_height, prop_angle)
    # 花かクローバーを1つ
    a = r.uniform(0, 2 * math.pi); x, z = edge_point(pl, a, r.uniform(0.25, 0.45))
    put(r.choice(['Flower_3_Group', 'Clover_1']), x, pl['top'] - 2, z, r.uniform(30, 45), r.uniform(0, 6.28))
    # 手前の縁から垂れるツタ（2本に1本の柱）
    if n % 2 == 0:
        a = r.uniform(1.3, 1.7) * math.pi          # 手前側
        x, z = edge_point(pl, a, -0.02)
        put('Prop_Vine4', x, pl['top'] - 230, z, 230, r.uniform(-0.3, 0.3) + math.pi, src=VILLAGE, mapping=BUILD)
    # 木箱（カービィの「×」のブロックの代わり。風見の丘の村と同じ木箱）を、ときどき縁に
    if n in (2, 6, 10):
        a = r.uniform(0.0, 0.3) * math.pi
        x, z = edge_point(pl, a, 0.12)
        put('Prop_Crate', x, pl['top'] - 2, z, 95, r.uniform(-0.2, 0.2), src=VILLAGE, mapping=BUILD)
# 頂上：トンネルのまわりに茂みと岩
top = pillars[-1]
for x, z, kind, h in [(9650, 54750, 'Bush_Common', 150), (10850, 54760, 'Bush_Common', 140), (9500, 54550, 'Rock_Medium_2', 120),
                      (11000, 54500, 'Rock_Medium_1', 110), (10600, 54450, 'Fern_1', 90), (9900, 54420, 'Grass_Common_Short', 50)]:
    prop_angle = rng.uniform(0, 6.28)
    # 左側から頂上へ入る場所を塞ぐ飾りの岩は、見た目ごと取り除く。
    if x == 9500 and z == 54550 and kind == 'Rock_Medium_2':
        continue
    put(kind, x, top['top'] - 4, z, h, prop_angle)

# ---------------------------------------------------------------- 木の橋（S4 → S6。谷をまたぐ板と、真ん中の柱）
bridge = MeshBuilder(); bcol = MeshBuilder()
sb = bs.StructureBuilder(VILLAGE)
BX0, BX1, BZ, BW = 9480.0, 10260.0, 53080.0, 170.0
btop = H0 + STEP * 3
sb.tiles('Floor_WoodDark', BX0, BX1, BZ - BW / 2, BZ + BW / 2, btop, tile=130.0, thickness=22.0)
mid = (BX0 + BX1) / 2
sb.put('Prop_Support', (mid - 30, BOTTOM_Y, BZ - 30, mid + 30, btop - 22, BZ + 30), 0)       # 谷底からの柱
sb.put('Prop_Support', (BX0 + 60 - 14, btop - 22 - 260, BZ - 14, BX0 + 60 + 14, btop - 22, BZ + 14), 0)
bcol.add(*box_mesh(BX0, btop - 22, BZ - BW / 2, BX1, btop, BZ + BW / 2, cell(10)))

# ---------------------------------------------------------------- 書き出し
groups = [('ClimbPalette.dds', *terrain.arrays())]
prop_groups = [(t, *m.arrays()) for t, m in sorted(deco.items())] + [(t, *m.arrays()) for t, m in sorted(sb.meshes.items())]
# 地形はなめらかな陰影、小物は面ごとの陰影（風見の丘と同じ）にしたいので、ファイルを分ける。
info = export_tkm(OUT / 'HillClimb.tkm', groups, flat_shading=False)
info_p = export_tkm(OUT / 'HillClimbProps.tkm', prop_groups, flat_shading=True)
print('props', info_p)
groups = groups + prop_groups
tp, tu, tt = terrain.arrays()
col = MeshBuilder(); col.add(tp, tu, tt); col.add(*bcol.arrays())
export_tkm(OUT / 'HillClimbCollision.tkm', [('ClimbPalette.dds', *col.arrays())])
import pickle; pickle.dump(groups, open(OUT / 'groups.pkl', 'wb'))
print(info, sorted(t for t, *_ in groups))
