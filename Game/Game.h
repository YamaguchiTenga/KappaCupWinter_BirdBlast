#pragma once

#include "Level3DRender/LevelRender.h"
#include "SoundManager.h"
#include "EffectManager.h"

class Player;
class GameCamera;
class Stage;
class Enemy;
class Bullet;
class BulletManager;
class EnemyManager;
class GameUI;
class GoalItem;
class AreaWarp;

class Game : public IGameObject
{
public:
	Game() {}
	~Game();
	bool Start();
	void Update();
	void Render(RenderContext& rc);

	void UpdateWeaponWheel();
private:
    // 森と丘ではBGM1、トンネルで荒野へ移った後はBGM2を指定する。
    void UpdateStageBGM();

	// ステージを残して停止し、その上に結果画面を表示する。
	void OpenResult(bool isCleared);

	Player* m_player;
	GameCamera* m_gameCamera;
	Stage* m_stage;
	Enemy* m_enemy;
	Bullet* m_bullet;
	BulletManager* m_bulletManager;
	EnemyManager* m_enemyManager;
	GameUI* m_gameUI = nullptr;
	GoalItem* m_goalItem = nullptr;
	AreaWarp* m_areaWarp = nullptr; // ステージ間の暗転を管理する。
	SoundManager m_soundManager;
	EffectManager m_effectManager;

	ModelRender m_modelRender;

	// 前回、武器選択を開いていたか。閉じた瞬間の確定と、開閉の入力判定に使う。
	bool m_wasSelectingWeapon = false;
	// ゴールかゲームオーバーで、リザルトへ移り始めたか。移っている間は、判定を繰り返さない。
	bool m_isLeaving = false;
};

