#pragma once
#include "Weapon.h"
#include <vector>

class Enemy;
class EnemyManager;
class SwordVisual;

// AI制作：地上は横薙ぎ、空中は縦回転、POWERは短い突進。1回の攻撃で同じ敵には1回だけ当たる。
class SwordWeapon : public Weapon
{
public:
    ~SwordWeapon() override;
    void Initialize(EnemyManager* enemyManager);
    void Update(float deltaTime, float cooldownRate = 1.0f) override;
    WeaponAttackResult HandleAttack(const WeaponAttackContext& context) override;
    void AttackCansel() override;
    void OnDeselected() override;
    bool ShouldUpdateDuringCooldown() const override { return true; }
    Vector3 GetAttackMoveVelocity(float deltaTime) const override;
    WeaponAnimationState GetAnimationState() const override
    {
        WeaponAnimationState state;
        if (!m_isAttacking) return state;
        state.type = WeaponAnimationState::Type::SwordGround;
        if (m_attackIsAir) state.type = WeaponAnimationState::Type::SwordAir;
        if (m_attackIsPower) state.type = WeaponAnimationState::Type::SwordPower;
        state.elapsed = m_attackElapsed;
        return state;
    }
    // 通常の地上横薙ぎ中だけ、移動入力による速度をゼロにする。
    bool IsMoveInputLocked() const override
    {
        return m_isAttacking && !m_attackIsAir && !m_attackIsPower;
    }

private:
    EnemyManager* m_enemyManager = nullptr; // 敵一覧の参照先。所有・破棄はしない。
    SwordVisual* m_visual = nullptr;        // この武器が生成・破棄する剣の見た目。
    CollisionObject* m_normalCollision = nullptr;
    CollisionObject* m_powerCollision = nullptr;
    std::vector<Enemy*> m_hitEnemies; // 今回の一振りで命中済みの敵。次の攻撃で空にする。
    Vector3 m_attackDirection = Vector3::AxisZ; // 振り始めたときの正面。攻撃途中では変えない。
    float m_attackElapsed = 0.0f;    // 今回の攻撃を始めてからの秒数。
    float m_attackDuration = 0.34f;  // 振り始めから戻し終えるまでの秒数。
    float m_previousSwingRatio = 0.0f; // 前回判定した剣の位置。フレーム間で通った範囲も調べる。
    Vector3 m_previousAttackPosition = Vector3::Zero; // 前フレームの攻撃位置。突進で通った範囲を調べる。
    bool m_attackIsAir = false;      // 通常剣は、開始時の接地状態で横・縦を決める。
    float m_dashSpeed = 1800.0f;     // POWERの水平突進速度。
    float m_dashStart = 0.04f;       // 構え終えて突進を始める秒数。
    float m_dashEnd = 0.26f;         // 突進を終える秒数。差の0.22秒だけ前進する。
    bool m_isAttacking = false;
    bool m_attackIsPower = false;   // 開始時のPOWERを記録し、一振りの途中では性能を変えない。
};
