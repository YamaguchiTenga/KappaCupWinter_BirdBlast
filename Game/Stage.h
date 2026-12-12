#pragma once
#include "BattleArea.h"
#include <array>
#include <memory>
#include <vector>

class Player;
class Stage : public IGameObject
{
public:

	Stage();
	~Stage();
	bool Start();
	void Update();
	void SetBattleDependencies(const Player* player, EnemyManager* enemyManager);
	void Render(RenderContext& rc);
	bool AreBattlesCleared() const;

private:
	ModelRender m_modelRender;
	PhysicsStaticObject m_physicsStaticObject;
    std::vector<std::unique_ptr<ModelRender>> m_scenery;
	const Player* m_player = nullptr;
	EnemyManager* m_enemyManager = nullptr;
	SkyCube* sky = nullptr;
	static constexpr int BattleAreaCount = 5;
	std::array<BattleArea, BattleAreaCount> m_battleAreas;
};

