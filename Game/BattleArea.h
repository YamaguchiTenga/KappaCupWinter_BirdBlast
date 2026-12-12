#pragma once
#include <memory>
#include "EnemySpawner.h"

class BattleArea
{
public:
    void Update(const Vector3& playerPosition, EnemyManager& enemyManager, float deltaTime);

    //曲がる道と高低差に合わせ、X・Y・Zの範囲で戦闘を開始する。
    void Initialize(const Vector3& entryCenter, const Vector3& entryHalfSize,
        const Vector3& gatePosition, float gateWidth, float gateRotationYDegrees,
        const std::vector<EnemySpawn>& spawns, const BattleArea* prerequisite = nullptr, bool hasGate = true);
    void Render(RenderContext& rc);

    bool BeginBattle();
    void CompleteBattle();

    bool IsBattleActive() const 
    {
        return m_isBattleActive;
    }
    bool IsCleared() const 
    {
        return m_isCleared; 
    }

private:
    void InitializeGate(const Vector3& position, float width, float height, float rotationYDegrees);
    bool m_hasGate = true;
    Vector3 m_entryCenter = Vector3::Zero;
    Vector3 m_entryHalfSize = Vector3::Zero;
    std::vector<EnemySpawn> m_spawns;
    const BattleArea* m_prerequisite = nullptr;
    EnemySpawner m_enemySpawner;
    ModelRender m_gateRender;
    ModelRender m_barrierRender;
    std::unique_ptr<PhysicsStaticObject> m_gateCollision;
    bool m_isBattleActive = false;
    bool m_isCleared = false;
};
