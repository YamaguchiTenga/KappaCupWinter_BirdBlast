#include "stdafx.h"
#include "BatEnemy.h"
#include "Player.h"
#include "BulletManager.h"
#include "SoundManager.h"

void BatEnemy::InitializeModel()
{
	m_hoverHeight = m_transform.m_position.y;
	m_bulletManager = FindGO<BulletManager>("bulletManager");

	m_batClips[0].Load("Assets/modelData/Enemy/03/Bat/Bat_Fly.tka");
	m_batClips[0].SetLoopFlag(true);
	// AI制作：羽を上げて体を引き、突進に備える専用アニメーション。
	m_batClips[1].Load("Assets/modelData/Enemy/03/Bat/Bat_DiveReady.tka");
	m_batClips[1].SetLoopFlag(false);
	m_modelRender.Init("Assets/modelData/Enemy/03/Bat/Bat.tkm", m_batClips, 2, enModelUpAxisY);
	m_modelRender.PlayAnimation(0);
}

//動きの計算
Vector3 BatEnemy::CalculateMoveVelocity() const
{
	//急降下攻撃中なら
	if (m_attackState == AttackState::Diving)
	{
		//向きに速度を掛ける
		return m_diveDirection * m_diveSpeed;
	}
	//上昇中なら
	else if (m_attackState == AttackState::Rising)
	{
		//上昇速度を返す
		return Vector3(0.0f, m_riseSpeed, 0.0f);
	}

	return Vector3::Zero;
}

void BatEnemy::Attack(float deltaTime)
{
	//待機状態なら
	if (m_attackState == AttackState::Waiting)
	{
		//待機時間を減らす
		m_waitTimeRemaining -= deltaTime;
		//待機時間が0になったら
		if (m_waitTimeRemaining <= 0.0f)
		{
			//各項目を0にして、状態を射撃に
			m_waitTimeRemaining = 0.0f;
			m_shotsCount = 0;
			m_shotTimeRemaining = 0.0f;
			m_attackState = AttackState::Shooting;
		}
	}
	//射撃状態なら
	else if (m_attackState == AttackState::Shooting)
	{
		//射撃の間隔の時間を減らす
		m_shotTimeRemaining -= deltaTime;
		//0になるまではリターンし続ける
		if (m_shotTimeRemaining > 0.0f)
		{
			return;
		}
		//弾の管理クラスを取得できてない、または初期化ができてない場合もリターンする
		if (m_bulletManager == nullptr || !m_bulletManager->IsStart())
		{
			return;
		}

		//発射位置。Offsetを足してその分位置をずらす
		const Vector3 firePosition = m_transform.m_position + m_fireOffset;
		//プレイヤーの位置。Offsetを足してその分位置をずらす
		const Vector3 targetPosition = GetPlayer().GetPosition() + m_targetOffset;
		//発射する弾のベクトル
		Vector3 shotDirection = targetPosition - firePosition;

		//距離のベクトルがほぼゼロだったらリターン
		if (shotDirection.Length() <= 0.001f || shotDirection.Length() >= 1000.0f)
		{
			return;
		}
		//距離があったら正規化
		shotDirection.Normalize();

		//発射ができたら
		if (m_bulletManager->RequestFire(firePosition, shotDirection * m_shotSpeed,BulletTeam::Enemy, BulletType::BatSoundWave))
		{
			//何発撃ったかを増やす
			SoundManager::PlaySE(SoundManager::Effect::BatShot);
			m_shotsCount++;
			//残り時間に間隔としている時間を入れる
			m_shotTimeRemaining = m_shotInterval;
			//既に撃った数が指定した数より多くなったら急降下攻撃
			if (m_shotsCount >= m_shotsPerAttack)
			{
				//急降下前の待ち時間を入れる
				m_divePreparationTimeRemaining = m_divePreparationTime;
				//状態を変える
				m_attackState = AttackState::PreparingDive;
			}
		}
	}
	//急降下前の待ち時間
	else if (m_attackState == AttackState::PreparingDive)
	{
		//残り時間を減らす
		m_divePreparationTimeRemaining -= deltaTime;
		//残り時間が0以下なら
		if (m_divePreparationTimeRemaining <= 0.0f)
		{
			//0にする
			m_divePreparationTimeRemaining = 0.0f;
			//急降下を開始する
			StartDive();
		}
	}
	//急降下攻撃中
	else if (m_attackState == AttackState::Diving)
	{
		//地面についたら
		if (GetCharacterController().IsOnGround())
		{
			//状態を上昇に
			m_attackState = AttackState::Rising;
		}
	}
	//上昇中なら
	else if (m_attackState == AttackState::Rising)
	{
		//通常時飛んでいる高度よりも高くなったなら
		if (m_transform.m_position.y >= m_hoverHeight)
		{
			//位置を通常時の高度にする
			m_transform.m_position.y = m_hoverHeight;
			//キャラクターコントローラーにも適用する
			GetCharacterController().SetPosition(m_transform.m_position);
			//待機時間を1に戻す
			m_waitTimeRemaining = 1.0f;
			//状態を待機に
			m_attackState = AttackState::Waiting;
		}
	}
}

void BatEnemy::UpdateAnimation()
{
	int animation = 0;
	if (m_attackState == AttackState::PreparingDive)
	{
		animation = 1;
	}

	if (animation != m_currentBatAnimation)
	{
		m_modelRender.PlayAnimation(animation, 0.1f);
		m_currentBatAnimation = animation;
	}
}

void BatEnemy::Render(RenderContext& rc)
{
	Enemy::Render(rc);
}

//急降下を開始する
void BatEnemy::StartDive()
{
	//状態を急降下攻撃に
	m_attackState = AttackState::Diving;
	//移動方向を決める
	//プレイヤーに向かうときのベクトルを求める
	m_diveDirection = GetPlayer().GetPosition() - m_transform.m_position;
	//距離がほぼゼロじゃなかったら
	if (m_diveDirection.Length() > 0.001f)
	{
		//正規化する
		m_diveDirection.Normalize();
	}
	else
	{
		m_diveDirection = Vector3::Zero;
	}
}
