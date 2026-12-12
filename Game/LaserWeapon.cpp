#include "stdafx.h"
#include "LaserWeapon.h"
#include"BulletManager.h"
#include "SoundManager.h"
#include"AimGuide.h"
#include <cmath>
#include "EnemyManager.h"
#include "Enemy.h"
#include "Bullet.h"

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

	// 離したフレームで時間を0に戻す前に、照準に入っていたかを覚える。
	// 照準を出した射撃は、敵へ自動補正せず、表示していた方向へ撃つ。
	const bool isAiming = !context.isPower && m_aimHoldTime >= m_aimStartDelay;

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
		isAimVisible = context.isHeld && isAiming;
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

	// 短押しの正面射撃だけ、近い方向にいる敵へ補正する。
	if (!isAiming)
	{
		shotDirection = ApplyAimAssist(context.position, shotDirection);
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

Vector3 LaserWeapon::ApplyAimAssist(const Vector3& firePosition, const Vector3& shotDirection) const
{
	if (m_enemyManager == nullptr)
	{
		return shotDirection;
	}

	// 補正する範囲の角度を、内積と比べられる値（cos）にする。
	// 長さ1のベクトルどうしの内積は、2つの向きのなす角のcosになる。
	// 向きが同じなら1、角度が開くほど小さくなる。例：50度ならcosは約0.643。
	// 内積がこの値以上なら、敵は発射方向から50度以内（円すいの中）にいる。
	const float assistAngleRadians = m_aimAssistAngle * (3.14159265f / 180.0f);
	const float minimumDot = std::cos(assistAngleRadians);

	// これまでに見つけた中で、発射方向とのずれが一番小さい敵への内積と方向。
	// 最初は円すいの端の値にしておき、それより内側の敵だけを候補にする。
	float bestDot = minimumDot;
	Vector3 bestDirection = shotDirection;

	for (Enemy* enemy : m_enemyManager->GetEnemies())
	{
		if (enemy == nullptr || !enemy->IsAimTarget())
		{
			continue;
		}

		// 発射位置から敵の胴体の中心へのベクトルと、その長さ（距離）。
		const Vector3 aimPosition = enemy->GetAimPosition();
		Vector3 toEnemy = aimPosition - firePosition;
		const float distance = toEnemy.Length();
		// 近すぎる（向きが決まらない）敵と、遠すぎる敵は対象にしない。
		if (distance < 1.0f || distance > m_aimAssistRange)
		{
			continue;
		}

		// 敵への方向を長さ1にして、発射方向との内積でずれの大きさを調べる。
		toEnemy.Normalize();
		const float dot = shotDirection.Dot(toEnemy);
		// 今の候補よりずれが大きい（内積が小さい）なら対象にしない。
		if (dot <= bestDot)
		{
			continue;
		}

		// 発射位置と敵の間に地形（壁・崖など）があれば、壁越しなので対象にしない。
		// 角度で候補を絞ってから調べるのは、線の判定が内積より重い処理だから。
		Vector3 hitPosition;
		if (Bullet::CheckStageHit(firePosition, aimPosition, hitPosition))
		{
			continue;
		}

		bestDot = dot;
		bestDirection = toEnemy;
	}

	return bestDirection;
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