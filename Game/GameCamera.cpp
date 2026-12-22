#include "stdafx.h"
#include "GameCamera.h"
#include "BulletManager.h"
#include"player.h"
#include <cmath>


GameCamera::GameCamera()
{
}


GameCamera::~GameCamera()
{
}

bool GameCamera::Start()
{
	m_toCameraPosition.Set(0.0f, 50.0f, -650.0f);

	m_player = FindGO<Player>("player");
	m_bulletManager = FindGO<BulletManager>("bulletManager");
	m_followY = m_player->GetPosition().y;
	m_followXZ = m_player->GetPosition();
	m_cameraDistanceRatio = 1.0f;
	m_cameraReturnDelayRemaining = 0.0f;
	m_hasPreviousCameraPivot = false;

	// 鳥の判定より小さな半径20の球で、谷壁を避ける。
	// この値を大きくすると地形から離れる距離も大きくなる。
	m_cameraCollisionSolver.Init(20.0f);

	//カメラのニアクリップとファークリップを設定する。
	g_camera3D->SetNear(1.0f);
	g_camera3D->SetFar(30000.0f);
	// 画角（縦に何度まで映すか）。初期値の60度より少し狭くして、遠近感を弱め、箱庭のような見た目にする。
	g_camera3D->SetViewAngle(Math::DegToRad(50.0f));

	m_fixedCameraController.Initialize();

	return true;
}

void GameCamera::StartShake()
{
	m_shakeTimeRemaining = ShakeDuration;
}

void GameCamera::Update()
{
	//演出中の更新はGameから呼ぶため、ここでは進めない。
	//通常のカメラの処理を防ぐため、演出中ならreturnはする
	if (m_cameraFocusController.IsFocusing())
	{
		return;
	}

	Vector3 target = m_player->GetPosition();
	// 落下復帰で高さが大きく変わった場合は、古い高さを引きずらない。
	if (std::abs(target.y - m_followY) > 800.0f) m_followY = target.y;
	if (m_player->IsOnGround())
	{
		const float verticalFollowSpeed = 600.0f;

		//実際に動く量は残りの距離によって変わるからmax
		const float maxStep = verticalFollowSpeed * g_gameTime->GetFrameDeltaTime();

		const float heightDifference = target.y - m_followY;
		if (heightDifference > maxStep)
		{
			m_followY += maxStep;
		}
		else if (heightDifference < -maxStep)
		{
			m_followY -= maxStep;
		}
		else
		{
			m_followY = target.y;
		}
	}
	target.y = m_followY;

	// 横の動きも、ほんの少し遅れて追いかける。カメラがぴったり付いてくるより、なめらかに見える。
	// 1 - e^(-速さ×時間)は、フレームの長さが変わっても同じ速さで近づく割合（速さ8なら0.1秒で約55％）。
	// 落下復帰などで大きく離れたときは、すぐに追いつかせる。
	{
		Vector3 toPlayer = m_player->GetPosition() - m_followXZ;
		toPlayer.y = 0.0f;
		if (toPlayer.Length() > 800.0f)
		{
			m_followXZ = m_player->GetPosition();
		}
		else
		{
			const float horizontalFollowSpeed = 8.0f;
			const float ratio = 1.0f - std::exp(-horizontalFollowSpeed * g_gameTime->GetFrameDeltaTime());
			m_followXZ += toPlayer * ratio;
		}
		target.x = m_followXZ.x;
		target.z = m_followXZ.z;
	}

	//現在の位置から使用するカメラ設定を選ぶ。
	m_fixedCameraController.Update(m_player->GetPosition(), g_gameTime->GetFrameDeltaTime());

	// 現在使用する固定カメラの設定を取得する。
	const CameraSetting& setting = m_fixedCameraController.GetCurrentSetting();

	// 注視点からカメラまでの位置を設定する。
	m_toCameraPosition = setting.cameraOffset;

	// プレイヤーを基準に、注視点をずらす。
	target += setting.targetOffset;

// カメラから見た、水平な奥方向を求める。
	Vector3 cameraForward = m_toCameraPosition * -1.0f;
	cameraForward.y = 0.0f;
	cameraForward.Normalize();

	Vector3 cameraPivot = m_player->GetPosition();
	cameraPivot.y += 100.0f;
	// 画面の中心を奥へずらし、プレイヤーを手前側に映す。
	target += cameraForward * setting.lookAhead;

		//視点を計算する。
	Vector3 pos = target + m_toCameraPosition;//m_toCameraPosition分座標をずらして三人称視点に

	//メインカメラに注視点と視点を設定する。
	Vector3 shakeOffset = Vector3::Zero;
	// 注視点から予定位置まで球を動かし、途中の地形にぶつかるか調べる。
	// ぶつかる場合は壁の手前へ補正し、ぶつからなければ予定位置を使う。
	if (m_shakeTimeRemaining > 0.0f)
	{
		const float shakeStrength = 60.0f;
		const float shakeSpeed = 100.0f;
		const float elapsedTime = ShakeDuration - m_shakeTimeRemaining;
		const float fade = m_shakeTimeRemaining / ShakeDuration;

		Vector3 right;
		right.Cross(Vector3::AxisY, cameraForward);
		shakeOffset += right * (std::sin(elapsedTime * shakeSpeed) * shakeStrength * fade);
		m_shakeTimeRemaining -= g_gameTime->GetFrameDeltaTime();
	}

	if (m_bulletManager != nullptr && m_bulletManager->IsPowerLaserFiring())
	{
		const float laserShakeStrength = 10.0f;
		const float laserShakeSpeed = 100.0f;
		m_laserShakeElapsed += g_gameTime->GetFrameDeltaTime();

		Vector3 right;
		right.Cross(Vector3::AxisY, cameraForward);
		shakeOffset += right * (std::sin(m_laserShakeElapsed * laserShakeSpeed) * laserShakeStrength);
	}
	else
	{
		m_laserShakeElapsed = 0.0f;
	}

	// 衝突判定の球より小さい揺れ幅に抑え、揺れだけで壁へ出入りしないようにする。
	const float shakeLength = shakeOffset.Length();
	if (shakeLength > m_cameraMaxShakeOffset)
	{
		shakeOffset *= m_cameraMaxShakeOffset / shakeLength;
	}

	// 固定カメラで決めた予定位置を使い、壁によって鳥へ寄せない。
	// 区間の切り替え・塔の回り込みで求めた位置は、そのまま反映する。
	Vector3 correctedPosition = pos;
	const float desiredDistance = (pos - cameraPivot).Length();
	float distanceRatio = 1.0f;
	if (desiredDistance > 0.001f)
	{
		distanceRatio = (correctedPosition - cameraPivot).Length() / desiredDistance;
	}

	// 位置と注視点を同じ割合で鳥へ寄せるため、壁の面でカメラの向きが跳ねない。
	target = cameraPivot + (target - cameraPivot) * distanceRatio;
	correctedPosition += shakeOffset * distanceRatio;
	if ((target - correctedPosition).Length() < 0.001f)
	{
		// 壁が極端に近くても、視点と注視点を同じ場所にして計算を壊さない。
		target = correctedPosition - m_toCameraPosition;
	}
	g_camera3D->SetTarget(target);
	g_camera3D->SetPosition(correctedPosition);

	//カメラの更新。
	g_camera3D->Update();
}


Vector3 GameCamera::ResolveCameraCollision(const Vector3& pivot, const Vector3& desiredPosition, float deltaTime)
{
	Vector3 toCamera = desiredPosition - pivot;
	const float desiredDistance = toCamera.Length();
	if (desiredDistance <= 0.001f)
	{
		return desiredPosition;
	}
	toCamera.Normalize();
	if (deltaTime < 0.0f)
	{
		deltaTime = 0.0f;
	}

	// チェックポイント復帰では、前の壁に寄った距離を引きずらない。
	if (m_hasPreviousCameraPivot && (pivot - m_previousCameraPivot).Length() > 2000.0f)
	{
		m_cameraDistanceRatio = 1.0f;
		m_cameraReturnDelayRemaining = 0.0f;
	}
	m_previousCameraPivot = pivot;
	m_hasPreviousCameraPivot = true;

	Vector3 hitPosition = desiredPosition;
	float safeDistance = desiredDistance;
	if (m_cameraCollisionSolver.Execute(hitPosition, desiredPosition, pivot))
	{
		// エンジンの結果をそのまま使うと、面の法線に沿って横や上にも動く。
		// 元の視線方向の距離だけ取り出し、画面の向きは変えない。
		const Vector3 fromPivot = hitPosition - pivot;
		safeDistance = fromPivot.x * toCamera.x + fromPivot.y * toCamera.y + fromPivot.z * toCamera.z;
		safeDistance -= m_cameraCollisionPadding;
		if (!std::isfinite(safeDistance) || safeDistance < 0.0f)
		{
			safeDistance = 0.0f;
		}
		else if (safeDistance > desiredDistance)
		{
			safeDistance = desiredDistance;
		}
	}
	const float allowedRatio = safeDistance / desiredDistance;
	if (allowedRatio < m_cameraDistanceRatio)
	{
		// 壁を貫通しないよう、近づく補正はそのフレームで行う。
		// 小さな数値の揺れだけで待ち時間を毎回リセットしない。
		if ((m_cameraDistanceRatio - allowedRatio) * desiredDistance > 5.0f)
		{
			m_cameraReturnDelayRemaining = m_cameraReturnDelay;
		}
		m_cameraDistanceRatio = allowedRatio;
	}
	else
	{
		m_cameraReturnDelayRemaining -= deltaTime;
		if (m_cameraReturnDelayRemaining < 0.0f)
		{
			m_cameraReturnDelayRemaining = 0.0f;
		}
		if (m_cameraReturnDelayRemaining <= 0.0f)
		{
			m_cameraDistanceRatio += m_cameraReturnSpeed * deltaTime / desiredDistance;
			if (m_cameraDistanceRatio > allowedRatio)
			{
				m_cameraDistanceRatio = allowedRatio;
			}
		}
	}
	// 壁がない間は比率1なので、区間カメラの角度・距離の切り替えはそのまま保つ。
	return pivot + toCamera * (desiredDistance * m_cameraDistanceRatio);
}

void GameCamera::StartFocus(const Vector3& cameraPosition, const Vector3& targetPosition)
{
	//現在の座標を移動の出発点として渡す。
	//移動先は呼び出した側が指定する
	m_cameraFocusController.StartFocus(
		g_camera3D->GetPosition(),
		g_camera3D->GetTarget(),
		cameraPosition,
		targetPosition);
}

void GameCamera::SnapToPlayer()
{
	// いつもはプレイヤーを少し遅れて追いかけるが、その「遅れ」をなくして、今の位置から始める。
	m_followXZ = m_player->GetPosition();
	m_followY = m_player->GetPosition().y;
	m_fixedCameraController.SnapToPosition(m_player->GetPosition());
	// ゲームが止まっていても、ここで1回カメラを動かしておく。
	Update();
}

void GameCamera::UpdateFocus(float deltaTime)
{
	//演出中の秒数を進める
	m_cameraFocusController.Update(deltaTime);

	//求めた座標をカメラへ反映する
	g_camera3D->SetPosition(m_cameraFocusController.GetCameraPosition());
	g_camera3D->SetTarget(m_cameraFocusController.GetTargetPosition());
	g_camera3D->Update();
}