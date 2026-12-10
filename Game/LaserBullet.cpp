#include "stdafx.h"
#include "LaserBullet.h"
#include"Bullet.h"
#include"EffectManager.h"
#include "Enemy.h"
void LaserBullet::Configure()
{
	// 親の更新で使うモデルは維持し、Renderでは下の見た目専用クラスだけを描く。
	m_modelRender.Init("Assets/modelData/Bullets/PlayerSphere.tkm");
	m_visual.Initialize();

	m_collisionSize = { 100.0f, 100.0f, 100.0f };

	m_limitTime = 2.0f;
}

void LaserBullet::Fire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team)
{
	Bullet::Fire(position, moveSpeed, team);
	m_visual.Fire(position, moveSpeed);
}

void LaserBullet::Update()
{
	Bullet::Update();
	// 命中して弾が消えた後も、発射した輪の時間は進める。
	m_visual.Update(g_gameTime->GetFrameDeltaTime(), m_transform.m_position, isActive());
}

void LaserBullet::Render(RenderContext& rc)
{
	m_visual.Draw(rc, isActive());
}

void LaserBullet::Move(float deltaTime)
{
	const Vector3 previousPosition = m_transform.m_position;
	Bullet::Move(deltaTime);

	Vector3 hitPosition = Vector3::Zero;
	if (Bullet::CheckStageHit(previousPosition, m_transform.m_position, hitPosition))
	{
		Deactivate();
	}
}

void LaserBullet::OnHitEnemy(Enemy* enemy)
{
	EffectManager::PlayEffect(EffectManager::Effect::LaserHit, m_transform.m_position,m_collisionSize * 0.1);
	//敵側がどの位置に当たったかを調べるために、当たり判定をそのまま渡す
	//弱点となる位置に当たったらダメージを敵側が増やしてくれる
	//弾の進行方向に敵をノックバックさせる形にするために、速度をそのまま渡した
	enemy->TakeDamageFromAttack(m_collisionObject, 1, m_moveSpeed);

	Deactivate();
}