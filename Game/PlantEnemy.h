#pragma once
#include "Enemy.h"

class BulletManager;

// 地面に根付いた植物の敵。発見すると葉を開き、開いた姿で待機する。
class PlantEnemy : public Enemy
{
public:
    ~PlantEnemy() override;
    void Update() override;

    //この敵は弱点があるのでそれぞれの武器の当たり判定を受け取り、
    //当たり判定を調べて、ダメージ、音などを変える
    bool IsHitAttack(CollisionObject* attackCollision) override;
    void TakeDamageFromAttack(
        CollisionObject* attackCollision,
        int damage,
        const Vector3& knockbackDirection) override;
private:
    //植物の胴体用の半径
    float GetBodyCollisionRadius() const override
    {
        return 70.0f;
    }

    //高さ
    float GetBodyCollisionHeight() const override
    {
        return 60.0f;
    }

    //体力
    int GetInitialHp() const override
    {
        return 9;
    }

    void InitializeModel() override;
    Vector3 CalculateMoveVelocity() const override;
    void Attack(float deltaTime) override;
    // 弾の出発点として、最後に更新された頭の座標を返す。
    Vector3 GetFirePosition() const;
    void UpdateAnimation() override;
    void UpdateModelRender(const Vector3& renderPosition, float animationSpeed) override;

    //頭付近にある2本の骨の位置を取得し、
    //当たり判定を置くための仮の位置を更新す。
    void UpdateHeadPosition();

    // 自分とプレイヤーの横方向の距離が、この値以内なら狙える。
    static constexpr float AttackRange = 2000.0f;
    // 狙い始めてから発射するまでの秒数。
    static constexpr float AimTime = 0.7f;
    // 発射に成功してから、再び狙い始めるまでの秒数。
    static constexpr float ShotCooldown = 1.2f;
    // 発射した弾が狙った位置に届くまでの秒数。
    static constexpr float FlightTime = 1.0f;
    // 弾の発射を依頼する相手。初期化時に取得する。
    BulletManager* m_bulletManager = nullptr;
    // 発射時の速度。狙っている間、プレイヤーの位置に合わせて更新する。
    Vector3 m_aimVelocity = Vector3::Zero;
    // プレイヤーの足元から狙う位置までの高さ。
    Vector3 m_targetOffset{ 0.0f, 50.0f, 0.0f };
    // 発射まで狙い続ける残り秒数。
    float m_aimTimeRemaining = 0.0f;
    // 再び狙い始められるまでの残り秒数。
    float m_cooldownRemaining = 0.0f;

    // モデル内で「DEF-eye.L / R」と名付けられている骨の番号。
    // 見た目の目そのものではなく、頭の部分を動かしている骨。
    // 初期化時に番号を取得し、毎フレームその骨を参照するために覚える。
    // -1は、骨の番号をまだ取得できていないことを表す。
    int m_leftEyeBone = -1;
    int m_rightEyeBone = -1;

    //頭の当たり判定を置く位置
    Vector3 m_headPosition = Vector3::Zero;

    // 配列番号と再生する動きの対応。番号の意味をコード上で分かるようにする。
    enum AnimationIndex
    {
        ClosedIdleAnimation,
        OpeningAnimation,
        OpenIdleAnimation,
        AnimationCount
    };
    AnimationClip m_animationClips[AnimationCount];
    // 再生中の動きを覚え、毎フレーム先頭から再生し直さないために使う。
    int m_plantAnimation = ClosedIdleAnimation;
    // 拡大率1のとき、モデルだけを地面の下へ下げる量。
    // 実際に下げる量にはモデルのY方向の拡大率を掛け、埋まる割合を保つ。
    float m_buriedDepth = 55.0f;

    // この植物が生成・破棄する、頭専用の当たり判定。
    CollisionObject* m_headCollision = nullptr;
    //当たり判定の半径
    float m_headCollisionRadius = 100.0f;
};
