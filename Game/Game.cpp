#include "stdafx.h"
#include "Game.h"
#include"Player.h"
#include"GameCamera.h"
#include"Stage.h"
#include"Enemy.h"
#include"Bullet.h"
#include"BulletManager.h"
#include"EnemyManager.h"
#include "GameUI.h"
#include "GoalItem.h"
#include "Result.h"
#include "gameObject/GameObjectManager.h"
Game::~Game()
{
	m_soundManager.StopBGM();
	DeleteGO(m_gameCamera);
	DeleteGO(m_stage);
	DeleteGO(m_enemyManager);
	DeleteGO(m_bulletManager);
	DeleteGO(m_player);
	if (m_gameUI != nullptr)
	{
		DeleteGO(m_gameUI);
	}
	if (m_goalItem != nullptr)
	{
		DeleteGO(m_goalItem);
	}
}

bool Game::Start()
{
	m_soundManager.Initialize();
	m_soundManager.PlayStageBGM();
	m_effectManager.Initialize();

	m_player = NewGO<Player>(0, "player");
	m_gameCamera = NewGO<GameCamera>(0, "gameCamera");
	m_stage = NewGO<Stage>(0, "stage");
	//m_enemy = NewGO<Enemy>(0, "enemy");
	//m_bullet = NewGO<Bullet>(0, "bullet");
	m_bulletManager = NewGO<BulletManager>(0, "bulletManager");
	m_enemyManager = NewGO<EnemyManager>(0, "enemyManager");
	m_stage->SetBattleDependencies(m_player, m_enemyManager);
	m_gameUI = NewGO<GameUI>(0, "gameUI");
	m_goalItem = NewGO<GoalItem>(0, "goalItem");
	return true;
}

void Game::Update()
{
    // 演出中でなければ、Stageで発生した全滅演出の依頼を1件受け取る。
    // プレイヤーが倒れた場合は演出を開始せず、通常のゲームオーバー判定へ進む。
    if (!m_gameCamera->IsFocusing() && m_player->GetHp() > 0)
    {
        CameraFocusRequest request;
        if (m_stage->TakeClearFocusRequest(request))
        {
            m_gameCamera->StartFocus(request.cameraPosition, request.targetPosition);
        }
    }

    //カメラ移動の演出中
	if (m_gameCamera->IsFocusing())
	{
		//Gameだけ更新を続け、プレイヤー・敵・弾などを止める。
		//SetPaused()は、その対象のみ更新を続ける
		GameObjectManager::GetInstance()->SetPaused(this);

		//GameCameraは停止対象なので、Gameから注目演出の更新を呼ぶ。。
		m_gameCamera->UpdateFocus(g_gameTime->GetFrameDeltaTime());

		//武器ホイールによるポーズ解除や、
		//ゲームオーバー・ゴール判定を演出中は行わない。
		return;
	}

	UpdateWeaponWheel();
	// ホイール操作中は、ゴールやゲームオーバーへの遷移判定を保留する。
	if (m_wasLtHeld)
	{
		return;
	}

	if (m_player->GetHp() <= 0)
	{
		Result* result = NewGO<Result>(0, "result");
		result->SetGameOver();
		DeleteGO(this);
		return;
	}

	if (m_goalItem->IsCollected())
	{
		NewGO<Result>(0, "result");
		DeleteGO(this);
	}
}

void Game::UpdateWeaponWheel()
{
	const bool isLtHeld = g_pad[0]->IsPress(enButtonLB2);
	if (isLtHeld)
	{
		// ホイールを操作できるよう、Gameだけ更新を続ける。
		GameObjectManager::GetInstance()->SetPaused(this);
	}
	else
	{
		// ポーズを解除して、ゲーム全体の更新を再開する。
		GameObjectManager::GetInstance()->SetPaused(nullptr);
	}

	m_gameUI->SetWeaponWheelVisible(
		isLtHeld,
		g_pad[0]->GetRStickXF(),
		g_pad[0]->GetRStickYF());

	if (m_wasLtHeld && !isLtHeld)
	{
		if (m_gameUI->GetHighlightedWeaponIndex() != m_player->GetSelectedWeaponIndex())//ホイールで選んでいる武器と今装備している武器が異なった場合
		{
			SoundManager::PlaySE(SoundManager::Effect::WeaponDecided);
			m_player->SelectWeapon(m_gameUI->GetHighlightedWeaponIndex());//ホイールで選ばれてる武器を装備させる
		}
	}

	m_wasLtHeld = isLtHeld;
}
void Game::Render(RenderContext& rc)
{
}
