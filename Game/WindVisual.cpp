#include "stdafx.h"
#include "WindVisual.h"

// AI実装：白い螺旋が巻き上がる竜巻。検証用で確認した通常・POWERの見た目を描く。
bool WindVisual::Start()
{
    ModelInitData visual;
    visual.m_tkmFilePath = "Assets/modelData/Weapons/Wind/WindBands.tkm";
    visual.m_fxFilePath = "Assets/shader/windBands.fx";
    visual.m_modelUpAxis = enModelUpAxisY;
    visual.m_expandConstantBuffer = &m_visualParameters;
    visual.m_expandConstantBufferSize = sizeof(m_visualParameters);
    // 明るさを加算せず、白い帯を半透明で重ねる。帯の隙間から鳥が見える。
    visual.m_alphaBlendMode = AlphaBlendMode_Trans;
    visual.m_isDepthWrite = false;
    visual.m_cullMode = D3D12_CULL_MODE_NONE;
    m_modelRender.InitForwardRendering(visual);
    m_modelRender.SetShadowCasterFlag(false);

    visual.m_tkmFilePath = "Assets/modelData/Weapons/Wind/PowerWind.tkm";
    visual.m_fxFilePath = "Assets/shader/powerWind.fx";
    m_powerModelRender.InitForwardRendering(visual);
    m_powerModelRender.SetShadowCasterFlag(false);
    return true;
}

void WindVisual::Show(const Vector3& position, const Vector3& direction, bool isPower)
{
    if (!m_isVisible)
    {
        m_visualParameters.x = 0.0f;
    }
    m_isVisible = true;
    m_position = position;
    m_isPower = isPower;
    if (direction.x * direction.x + direction.z * direction.z > 0.000001f)
    {
        m_rotation.SetRotationYFromDirectionXZ(direction);
    }
}

void WindVisual::Hide()
{
    m_isVisible = false;
    m_visualParameters = Vector4(0.0f, 0.0f, 0.0f, 0.0f);
}

void WindVisual::Update()
{
    if (!m_isVisible)
    {
        return;
    }
    m_visualParameters.x += g_gameTime->GetFrameDeltaTime();
    // 発動直後に急に濃くならないよう、0.12秒かけて帯を表示する。
    m_visualParameters.y = m_visualParameters.x / 0.12f;
    if (m_visualParameters.y > 1.0f)
    {
        m_visualParameters.y = 1.0f;
    }
    if (m_isPower)
    {
        m_powerModelRender.SetTRS(m_position, m_rotation, Vector3::One);
        m_powerModelRender.Update();
    }
    else
    {
        m_modelRender.SetTRS(m_position, m_rotation, Vector3::One);
        m_modelRender.Update();
    }
}

void WindVisual::Render(RenderContext& rc)
{
    if (m_isVisible)
    {
        if (m_isPower)
        {
            m_powerModelRender.Draw(rc);
        }
        else
        {
            m_modelRender.Draw(rc);
        }
    }
}
