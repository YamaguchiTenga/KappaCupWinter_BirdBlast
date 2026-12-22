#include "stdafx.h"
#include "MushroomEnemy.h"
#include "BulletManager.h"
#include "SoundManager.h"
#include <cmath>

void MushroomEnemy::InitializeModel()
{
	m_animationClips[0].Load("Assets/modelData/Enemy/01/Mushroom_Monster/MushroomMon_Idle.tka");
	m_animationClips[0].SetLoopFlag(true);
	m_animationClips[1].Load("Assets/modelData/Enemy/01/Mushroom_Monster/MushroomMon_Run.tka");
	m_animationClips[1].SetLoopFlag(true);
	m_modelRender.Init("Assets/modelData/Enemy/01/Mushroom_Monster/MushroomMon.tkm", m_animationClips, 2, enModelUpAxisZ);
	m_modelRender.PlayAnimation(0);
    // 通常顔の共有画像を書き換えず、別画像を参照するモデルを先に用意しておく。
    m_angryModelRender.Init("Assets/modelData/Enemy/01/Mushroom_Monster/MushroomMon_Angry.tkm", m_animationClips, 2, enModelUpAxisZ);
    m_angryModelRender.PlayAnimation(0);
	m_bulletManager = FindGO<BulletManager>("bulletManager");
}

Vector3 MushroomEnemy::CalculateMoveVelocity() const
{
	const Vector3& toPlayer = GetDirectionToPlayer();

	Vector3 velocity = Vector3::Zero;//速度。距離によって値を変更していく

	if (GetDistanceToPlayer() >= 800.0f)
	{
		//追跡範囲外。停止
	}
	else if (GetDistanceToPlayer() >= 600.0f)
	{
		velocity = toPlayer * m_moveSpeed;//向きと速さから、移動速度を作る
	}
	else if (GetDistanceToPlayer() >= 500.0f)
	{
		//停止
	}
	else
	{
		velocity = toPlayer * -m_backMoveSpeed;//速度を後退用のものに変更
	}

	return velocity;
}

void MushroomEnemy::Attack(float deltaTime)
{
	// 攻撃する距離でなければ、今回は何もしない。
	if (GetDistanceToPlayer() >= m_attackRange)
	{
		return;
	}

	m_attackTimer += deltaTime;
	if (m_attackTimer < m_attackInterval)
	{
		return;
	}

	Vector3 forward = Vector3::AxisZ;
	m_transform.m_rotation.Apply(forward);

	Vector3 bulletSpeed = forward * 500.0f;

	Vector3 firePosition = m_transform.m_position;
	firePosition.y += 50.0f;

	// 弾を確保できず発射に失敗した場合は、発射音も鳴らさない。
	if (m_bulletManager->RequestFire(firePosition, bulletSpeed, BulletTeam::Enemy, BulletType::MushroomSpore))
	{
		SoundManager::PlaySE(SoundManager::Effect::MushroomShot);
	}

	m_attackTimer = 0.0f;
}

void MushroomEnemy::UpdateAnimation()
{
    Enemy::UpdateAnimation();

    int animation = 0; // Idle
    if (IsMoving())
    {
        animation = 1; // Run
    }
    if (animation != m_angryAnimation)
    {
        m_angryModelRender.PlayAnimation(animation, 0.15f);
        m_angryAnimation = animation;
    }
}

void MushroomEnemy::UpdateModelRender(const Vector3& renderPosition, float animationSpeed)
{
    if (!HasNoticedPlayer())
    {
        Enemy::UpdateModelRender(renderPosition, animationSpeed);
        return;
    }

    Vector3 position = renderPosition;
    Vector3 scale = m_transform.m_scale;
    if (!IsDying())
    {
        // 開始と終了では元の高さ。途中だけ少し浮いて戻る。
        const float progress = GetNoticeReactionProgress();
        const float jump = std::sin(progress * 3.14159265f);
        position.y += jump * m_noticeJumpHeight;
    }

    // 当たり判定用のm_transformには書き戻さず、見た目だけに反映する。
    m_angryModelRender.SetAnimationSpeed(animationSpeed);
    m_angryModelRender.SetTRS(position, m_transform.m_rotation, scale);
    m_angryModelRender.Update();
}

void MushroomEnemy::Render(RenderContext& rc)
{
    if (!IsActive())
    {
        return;
    }
    if (HasNoticedPlayer())
    {
        m_angryModelRender.Draw(rc);
    }
    else
    {
        Enemy::Render(rc);
    }
}
