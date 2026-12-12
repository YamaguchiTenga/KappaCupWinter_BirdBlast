#include "stdafx.h"
#include "PlayerHpUI.h"
#include "Player.h"
#include <cmath>

namespace
{
    // m_position は、左端の宝石の中心。バーと数字はそこからの位置で置く。
    const float GemSize = 64.0f;
    const float BarWidth = 360.0f;
    const float BarHeight = 26.0f;
    // 宝石の中心から見た、バーの左端（縦は真ん中）の位置。宝石の後ろからバーが伸びるように少し重ねる。
    const Vector3 BarOffset{ 20.0f, 0.0f, 0.0f };
    // 宝石の中心から見た、数字の左上の位置。文字は「左上」を基準に置かれるので、バーの少し上に置く。
    const Vector3 TextOffset{ 45.0f, 43.0f, 0.0f };

    const float TrailWaitTime = 0.4f;     // 薄い色のバーが縮み始めるまでの時間（秒）。
    const float TrailShrinkSpeed = 0.6f;  // 薄い色のバーが縮む速さ（1秒でバー全体の6割）。
    const float LowHpRatio = 0.3f;        // この割合以下になったら点滅させる。
    const float BlinkSpeed = 6.0f;        // 点滅の速さ（約1回/秒）。
}

bool PlayerHpUI::Start()
{
    m_player = FindGO<Player>("player");

    m_gemRender.Init("Assets/UI/Adventure/HpGem.DDS", GemSize, GemSize);
    m_trackRender.Init("Assets/UI/Adventure/HpTrack2.DDS", BarWidth, BarHeight);
    m_trailRender.Init("Assets/UI/Adventure/HpTrail.DDS", BarWidth, BarHeight);
    m_fillRender.Init("Assets/UI/Adventure/HpFill2.DDS", BarWidth, BarHeight);

    //左端・縦の真ん中を基準にして、横幅を変えてもバーの左端が動かないようにする。
    const Vector2 leftCenter{ 0.0f, 0.5f };
    m_trackRender.SetPivot(leftCenter);
    m_trailRender.SetPivot(leftCenter);
    m_fillRender.SetPivot(leftCenter);

    m_gemRender.SetPosition(m_position);
    m_trackRender.SetPosition(m_position + BarOffset);
    m_trailRender.SetPosition(m_position + BarOffset);
    m_fillRender.SetPosition(m_position + BarOffset);
    m_gemRender.Update();
    m_trackRender.Update();
    m_trailRender.Update();
    m_fillRender.Update();

    //数字は白。どんな背景でも読めるよう、濃い茶色のふちを付ける。
    m_hpText.SetPosition(m_position + TextOffset);
    m_hpText.SetColor(1.0f, 1.0f, 1.0f, 1.0f);
    m_hpText.SetScale(0.6f);
    m_hpText.SetShadowParam(true, 2.0f, Vector4(0.25f, 0.14f, 0.05f, 1.0f));

    if (m_player != nullptr)
    {
        m_trailRatio = static_cast<float>(m_player->GetHp()) / m_player->GetMaxHp();
    }
    Update();
    return true;
}

void PlayerHpUI::Update()
{
    if (m_player == nullptr)
    {
        return;
    }

    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    m_time += deltaTime;

    const int hp = m_player->GetHp();
    const int maxHp = m_player->GetMaxHp();
    wchar_t hpText[32];
    swprintf_s(hpText, L"%d / %d", hp, maxHp);
    m_hpText.SetText(hpText);

    // HPの割合を小数で求め、バーの横幅に反映する。
    // 赤いバー：HP70/100なら横幅は0.7倍。
    const float hpRatio = static_cast<float>(hp) / maxHp;

    // 薄い色のバー：
    // ・HPが減った（赤いバーより長い）→ 少し待ってから、赤いバーの長さまで縮める。
    // ・HPが増えた（赤いバーより短い）→ すぐ赤いバーに合わせる。
    if (m_trailRatio > hpRatio)
    {
        if (m_trailWaitTimer > 0.0f)
        {
            m_trailWaitTimer -= deltaTime;
        }
        else
        {
            m_trailRatio -= TrailShrinkSpeed * deltaTime;
            if (m_trailRatio < hpRatio)
            {
                m_trailRatio = hpRatio;
            }
        }
    }
    else
    {
        m_trailRatio = hpRatio;
        // 次にダメージを受けたとき、待ってから縮み始めるよう準備しておく。
        m_trailWaitTimer = TrailWaitTime;
    }

    m_fillRender.SetScale({ hpRatio, 1.0f, 1.0f });
    m_trailRender.SetScale({ m_trailRatio, 1.0f, 1.0f });

    // HPが少ないときは、赤いバーを明るくしたり暗くしたりして危ないことを知らせる。
    float brightness = 1.0f;
    if (hpRatio <= LowHpRatio)
    {
        brightness = 0.8f + 0.2f * std::sin(m_time * BlinkSpeed);
    }
    m_fillRender.SetMulColor(Vector4(brightness, brightness, brightness, 1.0f));

    m_fillRender.Update();
    m_trailRender.Update();
}

void PlayerHpUI::Render(RenderContext& rc)
{
    if (IsVisible() && m_player != nullptr)
    {
        //奥から順に：濃い木の色 → 薄い色（減った分）→ 赤 → 宝石（バーの左端を隠す）→ 数字
        m_trackRender.Draw(rc);
        m_trailRender.Draw(rc);
        m_fillRender.Draw(rc);
        m_gemRender.Draw(rc);
        m_hpText.Draw(rc);
    }
}
