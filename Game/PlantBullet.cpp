#include "stdafx.h"
#include "PlantBullet.h"
#include "SporeArea.h"
#include <cmath>

void PlantBullet::Configure()
{
    m_modelRender.Init("Assets/modelData/Bullets/PlantSeed/PlantSeed.tkm");
    // AI制作の葉付きの種。モデル自体を直径約44で作っているため、等倍で表示する。
    m_transform.m_scale = { 1.0f, 1.0f, 1.0f };

    m_collisionSize = { 60.0f, 60.0f, 60.0f };

    m_limitTime = 3.0f;
}

void PlantBullet::Fire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team)
{
    Bullet::Fire(position, moveSpeed, team);
    m_spinAngle = 0.0f;
    m_transform.m_rotation.SetRotationYFromDirectionXZ(moveSpeed);
}

//発射された後の移動を計算
void PlantBullet::Move(float deltaTime)
{
    m_moveSpeed.y -= Gravity * deltaTime;

    m_transform.m_position += m_moveSpeed * deltaTime;

    // 移動と同じdeltaTimeを使い、SPEED中は種の回転もゆっくりにする。
    constexpr float spinSpeed = 720.0f; // 1秒に2回転。見た目だけを縦に回す速さ。
    m_spinAngle = std::fmod(m_spinAngle + spinSpeed * deltaTime, 360.0f);
    Quaternion rotation;
    rotation.SetRotationDegX(m_spinAngle);
    Quaternion heading;
    heading.SetRotationYFromDirectionXZ(m_moveSpeed);
    rotation.Multiply(heading);
    m_transform.m_rotation = rotation;
}

void PlantBullet::OnHitStage(const Vector3& hitPosition)
{
    // 地形に当たった位置へ種を戻し、胞子エリアを置く位置として使う。
    m_transform.m_position = hitPosition;
    CreateSporeArea();
}

void PlantBullet::OnHitPlayer()
{
    CreateSporeArea();
}

void PlantBullet::CreateSporeArea()
{
    if (!isActive())
    {
        return;
    }

    // 種が再利用されても胞子が残るよう、別のオブジェクトを生成する。
    auto* area = NewGO<SporeArea>(0, "sporeArea");
    area->SetPosition(m_transform.m_position);
    Deactivate();
}
