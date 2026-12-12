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

	// カメラを半径50の球として扱い、壁や床との間に余裕を持たせる。
	// この値を大きくすると地形から離れる距離も大きくなる。
	m_cameraCollisionSolver.Init(50.0f);

	//カメラのニアクリップとファークリップを設定する。
	g_camera3D->SetNear(1.0f);
	g_camera3D->SetFar(30000.0f);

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

	// 画面の中心を奥へずらし、プレイヤーを手前側に映す。
	target += cameraForward * setting.lookAhead;

		//視点を計算する。
	Vector3 pos = target + m_toCameraPosition;//m_toCameraPosition分座標をずらして三人称視点に

	//メインカメラに注視点と視点を設定する。
	g_camera3D->SetTarget(target);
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
		pos += right * (std::sin(elapsedTime * shakeSpeed) * shakeStrength * fade);
		m_shakeTimeRemaining -= g_gameTime->GetFrameDeltaTime();
	}

	if (m_bulletManager != nullptr && m_bulletManager->IsPowerLaserFiring())
	{
		const float laserShakeStrength = 10.0f;
		const float laserShakeSpeed = 100.0f;
		m_laserShakeElapsed += g_gameTime->GetFrameDeltaTime();

		Vector3 right;
		right.Cross(Vector3::AxisY, cameraForward);
		pos += right * (std::sin(m_laserShakeElapsed * laserShakeSpeed) * laserShakeStrength);
	}
	else
	{
		m_laserShakeElapsed = 0.0f;
	}

	Vector3 correctedPosition = pos;
	// m_cameraCollisionSolver.Execute(correctedPosition, pos, target);
	// m_toCameraPositionは変更しないので、障害物がなくなると元の距離に戻る。
	g_camera3D->SetPosition(correctedPosition);

	//カメラの更新。
	g_camera3D->Update();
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

void GameCamera::UpdateFocus(float deltaTime)
{
	//演出中の秒数を進める
	m_cameraFocusController.Update(deltaTime);

	//求めた座標をカメラへ反映する
	g_camera3D->SetPosition(m_cameraFocusController.GetCameraPosition());
	g_camera3D->SetTarget(m_cameraFocusController.GetTargetPosition());
	g_camera3D->Update();
}