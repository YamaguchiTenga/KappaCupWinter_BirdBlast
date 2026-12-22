#pragma once
#include "Bullet.h"

// 敵ごとの弾モデルを表示する。命中・威力・寿命の処理はBulletを使う。
class EnemyBullet : public Bullet
{
public:
    enum class Appearance
    {
        MushroomSpore,
        BatSoundWave,
        GoblinArrow,
    };

    // BulletManagerが生成直後に設定し、Start内のConfigureでモデルを選ぶ。
    void SetAppearance(Appearance appearance)
    {
        m_appearance = appearance;
    }

    void Fire(const Vector3& position, const Vector3& moveSpeed, BulletTeam team) override;

protected:
    void Configure() override;
    void Move(float deltaTime) override;

private:
    Appearance m_appearance = Appearance::MushroomSpore;
    float m_spinAngle = 0.0f; // 胞子の見た目を回す角度。飛ぶ方向や当たり判定には使わない。
};
