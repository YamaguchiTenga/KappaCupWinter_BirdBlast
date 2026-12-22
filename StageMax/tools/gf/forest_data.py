"""AI制作：巨大な森（地上の部分：エリア1〜7）の戦闘・戻る地点・落下範囲・カメラを JSON にする。
風見の丘とつなげた Stage.cpp は、stage/emit_combined.py がこの JSON と風見の丘のデータから作る。"""
import json, numpy as np
import design as d, terrain
from geo import World, Inst, all_hits
def log_at(tops, z):
    k = int(np.argmin([abs(t[0] - z) for t in tops])); zz, cx, top = tops[k][:3]; return (cx, top, zz)
L2 = d.LOG2_TOPS
MU, PL, BAT, AR = 'Mushroom', 'Plant', 'Bat', 'GoblinArcher'
RETURN = [
    ((0, 0, -300), '森1 草むらの入り口'), ((0, 0, 3000), '森1 なかほど'), ((0, 0, 6400), '森1 奥（倒木の手前）'),
    (log_at(L2, 7900), '森2 倒木の真ん中'), ((0, 0, 10300), '森3 根っこの広場の入り口'), ((0, 0, 13500), '森4 キノコの段々の下'),
    ((0, 480, 15400), '森4 上の台地'), ((-120, 485, 17420), '森5 2つ目の岩'), ((0, 480, 18600), '森6 大樹の根元の入り口'),
    ((0, 480, 20800), '森7 森の出口の上'), ((0, 0, 23000), '森7 森の出口の下'),
]
FALL = [
    ((-4200, 4200, 7100, 9000, -250), '森2 倒木の下のくぼ地（ふだんは柵で入れない。念のため）'),
    ((-3500, 3500, 16520, 18280, 280), '森5 岩の飛び石の下（台地480より200下）'),
]
MAIN = [
    dict(key='forest_root', name='根っこの広場（森の戦闘1）。左右の平たい石（高さ140）の上にアーチャー', center=(0, 0, 11600), half=(1300, 600, 1250),
         gate=(0, 0, 13150), gw=2600, gyaw=0, spawns=[((-800, 143, 12500), AR), ((800, 143, 12500), AR), ((-500, 3, 11200), MU), ((500, 3, 11300), MU),
                                                      ((0, 3, 11800), MU), ((-300, 3, 12200), MU), ((350, 3, 12150), PL)],
         focus=((0, 1100, 11200), (0, 150, 13400))),
    dict(key='forest_trunk', name='大樹の根元（森の戦闘2）。奥の3つの平たい石（高さ620）の上にアーチャー', center=(0, 480, 19400), half=(1450, 600, 1100),
         gate=(0, 480, 20540), gw=2900, gyaw=0, spawns=[((-950, 623, 19900), AR), ((950, 623, 19900), AR), ((0, 623, 20250), AR), ((-500, 483, 19100), MU),
                                                         ((500, 483, 19300), MU), ((0, 483, 19700), MU), ((400, 483, 18800), PL)],
         focus=((0, 1500, 19000), (0, 300, 21800))),
]
SIDE = [
    dict(name='森1 草むらのなかほど。キノコ3体', center=(0, 0, 3000), half=(900, 600, 700), spawns=[((-300, 3, 2900), MU), ((300, 3, 3100), MU), ((0, 3, 3400), MU)]),
    dict(name='森1 草むらの奥。キノコの群れのまわり', center=(0, 0, 5700), half=(900, 600, 600), spawns=[((-400, 3, 5300), MU), ((450, 3, 5400), MU), ((-150, 3, 5100), MU), ((650, 3, 6100), PL)]),
    dict(name='森2 倒木の橋。コウモリが渡るのをじゃまする', center=(log_at(L2, 7900)[0], 0, 7900), half=(1000, 800, 1400),
         spawns=[((log_at(L2, 7500)[0] - 300, 450, 7500), BAT), ((log_at(L2, 8600)[0] + 300, 450, 8600), BAT)]),
    dict(name='森4 キノコの段々の上の台地。キノコ3体、下に植物', center=(0, 480, 15400), half=(1250, 700, 1500),
         spawns=[((-500, 483, 15500), MU), ((100, 483, 15900), MU), ((0, 483, 16200), MU), ((700, 3, 13600), PL)]),
    dict(name='森5 岩の飛び石。コウモリと、向こう岸のキノコ', center=(0, 480, 17500), half=(1500, 800, 1300),
         spawns=[((-400, 930, 16900), BAT), ((400, 930, 17500), BAT), ((0, 930, 18000), BAT), ((-400, 483, 18500), MU), ((400, 483, 18650), MU)]),
    dict(name='森7 森の出口。下り坂のキノコ', center=(0, 200, 22200), half=(1300, 800, 1200),
         spawns=[((-400, 3, 22900), MU), ((400, 3, 23100), MU), ((0, 300, 21900), MU)]),
]
CAMS = [
    dict(name='森1 草むらの小道', s=(0, 0, -700), e=(0, 0, 6400), yaw=0, pitch=26, dist=1500, tgt=(0, 120, 0), ahead=250),
    dict(name='森2 倒木の橋', s=(0, 0, 6600), e=(300, 0, 10000), yaw=0, pitch=28, dist=1500, tgt=(0, 120, 0), ahead=300),
    dict(name='森3 根っこの広場（戦闘）', s=(0, 0, 10100), e=(0, 0, 13100), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=300),
    dict(name='森4 キノコの段々', s=(0, 0, 13300), e=(0, 480, 16400), yaw=0, pitch=28, dist=1600, tgt=(0, 120, 0), ahead=250),
    dict(name='森5 岩の飛び石', s=(0, 480, 16500), e=(0, 480, 18300), yaw=0, pitch=30, dist=1600, tgt=(0, 120, 0), ahead=300),
    dict(name='森6 大樹の根元（戦闘）', s=(0, 480, 18400), e=(0, 480, 20500), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=250),
    dict(name='森7 森の出口（下り坂）', s=(0, 480, 20600), e=(0, 0, 23500), yaw=0, pitch=28, dist=1600, tgt=(0, 120, 0), ahead=300),
]
# 敵の出る高さ・戻る地点を、実際の面（当たり判定の形）の上にそろえる
_w = World()
for _a, _i in d.INSTS:
    if _i.collide: _w.add_inst(_i)
for _a, _nm, _R, _t in d.LOGS: _w.add_inst(Inst('DeadTree_1', _R, _t), d.LOG_MASK)
for _a, _z0, _z1, _c in d.TERRAIN:
    if _c: _V, _F = terrain.grid(_z0, _z1); _w.add_mesh(_V, _F)
_w.build()
def snap(p, up):
    ys, _ = all_hits(_w.GG, _w.FF, p[0], p[2])
    if len(ys) == 0: return [float(v) for v in p]
    y = float(ys[np.argmin(np.abs(ys - p[1]))])
    return [float(p[0]), y + up, float(p[2])] if abs(y - p[1]) < 350 else [float(v) for v in p]
for b in MAIN + SIDE:
    b['spawns'] = [((snap(p, 3) if t != BAT else [float(v) for v in p]), t) for p, t in b['spawns']]
out = dict(areas=list(range(1, 8)), returns=[(snap(p, 20), c) for p, c in RETURN], falls=FALL, main=MAIN, side=SIDE, cams=CAMS,
           exit_z=d.EXIT_Z1)
json.dump(out, open('forest_data.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('main', len(MAIN), 'side', len(SIDE), 'enemies', sum(len(b['spawns']) for b in MAIN + SIDE), 'returns', len(RETURN))
