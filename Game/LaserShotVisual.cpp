#include "stdafx.h"
#include "LaserShotVisual.h"
#include <cmath>

void LaserShotVisual::InitializeModel(ModelRender& model, const char* path)
{
    ModelInitData data;
    data.m_tkmFilePath = path;
    data.m_fxFilePath = "Assets/shader/laserShot.fx";
    data.m_modelUpAxis = enModelUpAxisY;
    data.m_expandConstantBuffer = &m_parameters;
    data.m_expandConstantBufferSize = sizeof(m_parameters);
    data.m_alphaBlendMode = AlphaBlendMode_Add;
    data.m_isDepthWrite = false;
    data.m_cullMode = D3D12_CULL_MODE_BACK;
    model.InitForwardRendering(data);
    model.SetShadowCasterFlag(false);
}

void LaserShotVisual::Initialize()
{
    InitializeModel(m_bulletRender, "Assets/modelData/Bullets/LaserShot/LightBullet.tkm");
    InitializeModel(m_muzzleRender, "Assets/modelData/Bullets/LaserShot/MuzzleRing.tkm");
}

void LaserShotVisual::Fire(const Vector3& position, const Vector3& velocity)
{
    Vector3 direction = velocity;
    if (direction.Length() <= 0.001f)
    {
        direction = Vector3::AxisZ;
    }
    direction.Normalize();
    const float horizontalLength = sqrtf(direction.x * direction.x + direction.z * direction.z);
    m_rotation.SetRotationX(-atan2f(direction.y, horizontalLength));
    if (horizontalLength > 0.001f)
    {
        Quaternion yaw;
        yaw.SetRotationYFromDirectionXZ(direction);
        m_rotation.Multiply(yaw);
    }
    // 既存の発射位置から銃口側へ寄せる。攻撃判定の位置には加算しない。
    m_muzzlePosition = position + direction * 35.0f;
    m_elapsed = 0.0f;
    Update(0.0f, position, true);
}

void LaserShotVisual::Update(float deltaTime, const Vector3& position, bool isBulletActive)
{
    if (!isBulletActive && m_elapsed >= MuzzleDuration)
    {
        return;
    }
    m_elapsed += deltaTime;
    m_parameters.timeAndDuration.x = m_elapsed;
    const Vector3& eye = g_camera3D->GetPosition();
    m_parameters.eyePosition = Vector4(eye.x, eye.y, eye.z, 1.0f);
    if (isBulletActive)
    {
        m_bulletRender.SetTRS(position, m_rotation, Vector3(1.0f, 1.0f, 1.0f));
        m_bulletRender.Update();
    }
    if (m_elapsed < MuzzleDuration)
    {
        m_muzzleRender.SetTRS(m_muzzlePosition, m_rotation, Vector3(1.0f, 1.0f, 1.0f));
        m_muzzleRender.Update();
    }
}

void LaserShotVisual::Draw(RenderContext& rc, bool isBulletActive)
{
    if (isBulletActive)
    {
        m_bulletRender.Draw(rc);
    }
    // 弾が先に命中しても、銃口の輪だけは消え切るまで表示する。
    if (m_elapsed < MuzzleDuration)
    {
        m_muzzleRender.Draw(rc);
    }
}
