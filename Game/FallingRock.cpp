#include "stdafx.h"
#include "FallingRock.h"
#include "Player.h"
#include "EffectManager.h"
#include <cmath>
#include <algorithm>

namespace
{
    // ----- 調整用の数値（時間は世界の時間の秒） -----
    const float WaitDuration = 1.8f;      // 消えてから次の予告までの時間
    const float WarningDuration = 1.2f;   // 予告の時間（上で岩が揺れ、地面に砂ぼこりが出る）
    const float LandedDuration = 0.7f;    // 着地してから消えるまで
    const float DropHeight = 750.0f;      // 落ちはじめる高さ（地面から）。予告中の岩がカメラに映る高さにする
    const float Gravity = 3000.0f;        // 落ちる速さの増え方（プレイヤーの2倍。重く見せる）
    const float HitRadius = 120.0f;       // ダメージを受ける範囲（水平の半径）
    const int Damage = 15;                // ダメージ（敵の弾は10）
    const float ShakeAmplitude = 8.0f;       // 予告中の岩の揺れの大きさ
    const float ShakeFrequency = 14.0f;      // 予告中の岩の揺れの速さ（1秒に何回往復するか）
    const float DustInterval = 0.25f;        // 予告中、地面に砂ぼこりを出す間隔
    const float DustScale = 6.0f;
    const float Pi = 3.14159265f;

    const char* RockPath = "Assets/modelData/Floor/Canyon/FallingRock.tkm";
}

void FallingRock::Initialize(const Vector3& groundPosition, float startDelay)
{
    m_groundPosition = groundPosition;
    m_waitDuration = startDelay;

    // どちらも動くので、レイトレーシング（映り込み）には登録しない。
    m_rockRender.SetRaytracingWorld(false);
    m_rockRender.Init(RockPath, nullptr, 0, enModelUpAxisY);
    m_rockRender.SetShadowCasterFlag(true);
}

void FallingRock::ChangeState(State next)
{
    m_state = next;
    m_stateTime = 0.0f;
}

void FallingRock::Update()
{
    if (m_player == nullptr)
    {
        m_player = FindGO<Player>("player");
        if (m_player == nullptr) return;
    }
    const float deltaTime = m_player->GetAbilityController().GetSlowDeltaTime(g_gameTime->GetFrameDeltaTime());
    m_stateTime += deltaTime;

    switch (m_state)
    {
    case State::Waiting:
        if (m_stateTime >= m_waitDuration)
        {
            // 2回目からは決まった時間だけ待つ。
            m_waitDuration = WaitDuration;
            ChangeState(State::Warning);
            m_height = DropHeight;
            m_dustTimer = 0.0f;
            m_rotationDegrees += 137.0f;   // 毎回ちがう向きに見えるよう、半端な角度ずつ回す
        }
        break;

    case State::Warning:
    {
        // 落ちる場所の地面に、砂ぼこりをぱらぱら出す。
        m_dustTimer -= deltaTime;
        if (m_dustTimer <= 0.0f)
        {
            m_dustTimer = DustInterval;
            EffectManager::PlayEffect(EffectManager::Effect::WalkDust, m_groundPosition, { DustScale, DustScale, DustScale });
        }
        if (m_stateTime >= WarningDuration)
        {
            ChangeState(State::Falling);
            m_height = DropHeight;
            m_fallSpeed = 0.0f;
        }
        break;
    }

    case State::Falling:
        m_fallSpeed += Gravity * deltaTime;
        m_height -= m_fallSpeed * deltaTime;
        if (m_height <= 0.0f)
        {
            m_height = 0.0f;
            ChangeState(State::Landed);
            HitPlayerIfBelow();
            const float smoke = 18.0f;
            EffectManager::PlayEffect(EffectManager::Effect::EnemyDeathSmoke, m_groundPosition, { smoke, smoke, smoke });
        }
        break;

    case State::Landed:
        if (m_stateTime >= LandedDuration)
        {
            ChangeState(State::Waiting);
        }
        break;
    }

    // 岩の位置を反映する。予告中は、落ちる前の高さで左右に揺らす（だんだん大きく）。
    if (m_state != State::Waiting)
    {
        Vector3 position = m_groundPosition + Vector3(0.0f, m_height, 0.0f);
        if (m_state == State::Warning)
        {
            const float t = (std::min)(1.0f, m_stateTime / WarningDuration);
            position.x += std::sin(m_stateTime * ShakeFrequency * 2.0f * Pi) * ShakeAmplitude * t;
        }
        Quaternion rotation;
        rotation.SetRotationDegY(m_rotationDegrees);
        m_rockRender.SetTRS(position, rotation, Vector3::One);
        m_rockRender.Update();
    }
}

void FallingRock::HitPlayerIfBelow()
{
    // 水平の距離が近く、高さも地面の近く（飛び越えていない）なら当たり。
    Vector3 offset = m_player->GetPosition() - m_groundPosition;
    const float height = offset.y;
    offset.y = 0.0f;
    if (offset.Length() > HitRadius || height < -30.0f || height > 160.0f) return;
    // 岩の中心から外へはじき飛ばす。真ん中にいたときは、とりあえず手前（Zの負）へ。
    Vector3 knockback = offset.Length() > 1.0f ? offset : Vector3(0.0f, 0.0f, -1.0f);
    knockback.Normalize();
    m_player->TakeDamage(Damage, knockback);
}

void FallingRock::Render(RenderContext& rc)
{
    if (m_state != State::Waiting) m_rockRender.Draw(rc);
}
