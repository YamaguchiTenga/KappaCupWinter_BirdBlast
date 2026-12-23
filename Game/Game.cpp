#include "stdafx.h"
#include <cmath>
#include "Game.h"
#include"Player.h"
#include"GameCamera.h"
#include"Stage.h"
#include "AreaWarp.h"
#include"Enemy.h"
#include"Bullet.h"
#include"BulletManager.h"
#include"EnemyManager.h"
#include "GameUI.h"
#include "GoalItem.h"
#include "Result.h"
#include "LoadingScreen.h"
#include "PlayRecord.h"
#include "gameObject/GameObjectManager.h"
Game::~Game()
{
	m_soundManager.StopBGM();
	if (m_areaWarp != nullptr) DeleteGO(m_areaWarp);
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
	// StageとPlayerの初期化後、UpdateStageBGMで開始エリアに合う曲を流す。
	m_effectManager.Initialize();
	// クリアタイムと倒した敵の数を0から数え直す（リザルトで表示する）。
	ResetPlayRecord();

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
	// リザルトより上に出るエリア移動の暗転。終了時には片づける。
	m_areaWarp = NewGO<AreaWarp>(150, "areaWarp");
	m_areaWarp->Init(m_stage, m_gameCamera);
	return true;
}

void Game::Update()
{
	// リザルトを表示している間は、ゲームの判定を進めない。
	if (m_isLeaving) return;

	UpdateStageBGM();

	if (m_player->GetHp() <= 0)
	{
		// Gameだけを更新対象にし、敵・弾・カメラなどを止める。
		GameObjectManager::GetInstance()->SetPaused(this);
		m_gameUI->SetWeaponWheelVisible(false, 0.0f, 0.0f);
		m_wasSelectingWeapon = false;

		// Playerも停止対象なので、Gameから1フレーム分だけ死亡処理を進める。
		m_player->Update();
		if (!m_player->IsDeathAnimationFinished())
		{
			return;
		}

		// 最後まで再生した姿勢と、現在のステージを背景として残す。
		OpenResult(false);
		return;
	}

	// ----- ワープの演出（木のトンネル → 荒野の谷） -----
	// Gameはポーズ中も動くので、ここから演出を進める。
	if (!m_areaWarp->IsPlaying() && !m_gameCamera->IsFocusing() && m_player->GetHp() > 0 && m_stage->IsPlayerInWarpTunnel())
	{
		m_areaWarp->Begin();
	}
	if (m_areaWarp->IsPlaying())
	{
		m_areaWarp->Tick(g_gameTime->GetFrameDeltaTime());
		if (m_areaWarp->IsPausingGame())
		{
			// 暗くなっていく間は、プレイヤーや敵を止める。
			GameObjectManager::GetInstance()->SetPaused(this);
			return;
		}
		// 真っ暗になってからは止めない（新しい空のStartなどを動かすため）。下の通常の処理へ進む。
		GameObjectManager::GetInstance()->SetPaused(nullptr);
	}

    // 演出中でなければ、Stageで発生した全滅演出の依頼を1件受け取る。
    // プレイヤーが倒れた場合は、上の死亡モーションの終了待ちへ進む。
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
	if (m_wasSelectingWeapon)
	{
		return;
	}

	// 遊んだ時間を数える。演出中や武器選択中（上でreturnしている間）は数えない。
	GetPlayRecord().playTime += g_gameTime->GetFrameDeltaTime();

	if (m_goalItem->IsCollected())
	{
		OpenResult(true);
	}
}

void Game::OpenResult(bool isCleared)
{
    GetPlayRecord().isCleared = isCleared;
    m_isLeaving = true;
    // エリア移動の暗転をリザルトに残さない。
    if (m_areaWarp != nullptr)
    {
        DeleteGO(m_areaWarp);
        m_areaWarp = nullptr;
    }
    // 通常のHUDは結果画面に重ねない。背景となるステージと鳥は残す。
    if (m_gameUI != nullptr)
    {
        DeleteGO(m_gameUI);
        m_gameUI = nullptr;
    }
    // ゲームより後に描画し、背景を暗くする板と結果を上に重ねる。
    Result* result = NewGO<Result>(100, "result");
    result->UseGameBackground(this);
    if (!isCleared) result->SetGameOver();
    // 更新はResultだけ続ける。停止したオブジェクトの描画は続く。
    GameObjectManager::GetInstance()->SetPaused(result);
}

void Game::UpdateStageBGM()
{
    // 開始位置が確定してから、流す曲を選ぶ。
    if (!m_stage->IsStart() || !m_player->IsStart())
    {
        return;
    }

    SoundManager::StageBgm bgm = SoundManager::StageBgm::Forest;
    // トンネルで暗転して谷へ移ったら、BGM2へ切り替える。森から丘へ歩く間はBGM1を続ける。
    if (m_stage->IsCanyonStage())
    {
        bgm = SoundManager::StageBgm::Canyon;
    }
    m_soundManager.PlayStageBGM(bgm);
}

void Game::UpdateWeaponWheel()
{
	const float stickX = g_pad[0]->GetRStickXF();
	const float stickY = g_pad[0]->GetRStickYF();
	// 右スティックを中心からどれだけ倒したか。斜めも含めた長さで判断する。
	const float stickLength = std::sqrt(stickX * stickX + stickY * stickY);
	// 開く量と戻した量を分け、境目で選択画面が開閉を繰り返すのを防ぐ。
	const float startThreshold = 0.6f;
	const float releaseThreshold = 0.3f;
	bool isSelecting = false;
	if (m_wasSelectingWeapon)
	{
		// 選択中は、十分に中央へ戻すまで開いたままにする。
		isSelecting = stickLength > releaseThreshold;
	}
	else
	{
		// 閉じているときは、しっかり倒したら開く。
		isSelecting = stickLength >= startThreshold;
	}

	if (isSelecting)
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
		isSelecting,
		stickX,
		stickY);

	// 中央へ戻した瞬間だけ、選択した武器を確定する。
	if (m_wasSelectingWeapon && !isSelecting)
	{
		if (m_gameUI->GetHighlightedWeaponIndex() != m_player->GetSelectedWeaponIndex())//ホイールで選んでいる武器と今装備している武器が異なった場合
		{
			SoundManager::PlaySE(SoundManager::Effect::WeaponDecided);
			m_player->SelectWeapon(m_gameUI->GetHighlightedWeaponIndex());//ホイールで選ばれてる武器を装備させる
		}
	}

	m_wasSelectingWeapon = isSelecting;
}
void Game::Render(RenderContext& rc)
{
}
