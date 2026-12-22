#include "stdafx.h"
#include "BulletManager.h"
#include "Bullet.h"
#include "LaserBullet.h"
#include "PowerLaserBullet.h"
#include"BombBullet.h"
#include "PlantBullet.h"
#include "EnemyBullet.h"
#include "SporeArea.h"

bool BulletManager::Start()
{
	for (int i = 0;i < BulletCount;i++)
	{
        // EnemyShotを使うゴブリンの弾を、ダウンロードした矢の見た目にする。
        auto* arrowBullet = NewGO<EnemyBullet>(0);
        arrowBullet->SetAppearance(EnemyBullet::Appearance::GoblinArrow);
        m_enemyBullets[i] = arrowBullet;
        // 胞子・音波も、それぞれ別のモデルで初期化する。
        m_sporeBullets[i] = NewGO<EnemyBullet>(0);
        m_sporeBullets[i]->SetAppearance(EnemyBullet::Appearance::MushroomSpore);
        m_soundWaveBullets[i] = NewGO<EnemyBullet>(0);
        m_soundWaveBullets[i]->SetAppearance(EnemyBullet::Appearance::BatSoundWave);
		m_plantBullets[i] = NewGO<PlantBullet>(0);
	}

	for (int i = 0;i < BulletCount;i++)
	{
		m_laserBullets[i] = NewGO<LaserBullet>(0);
	}

	m_powerLaserBullet = NewGO<PowerLaserBullet>(0);

	for (int i = 0;i < BulletCount;i++)
	{
		m_bombBullets[i] = NewGO<BombBullet>(0);
	}
	return true;
}

BulletManager::BulletManager()
{
}

BulletManager::~BulletManager()
{
	// 弾が残した胞子エリアも破棄し、ゲーム終了後に残さない。
	GameObjectManager::GetInstance()->QueryGameObjects<SporeArea>("sporeArea",
		[](SporeArea* area)
		{
			DeleteGO(area);
			return true;
		});

	for (int i = 0;i < BulletCount;i++)
	{
		DeleteGO(m_enemyBullets[i]);
        DeleteGO(m_sporeBullets[i]);
        DeleteGO(m_soundWaveBullets[i]);
		DeleteGO(m_plantBullets[i]);
	}

	for (int i = 0;i < BulletCount;i++)
	{
		DeleteGO(m_laserBullets[i]);
	}

	DeleteGO(m_powerLaserBullet);

	for (int i = 0;i < BulletCount;i++)
	{
		DeleteGO(m_bombBullets[i]);
	}
}

bool BulletManager::RequestFire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team, BulletType type, bool isPower)
{
	if (type == BulletType::EnemyShot)
	{
		//基本弾。敵の通常の攻撃とする
		for (int i = 0; i < BulletCount; i++)//弾の数だけ調べる
		{
			if (m_enemyBullets[i]->IsStart() && !m_enemyBullets[i]->isActive())//弾がactiveじゃなければ
			{
				m_enemyBullets[i]->Fire(position, moveSpeed, team);//BulletクラスのFireを呼び出す。引数はこの関数とほぼ同じ形にしているので、そのまま渡して大丈夫
				return true;//一発しか撃たないようにリターンを入れる
			}
		}
	}
    else if (type == BulletType::MushroomSpore || type == BulletType::BatSoundWave)
    {
        // 発射した敵に合う弾の一覧を選ぶ。モデルはStartで初期化済みなので作り直さない。
        EnemyBullet** bullets = m_sporeBullets;
        if (type == BulletType::BatSoundWave)
        {
            bullets = m_soundWaveBullets;
        }

        for (int i = 0; i < BulletCount; i++)
        {
            if (bullets[i]->IsStart() && !bullets[i]->isActive())
            {
                bullets[i]->Fire(position, moveSpeed, team);
                return true;
            }
        }
    }
	else if (type == BulletType::PlantShot)
	{
		//植物の山なりの弾。敵の攻撃とする
		for (int i = 0; i < BulletCount; i++)//弾の数だけ調べる
		{
			if (m_plantBullets[i]->IsStart() && !m_plantBullets[i]->isActive())//初期化が終わり、弾がactiveじゃなければ
			{
				m_plantBullets[i]->Fire(position, moveSpeed, team);//BulletクラスのFireを呼び出す。引数はこの関数とほぼ同じ形にしているので、そのまま渡して大丈夫
				return true;//一発しか撃たないようにリターンを入れる
			}
		}
	}
	//ここからそれぞれの武器の処理
	else if (type == BulletType::Laser)
	{
		for (int i = 0; i < BulletCount; i++)
		{
			if (m_laserBullets[i]->IsStart() && !m_laserBullets[i]->isActive())//継承してるからisActiveもFireも使える
			{
				m_laserBullets[i]->Fire(position, moveSpeed, team);
				return true;
			}
		}
	}

	else if (type == BulletType::Bomb)
	{
		for (int i = 0; i < BulletCount; i++)
		{
			if (!m_bombBullets[i]->isActive())//継承してるからisActiveもFireも使える
			{
				m_bombBullets[i]->SetPower(isPower);
				m_bombBullets[i]->Fire(position, moveSpeed, team);
				return true;
			}
		}
	}
	return false;//全部調べても空きがなかった。発射できなかった
}

bool BulletManager::RequestPowerLaser(const Vector3& position, const Vector3& direction)
{
	if (!m_powerLaserBullet->IsActive())
	{
		m_powerLaserBullet->Fire(position, direction);
		return true;
	}

	return false;
}

bool BulletManager::IsPowerLaserFiring() const
{
	return m_powerLaserBullet->IsFiring();
}

void BulletManager::Update()
{

}