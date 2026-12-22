#include "stdafx.h"
#include "CrumblingFloor.h"
#include "Player.h"
#include "EffectManager.h"
#include <cmath>

namespace
{
    // ----- 調整用の数値（時間はすべて「世界の時間」の秒。SPEED中は実際には約3.3倍長くなる） -----
    // 乗ってから崩れるまで。例：1.0秒 → SPEED中は約3.3秒。
    const float ShakeDuration = 1.0f;
    // 落ちはじめてから見えなくなるまで。
    const float FallDuration = 0.8f;
    // 見えなくなってから元の場所に戻るまで。
    const float RespawnDelay = 2.5f;
    // 落ちるときの重力（プレイヤーと同じ1500）。
    const float FallGravity = 1500.0f;

    // 揺れの大きさ。揺れはじめは小さく、崩れる直前は大きくする（左右に±この値だけずれる）。
    const float ShakeStartAmplitude = 1.5f;
    const float ShakeEndAmplitude = 6.0f;
    // 揺れの速さ（1秒に何回往復するか）。
    const float ShakeFrequency = 18.0f;

    // ブロックの大きさ（モデルと同じ）。上面の中心から見て、横・奥は±100、高さは200。
    const float HalfSize = 100.0f;
    const float Thickness = 200.0f;
    // 「乗っている」とみなす範囲。プレイヤーの体の半径（25）くらい外側まで含める。
    const float StandMargin = 20.0f;

    const char* ModelPath = "Assets/modelData/Floor/Gimmick/BrickBlock.tkm";
    const char* CollisionPath = "Assets/modelData/Floor/Gimmick/BrickBlockCollision.tkm";

    const float Pi = 3.14159265f;
}

void CrumblingFloor::Initialize(const Vector3& topCenter)
{
    m_homePosition = topCenter;

    // 見た目。毎フレーム動くので、レイトレーシング（映り込み）には登録しない。
    // 登録すると、動いたあとも映り込みが元の位置に残ってしまうため。
    m_modelRender.SetRaytracingWorld(false);
    m_modelRender.Init(ModelPath, nullptr, 0, enModelUpAxisY);
    m_modelRender.SetShadowCasterFlag(true);
    MoveModel(m_homePosition);

    // 当たり判定を読むためだけのモデル。描かない。
    m_collisionModel.SetRaytracingWorld(false);
    m_collisionModel.Init(CollisionPath, nullptr, 0, enModelUpAxisY);
    m_collisionModel.SetPosition(m_homePosition);
    m_collisionModel.Update();
    CreateCollision();
}

void CrumblingFloor::Update()
{
    // プレイヤーはStageより後に作られることがあるので、見つかるまで毎フレーム探す。
    if (m_player == nullptr)
    {
        m_player = FindGO<Player>("player");
        if (m_player == nullptr) return;   // タイトルなどの背景では何もしない
    }

    // 世界の時間。SPEED中は0.3倍になるので、敵と同じように床の崩れもゆっくりになる。
    const float deltaTime = m_player->GetAbilityController().GetSlowDeltaTime(g_gameTime->GetFrameDeltaTime());
    m_stateTime += deltaTime;

    switch (m_state)
    {
    case State::Idle:    UpdateIdle(); break;
    case State::Shaking: UpdateShaking(deltaTime); break;
    case State::Falling: UpdateFalling(deltaTime); break;
    case State::Waiting: UpdateWaiting(deltaTime); break;
    }
}

void CrumblingFloor::UpdateIdle()
{
    // 乗られたら揺れはじめる。
    if (IsPlayerStandingOn())
    {
        m_state = State::Shaking;
        m_stateTime = 0.0f;
    }
}

void CrumblingFloor::UpdateShaking(float /*deltaTime*/)
{
    // 一度揺れはじめたら、降りても止まらない（乗り直してリセットはできない）。
    const float progress = m_stateTime / ShakeDuration;   // 0 → 1
    if (progress >= 1.0f)
    {
        // 崩れる：当たり判定を消して、見た目を落とす。上に立っていたプレイヤーも一緒に落ちる。
        RemoveCollision();
        m_state = State::Falling;
        m_stateTime = 0.0f;
        m_fallPosition = m_homePosition;
        m_fallSpeed = 0.0f;
        // 崩れた合図の煙（敵が消えるときと同じ煙）。ブロックの真ん中の高さに出す。
        const float scale = 14.0f;
        const Vector3 smokePosition = m_homePosition - Vector3(0.0f, Thickness * 0.5f, 0.0f);
        EffectManager::PlayEffect(EffectManager::Effect::EnemyDeathSmoke, smokePosition, { scale, scale, scale });
        return;
    }

    // 揺れ：左右（X）と前後（Z）を、少しずらした速さで往復させる。だんだん大きくする。
    // 例：progressが0.5なら大きさは約3.75。
    const float amplitude = ShakeStartAmplitude + (ShakeEndAmplitude - ShakeStartAmplitude) * progress;
    const float phase = m_stateTime * ShakeFrequency * 2.0f * Pi;
    Vector3 shaken = m_homePosition;
    shaken.x += std::sin(phase) * amplitude;
    shaken.z += std::sin(phase * 1.3f + 1.0f) * amplitude * 0.6f;
    MoveModel(shaken);
}

void CrumblingFloor::UpdateFalling(float deltaTime)
{
    // 重力で速くなりながら下へ落ちる。
    m_fallSpeed += FallGravity * deltaTime;
    m_fallPosition.y -= m_fallSpeed * deltaTime;
    MoveModel(m_fallPosition);

    if (m_stateTime >= FallDuration)
    {
        // 見えなくなったら、復活待ちへ。
        m_state = State::Waiting;
        m_stateTime = 0.0f;
    }
}

void CrumblingFloor::UpdateWaiting(float /*deltaTime*/)
{
    if (m_stateTime < RespawnDelay) return;
    // プレイヤーが床の場所に重なっているときは、閉じこめないように待つ。
    if (IsPlayerInsideSpace()) return;

    // 元の場所に戻す。
    MoveModel(m_homePosition);
    CreateCollision();
    m_state = State::Idle;
    m_stateTime = 0.0f;
}

bool CrumblingFloor::IsPlayerStandingOn() const
{
    if (!m_player->IsOnGround()) return false;
    // プレイヤーの位置は足元。床の上面から少し上（0〜40）にいて、横・奥の範囲内なら乗っている。
    const Vector3 offset = m_player->GetPosition() - m_homePosition;
    const float range = HalfSize + StandMargin;
    return std::abs(offset.x) < range && std::abs(offset.z) < range
        && offset.y > -10.0f && offset.y < 40.0f;
}

bool CrumblingFloor::IsPlayerInsideSpace() const
{
    // 床の厚み＋プレイヤーの背の高さ（約125）の範囲に、プレイヤーがいるか。
    const Vector3 offset = m_player->GetPosition() - m_homePosition;
    const float range = HalfSize + StandMargin;
    return std::abs(offset.x) < range && std::abs(offset.z) < range
        && offset.y > -Thickness - 130.0f && offset.y < 10.0f;
}

void CrumblingFloor::CreateCollision()
{
    m_physicsStaticObject = std::make_unique<PhysicsStaticObject>();
    m_physicsStaticObject->CreateFromModel(m_collisionModel.GetModel(), m_collisionModel.GetModel().GetWorldMatrix());
}

void CrumblingFloor::RemoveCollision()
{
    m_physicsStaticObject.reset();
}

void CrumblingFloor::MoveModel(const Vector3& position)
{
    m_modelRender.SetPosition(position);
    m_modelRender.Update();
}

void CrumblingFloor::Render(RenderContext& rc)
{
    // 復活待ちの間は見えない。
    if (m_state == State::Waiting) return;
    m_modelRender.Draw(rc);
}
