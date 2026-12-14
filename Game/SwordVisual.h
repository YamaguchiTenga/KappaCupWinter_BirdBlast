#pragma once
#include "Weapon.h"

// AI制作：剣の表示と攻撃・命中の見た目専用。攻撃判定はSwordWeaponが持つ。
class SwordVisual : public IGameObject
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;
    void Show(const Vector3& position, const Vector3& direction, bool isPower);
    void Hide();
    void ShowAttack(const Vector3& position, const Vector3& direction, const WeaponAnimationState& state);
    void PlayHit(const Vector3& position, bool isPower);
private:
    struct HitSpark
    {
        ModelRender render;
        Vector4 parameters{ 0.0f, 0.0f, 4.0f, 0.0f };
        Vector3 position = Vector3::Zero;
        float age = 0.0f;
        bool active = false;
    };
    ModelRender m_modelRender;
    Vector3 m_position = Vector3::Zero;
    Quaternion m_rotation = Quaternion::Identity;
    float m_scale = 1.0f;
    bool m_isVisible = false;
    // 0:横薙ぎ、1:縦回転、2:突進の刃、3:突進の風と開始時の衝撃。
    ModelRender m_attackRenders[4];
    Vector4 m_attackParameters[4]; // x:攻撃秒数 y:濃さ z:見た目の種類 w:POWERか。
    Vector3 m_attackPosition = Vector3::Zero;
    Vector3 m_attackDirection = Vector3::AxisZ;
    WeaponAnimationState m_attackState;
    HitSpark m_hitSparks[8]; // 複数の敵へ当たった場合も、使い回す数を固定する。
    int m_nextHitSpark = 0;
};
