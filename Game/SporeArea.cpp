#include "stdafx.h"
#include "SporeArea.h"
#include "Bullet.h"
#include "Player.h"
#include "EffectManager.h"

SporeArea::~SporeArea()
{
    if (m_isMistPlaying)
    {
        m_mistEffect.Stop();
    }
    if (m_damageCollision != nullptr)
    {
        m_damageCollision->SetIsEnable(false);
        DeleteGO(m_damageCollision);
    }
}

bool SporeArea::Start()
{
    m_player = FindGO<Player>("player");
    if (m_player == nullptr || m_player->IsDead())
    {
        DeleteGO(this);
        return true;
    }
    if (!m_player->IsStart())
    {
        return false;
    }

    // 壁や空中のプレイヤーに当たった場合も、直下の地面へ胞子を置く。
    const float groundSearchHeight = 20.0f;
    const float groundSearchDepth = 2000.0f;
    const Vector3 rayStart = m_position + Vector3(0.0f, groundSearchHeight, 0.0f);
    const Vector3 rayEnd = m_position - Vector3(0.0f, groundSearchDepth, 0.0f);
    Vector3 groundPosition = Vector3::Zero;
    if (!Bullet::CheckStageHit(rayStart, rayEnd, groundPosition))
    {
        // 地面が見つからない場所には、空中に判定を残さない。
        DeleteGO(this);
        return true;
    }
    m_position = groundPosition;

    m_damageCollision = NewGO<CollisionObject>(0);
    m_damageCollision->CreateSphere(m_position, Quaternion::Identity, m_radius);
    //一度作った当たり判定を使いまわすために自動削除をfalseに
    m_damageCollision->SetIsEnableAutoDelete(false);
    //命中判定に使う。胞子が残っている間だけ有効にする。
    m_damageCollision->SetIsEnable(true);//当たり判定も同時にtrueに

    // 素材内の地面の染みは半径2.5なので、判定の半径へ合わせて拡大する。
    const float effectBaseRadius = 2.5f;
    const float effectScale = m_radius / effectBaseRadius;
    // 地面と重なってちらつかないよう、見た目だけ少し上へずらす。
    const float effectHeightOffset = 2.0f;
    m_mistEffect.Init(static_cast<int>(EffectManager::Effect::SporeMist));
    m_mistEffect.SetPosition(m_position + Vector3(0.0f, effectHeightOffset, 0.0f));
    m_mistEffect.SetRotation(Quaternion::Identity);
    m_mistEffect.SetScale(Vector3(effectScale, effectScale, effectScale));
    m_mistEffect.Play();
    // SPEED中に生成された場合も、最初から同じ倍率で再生する。
    m_mistEffect.SetSpeed(m_player->GetAbilityController().GetSlowTimeScale());
    m_mistEffect.Update();
    m_isMistPlaying = true;
    return true;
}

void SporeArea::Update()
{
    if (m_player == nullptr || m_player->IsDead() || m_player->GetHp() <= 0)
    {
        Finish();
        return;
    }

    const AbilityController& ability = m_player->GetAbilityController();
    // SPEED中は経過時間を0.3倍にし、胞子の残り時間をゆっくり減らす。
    const float deltaTime = ability.GetSlowDeltaTime(g_gameTime->GetFrameDeltaTime());
    m_timeRemaining -= deltaTime;
    if (m_timeRemaining <= 0.0f)
    {
        Finish();
        return;
    }

    // モヤの見た目も同じ倍率にし、SPEED解除時には通常の1倍へ戻す。
    m_mistEffect.SetSpeed(ability.GetSlowTimeScale());
    m_mistEffect.Update();

    // ボムは敵一覧を調べるが、植物の種はプレイヤーだけを調べる。
    if (m_damageCollision->IsHit(m_player->GetCharacterController()))
    {
        const Vector3 knockbackDirection = m_player->GetPosition() - m_position;
        m_player->TakeDamage(m_damage, knockbackDirection);
    }
}

void SporeArea::Finish()
{
    if (m_damageCollision != nullptr)
    {
        m_damageCollision->SetIsEnable(false);
    }
    if (m_isMistPlaying)
    {
        m_mistEffect.Stop();
        m_isMistPlaying = false;
    }
    DeleteGO(this);
}
