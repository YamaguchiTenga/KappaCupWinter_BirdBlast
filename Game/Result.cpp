#include "stdafx.h"
#include "Result.h"
#include "Game.h"
#include "Title.h"
#include "gameObject/GameObjectManager.h"
#include "LoadingScreen.h"
#include "StageBackdrop.h"
#include "PlayRecord.h"
#include <cmath>
#include <cstdio>
#include <cwchar>
#include <initializer_list>

namespace
{
    // 画面の座標は、真ん中が(0,0)、右が+X、上が+Y（1920x1080）。
    const Vector3 HeadPosition(0.0f, 380.0f, 0.0f);
    const Vector3 PanelPosition(0.0f, 20.0f, 0.0f);
    const float PanelWidth = 820.0f;
    const float PanelHeight = 470.0f;
    // 板の中の、数字の右端と各行の縦の位置（文字は左上が基準なので、上端の位置）。
    const float ValueRightX = 360.0f;
    const float TimeTopY = 182.0f;
    const float CountTopY = 72.0f;
    const float ValueScale = 1.6f;
    // 文字1つの幅（ゲームの文字は等幅。倍率1で約22）。右そろえに使う。
    const float CharWidth = 22.0f;
    const Vector3 RankPosition(250.0f, -90.0f, 0.0f);
    const float RankSize = 180.0f;
    const Vector3 FirstButtonPosition(0.0f, -300.0f, 0.0f);
    const float ButtonSpacing = 105.0f;
    const Vector3 HintPosition(0.0f, -495.0f, 0.0f);

    // 数字が数え上がる時間と、ランクが出てくる時刻（秒）。
    const float CountUpTime = 1.0f;
    const float RankAppearTime = 1.3f;
    const float LeaveFadeTime = 0.5f;
    const float BackgroundDarkenTime = 0.35f; // 終了した場面を徐々に暗くする秒数。
    const float BackgroundOpacity = 0.55f; // 黒い板の濃さ。背景の鳥が見える程度にする。

    // ランクの基準。遊んでみて調整する。敵は全部で86体（主ルートの戦闘だけなら37体）。
    // ステージは「巨大な森」＋「風見の丘」で、前（風見の丘だけ）の約2倍の長さ。
    const float RankSTime = 720.0f;    // 12分以内で
    const int RankSCount = 68;         // 68体以上ならS（全体の約8割）
    const float RankATime = 1020.0f;   // 17分以内で
    const int RankACount = 48;         // 48体以上ならA（全体の約5.5割）

    const char* RankFiles[] = { "Assets/UI/Result/Rank_S.DDS", "Assets/UI/Result/Rank_A.DDS", "Assets/UI/Result/Rank_B.DDS" };
    const char* ButtonOnFiles[] = { "Assets/UI/Title/Button_Retry_On.DDS", "Assets/UI/Title/Button_ToTitle_On.DDS" };
    const char* ButtonOffFiles[] = { "Assets/UI/Title/Button_Retry_Off.DDS", "Assets/UI/Title/Button_ToTitle_Off.DDS" };

    // 文字を、右端がrightXになるように置く。
    void PlaceRight(FontRender& font, const wchar_t* text, float rightX, float topY, float scale)
    {
        const float width = static_cast<float>(wcslen(text)) * CharWidth * scale;
        font.SetText(text);
        font.SetPosition(Vector3(rightX - width, topY, 0.0f));
    }
}

Result::~Result()
{
    if (m_backdrop != nullptr) DeleteGO(m_backdrop);
    if (m_backgroundGame != nullptr) DeleteGO(m_backgroundGame);
}

bool Result::Start()
{
    m_soundManager.Initialize();
    // Gameから来たときは、読み込み済みのステージをそのまま使う。
    // 単独でResultを作った場合だけ、従来の背景を用意する。
    if (m_backgroundGame == nullptr)
    {
        m_backdrop = NewGO<StageBackdrop>(0, "stageBackdrop");
        m_backdrop->SetMode(StageBackdrop::Mode::Orbit);
    }
    m_backgroundDarken.Init("Assets/UI/Title/White.DDS", 1920.0f, 1080.0f);
    m_backgroundDarken.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, 0.0f));
    m_backgroundDarken.Update();

    m_head.Init(m_isGameOver ? "Assets/UI/Result/Head_GameOver.DDS" : "Assets/UI/Result/Head_Clear.DDS", 1100.0f, 200.0f);
    m_head.SetPosition(HeadPosition);
    m_head.Update();
    // ゲームオーバーのときは「クリアタイム」ではおかしいので、「プレイタイム」と書いた板を使う（12/17）。
    m_panel.Init(m_isGameOver ? "Assets/UI/Result/Panel_GameOver.DDS" : "Assets/UI/Result/Panel.DDS", PanelWidth, PanelHeight);
    m_panel.SetPosition(PanelPosition);
    m_panel.Update();
    for (int i = 0; i < Rank_Count; ++i)
    {
        m_rank[i].Init(RankFiles[i], RankSize, RankSize);
        m_rank[i].SetPosition(RankPosition);
    }
    for (int i = 0; i < Item_Count; ++i)
    {
        m_buttonOn[i].Init(ButtonOnFiles[i], 400.0f, 96.0f);
        m_buttonOff[i].Init(ButtonOffFiles[i], 400.0f, 96.0f);
        const Vector3 position = FirstButtonPosition + Vector3(0.0f, -ButtonSpacing * i, 0.0f);
        m_buttonOn[i].SetPosition(position);
        m_buttonOff[i].SetPosition(position);
        m_buttonOn[i].Update();
        m_buttonOff[i].Update();
    }
    m_hint.Init("Assets/UI/Title/Hint.DDS", 560.0f, 50.0f);
    m_hint.SetPosition(HintPosition);
    m_hint.Update();
    m_fade.Init("Assets/UI/Title/White.DDS", 1920.0f, 1080.0f);
    m_fade.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, 0.0f));
    m_fade.Update();

    // 数字の文字：板の茶色に合わせる。
    for (FontRender* font : { &m_timeText, &m_countText, &m_noRankText })
    {
        font->SetScale(ValueScale);
        font->SetColor(0.27f, 0.16f, 0.08f, 1.0f);
    }
    PlaceRight(m_noRankText, L"-", RankPosition.x + 20.0f, RankPosition.y + 40.0f, ValueScale * 1.5f);
    m_noRankText.SetScale(ValueScale * 1.5f);

    m_rankResult = DecideRank();
    UpdateNumbers();
    return true;
}

Result::Rank Result::DecideRank() const
{
    const PlayRecord& record = GetPlayRecord();
    if (record.playTime <= RankSTime && record.defeatedCount >= RankSCount) return Rank_S;
    if (record.playTime <= RankATime && record.defeatedCount >= RankACount) return Rank_A;
    return Rank_B;
}

void Result::UpdateNumbers()
{
    const PlayRecord& record = GetPlayRecord();
    // 0〜1：数え上げの進み具合。
    float rate = m_time / CountUpTime;
    if (rate > 1.0f) rate = 1.0f;

    // クリアタイムは「分:秒.1/10秒」。
    const float shownTime = record.playTime * rate;
    const int minutes = static_cast<int>(shownTime) / 60;
    const float seconds = shownTime - static_cast<float>(minutes * 60);
    wchar_t timeText[32];
    swprintf_s(timeText, L"%02d:%04.1f", minutes, seconds);
    PlaceRight(m_timeText, timeText, ValueRightX, TimeTopY, ValueScale);

    wchar_t countText[16];
    swprintf_s(countText, L"%d", static_cast<int>(static_cast<float>(record.defeatedCount) * rate + 0.5f));
    PlaceRight(m_countText, countText, ValueRightX, CountTopY, ValueScale);
}

void Result::Update()
{
    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    m_time += deltaTime;
    // 背景を徐々に暗くする。文字やボタンはこの板より後に描く。
    float darkenRate = m_time / BackgroundDarkenTime;
    if (darkenRate > 1.0f) darkenRate = 1.0f;
    m_backgroundDarken.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, BackgroundOpacity * darkenRate));
    m_backgroundDarken.Update();
    UpdateNumbers();

    // ランクは、少し遅れて大きい状態から縮みながら出てくる。
    if (m_time >= RankAppearTime)
    {
        float t = (m_time - RankAppearTime) / 0.25f;
        if (t > 1.0f) t = 1.0f;
        const float scale = 1.8f - 0.8f * t;
        m_rank[m_rankResult].SetScale(Vector3(scale, scale, 1.0f));
        m_rank[m_rankResult].Update();
    }

    if (m_leaveTimer >= 0.0f)
    {
        // 決定したあと：暗くしてから次の画面へ。
        m_leaveTimer += deltaTime;
        const float alpha = m_leaveTimer / LeaveFadeTime;
        m_fade.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, alpha > 1.0f ? 1.0f : alpha));
        m_fade.Update();
        if (m_leaveTimer >= LeaveFadeTime)
        {
            // ロード画面も更新できるようにする。Resultの削除時に背景のGameも片づける。
            GameObjectManager::GetInstance()->SetPaused(nullptr);
            if (m_selected == Item_Retry)
            {
                // ゲームを作り直すときは、ステージを読み込むロード画面を使う。
                LoadingScreen::Begin(LoadingScreen::Next::Game, nullptr, true);
            }
            else
            {
                // 軽いタイトルへは、ロード画面を挟まず直接切り替える。
                NewGO<Title>(0, "title");
            }
            DeleteGO(this);
        }
        return;
    }

    const int move = m_menuInput.UpdateMove();
    if (move != 0)
    {
        m_selected = (m_selected + move + Item_Count) % Item_Count;
        SoundManager::PlaySE(SoundManager::Effect::WeaponSelected);
    }
    const float pulse = 1.0f + std::sin(m_time * 6.0f) * 0.03f;
    m_buttonOn[m_selected].SetScale(Vector3(pulse, pulse, 1.0f));
    m_buttonOn[m_selected].Update();

    // 数え上げが終わるまでは決定できない（記録を見ずに飛ばさないように）。
    if (m_time >= CountUpTime && g_pad[0]->IsTrigger(enButtonA))
    {
        SoundManager::PlaySE(SoundManager::Effect::WeaponDecided);
        m_leaveTimer = 0.0f;
    }
}

void Result::Render(RenderContext& rc)
{
    m_backgroundDarken.Draw(rc);
    m_head.Draw(rc);
    m_panel.Draw(rc);
    m_timeText.Draw(rc);
    m_countText.Draw(rc);
    if (m_isGameOver) m_noRankText.Draw(rc);
    else if (m_time >= RankAppearTime) m_rank[m_rankResult].Draw(rc);
    for (int i = 0; i < Item_Count; ++i)
    {
        if (i == m_selected) m_buttonOn[i].Draw(rc);
        else m_buttonOff[i].Draw(rc);
    }
    m_hint.Draw(rc);
    m_fade.Draw(rc);
}
