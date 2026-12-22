#pragma once
#include"Actor.h"
#include "AbilityController.h"
#include "WeaponController.h"
class BulletManager;
class PlayerAfterImage;
class PlayerPowerAura;
class Player : public Actor
{
public:
	Player();
	~Player();

	bool Start()override;

	void Update()override;

	void Move();

	void Jump();

	void Rotation();

	void Render(RenderContext& rc)override;

	void Attack();

	void UpdateTakingDamage(float deltaTime);


	const Vector3& GetPosition() const
	{
		return m_transform.m_position;
	}

	// 残像が、写したモデルの画面内判定に使う向きと基準の大きさ。
	const Quaternion& GetRotation() const
	{
		return m_transform.m_rotation;
	}

	const Vector3& GetScale() const
	{
		return m_transform.m_scale;
	}

	// 描画に使った骨の行列。ジャンプの伸縮も含め、残像へそのまま写す。
	const Matrix& GetBoneWorldMatrix(int boneNo) const
	{
		return m_modelRender.GetBone(boneNo)->GetWorldMatrix();
	}

	bool IsOnGround()
	{
		return m_characterController.IsOnGround();
	}

	CharacterController& GetCharacterController()
	{
		return m_characterController;
	}

	const AbilityController& GetAbilityController() const
	{
		return m_abilityController;
	}

	//WeaponControllerはプレイヤーのメンバでprivateになっているので、プレイヤーを経由して情報を得る
	int GetSelectedWeaponIndex() const
	{
		return m_weaponController.GetSelectedWeaponIndex();
	}
	//同様にプレイヤーを経由して選択武器を変える
	void SelectWeapon(int weaponIndex)
	{
		m_weaponController.SelectWeapon(weaponIndex);
	}

	bool IsWindActive() const
	{
		return m_weaponController.IsWindActive();
	}

	// 谷ステージで落ちた際、移動と構えを止めて安全な地点へ戻す。
	void ReturnToStagePoint(const Vector3& position);
    // ワープ後の進行方向を設定する。位置や移動速度は変更しない。
    void FaceDirection(const Vector3& direction);
    // ステージの風が押す速度を足す。Moveで使った後に0へ戻す。
    void AddEnvironmentMove(const Vector3& velocity) { m_environmentMove += velocity; }

	void TakeDamage(int damage, const Vector3& knockbackDirection = Vector3::Zero);

	int GetHp() const
	{
		return m_hp;
	}

	// 開始前に終了扱いしないよう、死亡姿勢に切り替わったことも確認する。
	bool IsDeathAnimationFinished() const
	{
		return m_hp <= 0 && m_currentAnimation == DeathAnimation && !m_modelRender.IsPlayingAnimation();
	}

	int GetMaxHp() const
	{
		return m_maxHp;
	}

	void UpdateAbility();
private:
	void UpdateWeapons(float deltaTime);
	void UpdateKnockback(float deltaTime);
	void UpdateInvincibility(float deltaTime);
	void UpdateAnimation();
	// 死亡中は入力を受けず、落下と死亡モーションだけを進める。
	void UpdateDeath(float deltaTime);
	// 進行方向はそのままに、風の発動中だけ回した描画用の向きを返す。
	Quaternion UpdateWindVisualRotation(float deltaTime);
	// 現在の移動速度を、目標の移動速度へ少しずつ近づける。
	void UpdateMoveInertia(const Vector3& targetMoveSpeed, float deltaTime);
	// 踏み切り・着地を判断し、描画するモデルだけを伸縮させて更新する。
	void UpdateJumpVisual(float deltaTime);
	// 演出の経過時間から、現在の縦方向の拡大率を求める。
	float CalculateJumpVisualScale() const;
	void UpdateWeaponSelection();
	// 移動前後の位置を比べ、地上を歩いた距離に応じて足元の煙を出す。
	void UpdateFootDust(const Vector3& previousPosition);
	// 地上で移動入力がある間、一定時間ごとに足音を鳴らす。
	void UpdateFootsteps(float deltaTime);
private:
	static constexpr int ShootAnimation = 2;
	static constexpr int BombHoldAnimation = 3;
	static constexpr int AimAnimation = 4;
	static constexpr int BombThrowAnimation = 5;
	static constexpr int WindAnimation = 6;
	static constexpr int SwordGroundAnimation = 7;
	static constexpr int SwordAirAnimation = 8;
	static constexpr int SwordPowerAnimation = 9;
	static constexpr int SwordReadyAnimation = 10;
	static constexpr int SwordWalkAnimation = 11;
	static constexpr int HitAnimation = 12;
	static constexpr int DeathAnimation = 13;
	static constexpr int SwordJumpAnimation = 14;
	static constexpr int SwordFallAnimation = 15;
	static constexpr int JumpAnimation = 16;
	static constexpr int FallAnimation = 17;
	static constexpr int AnimationCount = 18;
	AnimationClip m_animationClips[AnimationCount];
	float m_lastSwordAnimationTime = -1.0f; // 前回の攻撃秒数。連続攻撃を先頭から再生し直すために使う。
	float m_windVisualAngle = 0.0f; // 見た目だけの回転角度。風の解除時に0へ戻す。
	float m_windVisualSpinSpeed = 720.0f; // 毎秒2回転。進行方向や移動速度には使わない。
	// Playerが生成・破棄する、SPEED中の残像の見た目。
	PlayerAfterImage* m_afterImage = nullptr;
	// Playerが生成・破棄する、POWER中の赤いオーラ。
	PlayerPowerAura* m_powerAura = nullptr;
	ModelRender m_heldBombRender;
	ModelRender m_heldPowerBombRender;
	bool m_isHoldingBomb = false;
	bool m_isHoldingPowerBomb = false;
	int m_currentAnimation = 0;

	// 前回煙を出してから地上を歩いた距離。停止・空中・被弾中は0に戻す。
	float m_footDustDistance = 0.0f;
	// 横方向へこの距離を歩くごとに、煙を1回出す。
	float m_footDustSpacing = 120.0f;
	// 敵出現時と同じ煙を、足元用に小さくするための拡大率。
	float m_footDustScale = 4.0f;
	// 足元の座標から煙を出す位置までのずらし量。
	Vector3 m_footDustOffset{ 0.0f, 3.0f, 0.0f };

	// 歩き始め、または前回の足音からの経過秒数。停止・空中・被弾中は0に戻す。
	float m_footstepTimer = 0.0f;
	// 移動入力がある間に足音を鳴らす時間間隔（秒）。
	float m_footstepInterval = 0.25f;

	Vector3 m_moveSpeed = Vector3::Zero;
	// 入力に由来する現在の移動速度。前のフレームの値から加速・減速する。
	Vector3 m_inputMoveSpeed = Vector3::Zero;
	// 1秒あたり、移動速度をどれだけ増やす・切り替えるか。
	float m_moveAcceleration = 10000.0f;
	// 入力を離したときや照準中に、1秒あたり速度をどれだけ減らすか。
	float m_moveDeceleration = 5000.0f;
	Vector3 m_externalMoveSpeed = Vector3::Zero;
	Vector3 m_environmentMove = Vector3::Zero; // ステージの風から加わる、このフレームの移動速度。
	//ノックバックの速度
	float m_knockbackSpeed = 800.0f;
	//ノックバックの減速ii
	float m_knockbackDeceleration = 4000.0f;
	CharacterController m_characterController;
	//ジャンプの強さ
	// ジャンプの強さ。ステージ（巨大な森・風見の丘）の段差は「ジャンプで約120まで届く」前提で作ってあるので600（重力1500で高さ約120）。
	float m_jumpPower = 600.0f; // 旧方式の値。現在の初速はm_jumpHeightと重力から求める。
	//verticalは縦という意味
	float m_verticalSpeed = 0.0f;
	// 離陸後、ボタンを離すか頂上へ到達するまでtrue。高さ調整を1回だけ行うために使う。
	bool m_isJumpRising = false;
	float m_jumpReleaseRatio = 0.45f; // 上昇中に離したとき、残す上向き速度の割合。
	float m_riseGravityScale = 1.4f; // 上昇中の重力倍率。素早く跳び上がるために使う。
	float m_fallGravityScale = 2.0f; // 下降中の重力倍率。落下に勢いを付けるために使う。
	float m_apexSpeed = 110.0f; // 上下速度の絶対値がこれ未満なら、頂上付近として扱う。
	float m_apexGravityScale = 0.78f; // 頂上付近の重力倍率。少しだけ滞空させる。
	float m_maxFallSpeed = 2600.0f; // 下向き速度の上限。落下が速くなり過ぎるのを防ぐ。
	float m_jumpHeight = 150.0f; // 長押し時の初速を求める基準の高さ。頂上の重力調整で実際は少し高くなる。
	bool m_isFlipping = false; // 見た目の前転中か。被弾・着地・別の姿勢で解除する。
	float m_flipElapsed = 0.0f; // 前転開始からの秒数。回転の進み具合を求める。
	float m_flipDuration = 0.42f; // 前転1回にかける秒数。
	float m_flipDirection = 1.0f; // 回転方向。反転させる場合は-1。
	float m_flipCenterHeight = 60.0f; // 足元から回転中心までの高さ。体の中央で回すために使う。
	bool IsInJumpPose() const { return m_currentAnimation == JumpAnimation || m_currentAnimation == FallAnimation; }
	// 伸縮演出を開始してからの秒数。-1は演出していない状態。
	float m_jumpVisualElapsed = -1.0f;
	// falseは踏み切り、trueは着地の伸縮を選ぶために使う。
	bool m_isLandingVisual = false;
	// 前のフレームで空中にいたか。空中から接地へ変わったときだけ着地演出を始める。
	bool m_wasInAir = false;
	//重力の強さ
	float m_gravity = 1500.0f; 
	//構え中に左右入力を最大まで倒したとき、1秒で回転する角度。
	float m_aimTurnSpeed = 200.0f;
	//通常移動で1秒間に回転できる角度。
	float m_moveTurnSpeed = 1000.0f;

	float m_windTurnSpeed = 200.0f;
	float m_windSpeed = 1000.0f;
	float m_powerWindSpeed = 100.0f;
	BulletManager* m_bulletManager = nullptr;

	int m_maxHp = 100;
	int m_hp = m_maxHp;
	float m_invincibleTimeRemaining = 0.0f;

	AbilityController m_abilityController;

	WeaponController m_weaponController;

	bool m_TakingDamage = false;
	float  m_TakingDamageTimer = 0.0f;


};

