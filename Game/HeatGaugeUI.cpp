#include "stdafx.h"
#include "HeatGaugeUI.h"
#include "Player.h"
#include <cmath>

namespace
{
    const float RingSize = 230.0f;               // 輪の直径。
    const float BannerWidth = 200.0f;
    const float BannerHeight = 50.0f;
    const float BannerOffsetY = 140.0f;          // メダルの中心から旗の中心までの高さ。
    const float TextScale = 0.6f;
    // 使っているフォントは、どの文字も幅22・行の高さ約43（大きさ1のとき）。
    // 文字は「左上」を基準に置かれるので、真ん中に置くときはこの値で幅と高さを求めてずらす。
    const float FontCharWidth = 22.0f;
    const float FontLineHeight = 43.0f;
    const float BlinkSpeed = 10.0f;              // OVERHEATの点滅の速さ（1秒あたりの角度。約1.6回/秒）。
}

bool HeatGaugeUI::Start()
{
    m_player = FindGO<Player>("player");

    m_trackRender.Init("Assets/UI/Adventure/HeatRingTrack.DDS", RingSize, RingSize);
    m_trackRender.SetPosition(m_position);//UIBaseの基準位置を画像へ設定する
    m_trackRender.Update();//表示位置・回転・大きさを描画用に反映する。

    //輪の画像を、heatRing.fxで熱の量だけ描く。
    SpriteInitData initData{};//データを入れるためのinitDataというインスタンスを作る。{}中身が空なのではSpriteInitDataに既に入っている初期値をつかうということ
    initData.m_ddsFilePath[0] = "Assets/UI/Adventure/HeatRingFill.DDS";
    initData.m_width = static_cast<UINT>(RingSize);
    initData.m_height = static_cast<UINT>(RingSize);
    initData.m_alphaBlendMode = AlphaBlendMode_Trans;//上に重ねる画像の透明度を見て、下の背景をどれだけ見せるかを決める
    initData.m_fxFilePath = "Assets/shader/heatRing.fx";
    initData.m_expandConstantBuffer = &m_fillRatio;//シェーダーのHeatRingParamsに、この値が毎回送られる
    initData.m_expandConstantBufferSize = sizeof(m_fillRatio);
    m_fillRender.Init(initData);//オーバーロードによりデータを入れていく方が使われる
    m_fillRender.SetPosition(m_position);
    m_fillRender.Update();

    //3色の旗は、同じ位置に重ねておき、状態に合わせて1枚だけ描く。
    const Vector3 bannerPosition = m_position + Vector3(0.0f, BannerOffsetY, 0.0f);
    m_speedBannerRender.Init("Assets/UI/Adventure/Banner_Speed.DDS", BannerWidth, BannerHeight);
    m_powerBannerRender.Init("Assets/UI/Adventure/Banner_Power.DDS", BannerWidth, BannerHeight);
    m_overheatBannerRender.Init("Assets/UI/Adventure/Banner_Overheat.DDS", BannerWidth, BannerHeight);
    m_speedBannerRender.SetPosition(bannerPosition);
    m_powerBannerRender.SetPosition(bannerPosition);
    m_overheatBannerRender.SetPosition(bannerPosition);
    m_speedBannerRender.Update();
    m_powerBannerRender.Update();
    m_overheatBannerRender.Update();

    //旗の上の文字は白。どんな背景でも読めるよう、濃い茶色のふちを付ける。
    m_bannerText.SetScale(TextScale);
    m_bannerText.SetColor(1.0f, 1.0f, 1.0f, 1.0f);
    m_bannerText.SetShadowParam(true, 2.0f, Vector4(0.25f, 0.14f, 0.05f, 1.0f));

    Update();
    return true;
}

void HeatGaugeUI::Update()
{
    if (m_player == nullptr)
    {
        return;
    }

    m_time += g_gameTime->GetFrameDeltaTime();

    //現在のヒート量を表示割合に反映する。
    const auto& ability = m_player->GetAbilityController();
    m_fillRatio = ability.GetGaugeRatio();

    //状態から、出す旗と文字を決める。NORMALのときは何も出さず、画面をすっきりさせる。
    const wchar_t* text = L"";
    m_bannerType = BannerType::None;
    if (ability.IsOverheat())
    {
        m_bannerType = BannerType::Overheat;
        text = L"OVERHEAT";
    }
    else if (ability.IsSpeedActive())
    {
        m_bannerType = BannerType::Speed;
        text = L"SPEED";
    }
    else if (ability.IsPowerActive())
    {
        m_bannerType = BannerType::Power;
        text = L"POWER";
    }

    //OVERHEATの間は、輪を点滅させて「今は使えない」ことを目立たせる。
    //sinは-1〜1を行き来するので、0.55〜1.0の間で明るさが揺れる。
    float brightness = 1.0f;
    if (m_bannerType == BannerType::Overheat)
    {
        brightness = 0.775f + 0.225f * std::sin(m_time * BlinkSpeed);
    }
    m_fillRender.SetMulColor(Vector4(brightness, brightness, brightness, 1.0f));

    //文字数から幅を求め、旗の真ん中に来るよう左上の位置を決める。
    //例：SPEED（5文字）なら幅は 5 × 22 × 0.6 = 66 なので、真ん中から左へ33ずらす。
    m_bannerText.SetText(text);
    const float textWidth = static_cast<float>(wcslen(text)) * FontCharWidth * TextScale;
    const float textHeight = FontLineHeight * TextScale;
    //旗は布の部分が少し上にあるので、真ん中より4だけ上に合わせる。
    const Vector3 center = m_position + Vector3(0.0f, BannerOffsetY + 4.0f, 0.0f);
    m_bannerText.SetPosition(center + Vector3(-textWidth * 0.5f, textHeight * 0.5f, 0.0f));
}

void HeatGaugeUI::Render(RenderContext& rc)
{
    // 非表示に設定されている場合は描画しない。
    if (!IsVisible())
    {
        return;
    }

    m_trackRender.Draw(rc);
    m_fillRender.Draw(rc);//空の輪の上に、熱の色の輪を重ねる

    if (m_isBannerHidden || m_bannerType == BannerType::None)
    {
        return;
    }
    switch (m_bannerType)
    {
    case BannerType::Speed:
        m_speedBannerRender.Draw(rc);
        break;
    case BannerType::Power:
        m_powerBannerRender.Draw(rc);
        break;
    case BannerType::Overheat:
        m_overheatBannerRender.Draw(rc);
        break;
    default:
        break;
    }
    m_bannerText.Draw(rc);
}
