#include "stdafx.h"
#include "LoadingScreen.h"
#include "Title.h"
#include "Game.h"
#include "Result.h"
#include "Stage.h"
#include "PlayRecord.h"
#include <cmath>

namespace
{
    // ほかのどの画面よりもあとに描くための優先度（大きいほどあとに描かれ、上に重なる）。
    const int LoadingPriority = 200;
    const float FadeInTime = 0.35f;    // 前の画面の上で暗くする時間（秒）
    const float FadeOutTime = 0.4f;    // ロード画面を消す時間（秒）
    // ロード画面を最低限見せる時間（秒）。読み込みが速くても、一瞬で消えてちらつかないようにする。
    const float MinShowTime = 1.5f;
    // ステージの読み込みが終わってから、さらに待つフレーム数（最初の数フレームは重いことがあるため）。
    const int ReadyWaitFrames = 3;

    const Vector3 LogoPosition(0.0f, 120.0f, 0.0f);
    const Vector3 NowLoadingPosition(620.0f, -440.0f, 0.0f);
    // 4個に増やしても、アイコン全体の中心は元の位置に保つ。
    const Vector3 FirstMedalPosition(512.5f, -360.0f, 0.0f);
    const float MedalSpacing = 95.0f;
    const float MedalSize = 80.0f;
    const char* MedalFiles[] = {
        "Assets/UI/Adventure/Medal_Laser.DDS",
        "Assets/UI/Adventure/Medal_Wind.DDS",
        "Assets/UI/Adventure/Medal_Bomb.DDS",
        "Assets/UI/Adventure/Medal_Sword.DDS"
    };
}

void LoadingScreen::Begin(Next next, IGameObject* previous, bool isAlreadyBlack)
{
    LoadingScreen* loading = NewGO<LoadingScreen>(LoadingPriority, "loadingScreen");
    loading->m_next = next;
    loading->m_previous = previous;
    if (isAlreadyBlack)
    {
        // すでに真っ黒なので、暗くする段階を飛ばす。
        loading->m_alpha = 1.0f;
    }
}

bool LoadingScreen::Start()
{
    m_background.Init("Assets/UI/Loading/Background.DDS", 1920.0f, 1080.0f);
    m_logo.Init("Assets/UI/Title/Logo.DDS", 1100.0f * 0.7f, 330.0f * 0.7f);
    m_logo.SetPosition(LogoPosition);
    m_nowLoading.Init("Assets/UI/Loading/NowLoading.DDS", 520.0f, 90.0f);
    m_nowLoading.SetPosition(NowLoadingPosition);
    // 画像の登録数と配列の大きさが一致していることを、ビルド時に確認する。
    static_assert(sizeof(MedalFiles) / sizeof(MedalFiles[0]) == MedalCount);
    for (int i = 0; i < MedalCount; ++i)
    {
        m_medals[i].Init(MedalFiles[i], MedalSize, MedalSize);
    }
    m_birds.Init();
    SetAlpha(m_alpha);
    return true;
}

void LoadingScreen::SetAlpha(float alpha)
{
    m_alpha = alpha < 0.0f ? 0.0f : (alpha > 1.0f ? 1.0f : alpha);
    const Vector4 color(1.0f, 1.0f, 1.0f, m_alpha);
    m_background.SetMulColor(color);
    m_logo.SetMulColor(color);
    m_nowLoading.SetMulColor(color);
    for (SpriteRender& medal : m_medals) medal.SetMulColor(color);
    m_birds.SetAlpha(m_alpha);
}

void LoadingScreen::Update()
{
    // 読み込みで止まったフレームは、経過時間がとても長くなる。演出が飛ばないように上限をつける。
    float deltaTime = g_gameTime->GetFrameDeltaTime();
    if (deltaTime > 0.05f) deltaTime = 0.05f;
    m_time += deltaTime;
    m_phaseTime += deltaTime;
    ++m_phaseFrames;

    switch (m_phase)
    {
    case Phase::FadeIn:
        SetAlpha(m_alpha + deltaTime / FadeInTime);
        if (m_alpha >= 1.0f)
        {
            // 真っ暗になったので、前の画面を消す（消えるのは次のフレームの最初）。
            if (m_previous != nullptr)
            {
                DeleteGO(m_previous);
                m_previous = nullptr;
            }
            m_phase = Phase::Show;
            m_phaseTime = 0.0f;
            m_phaseFrames = 0;
        }
        break;
    case Phase::Show:
        // 前の画面が消え、ロード画面が1回は画面に出てから、次の画面を作る。
        if (m_phaseFrames >= 2)
        {
            SpawnNext();
            m_phase = Phase::Wait;
            m_phaseFrames = 0;
        }
        break;
    case Phase::Wait:
        if (!IsNextReady())
        {
            m_phaseFrames = 0;
        }
        else if (m_phaseFrames >= ReadyWaitFrames && m_phaseTime >= MinShowTime)
        {
            m_phase = Phase::FadeOut;
            m_phaseTime = 0.0f;
        }
        break;
    case Phase::FadeOut:
        SetAlpha(m_alpha - deltaTime / FadeOutTime);
        if (m_alpha <= 0.0f)
        {
            DeleteGO(this);
        }
        break;
    }

    // メダルを順番に跳ねさせる（止まっていないことが分かるように）。
    for (int i = 0; i < MedalCount; ++i)
    {
        const float wave = std::sin(m_time * 6.0f - i * 0.9f);
        const float jump = wave > 0.0f ? wave * 24.0f : 0.0f;
        m_medals[i].SetPosition(FirstMedalPosition + Vector3(MedalSpacing * i, jump, 0.0f));
        m_medals[i].Update();
    }
    // 鳥は、ロード画面が出ている間（前の画面を暗くしている間と、消している間を除く）だけ新しく出す。
    m_birds.Update(deltaTime, m_phase == Phase::Show || m_phase == Phase::Wait);
    m_background.Update();
    m_logo.Update();
    m_nowLoading.Update();
}

void LoadingScreen::SpawnNext()
{
    switch (m_next)
    {
    case Next::Title:
        NewGO<Title>(0, "title");
        break;
    case Next::Game:
        NewGO<Game>(0, "game");
        break;
    case Next::Result:
    {
        Result* result = NewGO<Result>(0, "result");
        if (!GetPlayRecord().isCleared) result->SetGameOver();
        break;
    }
    }
}

bool LoadingScreen::IsNextReady() const
{
    // 通常はゲーム開始時だけ使う。旧来の呼び出しでも、軽い画面の準備を待てるようにする。
    if (m_next == Next::Title)
    {
        Title* title = FindGO<Title>("title");
        return title != nullptr && title->IsStart();
    }
    if (m_next == Next::Result)
    {
        Result* result = FindGO<Result>("result");
        return result != nullptr && result->IsStart();
    }
    // ゲーム開始時は、ステージの読み込み完了まで待つ。
    Stage* stage = FindGO<Stage>("stage");
    return stage != nullptr && stage->IsStart();
}

void LoadingScreen::Render(RenderContext& rc)
{
    if (m_alpha <= 0.0f) return;
    m_background.Draw(rc);
    // 前の画面の上で暗くしている間は、背景だけ（黒く）出す。
    if (m_phase == Phase::FadeIn)
    {
        return;
    }
    m_logo.Draw(rc);
    // 鳥は文字より先に描き、「NOW LOADING」の後ろを通るようにする。
    m_birds.Draw(rc);
    m_nowLoading.Draw(rc);
    for (SpriteRender& medal : m_medals) medal.Draw(rc);
}
