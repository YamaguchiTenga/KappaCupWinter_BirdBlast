#pragma once
#include"Bullet.h"
#include "LaserShotVisual.h"
class LaserBullet : public Bullet
{
public:
	void Fire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team) override;
	void Update() override;
	void Render(RenderContext& rc) override;
protected:
	void Configure() override;
	void Move(float deltaTime) override;
	void OnHitEnemy(Enemy* enemy) override;
private:
	// AI制作の見た目を所持する。攻撃判定は従来のBullet側を使う。
	LaserShotVisual m_visual;
};

