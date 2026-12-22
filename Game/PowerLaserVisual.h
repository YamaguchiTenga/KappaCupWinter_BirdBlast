#pragma once

// AI実装：パワーレーザーの見た目専用。照射時間・攻撃判定・ダメージは扱わない。
class PowerLaserVisual : public IGameObject
{
public:
    // 見た目のモデルとシェーダーを初期化する。生成後にエンジンから呼ばれる。
    bool Start() override;
    // 表示中だけ演出時間やカメラ位置、モデルの太さを更新する。
    void Update() override;
    // 表示フラグに応じて、見た目のモデルを描画する。
    void Render(RenderContext& rc) override;

    // PowerLaserBulletから発射位置と向きを受け取り、通常の太さで表示を始める。
    void Show(const Vector3& position, const Quaternion& rotation);
    // 終了演出で使う太さの割合を受け取る。1なら通常、0なら幅がなくなる。
    void SetWidthRatio(float ratio);
    // 表示を止める。オブジェクト自体を削除する処理ではない。
    void Hide();

private:
    //C++からGPUへ渡すデータ。専用シェーダーのBeamCbと順番・型をそろえる。
    //C++側の名前とHLSL側の名前は違ってもメモリ上の並びが合えば対応する
    struct BeamVisualParameters
    {
        // シェーダー側のfloat4 elapsedTimeに対応。xが経過秒数、y・z・wは現在未使用。
        Vector4 animation{ 0.0f, 0.0f, 0.0f, 0.0f };
        // カメラのワールド座標。シェーダーではxyzを使い、見る角度による明るさを求める。
        Vector4 eyePosition{ 0.0f, 0.0f, 0.0f, 1.0f };
    };
    // 初期化時にアドレスを渡し、その後も参照されるのでメンバとして生存させておく。
    BeamVisualParameters m_visualParameters;
    // レーザーの形を描画するモデル。攻撃判定はPowerLaserBulletが別に管理する。
    ModelRender m_modelRender;
    // Showで受け取った表示位置。
    Vector3 m_position = Vector3::Zero;
    // Showで受け取ったレーザーの向き。
    Quaternion m_rotation = Quaternion::Identity;
    // 通常時の太さの倍率。X・Yへ掛け、前方の長さであるZには掛けない。
    static constexpr float BeamWidthScale = 3.0f;
    // 現在の太さの割合。終了時にPowerLaserBulletから小さい値が渡される。
    float m_widthRatio = 1.0f;
    // 表示中かどうか。初期状態では隠しておき、発射時にShowで表示する。
    bool m_isVisible = false;
};
