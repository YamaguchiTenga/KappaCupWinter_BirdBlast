#pragma once

// AI制作：通常レーザーの見た目専用。命中判定・ダメージ・弾速は扱わない。
// LaserBulletがメンバとして所持し、発射・更新・描画を呼ぶ。
class LaserShotVisual
{
public:
    void Initialize();
    void Fire(const Vector3& position, const Vector3& velocity);
    void Update(float deltaTime, const Vector3& position, bool isBulletActive);
    void Draw(RenderContext& rc, bool isBulletActive);

private:
    void InitializeModel(ModelRender& model, const char* path);
    // HLSLの追加定数バッファと順序をそろえ、モデルが参照する間は保持する。
    struct VisualParameters
    {
        Vector4 timeAndDuration{ 1.0f, 0.16f, 0.0f, 0.0f };
        Vector4 eyePosition{ 0.0f, 0.0f, 0.0f, 1.0f };
    };
    VisualParameters m_parameters;
    ModelRender m_bulletRender;
    ModelRender m_muzzleRender;
    // 輪は発射した場所に残し、飛ぶ弾の位置とは分ける。
    Vector3 m_muzzlePosition = Vector3::Zero;
    Quaternion m_rotation = Quaternion::Identity;
    float m_elapsed = 1.0f;
    static constexpr float MuzzleDuration = 0.16f;
};
