#include "stdafx.h"
#include "WindZone.h"
#include "Player.h"
#include "EffectManager.h"
#include <cmath>
#include <algorithm>

namespace
{
    // ----- 調整用の数値（時間は世界の時間の秒。SPEED中は実際には約3.3倍長くなる） -----
    const float CalmDuration = 2.0f;      // 静かな時間
    const float WarningDuration = 0.7f;   // 予兆の時間
    const float BlowDuration = 2.6f;      // 吹く時間
    const float RampDuration = 0.35f;     // 吹きはじめ・終わりに強さを変える時間
    const float DustInterval = 0.08f;     // 吹いている間、砂ぼこりを出す間隔
    const float WarningDustInterval = 0.3f;
    const float DustScale = 9.0f;         // 砂ぼこりの大きさ（足元の煙は4）
}

void WindZone::Initialize(const Vector3& center, const Vector3& halfSize, const Vector3& direction, float strength, float phase)
{
    m_center = center;
    m_halfSize = halfSize;
    m_direction = direction;
    m_direction.y = 0.0f;
    m_direction.Normalize();
    m_strength = strength;
    // phaseだけ「静か」の時間を進めておく。
    m_stateTime = phase;
}

void WindZone::Update()
{
    if (m_player == nullptr)
    {
        m_player = FindGO<Player>("player");
        if (m_player == nullptr) return;
    }
    const AbilityController& ability = m_player->GetAbilityController();
    // 世界の時間。SPEED中は0.3倍。
    const float deltaTime = ability.GetSlowDeltaTime(g_gameTime->GetFrameDeltaTime());
    m_stateTime += deltaTime;

    // ----- 状態を進める -----
    switch (m_state)
    {
    case State::Calm:
        if (m_stateTime >= CalmDuration) { m_state = State::Warning; m_stateTime = 0.0f; }
        break;
    case State::Warning:
        if (m_stateTime >= WarningDuration) { m_state = State::Blowing; m_stateTime = 0.0f; }
        break;
    case State::Blowing:
        if (m_stateTime >= BlowDuration) { m_state = State::Calm; m_stateTime = 0.0f; }
        break;
    }

    // ----- 見た目：砂ぼこり -----
    if (m_state != State::Calm)
    {
        m_dustTimer -= deltaTime;
        if (m_dustTimer <= 0.0f)
        {
            const bool blowing = m_state == State::Blowing;
            m_dustTimer = blowing ? DustInterval : WarningDustInterval;
            SpawnDust(blowing ? DustScale : DustScale * 0.5f);
        }
    }

    // ----- プレイヤーを押す -----
    const float power = GetPower();
    if (power <= 0.0f || !IsPlayerInside()) return;
    // SPEED中は世界がゆっくりになるので、風も弱くなる（GetSlowTimeScaleは通常1.0、SPEED中0.3）。
    // 例：強さ380 → 通常は1秒に380、SPEED中は1秒に114だけ押される。
    const Vector3 push = m_direction * (m_strength * power * ability.GetSlowTimeScale());
    m_player->AddEnvironmentMove(push);
}

float WindZone::GetPower() const
{
    if (m_state != State::Blowing) return 0.0f;
    // 吹きはじめは0→1、終わりは1→0へ、RampDurationかけて変える。
    float power = 1.0f;
    if (m_stateTime < RampDuration) power = m_stateTime / RampDuration;
    const float remaining = BlowDuration - m_stateTime;
    if (remaining < RampDuration) power = (std::min)(power, remaining / RampDuration);
    return (std::max)(0.0f, power);
}

bool WindZone::IsPlayerInside() const
{
    const Vector3 offset = m_player->GetPosition() - m_center;
    return std::abs(offset.x) < m_halfSize.x && std::abs(offset.y) < m_halfSize.y && std::abs(offset.z) < m_halfSize.z;
}

void WindZone::SpawnDust(float scale)
{
    // 簡単な乱数（線形合同法）。毎回ちがう位置に出せればよいので、これで十分。
    auto random01 = [this]() {
        m_randomSeed = m_randomSeed * 1103515245u + 12345u;
        return ((m_randomSeed >> 16) & 0x7fff) / 32767.0f;
    };
    // 風上の側に寄せて出す（風が吹いてくる方から砂ぼこりが来るように見せる）。
    Vector3 position = m_center;
    position.x += (random01() * 2.0f - 1.0f) * m_halfSize.x;
    position.z += (random01() * 2.0f - 1.0f) * m_halfSize.z;
    position -= m_direction * (m_halfSize.x * 0.3f * random01());
    // 高さは範囲の下のほう（足元〜体の高さ）。
    position.y = m_center.y - m_halfSize.y * 0.5f + random01() * 120.0f;
    EffectManager::PlayEffect(EffectManager::Effect::WalkDust, position, Vector3(scale, scale, scale));
}
