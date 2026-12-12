#pragma once
#include "BattleArea.h"
#include <array>
#include <memory>
#include <vector>

class Player;

// StageがGameへ渡す注目演出の依頼。2つともステージ内の実際の座標。
struct CameraFocusRequest
{
    Vector3 cameraPosition;
    Vector3 targetPosition;
};
class Stage : public IGameObject
{
public:
    Stage();
    ~Stage();
    bool Start();
    void Update();
    void SetBattleDependencies(Player* player, EnemyManager* enemyManager);
    void Render(RenderContext& rc);
    bool AreBattlesCleared() const;
    // 未処理の演出依頼を1件取り出す。取り出した依頼は一覧から消し、繰り返し再生しない。
    bool TakeClearFocusRequest(CameraFocusRequest& request);
    const Vector3& GetGoalPosition() const { return m_goalPosition; }

private:
    void InitializeBattles();
    void UpdateFallRecovery();
    // 橋の下の谷へ落ちたかを、谷の範囲と高さで調べる。
    bool IsFallenIntoGorge(const Vector3& position) const;
    static constexpr int MainBattleAreaCount = 3;
    static constexpr int BattleAreaCount = 8;
    // 主ルートの進行に沿って並べた、落下復帰地点の数。
    static constexpr int ReturnPointCount = 10;
    ModelRender m_modelRender;
    PhysicsStaticObject m_physicsStaticObject;
    std::vector<std::unique_ptr<ModelRender>> m_scenery;
    Player* m_player = nullptr;
    EnemyManager* m_enemyManager = nullptr;
    SkyCube* sky = nullptr;
    std::array<BattleArea, BattleAreaCount> m_battleAreas;
    // 主ルートの各壁が開いたとき、どこから何を見るかを指定する。
    std::array<CameraFocusRequest, MainBattleAreaCount> m_clearFocusSettings;
    // 全滅した順にためる演出依頼。複数の戦闘が同時に終わっても、1件ずつ見せる。
    std::vector<CameraFocusRequest> m_clearFocusRequests;
    std::array<Vector3, ReturnPointCount> m_returnPoints;
    int m_returnPointIndex = 0;
    Vector3 m_goalPosition{ 2400.0f, 600.0f, 25500.0f };
};
