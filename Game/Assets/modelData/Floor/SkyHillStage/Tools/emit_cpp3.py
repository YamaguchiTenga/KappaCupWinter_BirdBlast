"""build_stage3.pyの配置から、Stage.cpp / Stage.h とカメラの初期化（FixedCameraController.cppに貼る部分）を作る。"""
import sys
from pathlib import Path
import build_stage3 as S

import json
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'cpp3')
LAYOUT = json.loads(Path(sys.argv[2] if len(sys.argv) > 2 else 'out4/DiscoveryStageLayout.json').read_text(encoding='utf-8'))
TILES = LAYOUT['report']['tiles']
OUT.mkdir(exist_ok=True)


def f(v):
    return f"{float(v):.1f}f"


def V3(p):
    return f"Vector3({f(p[0])}, {f(p[1])}, {f(p[2])})"


# ---------- カメラ ----------
cam = []
for i, c in enumerate(S.CAMERAS):
    cam.append(f"    // {i}：{c['name']}")
    cam.append(f"    m_cameraSettings[{i}].startPosition = {V3(c['start'])};")
    cam.append(f"    m_cameraSettings[{i}].endPosition = {V3(c['end'])};")
    cam.append(f"    m_cameraSettings[{i}].cameraOffset = MakeCameraOffset({f(c['yaw'])}, {f(c['pitch'])}, {f(c['dist'])});")
    cam.append(f"    m_cameraSettings[{i}].targetOffset = {V3(c['target'])};")
    cam.append(f"    m_cameraSettings[{i}].lookAhead = {f(c['ahead'])};")
    if 'orbit' in c:
        o = c['orbit']
        cam.append(f"    // 回り込み：塔の中心からプレイヤーへの水平な向きに、水平距離{o['distance']:.0f}・高さ{o['height']:.0f}の位置へカメラを置く")
        cam.append(f"    m_cameraSettings[{i}].isOrbit = true;")
        cam.append(f"    m_cameraSettings[{i}].orbitCenter = {V3(o['center'])};")
        cam.append(f"    m_cameraSettings[{i}].orbitDistance = {f(o['distance'])};")
        cam.append(f"    m_cameraSettings[{i}].orbitHeight = {f(o['height'])};")
        cam.append(f"    // 屋上（高さ{o['top_height']:.0f}以上）では回り込まず、後ろから映す")
        cam.append(f"    m_cameraSettings[{i}].orbitTopHeight = {f(o['top_height'])};")
        cam.append(f"    m_cameraSettings[{i}].orbitBaseOffset = m_cameraSettings[{i}].cameraOffset;")
    cam.append("")
(OUT / 'camera_init.txt').write_text("\n".join(cam), encoding='utf-8')

# ---------- 戦闘 ----------
NAMES = {
    'village': '村の広場。奥の見張り台（高さ+140）にアーチャー。木箱の段差から登るか、風で落とすか、ボムを投げ込む',
    'corridor': '遺跡の回廊。奥の遺跡の上（高さ+140）にアーチャーが3体。出口の壁が閉じる',
    'sky': '空の庭（最後の戦闘）。奥の遺跡の上にアーチャー、周りにコウモリ。入ると入口の壁が閉じる',
    'meadow': '森の谷。キノコだけの小さな戦闘（素通りできる）',
    'bank': '小川の向こう岸。上の段にキノコ、岸に植物（素通りできる）',
    'terrace': '段々の坂。段の上にキノコ、いちばん上に植物（素通りできる）',
    'backstreet': '村の裏通り。屋上にアーチャー、通りにキノコ（素通りできる）',
    'bridge': '谷の橋。コウモリ（素通りできる）',
    'ridge': '崖の尾根道。キノコとコウモリ。手前は壁のない谷なので、風で吹き飛ばすと落とせる（素通りできる）',
    'tower': '見張り塔。足場の上にキノコ、屋上にアーチャー、周りにコウモリ（素通りできる）',
    'pillars': '岩の柱渡り。ジャンプの途中をコウモリがじゃまする（素通りできる）',
}
main = [b for b in S.BATTLES if b['main']]
side = [b for b in S.BATTLES if not b['main']]
battles = []
for k, b in enumerate(main + side):
    c, hs = b['entry']
    gate = b.get('gate')
    prereq = 'nullptr' if (not b['main'] or k == 0) else f"&m_battleAreas[{k - 1}]"
    battles.append(f"    // {k}：{NAMES[b['name']]}")
    battles.append(f"    m_battleAreas[{k}].Initialize({V3(c)}, {V3(hs)},")
    if gate:
        battles.append(f"        {V3(gate[0])}, {f(gate[1])}, {f(gate[2])},")
    else:
        battles.append("        Vector3::Zero, 0.0f, 0.0f,")
    battles.append("        {")
    for p, t in b['spawns']:
        battles.append(f"            {{ {V3(p)}, EnemyType::{t} }},")
    battles.append(f"        }}, {prereq}, {'true' if b['main'] else 'false'});")
    battles.append("")
focus = ",\n".join(f"        CameraFocusRequest{{ {V3(b['focus'][0])}, {V3(b['focus'][1])} }}" for b in main)
returns = ",\n".join("        " + V3(p) for p in S.RETURN_POINTS)
rocks = "\n".join(f"        {{ {V3(p)}, {V3(sc)}, {f(r)} }}," for p, sc, r in S.BREAKABLE_ROCKS)
G = S.GORGE
def tile_table(kind):
    rows = []
    for k, t in enumerate(TILES[kind]):
        x0, x1, z0, z1 = t['bounds']
        rows.append(f"        {{ {f(x0)}, {f(x1)}, {f(z0)}, {f(z1)} }}, // {k}")
    return "\n".join(rows)
object_tiles = tile_table('Props')
battle_text = "\n".join(battles)

stage_cpp = f'''#include "stdafx.h"
#include "Stage.h"
#include "EnemyManager.h"
#include "Player.h"
#include "PlayRecord.h"
#include <cmath>

namespace
{{
    // ステージのモデルがあるフォルダ。生成スクリプトはSkyHillStage/Tools/build_stage3.py。
    // 地形・配置：AI制作。木・岩・草花：Quaternius Stylized Nature MegaKit（CC0）。
    // 家・塔・段・橋：Quaternius Medieval Village MegaKit / Fantasy Props MegaKit（CC0）。
    // 地形（草地と崖）。なめらかな陰影にするため、建物・木とは別のファイルにしてある。
    const char* StageTerrainPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageTerrain.tkm";
    // 建物・段・橋。
    const char* StageModelPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStage.tkm";
    // 木や草花。横・奥4000ごとの「タイル」に分けてある。%dにタイルの番号（0から）が入る。
    const char* StagePropsPathFormat = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageProps_%d.tkm";
    const char* StageCollisionPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageCollision.tkm";

    // タイルの範囲（X・Zの最小と最大）。TileBoundsはStage.hで定義。
    const TileBounds ObjectTileBounds[] =
    {{
{object_tiles}
    }};
    // カメラからこれより遠いタイルは描かない（霧や地形の陰で見えない距離）。
    const float TileDrawDistance = 9000.0f;

    // カメラ（XZ）からタイルの範囲までの水平な距離。範囲の中なら0。
    float DistanceToTile(const Vector3& cameraPosition, const TileBounds& bounds)
    {{
        // 範囲の外側にはみ出した量（中なら0）。
        float dx = 0.0f;
        if (cameraPosition.x < bounds.minX) dx = bounds.minX - cameraPosition.x;
        else if (cameraPosition.x > bounds.maxX) dx = cameraPosition.x - bounds.maxX;
        float dz = 0.0f;
        if (cameraPosition.z < bounds.minZ) dz = bounds.minZ - cameraPosition.z;
        else if (cameraPosition.z > bounds.maxZ) dz = cameraPosition.z - bounds.maxZ;
        return std::sqrt(dx * dx + dz * dz);
    }}

    // 落ちたら戻す範囲（X・Z）と、その高さ。範囲の中でこの高さより下にいたら、戻る地点へ移す。
    struct FallZone
    {{
        float minX, maxX, minZ, maxZ, fallHeight;
    }};
    const FallZone FallZones[] =
    {{
        // 谷の橋の下の谷（橋の上面420より300下）
        {{ {f(G['x0'])}, {f(G['x1'])}, {f(G['z0'])}, {f(G['z1'])}, 120.0f }},
        // 森の谷の小川（谷の床{S.H_VALLEY:.0f}より200下）
        {{ {f(S.STREAM['x0'])}, {f(S.STREAM['x1'])}, {f(S.STREAM['z0'])}, {f(S.STREAM['z1'])}, {f(S.H_VALLEY - 200)} }},
    }};
}}

Stage::Stage() {{}}

Stage::~Stage()
{{
    if (sky != nullptr) DeleteGO(sky);
}}

bool Stage::Start()
{{
    sky = NewGO<SkyCube>(0, "sky");
    sky->SetType(enSkyCubeType_DayToon_2);
    sky->SetScale(1500.0f);
    sky->SetLuminance(0.8f);
    // プレイヤーがいないとき（タイトルやリザルトの背景）は、空をカメラに合わせる。
    sky->SetPosition(m_player != nullptr ? m_player->GetPosition() : g_camera3D->GetPosition());

    // 地形と建物。レイトレーシング（環境光・映り込み）にも登録される（見た目の陰影に使われる）。
    m_terrainRender.Init(StageTerrainPath, nullptr, 0, enModelUpAxisY);
    m_terrainRender.Update();
    m_modelRender.Init(StageModelPath, nullptr, 0, enModelUpAxisY);
    m_modelRender.Update();
    // 木や草花のタイル。画面の外や遠くのタイルは描かない。
    LoadTiles(StagePropsPathFormat, ObjectTileBounds, ObjectTileCount, m_objectTiles);

    // 当たり判定。平らな床と、歩ける範囲を囲む見えない壁、段・足場・橋・家の箱。
    // 尾根道の手前と岩の柱のまわりには壁がない（落ちられる）。
    ModelRender collisionModel;
    // 当たり判定を読むためだけのモデル。描かないので、レイトレにも登録しない。
    collisionModel.SetRaytracingWorld(false);
    collisionModel.Init(StageCollisionPath, nullptr, 0, enModelUpAxisY);
    collisionModel.Update();
    m_physicsStaticObject.CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());

    InitializeBattles();

    // 落下時に戻る地点（進行順）。岩の柱は1本ごとに地点を置き、落ちても直前の柱からやり直せるようにする。
    m_returnPoints = {{
{returns}
    }};
    return true;
}}

void Stage::InitializeBattles()
{{
    // 配置元：SkyHillStage/DiscoveryStageLayout.json（build_stage3.pyのBATTLES）。
    // 先頭のMainBattleAreaCount個が主ルート（壁あり）。前の主ルートをクリアしないと次は始まらない。
    // 残りは寄り道や道中の敵（壁なし）。素通りもでき、ゴールの条件には含めない。
{battle_text}
    // 壁が開いたときに見せる視点（主ルートの順）。開いた出口や、ゴールを映す。
    m_clearFocusSettings = {{
{focus}
    }};
}}

void Stage::LoadTiles(const char* pathFormat, const TileBounds* bounds, int count, std::vector<Tile>& tiles)
{{
    for (int i = 0; i < count; ++i)
    {{
        char path[160];
        sprintf_s(path, pathFormat, i);
        Tile tile;
        tile.model = std::make_unique<ModelRender>();
        // レイトレーシングには登録する（登録しないと、そのモデルの環境光・映り込みの色がおかしくなる）。
        // このエンジンは、登録された全モデルのレイトレ用データを毎フレーム作り直すので、
        // 木の数を抑えて、頂点の合計を短いステージと同じくらいにしてある（build_stage3.py）。
        tile.model->Init(path, nullptr, 0, enModelUpAxisY);
        tile.model->Update();
        tile.bounds = bounds[i];
        tiles.push_back(std::move(tile));
    }}
}}

void Stage::DrawTiles(RenderContext& rc, std::vector<Tile>& tiles)
{{
    const Vector3& cameraPosition = g_camera3D->GetPosition();
    for (Tile& tile : tiles)
    {{
        // 遠いタイルは描かない。画面の外のタイルは、エンジンが自動で描かない。
        if (DistanceToTile(cameraPosition, tile.bounds) > TileDrawDistance) continue;
        tile.model->Draw(rc);
    }}
}}

void Stage::SetBattleDependencies(Player* player, EnemyManager* enemyManager)
{{
    m_player = player;
    m_enemyManager = enemyManager;
}}

bool Stage::IsFallenIntoZone(const Vector3& position) const
{{
    for (const FallZone& zone : FallZones)
    {{
        const bool insideX = zone.minX < position.x && position.x < zone.maxX;
        const bool insideZ = zone.minZ < position.z && position.z < zone.maxZ;
        if (insideX && insideZ && position.y < zone.fallHeight) return true;
    }}
    return false;
}}

void Stage::UpdateFallRecovery()
{{
    const Vector3 position = m_player->GetPosition();
    const Vector3& returnPoint = m_returnPoints[m_returnPointIndex];
    // 戻る地点より900以上下に落ちたか、谷や小川に落ちたら、戻る地点へ移す。
    // 尾根道（高さ420）や岩の柱（高さ1020）から落ちたときも、この判定で戻る。
    if (position.y < returnPoint.y - 900.0f || IsFallenIntoZone(position))
    {{
        // ステージの落下対策のみ。HPペナルティ・回復・スコアは追加しない。
        m_player->ReturnToStagePoint(returnPoint);
        return;
    }}
    if (!m_player->IsOnGround()) return;
    // 次の地点の近く（水平480以内、高さの差100以内）を地面に立って通ったら、そこを新しい戻る地点にする。
    for (int i = m_returnPointIndex + 1; i < ReturnPointCount; ++i)
    {{
        const Vector3 offset = position - m_returnPoints[i];
        if (offset.x * offset.x + offset.z * offset.z < 480.0f * 480.0f && std::abs(offset.y) < 100.0f)
            m_returnPointIndex = i;
    }}
}}

void Stage::Update()
{{
    // タイトルやリザルトの背景として使うとき（プレイヤーがいない）は、空をカメラに合わせるだけ。
    if (m_player == nullptr)
    {{
        sky->SetPosition(g_camera3D->GetPosition());
        return;
    }}
    if (!m_player->IsStart() || m_enemyManager == nullptr || !m_enemyManager->IsStart()) return;
    UpdateFallRecovery();
    sky->SetPosition(m_player->GetPosition());
    // 谷底へ落ちた敵（尾根道から吹き飛ばした敵など）が残り、戦闘の壁が永久に開かなくなることを防ぐ。
    for (Enemy* enemy : m_enemyManager->GetEnemies())
        if (enemy != nullptr && enemy->IsStart() && enemy->IsActive() && enemy->GetPosition().y < -800.0f)
        {{
            enemy->Deactivate();
            // 崖から落とした敵も、倒した数に入れる。
            GetPlayRecord().defeatedCount++;
        }}
    const Vector3& position = m_player->GetPosition();
    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    for (int i = 0; i < BattleAreaCount; ++i)
    {{
        BattleArea& area = m_battleAreas[i];
        // 更新前の状態と比べ、今回初めてクリアした区間だけを検出する。
        const bool wasCleared = area.IsCleared();
        area.Update(position, *m_enemyManager, deltaTime);

        if (i < MainBattleAreaCount && !wasCleared && area.IsCleared())
        {{
            // 壁のある主ルートだけ依頼する。壁のない寄り道は演出を挟まない。
            m_clearFocusRequests.push_back(m_clearFocusSettings[i]);
        }}
    }}
}}

void Stage::Render(RenderContext& rc)
{{
    m_terrainRender.Draw(rc);
    m_modelRender.Draw(rc);
    DrawTiles(rc, m_objectTiles);
    for (BattleArea& area : m_battleAreas) area.Render(rc);
}}

bool Stage::AreBattlesCleared() const
{{
    // 寄り道の敵は任意。主ルートの全滅を確認する。
    for (int i = 0; i < MainBattleAreaCount; ++i)
        if (!m_battleAreas[i].IsCleared()) return false;
    return true;
}}

bool Stage::TakeClearFocusRequest(CameraFocusRequest& request)
{{
    if (m_clearFocusRequests.empty())
    {{
        return false;
    }}

    // 依頼があるときだけ呼び出し元へ座標を渡し、その依頼を処理済みにする。
    request = m_clearFocusRequests.front();
    m_clearFocusRequests.erase(m_clearFocusRequests.begin());
    return true;
}}
'''

stage_h = f'''#pragma once
#include "BattleArea.h"
#include <array>
#include <memory>
#include <vector>

class Player;
// ステージの見た目の1タイルの範囲（X・Zの最小と最大）。カメラから遠いタイルを描かないために使う。
struct TileBounds
{{
    float minX, maxX, minZ, maxZ;
}};

// StageがGameへ渡す注目演出の依頼。2つともステージ内の実際の座標。
struct CameraFocusRequest
{{
    Vector3 cameraPosition;
    Vector3 targetPosition;
}};

// AI制作：新しいステージ「風見の丘と古い見張り塔」（長い版）。
// 生成スクリプトは Assets/modelData/Floor/SkyHillStage/Tools/build_stage3.py。
// カメラを先に決め、カメラ側の地形を低くした「ジオラマ」型の地形なので、カメラと鳥の間に地形が入らない。
// 進む順：岩の谷間 → 森の谷と小川 → 段々の坂 → 村の広場 → 裏通りと屋根の上 → 谷の橋 → 崖の尾根道
//         → 遺跡の回廊 → 見張り塔 → 岩の柱渡り → 空の庭（ゴール）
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
    // ステージの見た目の1タイル。モデルと、カメラからの距離を調べるための範囲（X・Z）。
    struct Tile
    {{
        std::unique_ptr<ModelRender> model;
        TileBounds bounds{{ 0.0f, 0.0f, 0.0f, 0.0f }};
    }};
    // pathFormatの%dに0からcount-1を入れたファイルを読み込み、tilesに加える。
    void LoadTiles(const char* pathFormat, const TileBounds* bounds, int count, std::vector<Tile>& tiles);
    // カメラから近いタイルだけ描く。
    void DrawTiles(RenderContext& rc, std::vector<Tile>& tiles);
    void InitializeBattles();
    void UpdateFallRecovery();
    // 谷（橋の下）や小川に落ちたかを調べる。
    bool IsFallenIntoZone(const Vector3& position) const;

    // 壁で道をふさぐ主ルートの戦闘の数。配列の先頭から、この数だけが主ルート。
    static constexpr int MainBattleAreaCount = {len(main)};
    // 寄り道（壁なし）を含めた戦闘の数。
    static constexpr int BattleAreaCount = {len(S.BATTLES)};
    // 落下時に戻る地点の数。
    static constexpr int ReturnPointCount = {len(S.RETURN_POINTS)};
    // タイルの数。build_stage3.pyが書き出したファイルの数と同じにする。
    static constexpr int ObjectTileCount = {len(TILES['Props'])};

    // 地形（草地と崖。陰影をなめらかにする。1つのモデル）。
    ModelRender m_terrainRender;
    // 建物・段・橋（角をはっきり見せる。1つのモデル）。
    ModelRender m_modelRender;
    // 木や草花のタイル。
    std::vector<Tile> m_objectTiles;
    PhysicsStaticObject m_physicsStaticObject;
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
    // ゴールの位置。空の庭の奥（高さ{S.GOAL[1]:.0f}）。
    Vector3 m_goalPosition{{ {f(S.GOAL[0])}, {f(S.GOAL[1])}, {f(S.GOAL[2])} }};
}};
'''


def write_crlf_bom(path, text):
    path.write_bytes(b'\xef\xbb\xbf' + text.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))


write_crlf_bom(OUT / 'Stage.cpp', stage_cpp)
write_crlf_bom(OUT / 'Stage.h', stage_h)
print('main', len(main), 'all', len(S.BATTLES), 'returns', len(S.RETURN_POINTS), 'cameras', len(S.CAMERAS))
