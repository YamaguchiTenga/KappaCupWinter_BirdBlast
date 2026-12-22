#pragma once
#include "camera/CameraCollisionSolver.h"
#include "FixedCameraController.h"
#include "CameraFocusController.h"

class Player;
class BulletManager;
class GameCamera : public IGameObject
{
public:
    // ワープ先の位置から追従と固定カメラの設定をやり直す。
    void SnapToPlayer();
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
	// 壁の補正を鳥へ近づく方向に限定し、離れるときだけゆっくり戻す。
	Vector3 ResolveCameraCollision(const Vector3& pivot, const Vector3& desiredPosition, float deltaTime);
	float m_cameraDistanceRatio = 1.0f;
	float m_cameraReturnDelayRemaining = 0.0f;
	Vector3 m_previousCameraPivot = Vector3::Zero;
	bool m_hasPreviousCameraPivot = false;
	float m_cameraReturnDelay = 0.2f;
	float m_cameraMaxShakeOffset = 12.0f; // 壁を避ける球の半径20より小さくする。
	float m_cameraReturnSpeed = 400.0f; // 元の距離へ戻す速さ（ワールド単位/秒）。
	float m_cameraCollisionPadding = 15.0f; // 壁際で揺れても近接面が食い込まない余裕。


	// 地形との衝突を調べ、安全なカメラ位置を求めるエンジンの機能。
	CameraCollisionSolver m_cameraCollisionSolver;

	//固定カメラの設定
	FixedCameraController m_fixedCameraController;

	Player* m_player;
	BulletManager* m_bulletManager = nullptr;
	float m_laserShakeElapsed = 0.0f;
	float m_followY = 0.0f;
	// 横方向（X・Z）に、少し遅れて追いかける位置。Yは使わない。
	Vector3 m_followXZ = Vector3::Zero;
	static constexpr float ShakeDuration = 0.15f;
	float m_shakeTimeRemaining = 0.0f;

	//注視点からカメラまでのベクトル
	Vector3 m_toCameraPosition  = Vector3::Zero;

	//注目演出の座標と演出中かどうかを管理する。
	CameraFocusController m_cameraFocusController;
};

