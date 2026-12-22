#pragma once
#include "Bullet.h"

class PlantBullet : public Bullet
{
public:
    // 再利用するたびに、種の見た目の回転を初期化する。
    void Fire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team) override;

    // 発射速度の計算と、実際の移動で共通して使う重力の強さ。
    static constexpr float Gravity = 3000.0f;

protected:
    //弾の見た目・当たり判定の大きさ・寿命を設定する。
    //子クラスで弾の種類ごとの設定を行う。
    void Configure() override;
    void Move(float deltaTime) override;
    void OnHitStage(const Vector3& hitPosition) override;
    void OnHitPlayer() override;

private:
    void CreateSporeArea();
    float m_spinAngle = 0.0f; // 飛行中の種を回す角度。移動や当たり判定には使わない。
};
