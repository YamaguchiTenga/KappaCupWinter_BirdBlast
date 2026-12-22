#include "stdafx.h"
#include "SwordWeapon.h"
#include "SwordVisual.h"
#include "SoundManager.h"
#include "Enemy.h"
#include "EnemyManager.h"
#include <algorithm>
#include <cmath>

SwordWeapon::~SwordWeapon()
{
    if (m_visual != nullptr) DeleteGO(m_visual);
    if (m_normalCollision != nullptr) DeleteGO(m_normalCollision);
    if (m_powerCollision != nullptr) DeleteGO(m_powerCollision);
}

void SwordWeapon::Initialize(EnemyManager* enemyManager)
{
    m_enemyManager = enemyManager;
    SetFireInterval(0.5f);
    m_visual = NewGO<SwordVisual>(0);
    // サイズは全体の幅・高さ・奥行き。剣の向きへ回転させて使う。
    m_normalCollision = NewGO<CollisionObject>(0);
    m_normalCollision->CreateBox(Vector3::Zero, Quaternion::Identity, Vector3(75.0f, 135.0f, 225.0f));
    m_normalCollision->SetIsEnableAutoDelete(false);
    m_normalCollision->SetIsEnable(false);
    m_powerCollision = NewGO<CollisionObject>(0);
    m_powerCollision->CreateBox(Vector3::Zero, Quaternion::Identity, Vector3(120.0f, 210.0f, 360.0f));
    m_powerCollision->SetIsEnableAutoDelete(false);
    m_powerCollision->SetIsEnable(false);
}

void SwordWeapon::Update(float deltaTime, float cooldownRate)
{
    Weapon::Update(deltaTime, cooldownRate);
    if (m_isAttacking)
    {
        m_attackElapsed += deltaTime;
        if (m_attackElapsed >= m_attackDuration)
        {
            AttackCansel();
        }
    }
}

namespace
{
    // 縦方向にも傾いた剣へ、細長い判定ボックスの向きを合わせる。
    Quaternion MakeBladeRotation(const Vector3& direction, const Vector3& forward)
    {
        const float horizontalLength = std::sqrt(direction.x * direction.x + direction.z * direction.z);
        Quaternion rotation;
        rotation.SetRotationX(-std::atan2(direction.y, horizontalLength));
        Vector3 horizontal = direction;
        horizontal.y = 0.0f;
        if (horizontal.Length() < 0.001f) horizontal = forward;
        Quaternion yaw;
        yaw.SetRotationYFromDirectionXZ(horizontal);
        rotation.Multiply(yaw);
        return rotation;
    }

    // アニメーションの手と同じ場所から剣を出し、判定も同じ軌道へ合わせる。
    Vector3 GetSwordGripOffset(const Vector3& forward, bool isAir, bool isPower, float ratio)
    {
        const Vector3 right(forward.z, 0.0f, -forward.x);
        if (isPower) return right * 24.0f + forward * 36.0f + Vector3(0.0f, 14.0f, 0.0f);
        if (isAir)
        {
            const float angle = ratio * 6.28318530f;
            return right * 20.0f + forward * (28.0f * std::cos(angle))
                + Vector3(0.0f, 6.0f - 28.0f * std::sin(angle), 0.0f);
        }
        return right * 30.0f + Vector3(0.0f, 20.0f, 0.0f);
    }

    Vector3 GetBladeDirection(const Vector3& forward, bool isAir, bool isPower, float ratio)
    {
        if (isPower) return forward;
        if (isAir)
        {
            // 上→前→下→後ろ→上の順で、縦に1回転する。
            const float angle = (90.0f - 360.0f * ratio) * 3.14159265f / 180.0f;
            return forward * std::cos(angle) + Vector3::AxisY * std::sin(angle);
        }
        Vector3 direction = forward;
        Quaternion swing;
        swing.SetRotationDegY(75.0f - 150.0f * ratio);
        swing.Apply(direction);
        return direction;
    }
}

Vector3 SwordWeapon::GetAttackMoveVelocity(float deltaTime) const
{
    if (!m_isAttacking || !m_attackIsPower || deltaTime <= 0.0f) return Vector3::Zero;
    // このフレームのうち、実際に突進時間へ重なる秒数だけ進む。
    float begin = m_attackElapsed;
    if (begin < m_dashStart) begin = m_dashStart;
    float end = m_attackElapsed + deltaTime;
    if (end > m_dashEnd) end = m_dashEnd;
    if (end <= begin) return Vector3::Zero;
    return m_attackDirection * (m_dashSpeed * (end - begin) / deltaTime);
}

WeaponAttackResult SwordWeapon::HandleAttack(const WeaponAttackContext& context)
{
    if (m_enemyManager == nullptr || m_normalCollision == nullptr || m_powerCollision == nullptr
        || !m_normalCollision->IsStart() || !m_powerCollision->IsStart())
    {
        return WeaponAttackResult::None;
    }

    // 通常は長押しでも繰り返せる。POWERの突進は押した瞬間だけ始める。
    const bool wantsAttack = context.isPressed || (!context.isPower && context.isHeld);
    if (!m_isAttacking && wantsAttack && CanFire())
    {
        m_attackDirection = context.direction;
        m_attackDirection.y = 0.0f;
        if (m_attackDirection.Length() <= 0.001f) return WeaponAttackResult::None;
        m_attackDirection.Normalize();
        m_attackIsPower = context.isPower;
        m_attackIsAir = context.isInAir;
        m_attackElapsed = 0.0f;
        m_previousSwingRatio = 0.0f;
        m_previousAttackPosition = context.position;
        m_attackDuration = 0.34f;
        SetFireInterval(0.5f);
        if (m_attackIsAir) m_attackDuration = 0.40f;
        if (m_attackIsPower)
        {
            m_attackDuration = 0.36f;
            SetFireInterval(0.65f);
            // POWER突進を開始した瞬間だけ再生する。長押し中は繰り返さない。
            SoundManager::PlaySE(SoundManager::Effect::SwordPowerDash);
        }
        else if (m_attackIsAir)
        {
            // 通常の空中回転斬りを開始したときだけ再生する。POWERの突進音とは重ねない。
            SoundManager::PlaySE(SoundManager::Effect::SwordAirSpin);
        }
        else
        {
            // 地上の通常横薙ぎを開始したときに、1回だけ再生する。
            SoundManager::PlaySE(SoundManager::Effect::SwordGroundSlash);
        }
        m_isAttacking = true;
        m_hitEnemies.clear();
        StartCooldown();
    }

    Vector3 forward = context.direction;
    forward.y = 0.0f;
    if (m_isAttacking) forward = m_attackDirection;
    if (forward.Length() <= 0.001f) forward = Vector3::AxisZ;
    forward.Normalize();
    bool isPower = context.isPower;
    if (m_isAttacking) isPower = m_attackIsPower;
    const float swingStart = 0.04f;
    float swingEnd = 0.20f;
    if (m_attackIsAir) swingEnd = 0.30f;
    if (m_attackIsPower) swingEnd = m_dashEnd;
    float swingRatio = 0.0f;
    if (m_isAttacking)
    {
        swingRatio = (m_attackElapsed - swingStart) / (swingEnd - swingStart);
        if (swingRatio < 0.0f) swingRatio = 0.0f;
        if (swingRatio > 1.0f) swingRatio = 1.0f;
    }

    const Vector3 gripPosition = context.position + GetSwordGripOffset(forward,
        m_isAttacking && m_attackIsAir, m_isAttacking && m_attackIsPower, swingRatio);
    Vector3 bladeDirection = forward;
    if (m_isAttacking) bladeDirection = GetBladeDirection(forward, m_attackIsAir, m_attackIsPower, swingRatio);
    if (m_isAttacking && !m_attackIsAir && !m_attackIsPower && m_attackElapsed > swingEnd)
    {
        // 横薙ぎ後は、鳥の手と一緒に正面の構えへ戻す。この間は判定を出さない。
        const float returnRatio = (m_attackElapsed - swingEnd) / (m_attackDuration - swingEnd);
        Quaternion back;
        back.SetRotationDegY(-75.0f + 75.0f * returnRatio);
        bladeDirection = forward;
        back.Apply(bladeDirection);
    }
    m_visual->Show(gripPosition, bladeDirection, isPower);
    m_visual->ShowAttack(context.position, forward, GetAnimationState());

    // 戻りの時間は攻撃しない。ただし前フレームから通過した未判定の範囲は拾う。
    const bool canHit = m_isAttacking && m_attackElapsed >= swingStart && m_previousSwingRatio < 1.0f;
    m_normalCollision->SetIsEnable(canHit && !m_attackIsPower);
    m_powerCollision->SetIsEnable(canHit && m_attackIsPower);
    if (!canHit)
    {
        m_previousAttackPosition = context.position;
        return WeaponAttackResult::None;
    }

    CollisionObject* collision = m_normalCollision;
    float centerDistance = 82.0f;
    int damage = 3;
    if (m_attackIsPower)
    {
        collision = m_powerCollision;
        centerDistance = 130.0f;
        damage = 5;
    }
    float totalAngle = 150.0f;
    if (m_attackIsAir) totalAngle = 360.0f;
    if (m_attackIsPower) totalAngle = 0.0f;
    int steps = static_cast<int>(std::ceil((swingRatio - m_previousSwingRatio) * totalAngle / 8.0f));
    const Vector3 movement = context.position - m_previousAttackPosition;
    const int moveSteps = static_cast<int>(std::ceil(movement.Length() / 35.0f));
    if (steps < moveSteps) steps = moveSteps;
    if (steps < 1) steps = 1;
    if (steps > 64) steps = 64;
    for (int step = 0; step <= steps; ++step)
    {
        const float stepRatio = static_cast<float>(step) / steps;
        const float ratio = m_previousSwingRatio + (swingRatio - m_previousSwingRatio) * stepRatio;
        const Vector3 hitDirection = GetBladeDirection(forward, m_attackIsAir, m_attackIsPower, ratio);
        const Vector3 origin = m_previousAttackPosition + movement * stepRatio;
        collision->SetPosition(origin + GetSwordGripOffset(forward, m_attackIsAir, m_attackIsPower, ratio) + hitDirection * centerDistance);
        collision->SetRotation(MakeBladeRotation(hitDirection, forward));
        for (Enemy* enemy : m_enemyManager->GetEnemies())
        {
            if (enemy == nullptr || !enemy->IsAimTarget()) continue;
            if (std::find(m_hitEnemies.begin(), m_hitEnemies.end(), enemy) != m_hitEnemies.end()) continue;
            if (!enemy->IsHitAttack(collision)) continue;
            m_hitEnemies.push_back(enemy);
            m_visual->PlayHit(enemy->GetAimPosition(), m_attackIsPower);
            enemy->TakeDamageFromAttack(collision, damage, forward);
        }
    }
    m_previousSwingRatio = swingRatio;
    m_previousAttackPosition = context.position;
    return WeaponAttackResult::None;
}

void SwordWeapon::AttackCansel()
{
    m_isAttacking = false;
    m_attackElapsed = 0.0f;
    m_previousSwingRatio = 0.0f;
    m_attackIsAir = false;
    m_attackIsPower = false;
    m_hitEnemies.clear();
    if (m_normalCollision != nullptr) m_normalCollision->SetIsEnable(false);
    if (m_powerCollision != nullptr) m_powerCollision->SetIsEnable(false);
    if (m_visual != nullptr) m_visual->Hide();
}

void SwordWeapon::OnDeselected()
{
    AttackCansel();
}
