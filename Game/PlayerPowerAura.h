#pragma once

class Player;

// AI制作・実装：POWER中、鳥の体から赤い光がにじむ見た目。攻撃判定や能力の性能は扱わない。
class PlayerPowerAura : public IGameObject
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

private:
    // HLSLと同じ並び。各Vector4はGPUへ送る16バイト分のデータ。
    struct ShaderParameters
    {
        // x：経過秒数、y：全体の濃さ、z：骨で変形した面を外へ広げる距離、w：0なら体、1なら外側の光。
        Vector4 animation{ 0.0f, 0.0f, 0.0f, 0.0f };
        Vector4 eyePosition{ 0.0f, 0.0f, 0.0f, 1.0f }; // 輪郭の向きを調べるためのカメラ位置。
    };
    ShaderParameters m_surfaceParameters;
    ShaderParameters m_glowParameters;
    Skeleton m_skeleton;         // 今描画している鳥の骨の姿勢を写す。残像と違い毎フレーム更新する。
    ModelRender m_surfaceRender; // 元の色や模様が見える、体表の薄い赤。
    ModelRender m_glowRender;    // 体表より少し外へ広げ、ふちからにじませる光。
    const Player* m_player = nullptr; // 能力と姿勢を参照する。生成・破棄はPlayerが行う。
    float m_elapsedTime = 0.0f;       // 光の脈動を進める秒数。完全に消えたら0へ戻す。
    float m_opacity = 0.0f;           // 発動・解除時に0〜1で変える、オーラ全体の濃さ。
};
