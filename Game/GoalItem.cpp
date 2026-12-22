#include "stdafx.h"
#include "GoalItem.h"
#include "Player.h"
#include "Stage.h"

bool GoalItem::Start()
{
    m_player = FindGO<Player>("player");
    m_stage = FindGO<Stage>("stage");
    if (m_stage == nullptr) return false;
    m_transform.m_position = m_stage->GetGoalPosition() + Vector3(0.0f, 50.0f, 0.0f);
    m_transform.m_scale.Set(1.0f, 1.0f, 1.0f);
    m_modelRender.Init("Assets/modelData/Items/GoalApple/GoalApple.tkm", nullptr, 0, enModelUpAxisY);
    Actor::Update();

    // 元のリンゴは残し、その表面と周囲に金色の光を重ねる。
    ModelInitData glow;
    glow.m_tkmFilePath = "Assets/modelData/Items/GoalApple/GoalGlow.tkm";
    glow.m_fxFilePath = "Assets/shader/goalItemGlow.fx";
    glow.m_modelUpAxis = enModelUpAxisY;
    glow.m_expandConstantBuffer = &m_glowParameters;
    glow.m_expandConstantBufferSize = sizeof(m_glowParameters);
    glow.m_alphaBlendMode = AlphaBlendMode_Add;
    glow.m_isDepthWrite = false; // 光でほかのモデルの奥行きを書き換えない。
    glow.m_isDepthTest = true;  // 壁や地面の向こう側からは見せない。
    glow.m_cullMode = D3D12_CULL_MODE_NONE;
    m_glowRender.SetRaytracingWorld(false);
    m_glowRender.InitForwardRendering(glow);
    m_glowRender.SetShadowCasterFlag(false);
    m_glowRender.SetTRS(m_transform.m_position, m_transform.m_rotation, m_transform.m_scale);
    m_glowRender.Update();
    const Vector3& eye = g_camera3D->GetPosition();
    m_glowParameters.eyePosition = Vector4(eye.x, eye.y, eye.z, 1.0f);
    return true;
}

void GoalItem::Update()
{
    // まだ取得できない間も、クリアアイテムの場所が分かるように光らせる。
    UpdateGlow();

    if (m_isCollected || m_player == nullptr || m_stage == nullptr || !m_stage->AreBattlesCleared())
    {
        return;
    }

    Vector3 playerCenter = m_player->GetPosition();
    playerCenter.y += 50.0f;
    const float pickupDistance = 60.0f;
    m_isCollected = (playerCenter - m_transform.m_position).Length() <= pickupDistance;
}

void GoalItem::Render(RenderContext& rc)
{
    if (!m_isCollected)
    {
        Actor::Render(rc);
        m_glowRender.Draw(rc);
    }
}

void GoalItem::UpdateGlow()
{
    if (m_isCollected)
    {
        return;
    }

    // 秒数をHLSLへ渡し、ゆっくりした明滅と小さなきらめきを動かす。
    m_glowParameters.animation.x += g_gameTime->GetFrameDeltaTime();
    const Vector3& eye = g_camera3D->GetPosition();
    m_glowParameters.eyePosition = Vector4(eye.x, eye.y, eye.z, 1.0f);
    m_glowRender.Update();
}
