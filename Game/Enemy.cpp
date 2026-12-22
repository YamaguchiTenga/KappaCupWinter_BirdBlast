#include "stdafx.h"
#include "PlayRecord.h"//倒した敵の数を数えるため。
#include "Enemy.h"
#include"Player.h"
#include"SoundManager.h"
#include "EffectManager.h"
#include <cmath>

bool Enemy::Start()
{
	InitializeModel();
	// 敵の種類に応じた大きさで、足元の座標を基準に胴体の判定を作る。
	m_characterController.Init(
		GetBodyCollisionRadius(),
		GetBodyCollisionHeight(),
		m_transform.m_position);
	m_contactCollision = NewGO<CollisionObject>(0);
	m_contactCollision->CreateCapsule(m_transform.m_position + m_contactOffset,
		Quaternion::Identity, m_contactRadius, m_contactHeight);
	m_contactCollision->SetIsEnableAutoDelete(false);
	m_player = FindGO<Player>("player");

	// この敵の種類に応じた初期HPを、現在のHPに設定する。
	m_hp = GetInitialHp();
	return true;
}

Enemy::Enemy()
{

}

Enemy::~Enemy()
{
	if (m_contactCollision != nullptr)
	{
		DeleteGO(m_contactCollision);
	}
}

void Enemy::Update()
{
	if (!m_isActive)//アクティブ中だけ
	{
		return;
	}

	const AbilityController& abilityController = m_player->GetAbilityController();//プレイヤーが持つabilityを取得
	float deltaTime = abilityController.GetSlowDeltaTime(g_gameTime->GetFrameDeltaTime());
	m_modelRender.SetAnimationSpeed(abilityController.GetSlowTimeScale());//アニメーションの速度を調整する

	UpdatePlayerInfo();
	CheckDeath();

	if (m_hitStop.IsActive())
	{
		UpdateHitStop(g_gameTime->GetFrameDeltaTime());
		return;
	}

	if (m_isDying)
	{
		UpdateDeath(deltaTime);
		return;
	}

	// 被弾停止中と撃破中は、発見リアクションの時間も進めない。
	UpdateNotice(deltaTime);

	//重力や風による移動は気づく前も処理する。
	Move(deltaTime);
	CheckPlayerContact();

	//プレイヤーに気づいている時
	if (m_hasNoticedPlayer)
	{
		//回転
		Rotate(deltaTime);

		//リアクションが終わったら攻撃を始める
		if (m_noticeReactionTimer <= 0.0f)
		{
			Attack(deltaTime);
		}
	}
	UpdateAnimation();
	UpdateModelRender(m_transform.m_position, abilityController.GetSlowTimeScale());

}

void Enemy::CheckPlayerContact()
{
	if (m_contactCollision == nullptr || m_player == nullptr || !m_player->IsStart() || m_hp <= 0)
	{
		return;
	}

	m_contactCollision->SetPosition(m_transform.m_position + m_contactOffset);
	if (m_player->IsWindActive())
	{
		return;
	}

	if (m_contactCollision->IsHit(m_player->GetCharacterController()))
	{
		const Vector3 knockbackDirection = m_player->GetPosition() - m_transform.m_position;
		m_player->TakeDamage(m_contactDamage, knockbackDirection);
	}
}

void Enemy::UpdatePlayerInfo()
{
	m_toPlayer = m_player->GetPosition() - m_transform.m_position;
	m_toPlayer.y = 0.0f;

	//正規化する前に距離を保存する。
	m_distanceToPlayer = m_toPlayer.Length();

	if (m_distanceToPlayer > 0.001f)//距離があった時のみ正規化
	{
		m_toPlayer.Normalize();
	}
	else
	{
		m_toPlayer = Vector3::Zero;
	}
}

void Enemy::TakeDamage(int damage, const Vector3& knockbackDirection)
{
	if (!m_isActive)
	{
		return;
	}

	const bool wasAlive = m_hp > 0;
	m_hp -= damage;
	SoundManager::PlaySE(SoundManager::Effect::AttackHit);
	m_hitStop.Start(0.2f);

	if (!wasAlive || m_hp > 0)
	{
		return;
	}

	Vector3 awayFromAttack = knockbackDirection;
	awayFromAttack.y = 0.0f;
	if (awayFromAttack.Length() > 0.001f)
	{
		awayFromAttack.Normalize();
		const float knockbackSpeed = 2000.0f;
		m_deathVelocity = awayFromAttack * knockbackSpeed;
	}
}

void Enemy::CheckDeath()
{
	if (m_hp <= 0 && !m_isDying)
	{
		m_isDying = true;
		if (m_contactCollision != nullptr)
		{
			m_contactCollision->SetIsEnable(false);
		}
		m_deathTimeRemaining = 0.25f;
		m_deathVelocity.y = 800.0f;
	}
}

void Enemy::UpdateDeath(float deltaTime)
{
	m_deathTimeRemaining -= deltaTime;

	if (m_deathTimeRemaining <= 0.0f)
	{
		SoundManager::PlaySE(SoundManager::Effect::EnemyDeath);
		EffectManager::PlayEffect(EffectManager::Effect::EnemyDeathSmoke, m_transform.m_position, { 20.0f, 20.0f, 20.0f });
		// 倒した敵の数に入れる（リザルトで表示する）。
		GetPlayRecord().defeatedCount++;
		Deactivate();
		return;
	}

	m_deathVelocity.y -= m_deathGravity * deltaTime;
	m_transform.m_position += m_deathVelocity * deltaTime;
	UpdateModelRender(m_transform.m_position, m_player->GetAbilityController().GetSlowTimeScale());
}

void Enemy::UpdateHitStop(float deltaTime)
{
	m_hitStop.Update(deltaTime);

	m_hitShakeTime += deltaTime;

	const float shakeWidth = 5.0f;
	const float shakeSpeed = 90.0f;

	Vector3 renderPosition = m_transform.m_position;
	if (m_hitStop.IsActive())
	{
		//std::sin() が-1から1の間を往復するので、それを利用して敵を振動させる
		renderPosition.x += std::sin(m_hitShakeTime * shakeSpeed) * shakeWidth;
	}
	else
	{
		m_hitShakeTime = 0.0f;
	}

	UpdateModelRender(renderPosition, 0.0f);
}

void Enemy::Deactivate()
{
	m_isActive = false;
	if (m_contactCollision != nullptr)
	{
		m_contactCollision->SetIsEnable(false);
	}
	//死亡した敵の体を物理ワールドから外し、通り抜けられるようにする
    m_characterController.RemoveRigidBoby();
}

void Enemy::Move(float deltaTime)
{
	//普段は移動量を0にする
	Vector3 velocity = Vector3::Zero;

	//プレイヤーに気づいていて、リアクションが終わってるなら
	if (m_hasNoticedPlayer && m_noticeReactionTimer <= 0.0f)
	{
		//敵ごとの移動速度を求める
		velocity = CalculateMoveVelocity();
	}

	//batはoverrideでfalseにして、重力の影響を受けないようにする
	if (UseGravity())
	{
		if (m_characterController.IsOnGround())
		{
			m_verticalSpeed = 0.0f;
		}
		else
		{
			m_verticalSpeed -= m_gravity * deltaTime;
		}

		velocity.y = m_verticalSpeed;
	}

	velocity += m_windPullSpeed;
	m_windPullSpeed = Vector3::Zero;

	//最終的な速度で動かす
	m_isMoving = fabsf(velocity.x) >= 0.001f || fabsf(velocity.z) >= 0.001f;
	m_transform.m_position = m_characterController.Execute(velocity, deltaTime);
}

void Enemy::UpdateAnimation()
{
	int animation;

	if (m_isMoving)
	{
		animation = 1; // 移動中はWalk
	}
	else
	{
		animation = 0; // 停止中はIdle
	}

	// 今と違うアニメーションなら切り替える。
	if (animation != m_currentAnimation)
	{
		m_modelRender.PlayAnimation(animation, 0.15f);
		m_currentAnimation = animation;
	}
}

void Enemy::Rotate(float deltaTime)
{
	if (m_distanceToPlayer <= 0.001f)
	{
		return;
	}

	float maxTurnAngle = m_turnSpeed * deltaTime;//このフレームで回転する角度

	Vector3 forward = Vector3::AxisZ;
	m_transform.m_rotation.Apply(forward);//現在の正面の角度

	//dotは内積
	//2つのベクトルの同じ軸の成分を掛けて足すと内積になる(向く方向にyは使わないからx.zで計算)
	float dot = forward.x * m_toPlayer.x + forward.z * m_toPlayer.z;

	// 計算誤差で内積が -1～1 を超えないようにする。(コサインも-1から1のため)
	if (dot > 1.0f) dot = 1.0f;
	if (dot < -1.0f) dot = -1.0f;

	float angle = acosf(dot);//2つの方向の角度差（ラジアン）

	float angleDeg = angle * (180.0f / 3.14159265f);//度数法に変換

	if (angleDeg <= maxTurnAngle)//角度差が回れる量以下なら、そのままプレイヤーへ向ける
	{
		m_transform.m_rotation.SetRotationYFromDirectionXZ(m_toPlayer);
		return;
	}

	//2つのベクトルの異なる軸の成分を掛けて引くと外積になる。y軸を求めている
	float crossY = forward.z * m_toPlayer.x - forward.x * m_toPlayer.z;

	if (crossY < 0.0f)//どっちに回転するか決める
	{
		maxTurnAngle = -maxTurnAngle;
	}

	Quaternion rotation;
	rotation.SetRotationDegY(maxTurnAngle);//rotationにmaxTurnAngle分回すという設定をする
	rotation.Apply(forward);//rotation分、forwardを変更

	m_transform.m_rotation.SetRotationYFromDirectionXZ(forward);//敵自身のrotationを変更させる
}

void Enemy::Render(RenderContext& rc)
{
	if (!m_isActive)
	{
		return;
	}
	Actor::Render(rc);
}

void Enemy::UpdateNotice(float deltaTime)
{
	//プレイヤーに気づいてるなら
	if (m_hasNoticedPlayer)
	{
		//残り時間が0以上なら
		if (m_noticeReactionTimer > 0.0f)
		{
			//リアクションの残り時間を減らす
			m_noticeReactionTimer -= deltaTime;
			//0を保たせる
			if (m_noticeReactionTimer < 0.0f)
			{
				m_noticeReactionTimer = 0.0f;
			}
		}
		//これ以上は処理しない
		return;
	}

	//プレイヤーとの距離が範囲内なら
	if (m_distanceToPlayer <= m_noticeDistance)
	{
		//敵が気づいたかをtrueに
		m_hasNoticedPlayer = true;
		// 未発見から発見へ変わった瞬間に、一度だけ鳴らす。
		SoundManager::PlaySE(SoundManager::Effect::Notice);
		//待ち時間を設定する。
		m_noticeReactionTimer = m_noticeReactionDuration;
	}
}
float Enemy::GetNoticeReactionProgress() const
{
    if (!m_hasNoticedPlayer || m_noticeReactionTimer <= 0.0f || m_noticeReactionDuration <= 0.0f)
    {
        return 0.0f;
    }
    return 1.0f - m_noticeReactionTimer / m_noticeReactionDuration;
}

void Enemy::UpdateModelRender(const Vector3& renderPosition, float animationSpeed)
{
    m_modelRender.SetAnimationSpeed(animationSpeed);
    m_modelRender.SetTRS(renderPosition, m_transform.m_rotation, m_transform.m_scale);
    m_modelRender.Update();
}
