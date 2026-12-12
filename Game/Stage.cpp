#include "stdafx.h"
#include "Stage.h"
#include "EnemyManager.h"
#include "Player.h"
#include <cmath>

namespace
{
    // 橋の下にある谷の範囲。斜面に引っかかっても、橋より下へ落ちたら復帰させる。
    const float GorgeMinX = -900.0f;
    const float GorgeMaxX = 3700.0f;
    const float GorgeMinZ = 11850.0f;
    const float GorgeMaxZ = 13150.0f;
    const float GorgeFallHeight = -150.0f;
}

Stage::Stage() {}

Stage::~Stage()
{
    if (sky != nullptr) DeleteGO(sky);
}

bool Stage::Start()
{
    // AI制作：DiscoveryStageの主ルート。岩の障害物と横の小部屋は配置しない。
    sky = NewGO<SkyCube>(0, "sky");
    sky->SetType(enSkyCubeType_DayToon_2);
    sky->SetScale(1500.0f);
    sky->SetLuminance(0.8f);
    if (m_player != nullptr) sky->SetPosition(m_player->GetPosition());
    m_modelRender.Init("Assets/modelData/Floor/DiscoveryStage/DiscoveryStage.tkm", nullptr, 0, enModelUpAxisY);
    m_modelRender.Update();
    for (int i = 0; i < 6; ++i)
    {
        char path[160];
        sprintf_s(path, "Assets/modelData/Floor/DiscoveryStage/DiscoveryStageProps_%d.tkm", i);
        auto model = std::make_unique<ModelRender>();
        model->Init(path, nullptr, 0, enModelUpAxisY);
        model->Update();
        m_scenery.push_back(std::move(model));
    }
    ModelRender collisionModel;
    collisionModel.Init("Assets/modelData/Floor/DiscoveryStage/DiscoveryStageCollision.tkm", nullptr, 0, enModelUpAxisY);
    collisionModel.Update();
    m_physicsStaticObject.CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    InitializeBattles();
    m_returnPoints = {
        Vector3(0.0f, 0.0f, -650.0f),
        Vector3(0.0f, 0.0f, 3000.0f),
        Vector3(1800.0f, 0.0f, 7600.0f),
        Vector3(1800.0f, 0.0f, 10700.0f),
        Vector3(600.0f, 0.0f, 11400.0f),
        Vector3(600.0f, -250.0f, 14900.0f),
        Vector3(2400.0f, 0.0f, 17750.0f),
        Vector3(2650.0f, 0.0f, 20800.0f),
        Vector3(2400.0f, 600.0f, 21800.0f),
        Vector3(2400.0f, 600.0f, 23800.0f)
    };
    return true;
}

void Stage::InitializeBattles()
{
    // 配置元：DiscoveryStage/DiscoveryStageLayout.json（build_stage.pyのBATTLES）。
    // 先頭のMainBattleAreaCount個が主ルート（壁あり）。前の主ルートをクリアしないと次は始まらない。
    // 残りは道中の敵（壁なし）。素通りもでき、ゴールの条件には含めない。
    // 3：崖下の広場。左右の高台（高さ140）にアーチャー。段差から登るか、風で落とすか、ボムを投げ込む
    m_battleAreas[0].Initialize(Vector3(1800.0f, 0.0f, 6300.0f), Vector3(1250.0f, 600.0f, 950.0f),
        Vector3(1800.0f, 0.0f, 7330.0f), 1100.0f, 0.0f,
        {
            { Vector3(620.0f, 143.0f, 5950.0f), EnemyType::GoblinArcher },
            { Vector3(620.0f, 143.0f, 6550.0f), EnemyType::GoblinArcher },
            { Vector3(2980.0f, 143.0f, 6450.0f), EnemyType::GoblinArcher },
            { Vector3(1500.0f, 3.0f, 6500.0f), EnemyType::Mushroom },
            { Vector3(2100.0f, 3.0f, 6650.0f), EnemyType::Mushroom },
            { Vector3(1800.0f, 3.0f, 6850.0f), EnemyType::Mushroom },
        }, nullptr, true);

    // 7：大広場。全種類の混合戦。風で集めてボム、POWERで一掃
    m_battleAreas[1].Initialize(Vector3(2400.0f, 0.0f, 18900.0f), Vector3(1600.0f, 600.0f, 1150.0f),
        Vector3(2400.0f, 0.0f, 20230.0f), 1100.0f, 0.0f,
        {
            { Vector3(1000.0f, 143.0f, 19700.0f), EnemyType::GoblinArcher },
            { Vector3(3800.0f, 143.0f, 19700.0f), EnemyType::GoblinArcher },
            { Vector3(2000.0f, 3.0f, 18600.0f), EnemyType::Mushroom },
            { Vector3(2400.0f, 3.0f, 18600.0f), EnemyType::Mushroom },
            { Vector3(2800.0f, 3.0f, 18600.0f), EnemyType::Mushroom },
            { Vector3(2000.0f, 3.0f, 19000.0f), EnemyType::Mushroom },
            { Vector3(2400.0f, 3.0f, 19000.0f), EnemyType::Mushroom },
            { Vector3(2800.0f, 3.0f, 19000.0f), EnemyType::Mushroom },
            { Vector3(2200.0f, 3.0f, 19400.0f), EnemyType::Mushroom },
            { Vector3(2600.0f, 3.0f, 19400.0f), EnemyType::Mushroom },
            { Vector3(1700.0f, 3.0f, 19300.0f), EnemyType::Plant },
            { Vector3(2000.0f, 420.0f, 19500.0f), EnemyType::Bat },
            { Vector3(2900.0f, 420.0f, 19500.0f), EnemyType::Bat },
        }, &m_battleAreas[0], true);

    // 9：ボスの闘技場。ボスができるまでの仮の敵。壁は入口側に置き、入ると後ろが閉じる
    m_battleAreas[2].Initialize(Vector3(2400.0f, 600.0f, 24900.0f), Vector3(1350.0f, 600.0f, 1000.0f),
        Vector3(2400.0f, 600.0f, 23430.0f), 1100.0f, 0.0f,
        {
            { Vector3(1000.0f, 1053.0f, 25100.0f), EnemyType::GoblinArcher },
            { Vector3(3800.0f, 1053.0f, 25100.0f), EnemyType::GoblinArcher },
            { Vector3(2100.0f, 1053.0f, 26200.0f), EnemyType::GoblinArcher },
            { Vector3(2700.0f, 1053.0f, 26200.0f), EnemyType::GoblinArcher },
            { Vector3(2100.0f, 603.0f, 24800.0f), EnemyType::Mushroom },
            { Vector3(2700.0f, 603.0f, 24800.0f), EnemyType::Mushroom },
            { Vector3(2400.0f, 603.0f, 25200.0f), EnemyType::Plant },
            { Vector3(1900.0f, 1050.0f, 25400.0f), EnemyType::Bat },
            { Vector3(2900.0f, 1050.0f, 25400.0f), EnemyType::Bat },
        }, &m_battleAreas[1], true);

    // 2：森の道。レーザーの基本。素通りもできる
    m_battleAreas[3].Initialize(Vector3(0.0f, 0.0f, 3000.0f), Vector3(1000.0f, 600.0f, 750.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-300.0f, 3.0f, 3200.0f), EnemyType::Mushroom },
            { Vector3(250.0f, 3.0f, 3350.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 3.0f, 3550.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 4：森の通路。素通りもできる
    m_battleAreas[4].Initialize(Vector3(1800.0f, 0.0f, 8400.0f), Vector3(450.0f, 600.0f, 600.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(1650.0f, 3.0f, 8800.0f), EnemyType::Mushroom },
            { Vector3(1950.0f, 3.0f, 8900.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 5：谷の橋。コウモリの急降下を上下の照準で落とす
    m_battleAreas[5].Initialize(Vector3(600.0f, 0.0f, 11700.0f), Vector3(700.0f, 800.0f, 450.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(300.0f, 420.0f, 12300.0f), EnemyType::Bat },
            { Vector3(900.0f, 450.0f, 12750.0f), EnemyType::Bat },
            { Vector3(600.0f, 400.0f, 13200.0f), EnemyType::Bat },
        }, nullptr, false);

    // 6：胞子の窪地。植物の弱点と胞子。岩を盾にして位置取りする
    m_battleAreas[6].Initialize(Vector3(600.0f, -250.0f, 15400.0f), Vector3(1100.0f, 600.0f, 850.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(150.0f, -247.0f, 15900.0f), EnemyType::Plant },
            { Vector3(1100.0f, -247.0f, 15150.0f), EnemyType::Plant },
            { Vector3(500.0f, -247.0f, 15450.0f), EnemyType::Mushroom },
            { Vector3(850.0f, -247.0f, 15950.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 8：塔を登る。足場の上にキノコ、屋上にアーチャー、周りにコウモリ。素通り（登るだけ）もできる
    m_battleAreas[7].Initialize(Vector3(2400.0f, 0.0f, 21800.0f), Vector3(1300.0f, 900.0f, 1250.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(2920.0f, 243.0f, 22340.0f), EnemyType::Mushroom },
            { Vector3(1880.0f, 423.0f, 22320.0f), EnemyType::Mushroom },
            { Vector3(2400.0f, 603.0f, 21650.0f), EnemyType::GoblinArcher },
            { Vector3(1900.0f, 450.0f, 21000.0f), EnemyType::Bat },
            { Vector3(2950.0f, 700.0f, 21650.0f), EnemyType::Bat },
        }, nullptr, false);
    // 壁が開いたときに見せる視点（主ルートの順）。
    // 崖下の広場・大広場は開いた出口を、ボスの闘技場はゴールを映す。
    m_clearFocusSettings = {
        CameraFocusRequest{ Vector3(1800.0f, 950.0f, 6300.0f), Vector3(1800.0f, 250.0f, 7400.0f) },
        CameraFocusRequest{ Vector3(2400.0f, 1050.0f, 19300.0f), Vector3(2400.0f, 250.0f, 20300.0f) },
        CameraFocusRequest{ Vector3(2400.0f, 1800.0f, 23900.0f), Vector3(2400.0f, 700.0f, 25500.0f) },
    };
}

void Stage::SetBattleDependencies(Player* player, EnemyManager* enemyManager)
{
    m_player = player;
    m_enemyManager = enemyManager;
}

bool Stage::IsFallenIntoGorge(const Vector3& position) const
{
    const bool insideX = GorgeMinX < position.x && position.x < GorgeMaxX;
    const bool insideZ = GorgeMinZ < position.z && position.z < GorgeMaxZ;
    return insideX && insideZ && position.y < GorgeFallHeight;
}

void Stage::UpdateFallRecovery()
{
    const Vector3 position = m_player->GetPosition();
    const Vector3& returnPoint = m_returnPoints[m_returnPointIndex];
    if (position.y < returnPoint.y - 900.0f || IsFallenIntoGorge(position))
    {
        // ステージの落下対策のみ。HPペナルティ・回復・スコアは追加しない。
        m_player->ReturnToStagePoint(returnPoint);
        return;
    }
    if (!m_player->IsOnGround()) return;
    for (int i = m_returnPointIndex + 1; i < ReturnPointCount; ++i)
    {
        const Vector3 offset = position - m_returnPoints[i];
        if (offset.x * offset.x + offset.z * offset.z < 480.0f * 480.0f && std::abs(offset.y) < 100.0f)
            m_returnPointIndex = i;
    }
}

void Stage::Update()
{
    if (m_player == nullptr || !m_player->IsStart() || m_enemyManager == nullptr || !m_enemyManager->IsStart()) return;
    UpdateFallRecovery();
    sky->SetPosition(m_player->GetPosition());
    // 谷底へ落ちた敵が残り、戦闘の壁が永久に開かなくなることを防ぐ。
    for (Enemy* enemy : m_enemyManager->GetEnemies())
        if (enemy != nullptr && enemy->IsStart() && enemy->IsActive() && enemy->GetPosition().y < -800.0f)
            enemy->Deactivate();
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
    m_modelRender.Draw(rc);
    for (auto& model : m_scenery) model->Draw(rc);
    for (BattleArea& area : m_battleAreas) area.Render(rc);
}

bool Stage::AreBattlesCleared() const
{
    // 道中の壁なし戦闘は任意。主ルート3区間の全滅を確認する。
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
}
