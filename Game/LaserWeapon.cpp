#include "stdafx.h"
#include "LaserWeapon.h"
#include"BulletManager.h"
#include "SoundManager.h"
#include"AimGuide.h"
#include <cmath>

LaserWeapon::LaserWeapon()
{
	SetFireInterval(0.5f);
	InitializeAimGuide();
}

//外(Contoroller)から呼び出して,BulletManagerのポインターを受け取り、発射を依頼する相手として保持する。
//IGameObjectを継承してなくてStartは自動で呼ばれないため、FindGOではなくこのやり方に
void LaserWeapon::SetBulletManager(BulletManager* bulletManager)
{
	m_bulletManager = bulletManager;
}

WeaponAttackResult LaserWeapon::HandleAttack(const WeaponAttackContext& context)
{
	//前フレームは押していて今は押していなければ、離した瞬間
	bool isReleased = m_wasAttackHeld && !context.isHeld;

	// 構え始めは水平に戻す。すぐ離した場合は上下に角度をつけない。
	if (!m_wasAttackHeld && context.isHeld)
	{
		m_aimHoldTime = 0.0f;
		m_aimPitch = 0.0f;
	}
	else if (context.isHeld && !context.isPower)
	{
		m_aimHoldTime += g_gameTime->GetFrameDeltaTime();
		if (m_aimHoldTime >= m_aimStartDelay)
		{
			// 小さなスティックの揺れでは照準を動かさない。
			const float stickDeadZone = 0.2f;
			if (std::abs(context.aimInput.y) >= stickDeadZone)
			{
				m_aimPitch += context.aimInput.y * m_aimPitchSpeed * g_gameTime->GetFrameDeltaTime();
			}
			if (m_aimPitch > m_aimUpLimit)
			{
				m_aimPitch = m_aimUpLimit;
			}
			else if (m_aimPitch < m_aimDownLimit)
			{
				m_aimPitch = m_aimDownLimit;
			}
		}
	}

	// 照準と発射に同じ方向を使う。POWERレーザーは従来の方向を使う。
	Vector3 shotDirection = context.direction;
	if (!context.isPower)
	{
		const float angle = m_aimPitch * (3.14159265f / 180.0f);
		shotDirection.x *= std::cos(angle);
		shotDirection.z *= std::cos(angle);
		shotDirection.y = std::sin(angle);
		shotDirection.Normalize();
	}

	//次のフレームで比較するため今回の入力状態を保存する
	m_wasAttackHeld = context.isHeld;

	if (context.isHeld)
	{
		const Vector3 lineEnd = context.position + shotDirection * 1000.0f;//1000は仮の数値
		m_aimGuide->SetLine(context.position, lineEnd);
	}

	bool isAimVisible = context.isHeld;
	if (!context.isPower)
	{
		isAimVisible = context.isHeld && m_aimHoldTime >= m_aimStartDelay;
	}
	m_aimGuide->SetVisible(isAimVisible);

	// 発射方向を求めた後にリセットし、次の攻撃へ角度を持ち越さない。
	if (isReleased)
	{
		m_aimHoldTime = 0.0f;
		m_aimPitch = 0.0f;
	}
	if (!isReleased)//離した瞬間でなければ終了
	{
		return WeaponAttackResult::None;
	}

	if (!CanFire())//射撃が可能でなければ終了
	{
		return WeaponAttackResult::None;
	}

	if (context.isPower)
	{
		if (m_bulletManager->RequestPowerLaser(context.position, context.direction))
		{
			SoundManager::PlaySE(SoundManager::Effect::PowerLaser);
			StartCooldown();
			return WeaponAttackResult::PowerLaser;
		}
		return WeaponAttackResult::None;
	}

	float shotSpeed = m_bulletSpeed;
	if (context.isSpeed)
	{
		constexpr float speedBulletVelocity = 1.25f;
		shotSpeed *= speedBulletVelocity;
	}

	Vector3 bulletSpeed = shotDirection * shotSpeed;//発射方向に速さを掛けて、弾の移動速度を求める。

	if (m_bulletManager->RequestFire(context.position, bulletSpeed, BulletTeam::Player,BulletType::Laser))
	{
		SoundManager::PlaySE(SoundManager::Effect::Laser);
		StartCooldown();//発射ができた時だけクールダウンを発生させる
		return WeaponAttackResult::Laser;
	}

	return WeaponAttackResult::None;
}

bool LaserWeapon::IsMovementAndRotationLocked() const
{
	return m_bulletManager->IsPowerLaserFiring();
}

bool LaserWeapon::IsMoveInputLocked()const
{
	return m_wasAttackHeld;
}

void LaserWeapon::OnDeselected()//武器を切り替えた時の処理
{
	AttackCansel();
}

void LaserWeapon::AttackCansel()//ダメージを受けた時の処理
{
	m_wasAttackHeld = false;
	m_aimHoldTime = 0.0f;
	m_aimPitch = 0.0f;
	m_aimGuide->SetVisible(false);
}