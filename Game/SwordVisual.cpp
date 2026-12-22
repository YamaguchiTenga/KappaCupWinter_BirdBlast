#include "stdafx.h"
#include "SwordVisual.h"
#include <cmath>

namespace
{
    // 斬撃・空中回転・POWER突進・命中の火花を、各方向へ1.5倍に拡大する。
    const Vector3 EffectScale(1.5f, 1.5f, 1.5f);

    Quaternion FaceDirection(Vector3 direction)
    {
        const float horizontalLength = std::sqrt(direction.x * direction.x + direction.z * direction.z);
        Quaternion rotation;
        rotation.SetRotationX(-std::atan2(direction.y, horizontalLength));
        direction.y = 0.0f;
        if (direction.Length() < 0.001f) direction = Vector3::AxisZ;
        Quaternion yaw;
        yaw.SetRotationYFromDirectionXZ(direction);
        rotation.Multiply(yaw);
        return rotation;
    }
}

bool SwordVisual::Start()
{
    m_modelRender.Init("Assets/modelData/Weapons/Sword/Sword.tkm", nullptr, 0, enModelUpAxisY);
    const char* paths[4] = {
        "Assets/modelData/Weapons/Sword/FX/GroundSlash.tkm",
        "Assets/modelData/Weapons/Sword/FX/AirSlash.tkm",
        "Assets/modelData/Weapons/Sword/FX/PowerBlade.tkm",
        "Assets/modelData/Weapons/Sword/FX/PowerTrail.tkm"
    };
    ModelInitData visual;
    visual.m_fxFilePath = "Assets/shader/swordEffects.fx";
    visual.m_modelUpAxis = enModelUpAxisY;
    // 輪郭の太い短時間の演出。強い加算発光は使わない。
    visual.m_alphaBlendMode = AlphaBlendMode_Trans;
    visual.m_isDepthWrite = false;
    visual.m_cullMode = D3D12_CULL_MODE_NONE;
    visual.m_expandConstantBufferSize = sizeof(Vector4);
    for (int i = 0; i < 4; ++i)
    {
        m_attackParameters[i] = Vector4(0.0f, 0.0f, static_cast<float>(i), 0.0f);
        visual.m_tkmFilePath = paths[i];
        visual.m_expandConstantBuffer = &m_attackParameters[i];
        m_attackRenders[i].InitForwardRendering(visual);
        m_attackRenders[i].SetShadowCasterFlag(false);
    }
    for (HitSpark& spark : m_hitSparks)
    {
        visual.m_tkmFilePath = "Assets/modelData/Weapons/Sword/FX/HitStar.tkm";
        visual.m_expandConstantBuffer = &spark.parameters;
        spark.render.InitForwardRendering(visual);
        spark.render.SetShadowCasterFlag(false);
    }
    return true;
}

void SwordVisual::Show(const Vector3& position, const Vector3& direction, bool isPower)
{
    m_isVisible = true;
    m_position = position;
    m_rotation = FaceDirection(direction);
    m_scale = 1.0f;
    if (isPower) m_scale = 1.6f;
}

void SwordVisual::ShowAttack(const Vector3& position, const Vector3& direction, const WeaponAnimationState& state)
{
    m_attackPosition = position;
    m_attackDirection = direction;
    m_attackState = state;
}

void SwordVisual::PlayHit(const Vector3& position, bool isPower)
{
    HitSpark& spark = m_hitSparks[m_nextHitSpark];
    m_nextHitSpark = (m_nextHitSpark + 1) % 8;
    spark.position = position;
    // 敵の体に埋もれないよう、カメラ側の表面付近へ出す。
    Vector3 toCamera = g_camera3D->GetPosition() - position;
    if (toCamera.Length() > 0.001f)
    {
        toCamera.Normalize();
        spark.position += toCamera * 45.0f;
    }
    spark.age = 0.0f;
    spark.active = true;
    spark.parameters = Vector4(0.0f, 1.0f, 4.0f, 0.0f);
    if (isPower) spark.parameters.w = 1.0f;
}

void SwordVisual::Hide()
{
    m_isVisible = false;
    m_attackState = {};
    // 命中済みの火花だけは、短い寿命まで消していく。
}

void SwordVisual::Update()
{
    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    if (m_isVisible)
    {
        m_modelRender.SetTRS(m_position, m_rotation, Vector3(m_scale, m_scale, m_scale));
        m_modelRender.Update();
    }
    const auto type = m_attackState.type;
    if (m_isVisible && type != WeaponAnimationState::Type::None)
    {
        Quaternion yaw;
        yaw.SetRotationYFromDirectionXZ(m_attackDirection);
        const Vector3 right(m_attackDirection.z, 0.0f, -m_attackDirection.x);
        Vector3 positions[4] = {
            m_attackPosition + right * 30.0f + Vector3(0.0f, 20.0f, 0.0f),
            m_attackPosition + right * 20.0f + Vector3(0.0f, 6.0f, 0.0f),
            m_attackPosition + right * 24.0f + m_attackDirection * 36.0f + Vector3(0.0f, 14.0f, 0.0f),
            m_attackPosition
        };
        for (int i = 0; i < 4; ++i)
        {
            float opacity = 0.0f;
            if (i == 0 && type == WeaponAnimationState::Type::SwordGround) opacity = 1.0f;
            if (i == 1 && type == WeaponAnimationState::Type::SwordAir) opacity = 1.0f;
            if (i >= 2 && type == WeaponAnimationState::Type::SwordPower) opacity = 1.0f;
            m_attackParameters[i] = Vector4(m_attackState.elapsed, opacity, static_cast<float>(i), 0.0f);
            m_attackRenders[i].SetTRS(positions[i], yaw, EffectScale);
            m_attackRenders[i].Update();
        }
    }
    for (HitSpark& spark : m_hitSparks)
    {
        if (!spark.active) continue;
        spark.age += deltaTime;
        if (spark.age >= 0.18f)
        {
            spark.active = false;
            continue;
        }
        spark.parameters.x = spark.age;
        const Vector3 toCamera = g_camera3D->GetPosition() - spark.position;
        spark.render.SetTRS(spark.position, FaceDirection(toCamera), EffectScale);
        spark.render.Update();
    }
}

void SwordVisual::Render(RenderContext& rc)
{
    if (m_isVisible) m_modelRender.Draw(rc);
    if (m_isVisible && m_attackState.type != WeaponAnimationState::Type::None)
    {
        for (int i = 0; i < 4; ++i)
        {
            if (m_attackParameters[i].y > 0.0f) m_attackRenders[i].Draw(rc);
        }
    }
    for (HitSpark& spark : m_hitSparks)
    {
        if (spark.active) spark.render.Draw(rc);
    }
}
