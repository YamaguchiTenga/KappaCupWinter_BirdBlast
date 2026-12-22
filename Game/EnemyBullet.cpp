#include "stdafx.h"
#include "EnemyBullet.h"
#include <cmath>

void EnemyBullet::Configure()
{
    if (m_appearance == Appearance::GoblinArrow)
    {
        // Quaternius制作の矢を変換したモデル。矢先が原点で、+Zを向いている。
        // Yが上・+Zが矢先のモデルなので、Z-up用の90度補正を入れずに読み込む。
        m_modelRender.Init("Assets/modelData/Bullets/GoblinArrow/GoblinArrow.tkm", nullptr, 0, enModelUpAxisY);
    }
    else if (m_appearance == Appearance::BatSoundWave)
    {
        m_modelRender.Init("Assets/modelData/Bullets/EnemyProjectiles/BatSoundWave.tkm");
    }
    else
    {
        m_modelRender.Init("Assets/modelData/Bullets/EnemyProjectiles/MushroomSpore.tkm");
    }

    // 旧EnemyShotと同じ大きさ・寿命を使い、見た目だけを変更する。
    m_collisionSize = { 10.0f, 10.0f, 10.0f };
    m_limitTime = 2.0f;
}

void EnemyBullet::Fire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team)
{
    Bullet::Fire(position, moveSpeed, team);
    m_spinAngle = 0.0f;
    m_transform.m_rotation = Quaternion::Identity;

    // 音波の輪の穴と矢先を、弾の進行方向へ向ける。上下に飛ぶ場合も傾きを合わせる。
    const bool needsDirection = m_appearance == Appearance::BatSoundWave ||
        m_appearance == Appearance::GoblinArrow;
    if (needsDirection && moveSpeed.Length() > 0.001f)
    {
        const float horizontalLength = std::sqrt(moveSpeed.x * moveSpeed.x + moveSpeed.z * moveSpeed.z);
        const float pitch = std::atan2(moveSpeed.y, horizontalLength);
        m_transform.m_rotation.SetRotationX(-pitch);

        Quaternion horizontalRotation;
        horizontalRotation.SetRotationYFromDirectionXZ(moveSpeed);
        m_transform.m_rotation.Multiply(horizontalRotation);
    }

    // 再利用前の位置が描画されないよう、発射位置をモデルにもすぐ反映する。
    Actor::Update();
}

void EnemyBullet::Move(float deltaTime)
{
    Bullet::Move(deltaTime);

    if (m_appearance == Appearance::MushroomSpore)
    {
        // 親から渡された時間はSPEEDの影響を受けるため、回転も移動と一緒に遅くなる。
        constexpr float spinSpeed = 180.0f; // 胞子が1秒で回る角度（度）。
        m_spinAngle = std::fmod(m_spinAngle + spinSpeed * deltaTime, 360.0f);
        m_transform.m_rotation.SetRotationDegY(m_spinAngle);
    }
}
