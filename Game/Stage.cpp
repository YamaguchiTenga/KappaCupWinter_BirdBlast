#include "stdafx.h"
#include "Stage.h"
#include "EnemyManager.h"
#include "Player.h"

Stage::Stage()
{
}

Stage::~Stage()
{
    if (sky != nullptr)
    {
        DeleteGO(sky);
    }
}

bool Stage::Start()
{
    // AI制作：検証用の谷地形と、同じ三角形の当たり判定を移植する。
    sky = NewGO<SkyCube>(0, "sky");
    sky->SetType(enSkyCubeType_DayToon_2);
    sky->SetScale(1500.0f);
    sky->SetLuminance(0.8f);
    if (m_player != nullptr) sky->SetPosition(m_player->GetPosition());
    m_modelRender.Init("Assets/modelData/Floor/ValleyStage/DecoratedBase.tkm", nullptr, 0, enModelUpAxisY);
    m_modelRender.Update();
    for (int i = 0; i < 6; ++i)
    {
        char path[160];
        sprintf_s(path, "Assets/modelData/Floor/ValleyStage/Scenery_%d.tkm", i);
        auto model = std::make_unique<ModelRender>();
        model->Init(path, nullptr, 0, enModelUpAxisY);
        model->Update();
        m_scenery.push_back(std::move(model));
    }
    ModelRender collisionModel;
    collisionModel.Init("Assets/modelData/Floor/ValleyStage/ValleyCollision.tkm", nullptr, 0, enModelUpAxisY);
    collisionModel.Update();
    m_physicsStaticObject.CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());

    InitializeBattles();
    return true;
}

void Stage::InitializeBattles()
{
    // 配置元はValleyStage/Source/PrototypeStage/Layout.json。
    // 本制作の敵とスポナーを使い、検証用のHP1やスコア処理は持ち込まない。
    // 1：主ルートの戦闘。
    // 最初の帰り道が合流する幅全体をふさぎ、寄り道側からの抜け道も防ぐ。
    m_battleAreas[0].Initialize(Vector3(0.000f, 0.000f, 1500.000f), Vector3(1600.000f, 600.000f, 1700.000f),
        Vector3(1450.000f, 212.727f, 4200.000f), 6200.000f, 0.000f,
        {
            { Vector3(-300.000f, 3.000f, 1000.000f), EnemyType::Plant },
            { Vector3(0.000f, 3.000f, 1200.000f), EnemyType::Mushroom },
            { Vector3(260.000f, 3.000f, 1350.000f), EnemyType::Mushroom },
            { Vector3(-200.000f, 3.000f, 1750.000f), EnemyType::Mushroom },
            { Vector3(150.000f, 3.000f, 1950.000f), EnemyType::Mushroom },
            { Vector3(450.000f, 3.000f, 2050.000f), EnemyType::Mushroom },
            { Vector3(650.000f, 423.000f, 1700.000f), EnemyType::Bat },
        }, nullptr, true);

    // 2：主ルートの戦闘。
    m_battleAreas[1].Initialize(Vector3(4200.000f, 360.000f, 6600.000f), Vector3(1700.000f, 600.000f, 1550.000f),
        Vector3(4200.000f, 478.125f, 8700.000f), 2100.000f, 0.000f,
        {
            { Vector3(3445.000f, 483.000f, 6075.000f), EnemyType::GoblinArcher },
            { Vector3(3545.000f, 483.000f, 6075.000f), EnemyType::GoblinArcher },
            { Vector3(3645.000f, 483.000f, 6075.000f), EnemyType::GoblinArcher },
            { Vector3(4950.000f, 543.000f, 6900.000f), EnemyType::GoblinArcher },
            { Vector3(3450.000f, 543.000f, 7400.000f), EnemyType::GoblinArcher },
            { Vector3(4100.000f, 363.000f, 6250.000f), EnemyType::Mushroom },
            { Vector3(4450.000f, 363.000f, 6500.000f), EnemyType::Mushroom },
            { Vector3(4050.000f, 363.000f, 7000.000f), EnemyType::Mushroom },
            { Vector3(4400.000f, 783.000f, 7300.000f), EnemyType::Bat },
        }, &m_battleAreas[0], true);

    // 3：主ルートの戦闘。
    m_battleAreas[2].Initialize(Vector3(4200.000f, 900.000f, 12600.000f), Vector3(1800.000f, 600.000f, 1550.000f),
        Vector3(1000.000f, 900.000f, 13800.000f), 2100.000f, 90.000f,
        {
            { Vector3(3300.000f, 903.000f, 12300.000f), EnemyType::GoblinArcher },
            { Vector3(5100.000f, 903.000f, 12900.000f), EnemyType::GoblinArcher },
            { Vector3(4100.000f, 903.000f, 12400.000f), EnemyType::Mushroom },
            { Vector3(4400.000f, 903.000f, 12700.000f), EnemyType::Mushroom },
            { Vector3(4200.000f, 1343.000f, 12500.000f), EnemyType::Bat },
        }, &m_battleAreas[1], true);

    // 4：主ルートの戦闘。
    m_battleAreas[3].Initialize(Vector3(-1800.000f, 1500.000f, 18500.000f), Vector3(1900.000f, 600.000f, 1600.000f),
        Vector3(-400.000f, 1500.000f, 19150.000f), 4800.000f, 90.000f,
        {
            { Vector3(-2160.000f, 1503.000f, 18200.000f), EnemyType::Mushroom },
            { Vector3(-2160.000f, 1503.000f, 18500.000f), EnemyType::Mushroom },
            { Vector3(-2160.000f, 1503.000f, 18800.000f), EnemyType::Mushroom },
            { Vector3(-1920.000f, 1503.000f, 18200.000f), EnemyType::Mushroom },
            { Vector3(-1920.000f, 1503.000f, 18500.000f), EnemyType::Mushroom },
            { Vector3(-1920.000f, 1503.000f, 18800.000f), EnemyType::Mushroom },
            { Vector3(-1680.000f, 1503.000f, 18200.000f), EnemyType::Mushroom },
            { Vector3(-1680.000f, 1503.000f, 18500.000f), EnemyType::Mushroom },
            { Vector3(-1680.000f, 1503.000f, 18800.000f), EnemyType::Mushroom },
            { Vector3(-1440.000f, 1503.000f, 18200.000f), EnemyType::Mushroom },
            { Vector3(-1440.000f, 1503.000f, 18500.000f), EnemyType::Mushroom },
            { Vector3(-1440.000f, 1503.000f, 18800.000f), EnemyType::Mushroom },
        }, &m_battleAreas[2], true);

    // 5：主ルートの戦闘。
    m_battleAreas[4].Initialize(Vector3(4500.000f, 1500.000f, 21600.000f), Vector3(1800.000f, 600.000f, 1650.000f),
        Vector3(4500.000f, 1258.621f, 24500.000f), 2100.000f, 0.000f,
        {
            { Vector3(3600.000f, 1503.000f, 21800.000f), EnemyType::GoblinArcher },
            { Vector3(5300.000f, 1503.000f, 22200.000f), EnemyType::GoblinArcher },
            { Vector3(4400.000f, 1503.000f, 21500.000f), EnemyType::Mushroom },
            { Vector3(4800.000f, 1503.000f, 21900.000f), EnemyType::Mushroom },
            { Vector3(3800.000f, 1923.000f, 21250.000f), EnemyType::Bat },
            { Vector3(5000.000f, 1953.000f, 22300.000f), EnemyType::Bat },
        }, &m_battleAreas[3], true);

    // 6：主ルートの戦闘。
    m_battleAreas[5].Initialize(Vector3(4500.000f, 1000.000f, 27500.000f), Vector3(1900.000f, 600.000f, 1650.000f),
        Vector3(4500.000f, 1000.000f, 28800.000f), 3040.000f, 0.000f,
        {
            { Vector3(3500.000f, 1003.000f, 27400.000f), EnemyType::GoblinArcher },
            { Vector3(5345.000f, 1123.000f, 27475.000f), EnemyType::GoblinArcher },
            { Vector3(5445.000f, 1123.000f, 27475.000f), EnemyType::GoblinArcher },
            { Vector3(5545.000f, 1123.000f, 27475.000f), EnemyType::GoblinArcher },
            { Vector3(3900.000f, 1003.000f, 27300.000f), EnemyType::Mushroom },
            { Vector3(3900.000f, 1003.000f, 27700.000f), EnemyType::Mushroom },
            { Vector3(4200.000f, 1003.000f, 27300.000f), EnemyType::Mushroom },
            { Vector3(4200.000f, 1003.000f, 27700.000f), EnemyType::Mushroom },
            { Vector3(4500.000f, 1003.000f, 27300.000f), EnemyType::Mushroom },
            { Vector3(4500.000f, 1003.000f, 27700.000f), EnemyType::Mushroom },
            { Vector3(4500.000f, 1423.000f, 28100.000f), EnemyType::Bat },
        }, &m_battleAreas[4], true);

    // 7：寄り道の戦闘。ゴール条件には含めない。
    m_battleAreas[6].Initialize(Vector3(3100.000f, 300.000f, 2300.000f), Vector3(700.000f, 600.000f, 800.000f),
        Vector3(0.000f, 0.000f, 0.000f), 0.000f, 0.000f,
        {
            { Vector3(2950.000f, 303.000f, 2300.000f), EnemyType::Mushroom },
            { Vector3(3350.000f, 303.000f, 2500.000f), EnemyType::Mushroom },
        }, nullptr, false);

    // 8：寄り道の戦闘。ゴール条件には含めない。
    m_battleAreas[7].Initialize(Vector3(7100.000f, 360.000f, 6300.000f), Vector3(700.000f, 600.000f, 950.000f),
        Vector3(0.000f, 0.000f, 0.000f), 0.000f, 0.000f,
        {
            { Vector3(6900.000f, 363.000f, 6100.000f), EnemyType::Mushroom },
            { Vector3(7300.000f, 363.000f, 6500.000f), EnemyType::Mushroom },
        }, nullptr, false);

    // 9：寄り道の戦闘。ゴール条件には含めない。
    m_battleAreas[8].Initialize(Vector3(8050.000f, 1640.000f, 21800.000f), Vector3(650.000f, 600.000f, 750.000f),
        Vector3(0.000f, 0.000f, 0.000f), 0.000f, 0.000f,
        {
            { Vector3(8300.000f, 1643.000f, 22000.000f), EnemyType::GoblinArcher },
        }, nullptr, false);

}

void Stage::SetBattleDependencies(const Player* player, EnemyManager* enemyManager)
{
    m_player = player;
    m_enemyManager = enemyManager;
}

void Stage::Update()
{
    if (m_player != nullptr && m_enemyManager != nullptr)
    {
        // 谷底へ落ちた敵が残り、戦闘の壁が永久に開かなくなることを防ぐ。
        for (Enemy* enemy : m_enemyManager->GetEnemies())
            if (enemy != nullptr && enemy->IsStart() && enemy->IsActive() && enemy->GetPosition().y < -800.0f)
                enemy->Deactivate();
        sky->SetPosition(m_player->GetPosition());
        const Vector3& playerPosition = m_player->GetPosition();
        const float deltaTime = g_gameTime->GetFrameDeltaTime();
        for (BattleArea& area : m_battleAreas)
        {
            area.Update(playerPosition, *m_enemyManager, deltaTime);
        }
    }
}

void Stage::Render(RenderContext& rc)
{
    m_modelRender.Draw(rc);
    for (auto& model : m_scenery) model->Draw(rc);
    for (BattleArea& area : m_battleAreas)
    {
        area.Render(rc);
    }
}

bool Stage::AreBattlesCleared() const
{
    // 寄り道の敵は任意。主ルート6区間の全滅を確認する。
    for (int i = 0; i < MainBattleAreaCount; ++i)
        if (!m_battleAreas[i].IsCleared()) return false;
    return true;
}
