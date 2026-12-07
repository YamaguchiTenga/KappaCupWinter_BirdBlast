#pragma once
#include "Enemy.h"

class BulletManager;

class MushroomEnemy : public Enemy
{
public:
    void Render(RenderContext& rc) override;

private:
    void UpdateAnimation() override;
    void UpdateModelRender(const Vector3& renderPosition, float animationSpeed) override;

    // AI制作の怒り顔モデル。元の顔も残し、発見したキノコだけ描き分ける。
    ModelRender m_angryModelRender;
    // 怒り顔側で再生中のアニメーション番号。毎フレーム先頭へ戻さないために覚える。
    int m_angryAnimation = 0;
    // びくっとする見た目の高さ。実際の座標と当たり判定には使わない。
    float m_noticeJumpHeight = 25.0f;

	void InitializeModel() override;
	Vector3 CalculateMoveVelocity() const override;
	void Attack(float deltaTime) override;

	AnimationClip m_animationClips[2];
	float m_moveSpeed = 300.0f;
	float m_backMoveSpeed = 150.0f;
	float m_attackTimer = 0.0f;
	float m_attackInterval = 1.0f;
	float m_attackRange = 650.0f;
	BulletManager* m_bulletManager = nullptr;
};
