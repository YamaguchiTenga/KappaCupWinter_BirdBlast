"""design.py から、巨大な森の Stage.h / Stage.cpp と、カメラの設定（FixedCameraController.cpp に入れる部分）を作る（AI制作）。"""
import numpy as np
import design as d
import pickle

def f(v): return ('%.1ff' % float(v))
def V3(p): return 'Vector3(%s, %s, %s)' % (f(p[0]), f(p[1]), f(p[2]))
def log_at(tops, z):
    k = int(np.argmin([abs(t[0] - z) for t in tops])); zz, cx, top = tops[k][:3]; return (cx, top, zz)

PX, PZ = d.PLAT_C
Y = d.PLAT_Y
GOAL = d.GOAL
SP = pickle.load(open('spiral.pkl', 'rb'))
# 段の上の板の中心（spiral.py の出力と同じ計算）
import spiral
TOPS = []
for k, (x, b, z, yaw) in enumerate(SP):
    tc = spiral.rot(spiral.top_c, yaw) * spiral.S
    TOPS.append((x + tc[0], b + spiral.S, z + tc[1]))
L2 = d.LOG2_TOPS; L8 = d.LOG8_TOPS
b8 = log_at(L8, 24000)
# 木の上の道（x 向きの枝は tops が (x, z, 上面, ...)）
L11 = d.LOG11_TOPS; L12 = d.LOG12_TOPS; L15 = d.LOG15_TOPS
def xlog(tops, k):
    t = tops[k]; return (t[0], t[2], t[1])          # (x, y, z)
SP2 = d.SPIRAL2; TOP2 = d.TOP2
P1 = d.PADS1; P2 = d.PADS2
A4X, A4Z = d.ARENA4; Y4 = d.Y4
NX, NZ = d.NEST; Y5 = d.Y5
PLAT_E = PX + 1466.0           # 戦闘3の広場の東のふち
A4_W = A4X - 1465.0            # 戦闘4の広場の西のふち
B1Z = d.B1_Z; B3Z = d.B3_Z

RETURN = [
    ((0, 0, -300), 'エリア1 草むらの入り口'),
    ((0, 0, 3000), 'エリア1 なかほど'),
    ((0, 0, 6400), 'エリア1 奥（倒木の手前）'),
    (log_at(L2, 7900), 'エリア2 倒木の真ん中'),
    ((0, 0, 10300), 'エリア3 根っこの広場の入り口'),
    ((0, 0, 13500), 'エリア4 キノコの段々の下'),
    ((0, 480, 15400), 'エリア4 上の台地'),
    ((-120, 485, 17420), 'エリア5 2つ目の岩'),
    ((0, 480, 18600), 'エリア6 大樹の根元の入り口'),
    ((0, 480, 20350), 'エリア7 幹の前'),
    (TOPS[2], 'エリア7 3つ目の段の上'),
    (TOPS[4], 'エリア7 いちばん上の段'),
    (b8, 'エリア8 枝の真ん中'),
    ((PX, Y, PZ - 900), 'エリア9 広場の手前'),
    (xlog(L11, len(L11) // 2), 'エリア11 枝1の真ん中'),
    (TOP2, 'エリア11 大樹2の階段のいちばん上'),
    (xlog(L12, len(L12) // 2), 'エリア12 枝2の真ん中'),
    (P1[3], 'エリア13 足場1の4つ目'),
    (P1[7], 'エリア13 足場1のいちばん奥'),
    ((A4X, Y4, A4Z - 900), 'エリア14 戦闘4の広場の手前'),
    (xlog(L15, len(L15) // 2), 'エリア15 枝3の真ん中'),
    (P2[2], 'エリア15 足場2の3つ目'),
    ((NX, Y5, NZ - 900), 'エリア10 鳥の巣の手前'),
]
FALL = [
    ((-4200, 4200, 7100, 9000, -250), 'エリア2 倒木の下のくぼ地（ふだんは柵で入れない。念のため）'),
    ((-3500, 3500, 16520, 18280, 280), 'エリア5 岩の飛び石の下（台地480より200下）'),
    ((-4500, 14000, 24400, 46000, 2300), 'エリア8〜15 木の上の道の下（いちばん低い所2600より300下。下の森には床がない）'),
]
S, MU, PL, BAT, AR = 'Mushroom', 'Mushroom', 'Plant', 'Bat', 'GoblinArcher'
def sp(p, t): return (p, t)
BATTLES = [
    # 主ルート（壁あり）
    dict(name='0：根っこの広場（戦闘1）。左右の平たい石（高さ140）の上にアーチャー', center=(0, 0, 11600), half=(1300, 600, 1250),
         gate=(0, 0, 13150), gw=2600, spawns=[((-800, 143, 12500), AR), ((800, 143, 12500), AR), ((-500, 3, 11200), MU), ((500, 3, 11300), MU),
                                              ((0, 3, 11800), MU), ((-300, 3, 12200), MU), ((350, 3, 12150), PL)], prev=None, main=True),
    dict(name='1：大樹の根元（戦闘2）。奥の3つの平たい石（高さ620）の上にアーチャー', center=(0, 480, 19400), half=(1450, 600, 1100),
         gate=(0, 480, 20540), gw=2900, spawns=[((-950, 623, 19900), AR), ((950, 623, 19900), AR), ((0, 623, 20250), AR), ((-500, 483, 19100), MU),
                                                 ((500, 483, 19300), MU), ((0, 483, 19700), MU), ((400, 483, 18800), PL)], prev=0, main=True),
    dict(name='2：巨大なサルノコシカケの上の広場（戦闘3）。東の枝1への出口に壁', center=(PX, Y, PZ), half=(1300, 700, 1400),
         gate=(PLAT_E + 60, Y, B1Z), gw=800, gyaw=90, spawns=[((PX - 800, Y + 143, PZ + 300), AR), ((PX + 800, Y + 143, PZ + 300), AR),
                                                        ((PX - 400, Y + 3, PZ + 900), AR), ((PX + 400, Y + 3, PZ + 900), AR),
                                                        ((PX - 300, Y + 3, PZ - 300), MU), ((PX + 300, Y + 3, PZ - 200), MU), ((PX, Y + 3, PZ + 200), PL),
                                                        ((PX - 500, Y + 450, PZ), BAT), ((PX + 500, Y + 450, PZ + 100), BAT)], prev=1, main=True),
    dict(name='3：足場1の先のサルノコシカケの広場（戦闘4）。西の枝3への出口に壁', center=(A4X, Y4, A4Z), half=(1300, 700, 1400),
         gate=(A4_W - 60, Y4, B3Z), gw=800, gyaw=90, spawns=[((A4X - 800, Y4 + 143, A4Z + 400), AR), ((A4X + 800, Y4 + 143, A4Z + 400), AR),
                                                        ((A4X, Y4 + 3, A4Z + 900), AR), ((A4X - 400, Y4 + 3, A4Z - 200), MU), ((A4X + 400, Y4 + 3, A4Z), MU),
                                                        ((A4X, Y4 + 3, A4Z + 400), MU), ((A4X + 300, Y4 + 3, A4Z - 600), PL), ((A4X, Y4 + 450, A4Z - 300), BAT)], prev=2, main=True),
    dict(name='4：鳥の巣（最後の戦闘）。入ると足場の側の壁が閉じる', center=(NX, Y5, NZ), half=(1300, 700, 1400),
         gate=(NX, Y5, NZ - 1650), gw=900, gyaw=0, spawns=[((NX - 850, Y5 + 143, NZ + 300), AR), ((NX + 850, Y5 + 143, NZ + 300), AR),
                                                       ((NX - 400, Y5 + 3, NZ + 900), AR), ((NX + 400, Y5 + 3, NZ + 900), AR),
                                                       ((NX - 300, Y5 + 3, NZ - 300), MU), ((NX + 300, Y5 + 3, NZ - 200), MU), ((NX, Y5 + 3, NZ + 200), PL),
                                                       ((NX - 500, Y5 + 450, NZ), BAT), ((NX + 500, Y5 + 450, NZ + 100), BAT), ((NX, Y5 + 450, NZ + 600), BAT)], prev=3, main=True),
    # 寄り道・道中（壁なし）
    dict(name='3：草むらのなかほど。キノコ3体', center=(0, 0, 3000), half=(900, 600, 700), spawns=[((-300, 3, 2900), MU), ((300, 3, 3100), MU), ((0, 3, 3400), MU)]),
    dict(name='4：草むらの奥。キノコの群れのまわり', center=(0, 0, 5700), half=(900, 600, 600), spawns=[((-400, 3, 5300), MU), ((450, 3, 5400), MU), ((-150, 3, 5100), MU), ((650, 3, 6100), PL)]),
    dict(name='5：倒木の橋。コウモリが渡るのをじゃまする', center=(log_at(L2, 7900)[0], 0, 7900), half=(1000, 800, 1400),
         spawns=[((log_at(L2, 7500)[0] - 300, 450, 7500), BAT), ((log_at(L2, 8600)[0] + 300, 450, 8600), BAT)]),
    dict(name='6：キノコの段々の上の台地。キノコ3体、下に植物', center=(0, 480, 15400), half=(1250, 700, 1500),
         spawns=[((-500, 483, 15500), MU), ((100, 483, 15900), MU), ((0, 483, 16200), MU), ((700, 3, 13600), PL)]),
    dict(name='7：岩の飛び石。コウモリと、向こう岸のキノコ', center=(0, 480, 17500), half=(1500, 800, 1300),
         spawns=[((-400, 930, 16900), BAT), ((400, 930, 17500), BAT), ((0, 930, 18000), BAT), ((-400, 483, 18500), MU), ((400, 483, 18650), MU)]),
    dict(name='8：幹のまわり。登る途中をコウモリがじゃまする', center=(900, 1500, 21800), half=(2000, 1500, 1500),
         spawns=[((500, 1400, 20900), BAT), ((1500, 1900, 21400), BAT), ((1900, 2400, 22200), BAT), ((-1200, 483, 21000), PL)]),
    dict(name='9：枝の道。枝の上のキノコと、まわりのコウモリ', center=(b8[0], Y, 24000), half=(900, 800, 1500),
         spawns=[((log_at(L8, 23300)[0] - 400, Y + 450, 23300), BAT), ((log_at(L8, 24800)[0] + 400, Y + 450, 24800), BAT), ((b8[0], Y + 450, 24100), BAT),
                 ((log_at(L8, 23400)[0], log_at(L8, 23400)[1] + 3, 23400), MU), ((log_at(L8, 24100)[0], log_at(L8, 24100)[1] + 3, 24100), MU),
                 ((log_at(L8, 24800)[0], log_at(L8, 24800)[1] + 3, 24800), MU)]),
    dict(name='10：枝1。コウモリ', center=(xlog(L11, len(L11) // 2)[0], Y, B1Z), half=(1400, 800, 900),
         spawns=[((xlog(L11, 3)[0], Y + 450, B1Z - 300), BAT), ((xlog(L11, 10)[0], Y + 450, B1Z + 300), BAT)]),
    dict(name='11：大樹2の階段。登る途中をコウモリがじゃまする', center=(SP2[1][0], SP2[1][1] + 400, SP2[1][2]), half=(1400, 1000, 1200),
         spawns=[((SP2[0][0] + 300, SP2[0][1] + 900, SP2[0][2] - 300), BAT), ((SP2[2][0] - 200, SP2[2][1] + 900, SP2[2][2] - 400), BAT)]),
    dict(name='12：枝2。枝の上のキノコと、まわりのコウモリ', center=(xlog(L12, len(L12) // 2)[0], Y4, xlog(L12, len(L12) // 2)[2]), half=(1400, 800, 900),
         spawns=[((xlog(L12, 4)[0], xlog(L12, 4)[1] + 3, xlog(L12, 4)[2]), MU), ((xlog(L12, 11)[0], xlog(L12, 11)[1] + 3, xlog(L12, 11)[2]), MU),
                 ((xlog(L12, 6)[0], Y4 + 450, xlog(L12, 6)[2] - 300), BAT), ((xlog(L12, 12)[0], Y4 + 450, xlog(L12, 12)[2] + 300), BAT)]),
    dict(name='13：足場1。跳び移る途中をコウモリがじゃまする', center=(P1[3][0], Y4, P1[3][2] + 300), half=(900, 1000, 2800),
         spawns=[((P1[1][0] - 300, Y4 + 450, P1[1][2]), BAT), ((P1[4][0] + 300, Y4 + 450, P1[4][2]), BAT), ((P1[6][0] - 300, Y4 + 450, P1[6][2]), BAT)]),
    dict(name='14：枝3。キノコとコウモリ', center=(xlog(L15, len(L15) // 2)[0], Y4, B3Z), half=(1400, 800, 900),
         spawns=[((xlog(L15, 6)[0], xlog(L15, 6)[1] + 3, xlog(L15, 6)[2]), MU), ((xlog(L15, 3)[0], Y4 + 450, B3Z + 300), BAT), ((xlog(L15, 12)[0], Y4 + 450, B3Z - 300), BAT)]),
    dict(name='15：足場2。コウモリ', center=(P2[2][0], Y4, P2[2][2]), half=(900, 1000, 2000),
         spawns=[((P2[1][0] + 300, Y4 + 450, P2[1][2]), BAT), ((P2[3][0] - 300, Y4 + 450, P2[3][2]), BAT)]),
]
# 足場の高さに合わせる：敵の出る高さ・戻る地点・ゴールを、その場所の実際の面（当たり判定の形）の上にそろえる
from geo import World, Inst, all_hits
import terrain as _tr
_w = World()
for _a, _i in d.INSTS:
    if _i.collide: _w.add_inst(_i)
for _a, _nm, _R, _t in d.LOGS: _w.add_inst(Inst('DeadTree_1', _R, _t), d.LOG_MASK)
for _a, _z0, _z1, _c in d.TERRAIN:
    if _c: _V, _F = _tr.grid(_z0, _z1); _w.add_mesh(_V, _F)
_w.build()
def snap(p, up):
    ys, _ = all_hits(_w.GG, _w.FF, p[0], p[2])
    if len(ys) == 0: return tuple(p)
    y = float(ys[np.argmin(np.abs(ys - p[1]))])
    return (p[0], y + up, p[2]) if abs(y - p[1]) < 250 else tuple(p)
for _b in BATTLES:
    _b['spawns'] = [((snap(p, 3) if t != BAT else p), t) for p, t in _b['spawns']]
RETURN = [(snap(p, 20), c) for p, c in RETURN]
GOAL = snap(GOAL, 0)

FOCUS = [((0, 1100, 11200), (0, 150, 13400)), ((0, 1500, 19000), (0, 700, 21000)),
         ((PX - 600, Y + 1000, PZ - 600), (PLAT_E + 400, Y + 100, B1Z)),
         ((A4X + 600, Y4 + 1000, A4Z - 600), (A4_W - 400, Y4 + 100, B3Z)),
         ((NX, Y5 + 1000, NZ - 900), (GOAL[0], Y5 + 100, GOAL[2]))]
CAMS = [
    # 基本はすべて「プレイヤーを後ろから見る」カメラ（yaw 0 ＝ 奥（z+）を向く）。戦闘の広場だけ少し高く・遠くして全体を見やすくする。
    dict(name='エリア1 草むらの小道', s=(0, 0, -700), e=(0, 0, 6400), yaw=0, pitch=26, dist=1500, tgt=(0, 120, 0), ahead=250),
    dict(name='エリア2 倒木の橋', s=(0, 0, 6600), e=(300, 0, 10000), yaw=0, pitch=28, dist=1500, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア3 根っこの広場（戦闘1）', s=(0, 0, 10100), e=(0, 0, 13100), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア4 キノコの段々', s=(0, 0, 13300), e=(0, 480, 16400), yaw=0, pitch=28, dist=1600, tgt=(0, 120, 0), ahead=250),
    dict(name='エリア5 岩の飛び石', s=(0, 480, 16500), e=(0, 480, 18300), yaw=0, pitch=30, dist=1600, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア6 大樹の根元（戦闘2）', s=(0, 480, 18400), e=(0, 480, 20500), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=250),
    dict(name='エリア7 幹のまわりの段', s=(0, 480, 20600), e=TOPS[4], yaw=0, pitch=30, dist=1700, tgt=(0, 120, 0), ahead=200),
    dict(name='エリア8 枝の道', s=(L8[0][1], Y, 22800), e=(L8[-1][1], Y, L8[-1][0]), yaw=0, pitch=30, dist=1700, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア9 サルノコシカケの広場（戦闘3）', s=(PX, Y, PZ - 1500), e=(PX, Y, PZ + 500), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=250),
    dict(name='エリア11 枝1（東へ）', s=(xlog(L11, 0)[0], Y, B1Z), e=(xlog(L11, -1)[0], Y, B1Z), yaw=90, pitch=30, dist=1700, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア11 大樹2の階段', s=(SP2[0][0], Y, SP2[0][2]), e=(TOP2[0], TOP2[1], TOP2[2]), yaw=90, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=200),
    dict(name='エリア12 枝2（東へ）', s=(xlog(L12, 0)[0], Y4, xlog(L12, 0)[2]), e=(xlog(L12, -1)[0], Y4, xlog(L12, -1)[2]), yaw=90, pitch=30, dist=1700, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア13 足場1（北へ）', s=(P1[0][0], Y4, P1[0][2]), e=(P1[-1][0], Y4, P1[-1][2]), yaw=0, pitch=32, dist=1700, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア14 サルノコシカケの広場（戦闘4）', s=(A4X, Y4, A4Z - 1500), e=(A4X, Y4, A4Z + 500), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=250),
    dict(name='エリア15 枝3（西へ）', s=(xlog(L15, 0)[0], Y4, B3Z), e=(xlog(L15, -1)[0], Y4, B3Z), yaw=-90, pitch=30, dist=1700, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア15 足場2（北へ）', s=(P2[0][0], Y4, P2[0][2]), e=(P2[-1][0], Y4, P2[-1][2]), yaw=0, pitch=32, dist=1700, tgt=(0, 120, 0), ahead=300),
    dict(name='エリア10 鳥の巣（戦闘5・ゴール）', s=(NX, Y5, NZ - 1500), e=(GOAL[0], Y5, GOAL[2] + 200), yaw=0, pitch=32, dist=1800, tgt=(0, 120, 0), ahead=250),
]

def stage_h():
    return f'''#pragma once
#include "BattleArea.h"
#include <array>
#include <vector>

class Player;

// StageがGameへ渡す注目演出の依頼。2つともステージ内の実際の座標。
struct CameraFocusRequest
{{
    Vector3 cameraPosition;
    Vector3 targetPosition;
}};

// AI制作：ステージ「巨大な森」。小さな鳥から見た巨大な森を、エサを求めて奥へ進む。
// 見た目と当たり判定は 3ds Max（StageMax/GiantForest.max）で作り、エリアごとの tkm に書き出したもの。
// 配置の元データ：StageMax の design.py（AI制作の配置スクリプト）。
// 進む順：1 草むらの小道 → 2 倒木の橋 → 3 根っこの広場（戦闘1）→ 4 キノコの段々 → 5 岩の飛び石
//         → 6 大樹の根元（戦闘2）→ 7 幹のまわりのサルノコシカケ → 8 枝の道 → 9 サルノコシカケの広場（戦闘3）
//         → 11 枝1と大樹2の階段 → 12 枝2 → 13 足場1 → 14 サルノコシカケの広場（戦闘4）→ 15 枝3と足場2 → 10 鳥の巣（戦闘5・ゴール）
// エリア16は木の上の道の下に見える森の床（見た目だけ）。
class Stage : public IGameObject
{{
public:
    Stage();
    ~Stage();
    bool Start();
    void Update();
    void SetBattleDependencies(Player* player, EnemyManager* enemyManager);
    void Render(RenderContext& rc);
    bool AreBattlesCleared() const;
    // 未処理の演出依頼を1件取り出す。取り出した依頼は一覧から消し、繰り返し再生しない。
    bool TakeClearFocusRequest(CameraFocusRequest& request);
    const Vector3& GetGoalPosition() const {{ return m_goalPosition; }}

private:
    void InitializeBattles();
    void UpdateFallRecovery();
    // 谷や枝の下に落ちたかを調べる。
    bool IsFallenIntoZone(const Vector3& position) const;

    // エリアの数（見た目のモデルの数）。
    static constexpr int AreaCount = 16;
    // 壁で道をふさぐ主ルートの戦闘の数。配列の先頭から、この数だけが主ルート。
    static constexpr int MainBattleAreaCount = {5};
    // 寄り道（壁なし）を含めた戦闘の数。
    static constexpr int BattleAreaCount = {len(BATTLES)};
    // 落下時に戻る地点の数。
    static constexpr int ReturnPointCount = {len(RETURN)};

    // エリアごとの見た目（カメラに映らないエリアは、モデルごと描画が省かれる）。
    std::array<ModelRender, AreaCount> m_areaRenders;
    // エリアごとの当たり判定（エリア10は見た目だけなので使わない）。
    std::array<PhysicsStaticObject, AreaCount> m_physicsStaticObjects;
    Player* m_player = nullptr;
    EnemyManager* m_enemyManager = nullptr;
    SkyCube* sky = nullptr;
    std::array<BattleArea, BattleAreaCount> m_battleAreas;
    // 主ルートの各壁が開いたとき、どこから何を見るかを指定する。
    std::array<CameraFocusRequest, MainBattleAreaCount> m_clearFocusSettings;
    // 全滅した順にためる演出依頼。複数の戦闘が同時に終わっても、1件ずつ見せる。
    std::vector<CameraFocusRequest> m_clearFocusRequests;
    // 落下時に戻る地点。進行順に並べ、近くを通るたびに次の地点へ進める。
    std::array<Vector3, ReturnPointCount> m_returnPoints;
    int m_returnPointIndex = 0;
    // ゴールの位置。サルノコシカケの広場の奥（エサの山）。
    Vector3 m_goalPosition{{ {f(GOAL[0])}, {f(GOAL[1])}, {f(GOAL[2])} }};
}};
'''

def stage_cpp():
    o = []
    w = o.append
    w('''#include "stdafx.h"
#include "Stage.h"
#include "EnemyManager.h"
#include "Player.h"
#include "PlayRecord.h"
#include <cmath>
#include <cstdio>

namespace
{
    // エリアごとのモデル。%dにエリアの番号（1〜10）が入る。
    // 見た目：3ds Max で、Quaternius Stylized Nature MegaKit（CC0）の部品を巨大にして並べたもの（配置：AI制作）。
    const char* AreaModelPathFormat = "Assets/modelData/Floor/GiantForest/GiantForest_Area%d.tkm";
    // 当たり判定：地面のコピー、見えない壁、足場（石・キノコ・倒木の上面の箱）。
    const char* AreaCollisionPathFormat = "Assets/modelData/Floor/GiantForest/GiantForest_Area%dCollision.tkm";
    // 当たり判定のあるエリアの数（エリア1〜15。エリア16は木の上の道の下の森の床で、見た目だけ）。
    const int CollisionAreaCount = 15;

    // 試験用：false にすると敵を一体も出さない（戦闘は始まらず、壁も出ず、ゴールはいつでも取れる）。
    // ステージの形やカメラだけを確かめたいときに使う。本番では true に戻す。
    const bool EnemiesEnabled = false;

    // 落ちたら戻す範囲（X・Z）と、その高さ。範囲の中でこの高さより下にいたら、戻る地点へ移す。
    struct FallZone
    {
        float minX, maxX, minZ, maxZ, fallHeight;
    };
    const FallZone FallZones[] =
    {''')
    for (x0, x1, z0, z1, h), c in FALL:
        w(f'        // {c}')
        w(f'        {{ {f(x0)}, {f(x1)}, {f(z0)}, {f(z1)}, {f(h)} }},')
    w('''    };
}

Stage::Stage() {}

Stage::~Stage()
{
    if (sky != nullptr) DeleteGO(sky);
}

bool Stage::Start()
{
    sky = NewGO<SkyCube>(0, "sky");
    sky->SetType(enSkyCubeType_DayToon_2);
    sky->SetScale(1500.0f);
    sky->SetLuminance(0.8f);
    // プレイヤーがいないとき（タイトルやリザルトの背景）は、空をカメラに合わせる。
    sky->SetPosition(m_player != nullptr ? m_player->GetPosition() : g_camera3D->GetPosition());

    char path[256];
    for (int i = 0; i < AreaCount; ++i)
    {
        // 見た目。レイトレーシング（環境光・映り込み）にも登録される。
        sprintf_s(path, AreaModelPathFormat, i + 1);
        m_areaRenders[i].Init(path, nullptr, 0, enModelUpAxisY);
        m_areaRenders[i].Update();
    }
    for (int i = 0; i < CollisionAreaCount; ++i)
    {
        // 当たり判定を読むためだけのモデル。描かないので、レイトレにも登録しない。
        sprintf_s(path, AreaCollisionPathFormat, i + 1);
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(path, nullptr, 0, enModelUpAxisY);
        collisionModel.Update();
        m_physicsStaticObjects[i].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }

    // 試験用に敵をオフにしているときは、戦闘（敵・壁）を作らない。
    if (EnemiesEnabled) InitializeBattles();

    // 落下時に戻る地点（進行順）。
    m_returnPoints = {''')
    for k, (p, c) in enumerate(RETURN):
        w(f'        {V3(p)}{"," if k < len(RETURN) - 1 else ""} // {c}')
    w('''    };
    return true;
}

void Stage::InitializeBattles()
{
    // 配置元：design.py（AI制作）。
    // 先頭のMainBattleAreaCount個が主ルート（壁あり）。前の主ルートをクリアしないと次は始まらない。
    // 残りは寄り道や道中の敵（壁なし）。素通りもでき、ゴールの条件には含めない。
    // 敵の高さ：地面・足場の上面＋3（キノコ・植物）、平たい石の上（＋143）にアーチャー、コウモリは＋450。''')
    for k, b in enumerate(BATTLES):
        w(f'    // {b["name"]}')
        main = b.get('main', False)
        gate = V3(b['gate']) if main else 'Vector3::Zero'
        gw = f(b['gw']) if main else '0.0f'
        gyaw = f(b.get('gyaw', 0)) if main else '0.0f'
        w(f'    m_battleAreas[{k}].Initialize({V3(b["center"])}, {V3(b["half"])},')
        w(f'        {gate}, {gw}, {gyaw},')
        w('        {')
        for p, t in b['spawns']:
            w(f'            {{ {V3(p)}, EnemyType::{t} }},')
        prev = f'&m_battleAreas[{b["prev"]}]' if b.get('prev') is not None else 'nullptr'
        w(f'        }}, {prev}, {"true" if main else "false"});')
        w('')
    w('    // 壁が開いたときに見せる視点（主ルートの順）。開いた出口や、ゴールを映す。')
    w('    m_clearFocusSettings = {')
    for k, (c, t) in enumerate(FOCUS):
        w(f'        CameraFocusRequest{{ {V3(c)}, {V3(t)} }}{"," if k < len(FOCUS) - 1 else ""}')
    w('''    };
}

void Stage::SetBattleDependencies(Player* player, EnemyManager* enemyManager)
{
    m_player = player;
    m_enemyManager = enemyManager;
}

bool Stage::IsFallenIntoZone(const Vector3& position) const
{
    for (const FallZone& zone : FallZones)
    {
        const bool insideX = zone.minX < position.x && position.x < zone.maxX;
        const bool insideZ = zone.minZ < position.z && position.z < zone.maxZ;
        if (insideX && insideZ && position.y < zone.fallHeight) return true;
    }
    return false;
}

void Stage::UpdateFallRecovery()
{
    const Vector3 position = m_player->GetPosition();
    const Vector3& returnPoint = m_returnPoints[m_returnPointIndex];
    // 戻る地点より900以上下に落ちたか、谷や枝の下に落ちたら、戻る地点へ移す。
    if (position.y < returnPoint.y - 900.0f || IsFallenIntoZone(position))
    {
        // ステージの落下対策のみ。HPペナルティ・回復・スコアは追加しない。
        m_player->ReturnToStagePoint(returnPoint);
        return;
    }
    if (!m_player->IsOnGround()) return;
    // 次の地点の近く（水平480以内、高さの差100以内）を地面に立って通ったら、そこを新しい戻る地点にする。
    for (int i = m_returnPointIndex + 1; i < ReturnPointCount; ++i)
    {
        const Vector3 offset = position - m_returnPoints[i];
        if (offset.x * offset.x + offset.z * offset.z < 480.0f * 480.0f && std::abs(offset.y) < 100.0f)
            m_returnPointIndex = i;
    }
}

void Stage::Update()
{
    // タイトルやリザルトの背景として使うとき（プレイヤーがいない）は、空をカメラに合わせるだけ。
    if (m_player == nullptr)
    {
        sky->SetPosition(g_camera3D->GetPosition());
        return;
    }
    if (!m_player->IsStart() || m_enemyManager == nullptr || !m_enemyManager->IsStart()) return;
    UpdateFallRecovery();
    sky->SetPosition(m_player->GetPosition());
    // 試験用に敵をオフにしているときは、戦闘の処理をしない。
    if (!EnemiesEnabled) return;
    // 谷や枝の下へ落ちた敵（下に床がないので落ち続ける）が残り、戦闘の壁が永久に開かなくなることを防ぐ。
    for (Enemy* enemy : m_enemyManager->GetEnemies())
        if (enemy != nullptr && enemy->IsStart() && enemy->IsActive() && enemy->GetPosition().y < -800.0f)
        {
            enemy->Deactivate();
            // 落とした敵も、倒した数に入れる。
            GetPlayRecord().defeatedCount++;
        }
    const Vector3& position = m_player->GetPosition();
    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    for (int i = 0; i < BattleAreaCount; ++i)
    {
        BattleArea& area = m_battleAreas[i];
        // 更新前の状態と比べ、今回初めてクリアした区間だけを検出する。
        const bool wasCleared = area.IsCleared();
        area.Update(position, *m_enemyManager, deltaTime);

        if (i < MainBattleAreaCount && !wasCleared && area.IsCleared())
        {
            // 壁のある主ルートだけ依頼する。壁のない寄り道は演出を挟まない。
            m_clearFocusRequests.push_back(m_clearFocusSettings[i]);
        }
    }
}

void Stage::Render(RenderContext& rc)
{
    for (ModelRender& render : m_areaRenders) render.Draw(rc);
    if (!EnemiesEnabled) return;
    for (BattleArea& area : m_battleAreas) area.Render(rc);
}

bool Stage::AreBattlesCleared() const
{
    // 試験用に敵をオフにしているときは、いつでもゴールできる。
    if (!EnemiesEnabled) return true;
    // 寄り道の敵は任意。主ルートの全滅を確認する。
    for (int i = 0; i < MainBattleAreaCount; ++i)
        if (!m_battleAreas[i].IsCleared()) return false;
    return true;
}

bool Stage::TakeClearFocusRequest(CameraFocusRequest& request)
{
    if (m_clearFocusRequests.empty())
    {
        return false;
    }

    // 依頼があるときだけ呼び出し元へ座標を渡し、その依頼を処理済みにする。
    request = m_clearFocusRequests.front();
    m_clearFocusRequests.erase(m_clearFocusRequests.begin());
    return true;
}''')
    return '\n'.join(o) + '\n'

def cams():
    o = []
    for k, c in enumerate(CAMS):
        o.append(f'    // {k}：{c["name"]}')
        o.append(f'    m_cameraSettings[{k}].startPosition = {V3(c["s"])};')
        o.append(f'    m_cameraSettings[{k}].endPosition = {V3(c["e"])};')
        o.append(f'    m_cameraSettings[{k}].cameraOffset = MakeCameraOffset({f(c["yaw"])}, {f(c["pitch"])}, {f(c["dist"])});')
        o.append(f'    m_cameraSettings[{k}].targetOffset = {V3(c["tgt"])};')
        o.append(f'    m_cameraSettings[{k}].lookAhead = {f(c["ahead"])};')
        if 'orbit' in c:
            ob = c['orbit']
            o.append(f'    // 回り込み：幹の中心からプレイヤーへの水平な向きに、水平距離{ob["dist"]}・高さ{ob["height"]}の位置へカメラを置く')
            o.append(f'    m_cameraSettings[{k}].isOrbit = true;')
            o.append(f'    m_cameraSettings[{k}].orbitCenter = {V3(ob["center"])};')
            o.append(f'    m_cameraSettings[{k}].orbitDistance = {f(ob["dist"])};')
            o.append(f'    m_cameraSettings[{k}].orbitHeight = {f(ob["height"])};')
            o.append(f'    // いちばん上の段（高さ{ob["top"]:.0f}以上）では回り込まず、後ろから映す')
            o.append(f'    m_cameraSettings[{k}].orbitTopHeight = {f(ob["top"])};')
            o.append(f'    m_cameraSettings[{k}].orbitBaseOffset = m_cameraSettings[{k}].cameraOffset;')
        o.append('')
    return '\n'.join(o)

import os
os.makedirs('cpp', exist_ok=True)
open('cpp/Stage.h', 'w', encoding='utf-8-sig', newline='\r\n').write(stage_h())
open('cpp/Stage.cpp', 'w', encoding='utf-8-sig', newline='\r\n').write(stage_cpp())
open('cpp/camera_init.txt', 'w', encoding='utf-8', newline='\r\n').write(cams())
print('cams', len(CAMS), 'battles', len(BATTLES), 'enemies', sum(len(b['spawns']) for b in BATTLES), 'returns', len(RETURN))
print('TOPS', [tuple(round(v) for v in t) for t in TOPS], 'goal', GOAL, 'L8 end', L8[-1])
