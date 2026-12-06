#pragma once
#include "camera/CameraCollisionSolver.h"
#include "FixedCameraController.h"
#include "CameraFocusController.h"

class Player;
class BulletManager;
class GameCamera : public IGameObject
{
public:
	GameCamera();
	~GameCamera();

	bool Start();
	void Update();
	void StartShake();

	//対象に移動して、見る演出を始める。
	void StartFocus(const Vector3& cameraPosition, const Vector3& targetPosition);

	//注目演出中かどうか。Gameがポーズを判断するために使う
	bool IsFocusing() const
	{
		return m_cameraFocusController.IsFocusing();
	}

	//ポーズ中もGameから呼び、注目演出だけを進める。
	void UpdateFocus(float deltaTime);

private:
	// 地形との衝突を調べ、安全なカメラ位置を求めるエンジンの機能。
	CameraCollisionSolver m_cameraCollisionSolver;

	//固定カメラの設定
	FixedCameraController m_fixedCameraController;

	Player* m_player;
	BulletManager* m_bulletManager = nullptr;
	float m_laserShakeElapsed = 0.0f;
	float m_followY = 0.0f;
	static constexpr float ShakeDuration = 0.15f;
	float m_shakeTimeRemaining = 0.0f;

	//注視点からカメラまでのベクトル
	Vector3 m_toCameraPosition  = Vector3::Zero;
	//注目演出の座標と演出中かどうかを管理する。
	CameraFocusController m_cameraFocusController;
};

