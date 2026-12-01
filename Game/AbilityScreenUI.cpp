#include "stdafx.h"
#include "AbilityScreenUI.h"
#include "Player.h"

bool AbilityScreenUI::Start()
{
    m_player = FindGO<Player>("player");

    const float screenWidth = static_cast<float>(g_graphicsEngine->GetFrameBufferWidth());
    const float screenHeight = static_cast<float>(g_graphicsEngine->GetFrameBufferHeight());
    m_darkenRender.Init("Assets/UI/WeaponWheelUI/WeaponWheel_Dim.DDS", screenWidth, screenHeight);
    m_darkenRender.SetPosition(m_position);
    m_darkenRender.SetMulColor(Vector4(1.0f, 1.0f, 1.0f, m_currentDarkenOpacity));
    m_darkenRender.Update();
    return true;
}

void AbilityScreenUI::Update()
{
    if (m_player == nullptr || !m_player->IsStart())
    {
        return;
    }

    //今回目指す透明度の倍率。0なら黒い画像が完全に透明になり、画面は暗くならない
    //毎フレームまず0にして,能力の発動中以外は目標値が0になるようにする
    float targetOpacity = 0.0f;

    //プレイヤーが持っている能力の管理クラスを、コピーせず参照で受け取る。
    const AbilityController& ability = m_player->GetAbilityController();

    //SPEEDかPOWERのどちらかが発動中なら
    if (ability.IsSpeedActive() || ability.IsPowerActive())
    {
        //目標とする暗さに設定した数値を入れる。
        targetOpacity = m_darkenOpacity;
    }

    //もし切り替え時間が0以下なら
    if (m_fadeDuration <= 0.0f)
    {
        //少しずつ変えずに目標値へすぐ切り替える。
        m_currentDarkenOpacity = targetOpacity;
    }
    //0以下以外なら
    else
    {
        //m_darkenOpacity / m_fadeDurationで、1秒間に変える量を求める。
        const float opacityStep = m_darkenOpacity / m_fadeDuration * g_gameTime->GetFrameDeltaTime();

        // 現在の値が目標より小さいなら
        if (m_currentDarkenOpacity < targetOpacity)
        {
            //黒い画像を少しずつ濃くして暗くする。
            m_currentDarkenOpacity += opacityStep;

            // 足した結果が目標を超えたら
            if (m_currentDarkenOpacity > targetOpacity)
            {
                //目標値に合わせて増加を止める。
                m_currentDarkenOpacity = targetOpacity;
            }
        }
        //現在の値が目標より大きいなら(能力を解除した瞬間以降、目標が0になるので条件に当てはまる)
        else if (m_currentDarkenOpacity > targetOpacity)
        {
            //黒い画像を少しずつ薄くして明るくする。
            m_currentDarkenOpacity -= opacityStep;

            //現在の数値が目標を下回ったら
            if (m_currentDarkenOpacity < targetOpacity)
            {
                //目標値に合わせて減少を止める。
                m_currentDarkenOpacity = targetOpacity;
            }
        }
        //現在の値と目標が同じ場合は、どちらの条件にも入らず、その値を保つ。
    }

    m_darkenRender.SetMulColor(Vector4(1.0f, 1.0f, 1.0f, m_currentDarkenOpacity));
    m_darkenRender.Update();
}

void AbilityScreenUI::Render(RenderContext& rc)
{
    if (!IsVisible() || m_player == nullptr || !m_player->IsStart())
    {
        return;
    }

    // 解除直後も、透明度が0になるまでは描画を続ける。
    if (m_currentDarkenOpacity <= 0.0f)
    {
        return;
    }

    m_darkenRender.Draw(rc);
}
