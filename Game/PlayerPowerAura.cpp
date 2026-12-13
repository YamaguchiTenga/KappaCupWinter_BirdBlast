#include "stdafx.h"
#include "PlayerPowerAura.h"
#include "Player.h"

bool PlayerPowerAura::Start()
{
    m_player = FindGO<Player>("player");
    m_skeleton.Init("Assets/modelData/Player/Player_WithGunMount.tks");
    // 写した骨のワールド行列を、そのまま使えるようにする。
    m_skeleton.SetMarkPlayAnimation();

    ModelInitData visual;
    visual.m_tkmFilePath = "Assets/modelData/Player/Player_WithGunMount.tkm";
    visual.m_fxFilePath = "Assets/shader/powerAura.fx";
    visual.m_vsEntryPointFunc = "VSMain";
    visual.m_vsSkinEntryPointFunc = "VSMainSkin";
    visual.m_psEntryPointFunc = "PSMain";
    visual.m_modelUpAxis = enModelUpAxisZ;
    visual.m_skeleton = &m_skeleton;
    visual.m_expandConstantBuffer = &m_surfaceParameters;
    visual.m_expandConstantBufferSize = sizeof(m_surfaceParameters);
    // 加算発光を使わず薄く重ね、体の色や模様を残す。裏面は描かない。
    visual.m_alphaBlendMode = AlphaBlendMode_Trans;
    visual.m_isDepthWrite = false;
    m_surfaceRender.InitForwardRendering(visual);
    m_surfaceRender.SetShadowCasterFlag(false);

    visual.m_expandConstantBuffer = &m_glowParameters;
    m_glowRender.InitForwardRendering(visual);
    m_glowRender.SetShadowCasterFlag(false);
    return true;
}

void PlayerPowerAura::Update()
{
    if (m_player == nullptr)
    {
        return;
    }

    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    const bool isPowerActive = m_player->GetAbilityController().IsPowerActive();
    // 0.15秒で現れ、解除後は0.2秒で消える。
    if (isPowerActive)
    {
        m_opacity += deltaTime / 0.15f;
        if (m_opacity > 1.0f)
        {
            m_opacity = 1.0f;
        }
    }
    else
    {
        m_opacity -= deltaTime / 0.2f;
        if (m_opacity < 0.0f)
        {
            m_opacity = 0.0f;
        }
    }

    if (m_opacity <= 0.0f)
    {
        m_elapsedTime = 0.0f;
        return;
    }

    m_elapsedTime += deltaTime;
    const Vector3 eye = g_camera3D->GetPosition();
    // 体表は0.6、外側は4だけ広げる。小さな距離に抑え、炎のような離れた形にしない。
    m_surfaceParameters.animation = Vector4(m_elapsedTime, m_opacity, 0.6f, 0.0f);
    m_glowParameters.animation = Vector4(m_elapsedTime, m_opacity, 4.0f, 1.0f);
    m_surfaceParameters.eyePosition = Vector4(eye.x, eye.y, eye.z, 1.0f);
    m_glowParameters.eyePosition = m_surfaceParameters.eyePosition;

    // 歩き・攻撃・ジャンプの伸縮を含む、現在の描画姿勢へ追従する。
    for (int bone = 0; bone < m_skeleton.GetNumBones(); ++bone)
    {
        m_skeleton.SetBoneLocalMatrix(bone, m_player->GetBoneWorldMatrix(bone));
    }
    // 写した行列はすでにワールド座標なので、追加の移動・回転は掛けない。
    m_skeleton.Update(g_matIdentity);

    // このTRSは画面内判定にも使う。骨で動く頂点の実際の位置は、上で写した行列から求める。
    m_surfaceRender.SetTRS(m_player->GetPosition(), m_player->GetRotation(), m_player->GetScale());
    m_surfaceRender.Update();
    m_glowRender.SetTRS(m_player->GetPosition(), m_player->GetRotation(), m_player->GetScale());
    m_glowRender.Update();
}

void PlayerPowerAura::Render(RenderContext& rc)
{
    if (m_opacity > 0.0f)
    {
        m_surfaceRender.Draw(rc);
        m_glowRender.Draw(rc);
    }
}
