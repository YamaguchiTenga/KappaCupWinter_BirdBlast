#pragma once
#include "graphics/effect/Effect.h"

class Player;

// 種の着弾後に残る、胞子の見た目とダメージ判定を管理する。
class SporeArea : public IGameObject
{
public:
    ~SporeArea() override;
    bool Start() override;
    void Update() override;

    // 生成直後、Start()が呼ばれる前に種の着弾位置を受け取る。
    void SetPosition(const Vector3& position)
    {
        m_position = position;
    }

private:
    // 見た目と判定を止め、このエリアの破棄を依頼する。
    void Finish();

    Vector3 m_position = Vector3::Zero;
    // 着弾位置を中心に、プレイヤーにダメージを与える範囲の半径。
    float m_radius = 180.0f;
    // 範囲内にいるときに与えるダメージ。無敵時間中はPlayer側が受け付けない。
    int m_damage = 10;
    // 胞子が残る秒数。モヤの素材の再生時間である3秒に合わせる。
    float m_timeRemaining = 3.0f;
    Player* m_player = nullptr;
    CollisionObject* m_damageCollision = nullptr;

    // エリア自身が再生・停止するため、独立して自動削除されるEmitterは使わない。
    nsK2EngineLow::Effect m_mistEffect;
    bool m_isMistPlaying = false;
};
