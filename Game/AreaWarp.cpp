#include "stdafx.h"
#include "AreaWarp.h"
#include "Stage.h"
#include "GameCamera.h"
#include <algorithm>

namespace
{
    // ----- 調整用の数値（秒） -----
    const float FadeOutDuration = 0.6f;   // 暗くなるまで
    const float HoldDuration = 0.5f;      // 真っ暗のまま待つ（新しい空の読み込みなどをここで隠す）
    const float FadeInDuration = 0.8f;    // 明るくなるまで
    const float NameDuration = 2.8f;      // エリア名を出している時間（出る・消えるを含む）
    const float NameFadeIn = 0.4f;
    const float NameFadeOut = 0.6f;
    // エリア名の位置（画面の真ん中が0。上がプラス）。
    const float NamePositionY = 260.0f;
    // 12/17：ワープしたあとのエリア名の文字は出さない（明るくなったら、そのまま遊べる）。
    // 処理と画像は残してあるので、出したくなったら true にする。
    const bool ShowAreaName = false;
}

void AreaWarp::Init(Stage* stage, GameCamera* camera)
{
    m_stage = stage;
    m_camera = camera;
    // 白い画像に黒をかけて、黒い板として使う（タイトル画面と同じやり方）。
    m_fade.Init("Assets/UI/Title/White.DDS", 1920.0f, 1080.0f);
    SetFadeAlpha(0.0f);
    m_areaName.Init("Assets/UI/Area/AreaName_Canyon.DDS", 1024.0f, 256.0f);
    m_areaName.SetPosition(Vector3(0.0f, NamePositionY, 0.0f));
    m_areaName.SetMulColor(Vector4(1.0f, 1.0f, 1.0f, 0.0f));
    m_areaName.Update();
}

void AreaWarp::Begin()
{
    if (m_phase != Phase::Idle) return;
    ChangePhase(Phase::FadeOut);
}

void AreaWarp::ChangePhase(Phase next)
{
    m_phase = next;
    m_time = 0.0f;
}

void AreaWarp::SetFadeAlpha(float alpha)
{
    m_fadeAlpha = (std::max)(0.0f, (std::min)(1.0f, alpha));
    m_fade.SetMulColor(Vector4(0.0f, 0.0f, 0.0f, m_fadeAlpha));
    m_fade.Update();
}

void AreaWarp::Tick(float deltaTime)
{
    if (m_phase == Phase::Idle) return;
    m_time += deltaTime;

    switch (m_phase)
    {
    case Phase::FadeOut:
        SetFadeAlpha(m_time / FadeOutDuration);
        if (m_time >= FadeOutDuration)
        {
            SetFadeAlpha(1.0f);
            // 真っ暗になったので、見えないうちに次のエリアへ移す。
            // Stage：プレイヤーの移動・落ちたときの戻る地点・空の入れかえ。
            m_stage->WarpToCanyon();
            // カメラ：新しい場所に一瞬で合わせる（いつものように少しずつ動くと、明るくなったときに大きく振れて見えるため）。
            m_camera->SnapToPlayer();
            ChangePhase(Phase::Hold);
        }
        break;

    case Phase::Hold:
        if (m_time >= HoldDuration) ChangePhase(Phase::FadeIn);
        break;

    case Phase::FadeIn:
        SetFadeAlpha(1.0f - m_time / FadeInDuration);
        if (m_time >= FadeInDuration)
        {
            SetFadeAlpha(0.0f);
            // エリア名を出さない設定なら、ここで演出を終える。
            ChangePhase(ShowAreaName ? Phase::ShowName : Phase::Idle);
        }
        break;

    case Phase::ShowName:
    {
        // 最初の0.4秒で出して、最後の0.6秒で消す。
        float alpha = 1.0f;
        if (m_time < NameFadeIn) alpha = m_time / NameFadeIn;
        if (m_time > NameDuration - NameFadeOut) alpha = (NameDuration - m_time) / NameFadeOut;
        m_nameAlpha = (std::max)(0.0f, (std::min)(1.0f, alpha));
        m_areaName.SetMulColor(Vector4(1.0f, 1.0f, 1.0f, m_nameAlpha));
        m_areaName.Update();
        if (m_time >= NameDuration)
        {
            m_nameAlpha = 0.0f;
            ChangePhase(Phase::Idle);
        }
        break;
    }

    default:
        break;
    }
}

void AreaWarp::Render(RenderContext& rc)
{
    if (m_phase == Phase::ShowName && m_nameAlpha > 0.0f) m_areaName.Draw(rc);
    if (m_fadeAlpha > 0.0f) m_fade.Draw(rc);
}
