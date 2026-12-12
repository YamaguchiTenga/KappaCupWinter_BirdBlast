#pragma once
#include"Actor.h"
#include "HitStop.h"

class Player;

class Enemy : public Actor
{
public:
	Enemy();
	~Enemy();

	bool Start()override;

	void Update()override;

	void Move(float deltaTime);

	void TakeDamage(int damage, const Vector3& knockbackDirection = Vector3::Zero);

	void CheckDeath();

	void Deactivate();//停止させるという意味

	void Rotate(float deltaTime);

	//プレイヤーとの距離を調べ、近づいていれば気づいた状態にする。
	void UpdateNotice(float deltaTime);

	virtual void UpdateAnimation();

	virtual bool UseGravity()
	{
		return true;
	}

	void UpdatePlayerInfo();//プレイヤーへの向きと距離を更新するための関数

	void Render(RenderContext& rc)override;

	//ここのconstは関数内でpositionの変更ができなくなるということ
	void SetPosition(const Vector3& position)
	{
		//position += 1;とか書いたらエラーになる
		m_transform.m_position = position;
	}

	void SetPullSpeed(const Vector3& velocity)
	{
		m_windPullSpeed = velocity;
	}

	const Vector3& GetPosition() const
	{
		return m_transform.m_position;
	}

	CharacterController& GetCharacterController()
	{
		return m_characterController;
	}

	bool IsActive() const
	{
		return m_isActive;
	}

	// 照準の補正（エイムアシスト）で狙う位置。
	// 足元の位置に、胴体のカプセルの中心までの高さ（半径＋中央部分の高さの半分）を足す。
	// 例：半径50・中央部分50の敵なら、足元から75上。
	Vector3 GetAimPosition() const
	{
		Vector3 aimPosition = m_transform.m_position;
		aimPosition.y += GetBodyCollisionRadius() + GetBodyCollisionHeight() * 0.5f;
		return aimPosition;
	}

	// 照準の補正の対象にできるか。出現済み・有効・倒れる途中ではない敵だけを対象にする。
	bool IsAimTarget() const
	{
		return IsStart() && m_isActive && !IsDying();
	}

	//攻撃の当たり判定が、この敵に重なっているかを調べる。
	//通常の敵はオーバーライドしない。キャラクターコントローラーを使う。
	virtual bool IsHitAttack(CollisionObject* attackCollision)
	{
		if (attackCollision == nullptr || !IsActive() || IsDying())
		{
			return false;
		}

		return attackCollision->IsHit(m_characterController);
	}

	//命中した攻撃の基本ダメージと、吹き飛ばす方向を受け取る。
	//通常の敵はオーバーライドをしない。受け取ったダメージをそのまま使う。
	virtual void TakeDamageFromAttack(
		CollisionObject* attackCollision,
		int damage,
		const Vector3& knockbackDirection)
	{
		TakeDamage(damage, knockbackDirection);
	}

protected:
    // 胴体のキャラクターコントローラーの半径。変更しない敵は従来の50を使う。
    virtual float GetBodyCollisionRadius() const
    {
        return 50.0f;
    }

    // 上下の丸みを除いた、カプセル中央部分の高さ。
    // 全高は「半径×2＋この高さ」。変更しない敵は従来の50を使う。
    virtual float GetBodyCollisionHeight() const
    {
        return 50.0f;
    }

    // 出現時のHPを返す。子クラスで変更しなければ3を使う。
    virtual int GetInitialHp() const
    {
        return 3;
    }

    // 子クラスが、その敵自身の発見状態と移動状態を見た目へ反映するために使う。
    bool HasNoticedPlayer() const { return m_hasNoticedPlayer; }
    bool IsMoving() const { return m_isMoving; }
    // 発見リアクション中の進み具合。開始が0、終了直前が1。演出していない間は0を返す。
    float GetNoticeReactionProgress() const;
    // 当たり判定の座標は変えず、描画位置とアニメーション速度だけを更新する。
    // 通常時・被弾停止中・撃破中から共通で呼び、子クラスの別表情にも反映する。
    virtual void UpdateModelRender(const Vector3& renderPosition, float animationSpeed);

	bool IsDying() const { return m_isDying; }
	const Player& GetPlayer() const { return *m_player; }
	virtual void InitializeModel() = 0;
	virtual Vector3 CalculateMoveVelocity() const = 0;
	virtual void Attack(float deltaTime) = 0;

	const Vector3& GetDirectionToPlayer() const { return m_toPlayer; }
	float GetDistanceToPlayer() const { return m_distanceToPlayer; }

private:
	void CheckPlayerContact();
	void UpdateDeath(float deltaTime);
	void UpdateHitStop(float deltaTime);

	HitStop m_hitStop;
	float m_hitShakeTime = 0.0f;
	bool m_isDying = false; // 撃破演出中か
	float m_deathTimeRemaining = 0.0f; // 消えるまでの残り時間（秒）
	Vector3 m_deathVelocity = Vector3::Zero; // 撃破時に吹っ飛ぶ速度

	int m_currentAnimation = 0;
	bool m_isMoving = false;

	CharacterController m_characterController;
	int m_hp = 0;
	int m_contactDamage = 10;
	CollisionObject* m_contactCollision = nullptr;
	float m_contactRadius = 60.0f;
	float m_contactHeight = 50.0f;
	Vector3 m_contactOffset = { 0.0f, 75.0f, 0.0f };
	bool m_isActive = true;
	Vector3 m_toPlayer = Vector3::Zero; // プレイヤーへ向かう方向
	float m_distanceToPlayer = 0.0f;    // 横方向の距離
	float m_turnSpeed = 200.0f; // 1秒で旋回できる角度
	float m_verticalSpeed = 0.0f; //現在の上下方向の速度
	float m_gravity = 1500.0f;//重力
	float m_deathGravity = 2400.0f;

	//プレイヤーに気づいたか
	bool m_hasNoticedPlayer = false;
	//プレイヤーに気づく距離。
	float m_noticeDistance = 800.0f;
	//発見リアクションが終わるまでの残り秒数。0になるまでは攻撃と移動を待たせる
	float m_noticeReactionTimer = 0.0f;
	// 発見してから移動・攻撃を始めるまでの秒数。
	float m_noticeReactionDuration = 0.4f;

	//風の武器による引き寄せられる速度
	Vector3 m_windPullSpeed = Vector3::Zero;

	Player* m_player = nullptr;
};
