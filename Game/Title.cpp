#include "stdafx.h"
#include "Title.h"
#include "LoadingScreen.h"
#include <cmath>

namespace
{
    // 画面の座標は、真ん中が(0,0)、右が+X、上が+Y（1920x1080）。
    const Vector3 LogoPosition(0.0f, 230.0f, 0.0f);
    const float LogoWidth = 1100.0f;
    const float LogoHeight = 330.0f;
    // 1つ目のボタンの位置と、ボタンどうしの縦の間隔。
    const Vector3 FirstButtonPosition(0.0f, -150.0f, 0.0f);
    const float ButtonSpacing = 110.0f;
    const float ButtonWidth = 400.0f;
    const float ButtonHeight = 96.0f;
    const Vector3 HintPosition(0.0f, -440.0f, 0.0f);
    // 「はじめる」を押してから、画面が真っ黒になるまでの時間（秒）。
    const float StartFadeTime = 0.5f;

    const char* ButtonOnFiles[] = { "Assets/UI/Title/Button_Start_On.DDS", "Assets/UI/Title/Button_Quit_On.DDS" };
    const char* ButtonOffFiles[] = { "Assets/UI/Title/Button_Start_Off.DDS", "Assets/UI/Title/Button_Quit_Off.DDS" };
}

bool Title::Start()
{
    m_soundManager.Initialize();
    // 画像だけで背景を作る。ステージ・当たり判定・ゲーム用オブジェクトは生成しない。
    m_background.Init("Assets/UI/Title/White.DDS", 1920.0f, 1080.0f);
    m_background.SetMulColor(Vector4(0.10f, 0.18f, 0.13f, 1.0f));
    m_background.Update();

    // ロード画面にも使っている鳥の画像から、1コマずつ切り出して動かす。
    SpriteInitData birdData{};
    birdData.m_ddsFilePath[0] = "Assets/UI/Loading/BirdWalk_Normal.DDS";
    birdData.m_width = 430;
    birdData.m_height = 430;
    birdData.m_alphaBlendMode = AlphaBlendMode_Trans;
    birdData.m_fxFilePath = "Assets/shader/birdSheet.fx";
    birdData.m_expandConstantBuffer = &m_birdSheetParams;
    birdData.m_expandConstantBufferSize = sizeof(m_birdSheetParams);
    m_bird.Init(birdData);
    m_bird.SetPosition(Vector3(-600.0f, -190.0f, 0.0f));
    m_bird.Update();

    m_logo.Init("Assets/UI/Title/Logo.DDS", LogoWidth, LogoHeight);
    m_logo.SetPosition(LogoPosition);
    m_logo.Update();
    for (int i = 0; i < Item_Count; ++i)
    {
        m_buttonOn[i].Init(ButtonOnFiles[i], ButtonWidth, ButtonHeight);
        m_buttonOff[i].Init(ButtonOffFiles[i], ButtonWidth, ButtonHeight);
        const Vector3 position = FirstButtonPosition + Vector3(0.0f, -ButtonSpacing * i, 0.0f);
        m_buttonOn[i].SetPosition(position);
        m_buttonOff[i].SetPosition(position);
        m_buttonOn[i].Update();
        m_buttonOff[i].Update();
    }
    m_hint.Init("Assets/UI/Title/Hint.DDS", 560.0f, 50.0f);
    m_hint.SetPosition(HintPosition);
    m_hint.Update();
    // 白い板を画面いっぱいに広げ、黒を掛けて使う。透明度はUpdateで決める。
    m_fade.Init("Assets/UI/Title/White.DDS", 1920.0f, 1080.0f);
    m_fade.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, 1.0f));
    m_fade.Update();
    return true;
}

void Title::Update()
{
    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    m_time += deltaTime;
    // 0.55秒で12コマを一巡する。その場で歩く鳥を、メニューの左側に表示する。
    const float birdPhase = std::fmod(m_time, 0.55f) / 0.55f;
    m_birdSheetParams.frame = static_cast<float>(static_cast<int>(birdPhase * 12.0f));
    m_bird.Update();

    // ロゴをゆっくり上下に揺らす（止まった絵に見えないように）。
    m_logo.SetPosition(LogoPosition + Vector3(0.0f, std::sin(m_time * 1.5f) * 8.0f, 0.0f));
    m_logo.Update();

    if (m_startTimer >= 0.0f)
    {
        // 「はじめる」を押したあと：暗くしてからゲームを始める。
        m_startTimer += deltaTime;
        const float alpha = m_startTimer / StartFadeTime;
        m_fade.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, alpha > 1.0f ? 1.0f : alpha));
        m_fade.Update();
        if (m_startTimer >= StartFadeTime)
        {
            // 真っ黒になったので、ロード画面に切り替えてからゲームを作る。
            // ステージの読み込みは、ここでゲームを開始するときに行う。
            LoadingScreen::Begin(LoadingScreen::Next::Game, nullptr, true);
            DeleteGO(this);
        }
        return;
    }

    // 起動時もタイトルへ戻ったときも、0.35秒かけて黒い板を透明にする。
    float fadeAlpha = 1.0f - m_time / 0.35f;
    if (fadeAlpha < 0.0f) fadeAlpha = 0.0f;
    m_fade.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, fadeAlpha));
    m_fade.Update();

    const int move = m_menuInput.UpdateMove();
    if (move != 0)
    {
        // 上下で選ぶ。端まで行ったら反対の端へ回る。
        m_selected = (m_selected + move + Item_Count) % Item_Count;
        SoundManager::PlaySE(SoundManager::Effect::WeaponSelected);
    }
    UpdateButtons();

    if (g_pad[0]->IsTrigger(enButtonA))
    {
        SoundManager::PlaySE(SoundManager::Effect::WeaponDecided);
        if (m_selected == Item_Start)
        {
            m_startTimer = 0.0f;
        }
        else
        {
            // 「おわる」：ウィンドウを閉じる（メインループが終わる）。
            PostQuitMessage(0);
        }
    }
}

void Title::UpdateButtons()
{
    // 選ばれているボタンだけ、少し大きく脈打たせる。
    const float pulse = 1.0f + std::sin(m_time * 6.0f) * 0.03f;
    for (int i = 0; i < Item_Count; ++i)
    {
        m_buttonOn[i].SetScale(Vector3(pulse, pulse, 1.0f));
        m_buttonOn[i].Update();
    }
}

void Title::Render(RenderContext& rc)
{
    m_background.Draw(rc);
    m_bird.Draw(rc);
    m_logo.Draw(rc);
    for (int i = 0; i < Item_Count; ++i)
    {
        if (i == m_selected) m_buttonOn[i].Draw(rc);
        else m_buttonOff[i].Draw(rc);
    }
    m_hint.Draw(rc);
    m_fade.Draw(rc);
}
