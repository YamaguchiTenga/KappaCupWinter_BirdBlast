#pragma once
#include "Actor.h"

class EnemyManager;
class Player;
class Enemy;

enum class BulletTeam
{
	Player,
	Enemy,
};

enum BulletType
{
	Laser,     // プレイヤーの基本射撃
	Bomb,      // ボム
	EnemyShot, // 敵の基本射撃
	PlantShot, // 植物の山なりの弾
	MushroomSpore, // キノコの胞子。移動・威力は旧EnemyShotと同じ。
	BatSoundWave,  // コウモリの音波。移動・威力は旧EnemyShotと同じ。
};

class Bullet : public Actor
{
public:
	//移動経路が地面や壁に当たったか調べる。予測と、実弾の両方で使う
	//子だけじゃなくてbombWeaponでも使うのでstatic
	static bool CheckStageHit(
		const Vector3& start,
		const Vector3& end,
		Vector3& hitPosition
	);

	Bullet();
	~Bullet();

	bool Start();

	void Update();

	void Render(RenderContext& rc);

	virtual void Fire(const Vector3& position, const Vector3& moveSpeed,BulletTeam team);

	void Deactivate();//停止させるという意味

	void CheckHit();

	bool isActive()const
	{
		return m_isActive;
	}

protected:
	virtual void Move(float deltaTime);

	//弾の見た目・当たり判定の大きさ・寿命を設定する。
	//子クラスで弾の種類ごとの設定を行う。
	virtual void Configure();

	//敵に命中したときの処理。
	virtual void OnHitEnemy(Enemy* enemy);
	// 地形に当たった位置を受け取る。植物の弾は、着弾後に胞子エリアを残す。
	virtual void OnHitStage(const Vector3& hitPosition);
	// プレイヤーに当たったときの処理。植物の弾は直撃の代わりに胞子エリアを残す。
	virtual void OnHitPlayer();
	virtual void OnLifetimeExpired();

	float m_limitTime = 0.0f;
	Vector3 m_moveSpeed = Vector3::Zero;
	Vector3 m_collisionSize = Vector3::Zero;

	BulletTeam m_team = BulletTeam::Player;//敵の弾かプレイヤーの弾か判断する用

protected:
	EnemyManager* m_enemyManager = nullptr;
	// 親が取得したプレイヤーを、子クラスの命中処理でも使えるようにする。
	Player* m_player = nullptr;
	CollisionObject* m_collisionObject = nullptr;//子クラスが敵に当たり判定を渡すのに必要なため、pretectedにした
private:
	bool m_isActive = false;
	float m_activeTimer = 0.0f;//発射して、何秒経過したか記録する

};

