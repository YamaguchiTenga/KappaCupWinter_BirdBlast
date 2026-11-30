#pragma once
#include"Enemy.h"

class BulletManager;

class BatEnemy : public Enemy
{
public:
	void Render(RenderContext& rc) override;
private:
	//現在の状態を設定
	enum class AttackState
	{
		Shooting,
		PreparingDive,
		Diving,
		Rising,
		Waiting
	};
	AttackState m_attackState = AttackState::Waiting;

	//待機時間の残り時間
	float m_waitTimeRemaining = 1.0f;
	//射撃の感覚の残り時間
	float m_shotTimeRemaining = 0.0f;
	//射撃の間隔
	float m_shotInterval = 0.4f;
	//急降下前の待ち時間
	float m_divePreparationTime = 1.0f;
	//急降下前の待ち時間の残り時間
	float m_divePreparationTimeRemaining = 0.0f;
	//弾の速度
	float m_shotSpeed = 700.0f;
	//何発撃ったら状態を切り替えるか
	int m_shotsPerAttack = 3;
	//何発撃ったか
	int m_shotsCount = 0;
	//発射位置をずらすための変数
	Vector3 m_fireOffset = { 0.0f, 120.0f, 0.0f };
	//ターゲットとする位置をずらすための変数
	Vector3 m_targetOffset = { 0.0f, 50.0f, 0.0f };
	BulletManager* m_bulletManager = nullptr;


	//普段飛んでいる高度
	float m_hoverHeight = 0.0f;
	//急降下してくる速度
	float m_diveSpeed = 800.0f;
	//上昇する速度
	float m_riseSpeed = 300.0f;
	//急降下してくる方向
	Vector3 m_diveDirection = Vector3::Zero;
	AnimationClip m_batClips[2];
	int m_currentBatAnimation = 0;

	void InitializeModel() override;
	Vector3 CalculateMoveVelocity() const override;
	void Attack(float deltaTime) override;
	void UpdateAnimation() override;
	void StartDive();

	bool UseGravity()override
	{
		return false;
	}

};

