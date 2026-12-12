#pragma once
#include"Weapon.h"

class BulletManager;
class EnemyManager;

class LaserWeapon : public Weapon
{
public:
	LaserWeapon();

	WeaponAttackResult HandleAttack(const WeaponAttackContext& context) override;
	void OnDeselected() override;
	bool IsMovementAndRotationLocked() const override;
	bool IsMoveInputLocked() const override;
	void AttackCansel() override;

public:
	void SetBulletManager(BulletManager* bulletManager);

	// 短押し射撃の補正で敵を探すため、既存のEnemyManagerを受け取る。所有はしない。
	void SetEnemyManager(EnemyManager* enemyManager)
	{
		m_enemyManager = enemyManager;
	}

private:
	BulletManager* m_bulletManager = nullptr;
	EnemyManager* m_enemyManager = nullptr;

	// 正面射撃を、正面に近い敵へ向ける。長押しで照準を出した射撃には使わない。
	Vector3 ApplyAimAssist(const Vector3& firePosition, const Vector3& shotDirection) const;
	// 正面から何度以内の敵を候補にするか。角度が最も小さい敵を選ぶ。
	float m_aimAssistAngle = 50.0f;
	// 発射位置からこの距離以内の敵だけを候補にする。
	float m_aimAssistRange = 2000.0f;

	// 通常レーザーを構えている時間と、水平からの上下角度（度）。
	float m_aimHoldTime = 0.0f;
	float m_aimPitch = 0.0f;
	// この秒数だけ長押ししたら照準を出し、手動で狙う射撃にする。
	float m_aimStartDelay = 0.2f;
	float m_aimPitchSpeed = 75.0f;
	float m_aimUpLimit = 60.0f;
	float m_aimDownLimit = -45.0f;

	float m_bulletSpeed = 3000.0f;//移動速度
};

