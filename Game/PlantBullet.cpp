#include "stdafx.h"
#include "PlantBullet.h"
#include "SporeArea.h"

void PlantBullet::Configure()
{
    m_modelRender.Init("Assets/modelData/Bullets/PlayerSphere.tkm");
    // 仮の見た目として、既存の敵弾の球を6倍にする。
    m_transform.m_scale = { 6.0f, 6.0f, 6.0f };

    m_collisionSize = { 60.0f, 60.0f, 60.0f };

    m_limitTime = 3.0f;
}

//発射された後の移動を計算
void PlantBullet::Move(float deltaTime)
{
    m_moveSpeed.y -= Gravity * deltaTime;

    m_transform.m_position += m_moveSpeed * deltaTime;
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
