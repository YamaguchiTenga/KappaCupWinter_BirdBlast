#include "stdafx.h"
#include "BattleArea.h"
#include <cmath>

void BattleArea::Initialize(
    const Vector3& entryCenter,
    const Vector3& entryHalfSize,
    const Vector3& gatePosition,
    float gateWidth,
    float gateRotationYDegrees,
    const std::vector<EnemySpawn>& spawns,
    const BattleArea* prerequisite,
    bool hasGate)
{
    // プレイヤーが入ったら戦闘を開始する範囲。
    // 中心から各軸方向へentryHalfSize以内なら、範囲内と判断する。
    m_entryCenter = entryCenter;
    m_entryHalfSize = entryHalfSize;

    // 戦闘開始時に出す敵の一覧。
    m_spawns = spawns;

    // この区間を開始する前に、クリアが必要な別の区間への参照。
    m_prerequisite = prerequisite;

    // この戦闘で通路を塞ぐ壁を使うか。
    m_hasGate = hasGate;

    if (m_hasGate)
    {
        // 壁の表示上の高さ。壁モデルの拡大率を求めるために使う。
        const float gateHeight = 750.0f;

        InitializeGate(
            gatePosition,
            gateWidth,
            gateHeight,
            gateRotationYDegrees);
    }
}

void BattleArea::InitializeGate(const Vector3& position, float width, float height, float rotationYDegrees)
{
    //柵と半透明の壁を、谷道の幅・高さ・向きに合わせる。
    // 壁モデルの元の幅448・高さ214を基準にする。
    Quaternion rotation;
    rotation.SetRotationDegY(rotationYDegrees);
    const Vector3 scale(width / 448.0f, height / 214.0f, 1.0f);
    m_gateRender.Init("Assets/modelData/Floor/Forest/ForestGate.tkm", nullptr, 0, enModelUpAxisY);
    m_gateRender.SetTRS(position, rotation, scale);
    m_gateRender.Update();
    m_barrierRender.Init("Assets/modelData/Floor/Forest/ForestBarrier.tkm", nullptr, 0, enModelUpAxisY, false);
    m_barrierRender.SetTRS(position, rotation, scale);
    m_barrierRender.Update();
}

void BattleArea::Render(RenderContext& rc)
{

    if (IsBattleActive() && m_hasGate)
    {
        m_gateRender.Draw(rc);
        m_barrierRender.Draw(rc);
    }
}

void BattleArea::Update(const Vector3& playerPosition, EnemyManager& enemyManager, float deltaTime)
{
    m_enemySpawner.Update(enemyManager, deltaTime);

    if (m_isBattleActive && m_enemySpawner.AreAllSpawnedEnemiesDefeated())
    {
        CompleteBattle();
    }

    //エリアの中心からプレイヤーへ向かうベクトル。
    const Vector3 offset = playerPosition - m_entryCenter;

    //各軸の距離が範囲の半分の大きさ以内なら、プレイヤーは範囲内にいる。
    const bool inside =
        std::abs(offset.x) <= m_entryHalfSize.x &&
        std::abs(offset.y) <= m_entryHalfSize.y &&
        std::abs(offset.z) <= m_entryHalfSize.z;

    //範囲内かつ戦闘が開始されたら
    if (inside && BeginBattle())
    {
        //敵を出現される
        m_enemySpawner.BeginSpawn(m_spawns);
    }
}

bool BattleArea::BeginBattle()
{
    //戦闘中やクリア済みの区画ではリターン
    if (m_isBattleActive || m_isCleared || (m_prerequisite != nullptr && !m_prerequisite->IsCleared()))
    {
        return false;
    }

    if (m_hasGate)
    {
        //reset()やBattleAreaの破棄時に自動で削除され、
        //手動でdeleteし忘れることを防ぐ。
        m_gateCollision = std::make_unique<PhysicsStaticObject>();
        //面全体を通れなくする。
        m_gateCollision->CreateFromModel(m_barrierRender.GetModel(), m_barrierRender.GetModel().GetWorldMatrix());
    }
    m_isBattleActive = true;
    return true;
}

//戦闘を完了させる
void BattleArea::CompleteBattle()
{
    //戦闘中なら
    if (m_isBattleActive)
    {
        //std::unique_ptrなのでreset()を呼ぶ
        //当たり判定を消す
        m_gateCollision.reset();
        //戦闘をfalseに
        m_isBattleActive = false;
        //クリアかをtrueに
        m_isCleared = true;
    }
}
