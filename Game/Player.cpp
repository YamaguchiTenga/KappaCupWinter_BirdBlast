#include "stdafx.h"
#include "Player.h"
#include "Stage.h"
#include "PlayerAfterImage.h"
#include "PlayerPowerAura.h"
#include"BulletManager.h"
#include"Bullet.h"
#include "EffectManager.h"
#include "SoundManager.h"
#include <cmath>

Player::Player()
{
}

Player::~Player()
{
	if (m_afterImage != nullptr)
	{
		DeleteGO(m_afterImage);
	}
	if (m_powerAura != nullptr)
	{
		DeleteGO(m_powerAura);
	}
}

bool Player::Start()
{
	m_bulletManager = FindGO<BulletManager>("bulletManager");

	m_weaponController.Initialize(m_bulletManager);

	m_animationClips[0].Load("Assets/modelData/Player/Idle_Stowed_Player.tka");
	m_animationClips[0].SetLoopFlag(true);
	m_animationClips[1].Load("Assets/modelData/Player/Walk_Stowed_Player.tka");
	m_animationClips[1].SetLoopFlag(true);
	m_animationClips[ShootAnimation].Load("Assets/modelData/Player/Shoot_Player.tka");
	m_animationClips[ShootAnimation].SetLoopFlag(false);
	m_animationClips[BombHoldAnimation].Load("Assets/modelData/Player/BombHold_Stowed_Player.tka");
	m_animationClips[BombHoldAnimation].SetLoopFlag(true);
	m_animationClips[AimAnimation].Load("Assets/modelData/Player/Aim_Player.tka");
	m_animationClips[AimAnimation].SetLoopFlag(true);
	m_animationClips[BombThrowAnimation].Load("Assets/modelData/Player/BombThrow_Player.tka");
	m_animationClips[BombThrowAnimation].SetLoopFlag(false);
	m_animationClips[WindAnimation].Load("Assets/modelData/Player/WindSpin_Player.tka");
	m_animationClips[WindAnimation].SetLoopFlag(true);
	m_animationClips[SwordGroundAnimation].Load("Assets/modelData/Player/Sword_Ground_Player.tka");
	m_animationClips[SwordGroundAnimation].SetLoopFlag(false);
	m_animationClips[SwordAirAnimation].Load("Assets/modelData/Player/Sword_Air_Player.tka");
	m_animationClips[SwordAirAnimation].SetLoopFlag(false);
	m_animationClips[SwordPowerAnimation].Load("Assets/modelData/Player/Sword_Power_Player.tka");
	m_animationClips[SwordPowerAnimation].SetLoopFlag(false);
	m_animationClips[SwordReadyAnimation].Load("Assets/modelData/Player/Sword_Ready_Player.tka");
	m_animationClips[SwordReadyAnimation].SetLoopFlag(true);
	m_animationClips[SwordWalkAnimation].Load("Assets/modelData/Player/Sword_Walk_Player.tka");
	m_animationClips[SwordWalkAnimation].SetLoopFlag(true);
	// 付属の被弾モーションを、今の操作不能時間0.3秒に合わせて変換したもの。
	m_animationClips[HitAnimation].Load("Assets/modelData/Player/Hit_Stowed_Player.tka");
	m_animationClips[HitAnimation].SetLoopFlag(false);
	// 付属の死亡モーション。銃を背中に収納し、元の約0.73秒で1回だけ再生する。
	m_animationClips[DeathAnimation].Load("Assets/modelData/Player/Death_Stowed_Player.tka");
	m_animationClips[DeathAnimation].SetLoopFlag(false);
	// 剣を持った上昇・落下の姿勢。剣を持つ手と背中の銃は構えの位置を保つ。
	m_animationClips[SwordJumpAnimation].Load("Assets/modelData/Player/Sword_Jump_Player.tka");
	m_animationClips[SwordJumpAnimation].SetLoopFlag(false);
	m_animationClips[SwordFallAnimation].Load("Assets/modelData/Player/Sword_Fall_Player.tka");
	m_animationClips[SwordFallAnimation].SetLoopFlag(true);
	m_animationClips[JumpAnimation].Load("Assets/modelData/Player/Jump_Player.tka");
	m_animationClips[JumpAnimation].SetLoopFlag(false);
	m_animationClips[FallAnimation].Load("Assets/modelData/Player/Fall_Player.tka");
	m_animationClips[FallAnimation].SetLoopFlag(true);
	m_modelRender.Init("Assets/modelData/Player/Player_WithGunMount.tkm", m_animationClips, AnimationCount);
	m_heldBombRender.Init("Assets/modelData/Bullets/QuaterniusBomb/Bomb.tkm");
	m_heldPowerBombRender.Init("Assets/modelData/Bullets/PowerBomb/PowerBomb.tkm");
	m_modelRender.PlayAnimation(0);
	m_transform.m_scale = { 2.0f, 2.0f, 2.0f };

	m_transform.m_rotation.SetRotationDegY(90.0f);
	// スタート地点：巨大な森の入口（草むらの小道の手前）。
	m_transform.m_position.z = -300.0f + Stage::ForestShiftZ;
	m_characterController.Init(25.0f, 75.0f, m_transform.m_position);
	// Playerより後に更新され、そのフレームで描画する姿勢を写し取る。
	m_afterImage = NewGO<PlayerAfterImage>(0, "playerAfterImage");
	m_powerAura = NewGO<PlayerPowerAura>(0, "playerPowerAura");
	return true;
}

void Player::Update()
{
	float deltaTime = g_gameTime->GetFrameDeltaTime();

	// HPが0になったら、移動・攻撃などの入力処理へ進まない。
	if (m_hp <= 0)
	{
		UpdateDeath(deltaTime);
		return;
	}

	UpdateTakingDamage(deltaTime);

	UpdateInvincibility(deltaTime);

	UpdateWeaponSelection();
	UpdateAbility();
	const Vector3 previousPosition = m_transform.m_position;
	Move();
	UpdateFootDust(previousPosition);
	UpdateFootsteps(deltaTime);

	UpdateKnockback(deltaTime);
	Rotation();
	UpdateWeapons(deltaTime);
	Attack();
	UpdateAnimation();
	UpdateJumpVisual(deltaTime);
}

void Player::UpdateWeapons(float deltaTime)
{
	float cooldownRate = 1.0f;
	if (m_abilityController.IsSpeedActive())
	{
		cooldownRate = 5.0f;
	}
	m_weaponController.Update(deltaTime, cooldownRate);
}

void Player::UpdateKnockback(float deltaTime)
{
	const float externalSpeed = m_externalMoveSpeed.Length();
	if (externalSpeed > 0.0f)
	{
		const float remainingSpeed = externalSpeed - m_knockbackDeceleration * deltaTime;
		if (remainingSpeed > 0.0f)
		{
			m_externalMoveSpeed *= remainingSpeed / externalSpeed;
		}
		else
		{
			m_externalMoveSpeed = Vector3::Zero;
		}
	}
}

void Player::UpdateJumpVisual(float deltaTime)
{
	// ジャンプ開始直後は接地判定が残る場合があるので、上向きの速度も調べる。
	const bool isInAir = !m_characterController.IsOnGround() || m_verticalSpeed > 0.0f;
	if (m_wasInAir && !isInAir)
	{
		// 前のフレームは空中、今は接地しているので、この1回だけ着地音を鳴らす。
		if (m_hp > 0)
		{
			SoundManager::PlaySE(SoundManager::Effect::PlayerLand);
		}
		m_isLandingVisual = true;
		m_jumpVisualElapsed = 0.0f;
	}
	m_wasInAir = isInAir;

	// 被弾中や倒れた後には、ジャンプの伸縮を残さない。
	if (m_TakingDamage || m_hp <= 0)
	{
		m_jumpVisualElapsed = -1.0f;
	}

	const float verticalScale = CalculateJumpVisualScale();
	// 縦につぶすと横に広がり、縦に伸ばすと横に細くなる。体積をほぼ一定に保つ。
	const float horizontalScale = 1.0f / sqrtf(verticalScale);
	const Vector3 renderScale(
		m_transform.m_scale.x * horizontalScale,
		m_transform.m_scale.y * verticalScale,
		m_transform.m_scale.z * horizontalScale);

	// 元の大きさ・位置と当たり判定は変えず、描画する大きさだけを変える。
	Quaternion renderRotation = UpdateWindVisualRotation(deltaTime);
	Vector3 renderPosition = m_transform.m_position;

	// ----- 一番高いジャンプのときの前回り（AI制作・12/16） -----
	// 着地したり、ダメージを受けたり、ほかの姿勢になったら、回転をやめる。
	if (m_isFlipping && (!isInAir || m_TakingDamage || m_hp <= 0 || !IsInJumpPose()))
	{
		m_isFlipping = false;
	}
	if (m_isFlipping)
	{
		m_flipElapsed += deltaTime;
		float t = m_flipElapsed / m_flipDuration;
		if (t >= 1.0f)
		{
			t = 1.0f;
			m_isFlipping = false;
		}
		// 最初に勢いよく回り、最後はゆっくり止まる（1−(1−t)^2）。
		const float eased = 1.0f - (1.0f - t) * (1.0f - t);
		const float angle = 360.0f * eased * m_flipDirection;
		// 鳥の体の「左右の軸」（モデルのX軸）で回す。先に回してから、いつもの向き（ヨー）を付ける。
		Quaternion flipRotation;
		flipRotation.SetRotationDeg(Vector3::AxisX, angle);
		Quaternion rotated;
		rotated.Multiply(flipRotation, renderRotation);   // flip を先、renderRotation をあとにかける
		// 足元ではなく体の真ん中を中心に回るよう、位置をずらす。
		// 真ん中（足元から上へ m_flipCenterHeight）が、回したあとも同じ場所に来るようにする。
		Vector3 center(0.0f, m_flipCenterHeight, 0.0f);
		Vector3 rotatedCenter = center;
		rotated.Apply(rotatedCenter);
		renderPosition = renderPosition + center - rotatedCenter;
		renderRotation = rotated;
	}
	m_modelRender.SetTRS(renderPosition, renderRotation, renderScale);
	m_modelRender.Update();

	if (m_jumpVisualElapsed >= 0.0f)
	{
		m_jumpVisualElapsed += deltaTime;
		if (m_jumpVisualElapsed >= 0.24f)
		{
			m_jumpVisualElapsed = -1.0f;
		}
	}
}


Quaternion Player::UpdateWindVisualRotation(float deltaTime)
{
    if (!m_weaponController.IsWindActive())
    {
        m_windVisualAngle = 0.0f;
        return m_transform.m_rotation;
    }

    m_windVisualAngle += m_windVisualSpinSpeed * deltaTime;
    m_windVisualAngle = std::fmod(m_windVisualAngle, 360.0f);
    // m_transformの向きは移動に使うため、描画専用の向きを別に作る。
    Vector3 visualForward = Vector3::AxisZ;
    m_transform.m_rotation.Apply(visualForward);
    Quaternion spinRotation;
    spinRotation.SetRotationDegY(m_windVisualAngle);
    spinRotation.Apply(visualForward);
    Quaternion visualRotation;
    visualRotation.SetRotationYFromDirectionXZ(visualForward);
    return visualRotation;
}

float Player::CalculateJumpVisualScale() const
{
	if (m_jumpVisualElapsed < 0.0f)
	{
		return 1.0f;
	}

	// timeは演出開始からの秒数、scaleはその時点の縦方向の拡大率。
	struct ScaleKey
	{
		float time;
		float scale;
	};
	const ScaleKey takeoffKeys[] = {
		{ 0.0f, 0.88f },  // 踏み切りで少しつぶす。
		{ 0.055f, 1.14f }, // 跳び上がる勢いを表すために伸ばす。
		{ 0.15f, 1.0f }   // 空中では元の大きさへ戻す。
	};
	const ScaleKey landingKeys[] = {
		{ 0.0f, 1.0f },
		{ 0.045f, 0.82f }, // 着地の衝撃で沈む。
		{ 0.14f, 1.04f },  // 少しだけ反動を付けて戻す。
		{ 0.24f, 1.0f }
	};

	// 今回使う演出の値の一覧と、その要素数を選ぶ。
	const ScaleKey* keys = takeoffKeys;
	int keyCount = 3;
	if (m_isLandingVisual)
	{
		keys = landingKeys;
		keyCount = 4;
	}

	for (int i = 1; i < keyCount; ++i)
	{
		if (m_jumpVisualElapsed <= keys[i].time)
		{
			// 前後の時刻の間を何割進んだかを求め、その割合で拡大率を変える。
			float ratio = (m_jumpVisualElapsed - keys[i - 1].time) / (keys[i].time - keys[i - 1].time);
			// 変化の始めと終わりを緩やかにして、急に折れ曲がる動きを避ける。
			ratio = ratio * ratio * (3.0f - 2.0f * ratio);
			return keys[i - 1].scale + (keys[i].scale - keys[i - 1].scale) * ratio;
		}
	}
	return 1.0f;
}

void Player::UpdateFootDust(const Vector3& previousPosition)
{
	// 歩いていないとき、ジャンプ中、被弾中には煙を出さない。
	Vector3 inputMoveSpeed = m_inputMoveSpeed;
	inputMoveSpeed.y = 0.0f;
	if (!m_characterController.IsOnGround() || m_verticalSpeed > 0.0f ||
		m_TakingDamage || m_hp <= 0 || inputMoveSpeed.Length() <= 0.001f)
	{
		m_footDustDistance = 0.0f;
		return;
	}

	// 高さの変化を除き、このフレームで実際に進んだ距離を求める。
	Vector3 movement = m_transform.m_position - previousPosition;
	movement.y = 0.0f;
	const float movedDistance = movement.Length();
	if (movedDistance <= 0.001f)
	{
		// 壁に押し付けているだけなら、歩行入力があっても煙を出さない。
		m_footDustDistance = 0.0f;
		return;
	}

	m_footDustDistance += movedDistance;
	if (m_footDustDistance < m_footDustSpacing)
	{
		return;
	}
	// 今回の煙に使った距離だけ引き、余った距離を次へ持ち越す。
	m_footDustDistance -= m_footDustSpacing;

	EffectManager::PlayEffect(EffectManager::Effect::WalkDust,
		m_transform.m_position + m_footDustOffset,
		Vector3(m_footDustScale, m_footDustScale, m_footDustScale));
}

void Player::UpdateFootsteps(float deltaTime)
{
	//入力による移動を取得
	Vector3 inputMoveSpeed = m_inputMoveSpeed;
	//XとZが動いているかを調べたいため、Yを0にして除外する
	inputMoveSpeed.y = 0.0f;
	//空中にいるか、縦の速度が0以上か、ダメージを受けているか、XかZの移動がほぼ0だったら
	if (!m_characterController.IsOnGround() || m_verticalSpeed > 0.0f ||
		m_TakingDamage || inputMoveSpeed.Length() <= 0.001f ||
		m_weaponController.IsWindActive())
	{
		//足音を鳴らすためのタイマーを0にして
		m_footstepTimer = 0.0f;
		//リターン
		return;
	}
	//条件を満たしていればタイマーを進める
	m_footstepTimer += deltaTime;
	//設定した間隔に達するまではリターンし続ける
	if (m_footstepTimer < m_footstepInterval)
	{
		return;
	}
	//設定した感覚に達したら音を鳴らして
	SoundManager::PlaySE(SoundManager::Effect::Footstep);
	//経過時間を0に戻し、次の足音まで数え直す
	m_footstepTimer = 0.0f;
}

void Player::TakeDamage(int damage, const Vector3& knockbackDirection)
{
	//無敵状態ならリターン
	if (m_invincibleTimeRemaining > 0.0f)
	{
		return;
	}
	//HPを減らす
	m_hp -= damage;
	if (m_hp < 0)
	{
		m_hp = 0;
	}
	//ダメージを受けている状態にする
	m_TakingDamage = true;
	m_isJumpRising = false;
	m_isFlipping = false;
	m_TakingDamageTimer = 0.3f;
	//ボムの構えを無効化する
	m_isHoldingBomb = false;
	m_isHoldingPowerBomb = false;
	//攻撃を中断させる
	m_weaponController.AttackCansel();
	//無敵時間をセット
	const float invincibleDuration = 1.0f;
	//無敵の残り時間に入れる
	m_invincibleTimeRemaining = invincibleDuration;
	//呼び出し元が設定するノックバックを入れる
	Vector3 direction = knockbackDirection;
	//Y方向にはさせない
	direction.y = 0.0f;
	//ノックバックが0以上あれば
	if (direction.Length() > 0.001f)
	{
		//正規化して
		direction.Normalize();
		//設定したノックバックの速度を掛ける
		m_externalMoveSpeed = direction * m_knockbackSpeed;
	}
}

void Player::UpdateInvincibility(float deltaTime)
{
	//無敵時間が残っていれば
	if (m_invincibleTimeRemaining > 0.0f)
	{
		//減らす
		m_invincibleTimeRemaining -= deltaTime;
		//0いかになれば
		if (m_invincibleTimeRemaining < 0.0f)
		{
			//0で保つ
			m_invincibleTimeRemaining = 0.0f;
		}
	}
}

void Player::UpdateTakingDamage(float deltaTime)
{
	//ダメージを受けていなかったらリターン
	if (!m_TakingDamage)
	{
		return;
	}
	//タイマーを減らす
	m_TakingDamageTimer -= deltaTime;
	//0以下になったら
	if (m_TakingDamageTimer <= 0.0f)
	{
		//0で保つ
		m_TakingDamageTimer = 0.0f;
		//ダメージを受けているか、をfalseに
		m_TakingDamage = false;
	}
}

void Player::UpdateDeath(float deltaTime)
{
    // 死亡モーションを始めるときだけ、構え・攻撃・移動・能力を解除する。
    if (m_currentAnimation != DeathAnimation)
    {
        m_weaponController.AttackCansel();
        m_isHoldingBomb = false;
        m_isHoldingPowerBomb = false;
        m_inputMoveSpeed = Vector3::Zero;
        m_externalMoveSpeed = Vector3::Zero;
        m_moveSpeed = Vector3::Zero;
        m_verticalSpeed = 0.0f;
        m_jumpVisualElapsed = -1.0f;
        m_isJumpRising = false;
        m_isFlipping = false;
        m_environmentMove = Vector3::Zero;
        m_abilityController.StopSpeed();
        m_abilityController.StopPower();
    }

    // 空中で倒れた場合は、入力による移動をせず重力だけで地面へ落ちる。
    if (!m_characterController.IsOnGround())
    {
        m_verticalSpeed -= m_gravity * deltaTime;
    }
    else
    {
        m_verticalSpeed = 0.0f;
    }
    Vector3 fallVelocity(0.0f, m_verticalSpeed, 0.0f);
    m_transform.m_position = m_characterController.Execute(fallVelocity, deltaTime);

    UpdateAnimation();
    Actor::Update();

    // Gameが周囲を止めている間も、鳥の残像とオーラは消えるところまで更新する。
    if (m_afterImage != nullptr) m_afterImage->Update();
    if (m_powerAura != nullptr) m_powerAura->Update();
}

void Player::UpdateAnimation()
{
    //普段は通常の速さで再生する。新しい攻撃の開始フレームは0にして、アニメーションの経過時間も0にする
    m_modelRender.SetAnimationSpeed(1.0f);

    // 死亡は被弾よりも優先する。最後まで再生した後も、この姿勢を保つ。
    if (m_hp <= 0)
    {
        if (m_currentAnimation != DeathAnimation)
        {
            m_modelRender.PlayAnimation(DeathAnimation, 0.04f);
            m_currentAnimation = DeathAnimation;
        }
        m_lastSwordAnimationTime = -1.0f;
        return;
    }

    // 被弾中は、攻撃・構え・歩行より先に被弾姿勢を選ぶ。
    // 同じアニメーションを毎フレーム先頭から再生し直さない。
    if (m_TakingDamage)
    {
        if (m_currentAnimation != HitAnimation)
        {
            m_modelRender.PlayAnimation(HitAnimation, 0.025f);
            m_currentAnimation = HitAnimation;
        }
        // 中断前の剣の攻撃秒数を残さない。
        m_lastSwordAnimationTime = -1.0f;
        return;
    }

    //剣の状態かつダメージを受けていない時
    if (GetSelectedWeaponIndex() == 3 && !m_TakingDamage)
    {
		//アニメーションの状態を取得
        const WeaponAnimationState state = m_weaponController.GetAnimationState();

        int animation = SwordReadyAnimation;
        // 攻撃しておらず、接地して横に移動しているときは、剣を持った歩行を選ぶ。
        // 空中では剣用の上昇・落下姿勢を使う。下の攻撃状態がこれらの姿勢より優先される。
        const bool isSwordAttack = state.type != WeaponAnimationState::Type::None;
        const bool isMoving = fabsf(m_inputMoveSpeed.x) >= 0.001f || fabsf(m_inputMoveSpeed.z) >= 0.001f;
        // 離陸直後は接地判定が残る場合があるので、上向きの速度も調べる。
        const bool isInAir = !m_characterController.IsOnGround() || m_verticalSpeed > 0.0f;
        if (!isSwordAttack)
        {
            if (isInAir)
            {
                if (m_verticalSpeed > 0.0f)
                {
                    animation = SwordJumpAnimation;
                }
                else
                {
                    animation = SwordFallAnimation;
                }
            }
            else if (isMoving)
            {
                animation = SwordWalkAnimation;
            }
        }
        if (state.type == WeaponAnimationState::Type::SwordGround) animation = SwordGroundAnimation;
        if (state.type == WeaponAnimationState::Type::SwordAir) animation = SwordAirAnimation;
        if (state.type == WeaponAnimationState::Type::SwordPower) animation = SwordPowerAnimation;
        // SPEEDで次の一振りが間を空けず始まった場合も、先頭から再生する。
        const bool restarted = state.elapsed >= 0.0f && state.elapsed < m_lastSwordAnimationTime;
        if (animation != m_currentAnimation || restarted)
        {
            float blend = 0.0f;
            if (!isSwordAttack) blend = 0.08f;
            m_modelRender.PlayAnimation(animation, blend);
            // 剣の攻撃時計が0のフレームは、アニメーションも0秒目を表示する。
            if (isSwordAttack) m_modelRender.SetAnimationSpeed(0.0f);
            m_currentAnimation = animation;
        }
        m_lastSwordAnimationTime = state.elapsed;
        return;
    }
    m_lastSwordAnimationTime = -1.0f;

    // 風の専用ポーズを待機・歩行・前の射撃モーションより優先する。
    if (m_weaponController.IsWindActive())
    {
        if (m_currentAnimation != WindAnimation)
        {
            m_modelRender.PlayAnimation(WindAnimation, 0.1f);
            m_currentAnimation = WindAnimation;
        }
        return;
    }
	// ボムを投げた後は、腕の振り下ろしが終わるまで待機・歩行に戻さない。
	// 被弾・持ち替え・次のボムを構えた場合は、投げ動作を中断できる。
	const int bombWeaponIndex = 1;
	if (m_currentAnimation == BombThrowAnimation && !m_TakingDamage &&
		GetSelectedWeaponIndex() == bombWeaponIndex && !m_isHoldingBomb &&
		m_modelRender.IsPlayingAnimation())
	{
		return;
	}

	// ボムを構えておらず、現在のアニメーションが射撃で、まだ再生中なら、
	// returnでこの関数を終え、射撃が途中で待機や歩行に切り替わるのを防ぐ。
	// ボムを構えたときはここで止めず、下のボム用アニメーションまで処理を進める。
	if (!m_isHoldingBomb && m_currentAnimation == ShootAnimation && m_modelRender.IsPlayingAnimation())
	{
		return;
	}

	// 今回再生したいアニメーションの番号を入れるローカル変数。
	int animation;

	//fabsfは絶対値。XかZの一方でも動いていれば歩行にする
	//0.001fより小さい値は止まっているものとして扱う。
	if (fabsf(m_inputMoveSpeed.x) >= 0.001f || fabsf(m_inputMoveSpeed.z) >= 0.001f)
	{
		animation = 1; //歩行アニメーションの番号
	}
	else
	{
		animation = 0; //移動入力がなければ待機アニメーション
	}

	//武器一覧ではレーザーが0番に登録されている
	const int laserWeaponIndex = 0;
	//選んでいる武器がレーザーで、移動と向きが固定されてるなら
	if (GetSelectedWeaponIndex() == laserWeaponIndex && (m_weaponController.IsMoveInputLocked() || m_weaponController.IsMovementAndRotationLocked()))
	{
		//待機・歩行の番号を上書きし、構えを優先する。
		animation = AimAnimation;
	}

	// ボムを構えているなら。
	if (m_isHoldingBomb)
	{
		//ボム用の姿勢を選ぶ
		animation = BombHoldAnimation;
	}

	// 空中で、待機か歩行の姿勢を選んでいたら、ジャンプ専用の姿勢にする（AI制作・12/16）。
	// 上がっている間は「上がる姿勢」、落ちている間は「落ちる姿勢」。構えやボムなど、ほかの姿勢はそのまま。
	// ジャンプ開始の直後は接地判定が残ることがあるので、上向きの速さも調べる。
	{
		const bool isInAir = !m_characterController.IsOnGround() || m_verticalSpeed > 0.0f;
		if (isInAir && !m_TakingDamage && (animation == 0 || animation == 1))
		{
			animation = m_verticalSpeed > 0.0f ? JumpAnimation : FallAnimation;
		}
	}

	//animationは今回選んだ番号、m_currentAnimationは現在再生している番号
	//違うときだけ切り替え、同じアニメーションを毎フレーム先頭から再生し直さない
	if (animation != m_currentAnimation)
	{
		// blendは2つの姿勢を混ぜること。通常は0.15秒かけて滑らかに切り替える。
		float blendTime = 0.15f;
		// ジャンプ専用の姿勢への切り替えは、キビキビ見えるように速くする（AI制作・12/16）。
		if (animation == JumpAnimation || animation == FallAnimation || m_currentAnimation == JumpAnimation || m_currentAnimation == FallAnimation)
		{
			blendTime = 0.07f;
		}


		// 切り替える前の姿勢で、銃を手に持っているかを調べる。
		// 構えか射撃ならtrue、それ以外（背中に収納している姿勢）ならfalse。
		const bool wasGunInHand = m_currentAnimation == AimAnimation || m_currentAnimation == ShootAnimation;
		// 次に再生する姿勢でも、同じように銃を手に持つか調べる。
		const bool isGunInHand = animation == AimAnimation || animation == ShootAnimation;

		// bool同士の!=は、片方がtrueでもう片方がfalseのときに成立する。
		// つまり、背中から手へ持ち替えるか、手から背中へ収納する場合。
		if (wasGunInHand != isGunInHand)
		{
			// 途中の姿勢を混ぜると銃が体を通り抜けて見えるので、瞬時に切り替える。
			blendTime = 0.0f;
		}

		// 選んだ番号のアニメーションを、決めた切り替え時間で再生する。
		m_modelRender.PlayAnimation(animation, blendTime);
		// 現在の番号を更新し、次のフレームの切り替え判定に使う。
		m_currentAnimation = animation;
	}
}

void Player::Move()
{
	//武器による移動制限がかかっていたら
	if (m_weaponController.IsMovementAndRotationLocked())
	{
		//入力による移動を0にする
		m_inputMoveSpeed = Vector3::Zero;
		//入力以外による移動があったら
		if (m_externalMoveSpeed.Length() > 0.0f)
		{
			//キャラクターコントローラーの位置を更新する
			m_transform.m_position = m_characterController.Execute(m_externalMoveSpeed, g_gameTime->GetFrameDeltaTime());
		}
		m_environmentMove = Vector3::Zero;
		return;
	}
	//左スティック
	Vector3 stickL = Vector3::Zero;
	stickL.x = g_pad[0]->GetLStickXF();
	stickL.y = g_pad[0]->GetLStickYF();

	//カメラが向いている方向
	Vector3 forward = g_camera3D->GetForward();
	//カメラから見て右方向
	Vector3 right = g_camera3D->GetRight();

	//y方向には移動させない。
	forward.y = 0.0f;
	right.y = 0.0f;

	//正規化
	forward.Normalize();
	right.Normalize();

	//通常時の移動速度
	constexpr float normalMoveSpeed = 1000.0f;
	//SPEED発動中の移動速度
	constexpr float boostedMoveSpeed = 1500.0f;
	//普段は移動速度を通常時のものを入れる
	float moveSpeed = normalMoveSpeed;
	//SPEEDが発動中なら
	if (m_abilityController.IsSpeedActive())
	{
		//移動速度も専用の数値を入れる
		moveSpeed = boostedMoveSpeed;
	}

	//カメラ基準の向きにスティックの入力と移動速度を掛けている
	right *= stickL.x * moveSpeed;
	forward *= stickL.y * moveSpeed;
	//それらを足して入力による移動速度を作る
	// ここでは目標の速度を作り、現在の速度にはまだ代入しない。
	Vector3 targetMoveSpeed = right + forward;

	//武器による移動制限中
	if (m_weaponController.IsMoveInputLocked())
	{
		//入力による移動をゼロに
		//目標だけをゼロにすることで、構えた瞬間も少し進みながら減速する。
		targetMoveSpeed = Vector3::Zero;
	}
	// 射撃中とボムを投げる動作中は入力による横移動と再加速を止める。
	if ((m_currentAnimation == ShootAnimation || m_currentAnimation == BombThrowAnimation) &&
		m_modelRender.IsPlayingAnimation())
	{
		m_inputMoveSpeed = Vector3::Zero;
	}
	else
	{
		UpdateMoveInertia(targetMoveSpeed, g_gameTime->GetFrameDeltaTime());
	}
	//地面についているなら
	if (m_characterController.IsOnGround())
	{
		//重力をゼロに
		m_verticalSpeed = 0.0f;
		m_isJumpRising = false;
		m_isFlipping = false;

		if (g_pad[0]->IsTrigger(enButtonA))
		{
			Jump();
		}
	}
	else
	{
		// ジャンプボタンを押している長さで高さを変える（AI制作・12/16）。
		// 上がっている途中でボタンを離したら、上がる速さを弱める（1回だけ）。押し続ければ、今までどおりの高さまで上がる。
		if (m_isJumpRising)
		{
			if (m_verticalSpeed <= 0.0f)
			{
				// 一番高いところを過ぎたら、もう調べない。
				m_isJumpRising = false;
				// ボタンを押したまま頂上まで来た＝一番高いジャンプなので、前へ1回転する（AI制作・12/16）。
				// 剣やボムなど、ほかの動きをしている間は回らない（ジャンプ専用の姿勢のときだけ）。
				if (IsInJumpPose())
				{
					m_isFlipping = true;
					m_flipElapsed = 0.0f;
				}
			}
			else if (!g_pad[0]->IsPress(enButtonA))
			{
				m_verticalSpeed *= m_jumpReleaseRatio;
				m_isJumpRising = false;
			}
		}
		//重力を作る
		// 上昇・頂上・下降で重力の強さを変える（AI制作・12/16）。上がるのも落ちるのも速く、頂上だけ少しふわっとする。
		float gravityScale = m_verticalSpeed > 0.0f ? m_riseGravityScale : m_fallGravityScale;
		if (std::abs(m_verticalSpeed) < m_apexSpeed)
		{
			gravityScale = m_apexGravityScale;
		}
		m_verticalSpeed -= m_gravity * gravityScale * g_gameTime->GetFrameDeltaTime();
		// 落ちる速さが速くなりすぎないようにする。
		if (m_verticalSpeed < -m_maxFallSpeed)
		{
			m_verticalSpeed = -m_maxFallSpeed;
		}
	}
	//ダメージを受けた時
	if (m_TakingDamage)
	{
		//重力をゼロに
		m_verticalSpeed = 0.0f;
		//入力による移動をゼロに
		m_inputMoveSpeed = Vector3::Zero;
	}
	//風の武器の使用中
	if (m_weaponController.IsWindActive())
	{
		float powerWindSpeed = 300.0f;
		float windSpeed = 1500.0f;
		//正面の基準になる方向を用意する。
		//回転が0度のときの正面を＋Z方向と決めているので、Z
		Vector3 forward = Vector3::AxisZ;
		//基準方向を現在の回転に合わせて回し、プレイヤーの正面方向を求める。
		m_transform.m_rotation.Apply(forward);
		//かつパワーなら
		if (m_abilityController.IsPowerActive())
		{
			//移動速度をそれ専用のものに
			m_inputMoveSpeed = forward * powerWindSpeed;
		}
		//パワーじゃないなら
		else
		{
			//移動速度を通常時の風に
			m_inputMoveSpeed = forward * windSpeed;
		}
	}
    // 横薙ぎ中は慣性による移動も止める。重力とノックバックは下で加える。
    if (m_weaponController.GetAnimationState().type == WeaponAnimationState::Type::SwordGround)
    {
        m_inputMoveSpeed = Vector3::Zero;
    }
    // POWER剣の突進中は、通常入力より攻撃による移動を優先する。
    const Vector3 attackVelocity = m_weaponController.GetAttackMoveVelocity(g_gameTime->GetFrameDeltaTime());
    if (!m_TakingDamage && m_weaponController.GetAnimationState().type == WeaponAnimationState::Type::SwordPower)
    {
        m_inputMoveSpeed = attackVelocity;
    }
	//合計して最終的な速度を決定する
	m_moveSpeed = m_inputMoveSpeed + m_externalMoveSpeed + m_environmentMove;
	// 風などから加わった移動は、このフレームで使い切る。
	m_environmentMove = Vector3::Zero;
	m_moveSpeed.y += m_verticalSpeed;
	//キャラクターコントローラーにその速度を入れる
	m_transform.m_position = m_characterController.Execute(m_moveSpeed, g_gameTime->GetFrameDeltaTime());
}

void Player::UpdateMoveInertia(const Vector3& targetMoveSpeed, float deltaTime)
{
	// 現在の速度を目標へ合わせるために、各方向へどれだけ変える必要があるか。
	Vector3 speedDifference = targetMoveSpeed - m_inputMoveSpeed;
	// 目標の速度まで、あとどれだけ変える必要があるか。
	const float differenceLength = speedDifference.Length();

	// 今回使う、1秒あたりの速度の変化量。
	float speedChangeRate = m_moveAcceleration;
	// 入力なし、または照準中で停止を目標にしている場合は、減速用の値を使う。
	if (targetMoveSpeed.Length() <= 0.001f)
	{
		speedChangeRate = m_moveDeceleration;
	}

	// このフレームで変更できる速度の上限。
	const float maxSpeedChange = speedChangeRate * deltaTime;
	if (differenceLength <= maxSpeedChange)
	{
		// 目標を通り越したり、いつまでも少し動き続けたりするのを防ぐ。
		m_inputMoveSpeed = targetMoveSpeed;
	}
	else
	{
		// 速度を変える方向だけを取り出し、今回変更できる量を掛ける。
		speedDifference.Normalize();
		m_inputMoveSpeed += speedDifference * maxSpeedChange;
	}
}

void Player::Rotation()
{
    // 剣を振り始めた向きを維持し、鳥の姿勢と剣の判定の向きを合わせる。
    if (m_weaponController.GetAnimationState().type != WeaponAnimationState::Type::None)
    {
        return;
    }
	//武器によって移動も回転もできないならリターン
	if (m_weaponController.IsMovementAndRotationLocked())
	{
		return;
	}
	//武器によって移動ができないなら
	if (m_weaponController.IsMoveInputLocked())
	{
		//回転の基準となる角度
		Vector3 forward = Vector3::AxisZ;
		//現在向いている角度分forwardを回す
		m_transform.m_rotation.Apply(forward);

		//このフレームで左右に回す角度を求める。
		float turnAngle = g_pad[0]->GetLStickXF()* m_aimTurnSpeed* g_gameTime->GetFrameDeltaTime();
		//今回追加で回す(forwardに足す)分を入れるローカル変数
		Quaternion rotation;
		//rotationをturnAngle分回して変更するという設定をする
		rotation.SetRotationDegY(turnAngle);
		//変更したrotation分、forwardを回す
		rotation.Apply(forward);
		//forwardをm_transform.m_rotationに入れ、プレイヤーに保存する
		m_transform.m_rotation.SetRotationYFromDirectionXZ(forward);
		return;
	}
	//風の発動中
	if (m_weaponController.IsWindActive())
	{
		//回転の基準になる角度
		Vector3 forward = Vector3::AxisZ;
		//現在向いている角度分forwardを回す
		m_transform.m_rotation.Apply(forward);
		//今回追加で回す分を入れるローカル変数
		Quaternion rotation;
		//このフレームで左右に回す角度を求める
		float turnAngle = g_pad[0]->GetLStickXF() * m_windTurnSpeed * g_gameTime->GetFrameDeltaTime();
		//rotationをturunAngle分回す設定をする
		rotation.SetRotationDegY(turnAngle);
		//変更したrotation分forwardを回す
		rotation.Apply(forward);
		//forwardをm_transform.m_rotationに入れ、プレイヤーに保存する
		m_transform.m_rotation.SetRotationYFromDirectionXZ(forward);
		return;
	}
	//xかzの移動速度があったら(スティックの入力があったら)。
	if (fabsf(m_inputMoveSpeed.x) >= 0.001f || fabsf(m_inputMoveSpeed.z) >= 0.001f)
	{
		Vector3 targetDirection = m_inputMoveSpeed;
		targetDirection.y = 0.0f;
		targetDirection.Normalize();

		Vector3 forward = Vector3::AxisZ;
		m_transform.m_rotation.Apply(forward);

		// 現在の正面から移動方向まで、左右どちらへ何度回るか求める。
		const float dot = forward.x * targetDirection.x + forward.z * targetDirection.z;
		const float crossY = forward.z * targetDirection.x - forward.x * targetDirection.z;
		float turnAngle = atan2f(crossY, dot) * (180.0f / 3.14159265f);

		// このフレームで回れる角度を上限にする。
		const float maxTurnAngle = m_moveTurnSpeed * g_gameTime->GetFrameDeltaTime();
		if (turnAngle > maxTurnAngle)
		{
			turnAngle = maxTurnAngle;
		}
		else if (turnAngle < -maxTurnAngle)
		{
			turnAngle = -maxTurnAngle;
		}

		Quaternion rotation;
		rotation.SetRotationDegY(turnAngle);
		rotation.Apply(forward);
		m_transform.m_rotation.SetRotationYFromDirectionXZ(forward);
	}
}

void Player::Jump()
{
	// ジャンプ開始時に鳴らす。被弾中は後で上向きの速度が消されるため鳴らさない。
	if (!m_TakingDamage && m_hp > 0)
	{
		SoundManager::PlaySE(SoundManager::Effect::PlayerJump);
	}
	constexpr float speedJumpMultiplier = 1.15f;
	// 高さと上昇中の重力から初速を求める。頂上付近では重力を弱めるので、実際の高さは少し増える。
	m_verticalSpeed = std::sqrt(2.0f * m_gravity * m_riseGravityScale * m_jumpHeight);
	m_isJumpRising = true;
	m_isFlipping = false;
	if (m_abilityController.IsSpeedActive())
	{
		m_verticalSpeed *= speedJumpMultiplier;
	}

	// 移動はすぐ始め、見た目の踏み切り演出だけをここから再生する。
	m_isLandingVisual = false;
	m_jumpVisualElapsed = 0.0f;
}

void Player::Attack()
{
	if (m_TakingDamage)
	{
		m_isHoldingBomb = false;
		m_isHoldingPowerBomb = false;
		return;
	}

	WeaponAttackContext context;

	//攻撃ボタンの状態
	context.isPressed = g_pad[0]->IsTrigger(enButtonX);
	context.isHeld = g_pad[0]->IsPress(enButtonX);

	//発射位置：プレイヤーの位置から少し上
	context.position = m_transform.m_position;
	context.position.y += 50.0f;

	//発射方向：プレイヤーが現在向いている方向
	context.direction = Vector3::AxisZ;
	m_transform.m_rotation.Apply(context.direction);

	//現在の状態
	context.isPower = m_abilityController.IsPowerActive();
	context.isSpeed = m_abilityController.IsSpeedActive();
	context.isInAir = !m_characterController.IsOnGround() || m_verticalSpeed > 0.0f;

	constexpr int BombWeaponIndex = 1;
	const bool isBombSelected = GetSelectedWeaponIndex() == BombWeaponIndex;
	// 待ち時間中は、入力があってもボムを持つ見た目にしない。
	m_isHoldingBomb = isBombSelected && context.isHeld && m_weaponController.CanStartAttack();
	m_isHoldingPowerBomb = m_isHoldingBomb && context.isPower;
	if (isBombSelected)
	{
		Vector3 holdOffset(45.0f, 125.0f, 0.0f);
		m_transform.m_rotation.Apply(holdOffset);
		context.position = m_transform.m_position + holdOffset;
	}

	if (m_isHoldingBomb)
	{
		ModelRender& bombRender = m_isHoldingPowerBomb ? m_heldPowerBombRender : m_heldBombRender;
		const float scale = m_isHoldingPowerBomb ? 10.0f : 5.0f;
		bombRender.SetTRS(context.position, m_transform.m_rotation, Vector3(scale, scale, scale));
		bombRender.Update();
	}

	context.aimInput.x = g_pad[0]->GetLStickXF();
	context.aimInput.y = g_pad[0]->GetLStickYF();

	//撃つかどうかの判断と発射は、武器側へ任せる
	const WeaponAttackResult attackResult = m_weaponController.HandleAttack(context);
	if (attackResult == WeaponAttackResult::Laser)
	{
		// 発射が成功した瞬間に、慣性で残っている入力由来の速度も止める。
		m_inputMoveSpeed = Vector3::Zero;
		m_modelRender.PlayAnimation(ShootAnimation, 0.0f);
		m_currentAnimation = ShootAnimation;
	}
	else if (attackResult == WeaponAttackResult::Bomb)
	{
		// ボムの生成に成功した瞬間に、前へ投げる動作を再生する。
		// 投げた瞬間に、慣性で残っている入力由来の速度も止める。
		m_inputMoveSpeed = Vector3::Zero;
		m_modelRender.PlayAnimation(BombThrowAnimation, 0.0f);
		m_currentAnimation = BombThrowAnimation;
	}

	//これでPlayer → Controller → LaserWeapon → BulletManagerの流れ

}

void Player::UpdateAbility()
{
    // 更新・入力の前の状態。実際に能力が切り替わったときだけ音を鳴らすために覚える。
    const bool wasSpeedActive = m_abilityController.IsSpeedActive();
    const bool wasPowerActive = m_abilityController.IsPowerActive();
	//使用状態に応じて、ゲージを増加・冷却する。
	m_abilityController.Update(g_gameTime->GetFrameDeltaTime());

	if (g_pad[0]->IsTrigger(enButtonRB1))
	{
		if (m_abilityController.IsSpeedActive())
		{
			m_abilityController.StopSpeed();
		}
		else
		{
			m_abilityController.StartSpeed();
		}
	}

	if (g_pad[0]->IsTrigger(enButtonLB1))
	{
		if (m_abilityController.IsPowerActive())
		{
			m_abilityController.StopPower();
		}
		else
		{
			m_abilityController.StartPower();
		}
	}

    const bool isSpeedActive = m_abilityController.IsSpeedActive();
    const bool isPowerActive = m_abilityController.IsPowerActive();
    if (wasSpeedActive != isSpeedActive || wasPowerActive != isPowerActive)
    {
        // SPEEDとPOWERの直接切り替えでは、新しい能力の発動音だけを鳴らす。
        if (isSpeedActive || isPowerActive)
        {
            SoundManager::PlaySE(SoundManager::Effect::AbilityActivated);
        }
        else
        {
            // 手動解除と、ゲージ上限による自動解除の両方を含む。
            SoundManager::PlaySE(SoundManager::Effect::AbilityDeactivated);
        }
    }
}

void Player::UpdateWeaponSelection()
{
	if (g_pad[0]->IsTrigger(enButtonUp))
	{
		m_weaponController.SelectWeapon(0);
	}
	else if (g_pad[0]->IsTrigger(enButtonDown))
	{
		m_weaponController.SelectWeapon(1);
	}
}

void Player::Render(RenderContext& rc)
{
	//blinkは点滅
	const float blinkInterval = 0.1f;
	const int blinkStep = static_cast<int>(m_invincibleTimeRemaining / blinkInterval);//切り捨てさせて常に整数として扱う
	// 死亡モーションは、無敵時間の点滅で見えなくならないよう常に描く。
	if (m_hp <= 0 || blinkStep % 2 == 0)
	{
		Actor::Render(rc);
		if (m_isHoldingBomb)
		{
			if (m_isHoldingPowerBomb)
			{
				m_heldPowerBombRender.Draw(rc);
			}
			else
			{
				m_heldBombRender.Draw(rc);
			}
		}
	}
}


void Player::FaceDirection(const Vector3& direction)
{
    // 移動のときと同じく、水平な向きから回転を作る（Z+ を向かせるなら (0, 0, 1)）。
    Vector3 flat(direction.x, 0.0f, direction.z);
    if (flat.LengthSq() < 0.0001f) return;
    flat.Normalize();
    m_transform.m_rotation.SetRotationYFromDirectionXZ(flat);
    Actor::Update();
}

void Player::ReturnToStagePoint(const Vector3& position)
{
    m_weaponController.AttackCansel();
    m_isHoldingBomb = false;
    m_isHoldingPowerBomb = false;
    m_verticalSpeed = 0.0f;
    m_moveSpeed = Vector3::Zero;
    m_inputMoveSpeed = Vector3::Zero;
    m_externalMoveSpeed = Vector3::Zero;
    m_environmentMove = Vector3::Zero;
    m_isJumpRising = false;
    m_isFlipping = false;
    m_characterController.SetPosition(position);
    Vector3 zeroVelocity = Vector3::Zero;
    m_transform.m_position = m_characterController.Execute(zeroVelocity, 0.0f);
    // 復帰直後に、落下前の伸縮や着地判定を引き継がない。
    m_jumpVisualElapsed = -1.0f;
    m_isLandingVisual = false;
    m_wasInAir = false;
    Actor::Update();
}
