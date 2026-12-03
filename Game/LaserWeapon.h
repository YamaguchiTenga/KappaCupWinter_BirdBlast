#pragma once
#include"Weapon.h"

class BulletManager;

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

private:
	BulletManager* m_bulletManager = nullptr;

	// 通常レーザーを構えている時間と、水平からの上下角度（度）。
	float m_aimHoldTime = 0.0f;
	float m_aimPitch = 0.0f;
	float m_aimStartDelay = 0.15f;
	float m_aimPitchSpeed = 75.0f;
	float m_aimUpLimit = 60.0f;
	float m_aimDownLimit = -45.0f;

	float m_bulletSpeed = 1000.0f;//移動速度
};

