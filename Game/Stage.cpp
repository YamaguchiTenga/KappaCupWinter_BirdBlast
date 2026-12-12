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

    // 1：最初の広場。地上の敵で武器の使い分けを試す。
    m_battleAreas[0].Initialize(1100.0f, 1450.0f, 2900.0f,
        {
            { Vector3(-350.0f, 0.0f, 1900.0f), EnemyType::Plant },
            { Vector3(350.0f, 0.0f, 2050.0f), EnemyType::Mushroom },
            { Vector3(-650.0f, 0.0f, 2250.0f), EnemyType::Mushroom },
            { Vector3(650.0f, 0.0f, 2350.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 0.0f, 2500.0f), EnemyType::Mushroom }
        });

    // 2：岩を遮蔽物にしながら、低い足場の弓兵へ近づく。
    m_battleAreas[1].Initialize(4500.0f, 4800.0f, 6500.0f,
        {
            { Vector3(-850.0f, 80.0f, 5620.0f), EnemyType::GoblinArcher },
            { Vector3(850.0f, 80.0f, 5620.0f), EnemyType::GoblinArcher },
            { Vector3(-350.0f, 0.0f, 5350.0f), EnemyType::Mushroom },
            { Vector3(350.0f, 0.0f, 5450.0f), EnemyType::Mushroom },
            { Vector3(-700.0f, 0.0f, 6000.0f), EnemyType::Mushroom },
            { Vector3(700.0f, 0.0f, 6100.0f), EnemyType::Mushroom }
        }, &m_battleAreas[0]);

    // 3：空中の敵と地上の敵。ここを抜けると段差と橋がある。
    m_battleAreas[2].Initialize(8000.0f, 8300.0f, 10000.0f,
        {
            { Vector3(-450.0f, 200.0f, 9000.0f), EnemyType::Bat },
            { Vector3(450.0f, 200.0f, 9300.0f), EnemyType::Bat },
            { Vector3(-700.0f, 0.0f, 8700.0f), EnemyType::Mushroom },
            { Vector3(700.0f, 0.0f, 8850.0f), EnemyType::Mushroom },
            { Vector3(-300.0f, 0.0f, 9500.0f), EnemyType::Mushroom },
            { Vector3(300.0f, 0.0f, 9600.0f), EnemyType::Mushroom }
        }, &m_battleAreas[1]);

    // 4：橋の先の混合戦。正面だけでなく左右の足場にも注意する。
    m_battleAreas[3].Initialize(12380.0f, 12680.0f, 14000.0f,
        {
            { Vector3(-850.0f, 80.0f, 13120.0f), EnemyType::GoblinArcher },
            { Vector3(850.0f, 80.0f, 13120.0f), EnemyType::GoblinArcher },
            { Vector3(0.0f, 200.0f, 13500.0f), EnemyType::Bat },
            { Vector3(-450.0f, 0.0f, 12900.0f), EnemyType::Mushroom },
            { Vector3(450.0f, 0.0f, 13000.0f), EnemyType::Mushroom },
            { Vector3(-650.0f, 0.0f, 13600.0f), EnemyType::Mushroom },
            { Vector3(650.0f, 0.0f, 13700.0f), EnemyType::Mushroom }
        }, &m_battleAreas[2]);

    // 5：最後の広場。全種類の敵を倒すと、ゴールへ進める。
    m_battleAreas[4].Initialize(15900.0f, 16200.0f, 18000.0f,
        {
            { Vector3(-850.0f, 80.0f, 17120.0f), EnemyType::GoblinArcher },
            { Vector3(850.0f, 80.0f, 17120.0f), EnemyType::GoblinArcher },
            { Vector3(-350.0f, 200.0f, 17400.0f), EnemyType::Bat },
            { Vector3(350.0f, 200.0f, 17600.0f), EnemyType::Bat },
            { Vector3(-600.0f, 0.0f, 16600.0f), EnemyType::Mushroom },
            { Vector3(600.0f, 0.0f, 16700.0f), EnemyType::Mushroom },
            { Vector3(-300.0f, 0.0f, 17200.0f), EnemyType::Mushroom },
            { Vector3(300.0f, 0.0f, 17300.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 0.0f, 17700.0f), EnemyType::Mushroom }
        }, &m_battleAreas[3]);
    return true;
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
    return m_battleAreas.back().IsCleared();
}
