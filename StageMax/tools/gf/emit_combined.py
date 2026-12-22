"""AI制作：「巨大な森」（エリア1〜7）のあとに、前のステージ「風見の丘」をそのままつなげた Stage.cpp / Stage.h と、
カメラの初期化（FixedCameraController.cpp に貼る部分）を作る。

・巨大な森はそのままの座標（スタートが原点）。
・風見の丘は、モデルも座標も奥（+Z）へ SKYHILL_OFFSET_Z だけずらして置く。
  風見の丘の地形の手前の端（z -2600、入口の細い道の始まり）が、森の出口の端（z 23600）に重なる。
使い方：python3 emit_combined.py <出力フォルダ> <いまのStage.cpp（森の戦闘の元）> <DiscoveryStageLayout.json>
"""
import sys, re, json
from pathlib import Path
sys.path.insert(0, '/home/claude/work/stage')
import build_stage3 as S

OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
FOREST_CPP = Path(sys.argv[2]).read_text(encoding='utf-8-sig')
LAYOUT = json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'))
FOREST = json.load(open('/home/claude/work/gf/forest_data.json', encoding='utf-8'))
TILES = LAYOUT['report']['tiles']['Props']
OFF = 26200.0          # 風見の丘を奥へずらす量（z）。 23600 - (-2600)


def f(v):
    return f"{float(v):.1f}f"


def V3(p):
    return f"Vector3({f(p[0])}, {f(p[1])}, {f(p[2])})"


def sh(p):
    """風見の丘の座標を、つなげたステージの座標にする（奥へずらす）。"""
    return (p[0], p[1], p[2] + OFF)


# ---------- カメラ ----------
cams = []
for c in FOREST['cams']:
    cams.append(dict(name=c['name'], start=c['s'], end=c['e'], yaw=c['yaw'], pitch=c['pitch'], dist=c['dist'], target=c['tgt'], ahead=c['ahead']))
for k, c in enumerate(S.CAMERAS):
    c = dict(c)
    c['name'] = '風見の丘 ' + c['name']
    start = c['start']
    # 最初のカメラは、森の出口からの入口の細い道（z -2600 から）も映す
    if k == 0: start = (start[0], start[1], -2600)
    c['start'] = sh(start); c['end'] = sh(c['end'])
    if 'orbit' in c:
        c['orbit'] = dict(c['orbit']); c['orbit']['center'] = sh(c['orbit']['center'])
    cams.append(c)
cam = []
for i, c in enumerate(cams):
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
CAMERA_COUNT = len(cams)

# ---------- 戦闘 ----------
# 森の戦闘は、いまの Stage.cpp の書き方（敵の位置など）をそのまま使う。番号だけ付け直す。
fblocks = {int(i): b for b, i in re.findall(r'(    // \d+：[^\n]*\n    m_battleAreas\[(\d+)\]\.Initialize\(.*?\);\n)', FOREST_CPP, re.S)}
F_MAIN = [0, 1]               # 根っこの広場、大樹の根元
F_SIDE = [5, 6, 7, 8, 9]      # 草むら×2、倒木、キノコの段々、岩の飛び石

OLD_NAMES = {
    'village': '風見の丘 村の広場。奥の見張り台（高さ+140）にアーチャー。木箱の段差から登るか、風で落とすか、ボムを投げ込む',
    'corridor': '風見の丘 遺跡の回廊。奥の遺跡の上（高さ+140）にアーチャーが3体。出口の壁が閉じる',
    'sky': '風見の丘 空の庭（最後の戦闘）。奥の遺跡の上にアーチャー、周りにコウモリ。入ると入口の壁が閉じる',
    'meadow': '風見の丘 森の谷。キノコだけの小さな戦闘（素通りできる）',
    'bank': '風見の丘 小川の向こう岸。上の段にキノコ、岸に植物（素通りできる）',
    'terrace': '風見の丘 段々の坂。段の上にキノコ、いちばん上に植物（素通りできる）',
    'backstreet': '風見の丘 村の裏通り。屋上にアーチャー、通りにキノコ（素通りできる）',
    'bridge': '風見の丘 谷の橋。コウモリ（素通りできる）',
    'ridge': '風見の丘 崖の尾根道。キノコとコウモリ。手前は壁のない谷なので、風で吹き飛ばすと落とせる（素通りできる）',
    'tower': '風見の丘 見張り塔。足場の上にキノコ、屋上にアーチャー、周りにコウモリ（素通りできる）',
    'pillars': '風見の丘 岩の柱渡り。ジャンプの途中をコウモリがじゃまする（素通りできる）',
}
old_main = [b for b in S.BATTLES if b['main']]
old_side = [b for b in S.BATTLES if not b['main']]

battles = []
index = 0
def renumber(block, k, prereq):
    block = re.sub(r'^    // \d+：', f'    // {k}：森 ', block, count=1, flags=re.M)
    block = re.sub(r'm_battleAreas\[\d+\]\.Initialize', f'm_battleAreas[{k}].Initialize', block, count=1)
    block = re.sub(r'\}, (nullptr|&m_battleAreas\[\d+\]), (true|false)\);', lambda m: f'}}, {prereq}, {m.group(2)});', block)
    return block

def old_block(b, k, prereq):
    c, hs = b['entry']; gate = b.get('gate')
    L = [f"    // {k}：{OLD_NAMES[b['name']]}", f"    m_battleAreas[{k}].Initialize({V3(sh(c))}, {V3(hs)},"]
    L.append(f"        {V3(sh(gate[0]))}, {f(gate[1])}, {f(gate[2])}," if gate else "        Vector3::Zero, 0.0f, 0.0f,")
    L.append("        {")
    for p, t in b['spawns']:
        L.append(f"            {{ {V3(sh(p))}, EnemyType::{t} }},")
    L.append(f"        }}, {prereq}, {'true' if b['main'] else 'false'});")
    return "\n".join(L) + "\n"

def json_block(b, k):
    c, hs = b['center'], b['half']
    L = [f"    // {k}：{b['name']}", f"    m_battleAreas[{k}].Initialize({V3(c)}, {V3(hs)},", "        Vector3::Zero, 0.0f, 0.0f,", "        {"]
    for p, t in b['spawns']:
        L.append(f"            {{ {V3(p)}, EnemyType::{t} }},")
    L.append("        }, nullptr, false);")
    return "\n".join(L) + "\n"

# 主ルート（壁あり）：森2つ → 風見の丘3つ。前の主ルートをクリアしないと次は始まらない。
main_count = 0
for i in F_MAIN:
    battles.append(renumber(fblocks[i], index, 'nullptr' if index == 0 else f'&m_battleAreas[{index - 1}]')); index += 1
for b in old_main:
    battles.append(old_block(b, index, f'&m_battleAreas[{index - 1}]')); index += 1
main_count = index
# 寄り道（壁なし）
for i in F_SIDE:
    battles.append(renumber(fblocks[i], index, 'nullptr')); index += 1
exit_side = FOREST['side'][-1]      # 森7 森の出口の下り坂のキノコ
battles.append(json_block(exit_side, index)); index += 1
for b in old_side:
    battles.append(old_block(b, index, 'nullptr')); index += 1
battle_count = index
enemy_count = sum(len(re.findall(r'EnemyType::', b)) for b in battles)

focus = [FOREST['main'][0]['focus'], FOREST['main'][1]['focus']] + [(sh(b['focus'][0]), sh(b['focus'][1])) for b in old_main]
focus_text = ",\n".join(f"        CameraFocusRequest{{ {V3(a)}, {V3(b)} }}" for a, b in focus)

returns = [(p, c) for p, c in FOREST['returns']]
old_ret_names = {0: '風見の丘 岩の谷間'}
for k, p in enumerate(S.RETURN_POINTS):
    returns.append((sh(p), f'風見の丘の戻る地点{k + 1}'))
returns_text = "\n".join(f"        {V3(p)}{',' if k + 1 < len(returns) else ''} // {c}" for k, (p, c) in enumerate(returns))

tile_rows = []
for k, t in enumerate(TILES):
    x0, x1, z0, z1 = t['bounds']
    tile_rows.append(f"        {{ {f(x0)}, {f(x1)}, {f(z0 + OFF)}, {f(z1 + OFF)} }}, // {k}")
tile_text = "\n".join(tile_rows)

G = S.GORGE; ST = S.STREAM
goal = sh(S.GOAL)
fz = []
for (x0, x1, z0, z1, y), c in FOREST['falls']:
    fz.append(f"        // 森 {c}\n        {{ {f(x0)}, {f(x1)}, {f(z0)}, {f(z1)}, {f(y)} }},")
fz.append(f"        // 風見の丘 谷の橋の下の谷（橋の上面420より300下）\n        {{ {f(G['x0'])}, {f(G['x1'])}, {f(G['z0'] + OFF)}, {f(G['z1'] + OFF)}, 120.0f }},")
fz.append(f"        // 風見の丘 森の谷の小川（谷の床{S.H_VALLEY:.0f}より200下）\n        {{ {f(ST['x0'])}, {f(ST['x1'])}, {f(ST['z0'] + OFF)}, {f(ST['z1'] + OFF)}, {f(S.H_VALLEY - 200)} }},")
fall_text = "\n".join(fz)
F_AREAS = len(FOREST['areas'])

stage_cpp = f'''#include "stdafx.h"
#include "Stage.h"
#include "EnemyManager.h"
#include "Player.h"
#include "PlayRecord.h"
#include <cmath>
#include <cstdio>

namespace
{{
    // ===== 前半：巨大な森（エリア1〜{F_AREAS}） =====
    // エリアごとのモデル。%dにエリアの番号（1〜{F_AREAS}）が入る。
    // 見た目：Quaternius Stylized Nature MegaKit（CC0）の部品を巨大にして並べたもの（配置：AI制作。StageMax/tools/gf/design.py）。
    const char* AreaModelPathFormat = "Assets/modelData/Floor/GiantForest/GiantForest_Area%d.tkm";
    // 当たり判定：地面のコピー、見えない壁、足場（石・キノコ・倒木の上面の箱）。
    const char* AreaCollisionPathFormat = "Assets/modelData/Floor/GiantForest/GiantForest_Area%dCollision.tkm";

    // ===== 後半：風見の丘（前のステージをそのまま使う） =====
    // 生成スクリプトは SkyHillStage/Tools/build_stage3.py。森の出口から入る細い道（z -2600〜-300）を足してある。
    // 地形・配置：AI制作。木・岩・草花：Quaternius Stylized Nature MegaKit（CC0）。
    // 家・塔・段・橋：Quaternius Medieval Village MegaKit / Fantasy Props MegaKit（CC0）。
    const char* SkyHillTerrainPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageTerrain.tkm";
    const char* SkyHillModelPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStage.tkm";
    // 木や草花。横・奥4000ごとの「タイル」に分けてある。%dにタイルの番号（0から）が入る。
    const char* SkyHillPropsPathFormat = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageProps_%d.tkm";
    const char* SkyHillCollisionPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageCollision.tkm";
    // 風見の丘のモデルを置く位置。モデルの中の座標は元のステージのままなので、奥（+Z）へ{OFF:.0f}ずらして、
    // 風見の丘の入口（元の z -2600）を、森の出口の端（z 23600）に合わせる。
    // 下の戦闘・戻る地点・カメラなどの座標は、すでにこの分をずらした値で書いてある。
    const Vector3 SkyHillOffset(0.0f, 0.0f, {f(OFF)});

    // 風見の丘のタイルの範囲（X・Zの最小と最大。ずらしたあとの座標）。TileBoundsはStage.hで定義。
    const TileBounds SkyHillTileBounds[] =
    {{
{tile_text}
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

    // 試験用：false にすると敵を一体も出さない（戦闘は始まらず、壁も出ず、ゴールはいつでも取れる）。
    // ステージの形やカメラだけを確かめたいときに使う。本番では true に戻す。
    const bool EnemiesEnabled = false;

    // 落ちたら戻す範囲（X・Z）と、その高さ。範囲の中でこの高さより下にいたら、戻る地点へ移す。
    struct FallZone
    {{
        float minX, maxX, minZ, maxZ, fallHeight;
    }};
    const FallZone FallZones[] =
    {{
{fall_text}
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

    // ----- 巨大な森 -----
    char path[256];
    for (int i = 0; i < ForestAreaCount; ++i)
    {{
        // 見た目。レイトレーシング（環境光・映り込み）にも登録される。
        sprintf_s(path, AreaModelPathFormat, i + 1);
        m_areaRenders[i].Init(path, nullptr, 0, enModelUpAxisY);
        m_areaRenders[i].Update();

        // 当たり判定を読むためだけのモデル。描かないので、レイトレにも登録しない。
        sprintf_s(path, AreaCollisionPathFormat, i + 1);
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(path, nullptr, 0, enModelUpAxisY);
        collisionModel.Update();
        m_physicsStaticObjects[i].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }}

    // ----- 風見の丘（奥へずらして置く） -----
    // 地形（草地と崖。陰影をなめらかにするため、建物とは別のモデル）と、建物・段・橋。
    m_skyHillTerrainRender.Init(SkyHillTerrainPath, nullptr, 0, enModelUpAxisY);
    m_skyHillTerrainRender.SetPosition(SkyHillOffset);
    m_skyHillTerrainRender.Update();
    m_skyHillModelRender.Init(SkyHillModelPath, nullptr, 0, enModelUpAxisY);
    m_skyHillModelRender.SetPosition(SkyHillOffset);
    m_skyHillModelRender.Update();
    // 木や草花のタイル。画面の外や遠くのタイルは描かない。
    LoadTiles(SkyHillPropsPathFormat, SkyHillTileBounds, SkyHillTileCount, m_skyHillTiles);
    {{
        // 当たり判定。平らな床と、歩ける範囲を囲む見えない壁、段・足場・橋・家の箱。
        // 位置をずらしたモデルのワールド行列を渡すので、当たり判定も同じだけずれる。
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(SkyHillCollisionPath, nullptr, 0, enModelUpAxisY);
        collisionModel.SetPosition(SkyHillOffset);
        collisionModel.Update();
        m_physicsStaticObjects[ForestAreaCount].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }}

    // 試験用に敵をオフにしているときは、戦闘（敵・壁）を作らない。
    if (EnemiesEnabled) InitializeBattles();

    // 落下時に戻る地点（進行順）。森 → 風見の丘。風見の丘の岩の柱は1本ごとに地点がある。
    m_returnPoints = {{
{returns_text}
    }};
    return true;
}}

void Stage::InitializeBattles()
{{
    // 配置元：森は design.py、風見の丘は build_stage3.py（どちらもAI制作）。
    // 先頭のMainBattleAreaCount個が主ルート（壁あり）。前の主ルートをクリアしないと次は始まらない。
    // 残りは寄り道や道中の敵（壁なし）。素通りもでき、ゴールの条件には含めない。
{"".join(b + chr(10) for b in battles)}    // 壁が開いたときに見せる視点（主ルートの順）。開いた出口や、ゴールを映す。
    m_clearFocusSettings = {{
{focus_text}
    }};
}}

void Stage::LoadTiles(const char* pathFormat, const TileBounds* bounds, int count, std::vector<Tile>& tiles)
{{
    for (int i = 0; i < count; ++i)
    {{
        char tilePath[160];
        sprintf_s(tilePath, pathFormat, i);
        Tile tile;
        tile.model = std::make_unique<ModelRender>();
        // レイトレーシングには登録する（登録しないと、そのモデルの環境光・映り込みの色がおかしくなる）。
        tile.model->Init(tilePath, nullptr, 0, enModelUpAxisY);
        // 風見の丘のタイルなので、ほかの風見の丘のモデルと同じだけ奥へずらす。
        tile.model->SetPosition(SkyHillOffset);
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
    // 戻る地点より900以上下に落ちたか、くぼ地・谷・小川に落ちたら、戻る地点へ移す。
    // 風見の丘の尾根道（高さ420）や岩の柱（高さ1020）から落ちたときも、この判定で戻る。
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
    // 試験用に敵をオフにしているときは、戦闘の処理をしない。
    if (!EnemiesEnabled) return;
    // 谷底へ落ちた敵（尾根道から吹き飛ばした敵など）が残り、戦闘の壁が永久に開かなくなることを防ぐ。
    for (Enemy* enemy : m_enemyManager->GetEnemies())
        if (enemy != nullptr && enemy->IsStart() && enemy->IsActive() && enemy->GetPosition().y < -800.0f)
        {{
            enemy->Deactivate();
            // 落とした敵も、倒した数に入れる。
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
    for (ModelRender& render : m_areaRenders) render.Draw(rc);
    m_skyHillTerrainRender.Draw(rc);
    m_skyHillModelRender.Draw(rc);
    DrawTiles(rc, m_skyHillTiles);
    if (!EnemiesEnabled) return;
    for (BattleArea& area : m_battleAreas) area.Render(rc);
}}

bool Stage::AreBattlesCleared() const
{{
    // 試験用に敵をオフにしているときは、いつでもゴールできる。
    if (!EnemiesEnabled) return true;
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

// AI制作：ステージ「巨大な森 → 風見の丘」。
// 小さな鳥が、エサを求めて巨大な森を抜け、その先の風見の丘を越えて、空の庭（ゴール）を目指す。
// 前半の森：1 草むらの小道 → 2 倒木の橋 → 3 根っこの広場（戦闘1）→ 4 キノコの段々 → 5 岩の飛び石
//           → 6 大樹の根元（戦闘2）→ 7 森の出口
// 後半の風見の丘（前のステージをそのまま、奥へずらして置く）：岩の谷間 → 森の谷と小川 → 段々の坂
//           → 村の広場（戦闘3）→ 裏通りと屋根の上 → 谷の橋 → 崖の尾根道 → 遺跡の回廊（戦闘4）
//           → 見張り塔 → 岩の柱渡り → 空の庭（戦闘5・ゴール）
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
    // 風見の丘の見た目の1タイル。モデルと、カメラからの距離を調べるための範囲（X・Z）。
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
    // くぼ地・谷・小川に落ちたかを調べる。
    bool IsFallenIntoZone(const Vector3& position) const;

    // 森のエリアの数（見た目と当たり判定のモデルの数）。
    static constexpr int ForestAreaCount = {F_AREAS};
    // 風見の丘のタイルの数。build_stage3.pyが書き出したファイルの数と同じにする。
    static constexpr int SkyHillTileCount = {len(TILES)};
    // 壁で道をふさぐ主ルートの戦闘の数。配列の先頭から、この数だけが主ルート（森2つ＋風見の丘3つ）。
    static constexpr int MainBattleAreaCount = {main_count};
    // 寄り道（壁なし）を含めた戦闘の数。
    static constexpr int BattleAreaCount = {battle_count};
    // 落下時に戻る地点の数。
    static constexpr int ReturnPointCount = {len(returns)};

    // 森のエリアごとの見た目（カメラに映らないエリアは、モデルごと描画が省かれる）。
    std::array<ModelRender, ForestAreaCount> m_areaRenders;
    // 風見の丘の地形と、建物・段・橋。
    ModelRender m_skyHillTerrainRender;
    ModelRender m_skyHillModelRender;
    // 風見の丘の木や草花のタイル。
    std::vector<Tile> m_skyHillTiles;
    // 当たり判定。森のエリアごと（ForestAreaCount個）＋風見の丘（1個）。
    std::array<PhysicsStaticObject, ForestAreaCount + 1> m_physicsStaticObjects;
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
    // ゴールの位置。風見の丘の空の庭の奥（高さ{goal[1]:.0f}）。
    Vector3 m_goalPosition{{ {f(goal[0])}, {f(goal[1])}, {f(goal[2])} }};
}};
'''


def write_crlf_bom(path, text):
    path.write_bytes(b'\xef\xbb\xbf' + text.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))


write_crlf_bom(OUT / 'Stage.cpp', stage_cpp)
write_crlf_bom(OUT / 'Stage.h', stage_h)
json.dump(dict(cameras=CAMERA_COUNT, main=main_count, battles=battle_count, enemies=enemy_count, returns=len(returns),
               goal=goal, tiles=len(TILES)), open(OUT / 'summary.json', 'w'), ensure_ascii=False)
print('cameras', CAMERA_COUNT, 'main', main_count, 'battles', battle_count, 'enemies', enemy_count, 'returns', len(returns), 'goal', goal)
