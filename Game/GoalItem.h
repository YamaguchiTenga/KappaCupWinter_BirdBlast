#pragma once
#include "Actor.h"

class Player;
class Stage;

class GoalItem : public Actor
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

    bool IsCollected() const { return m_isCollected; }

private:
    // 見た目の光だけを更新する。取得条件や判定には使わない。
    void UpdateGlow();

    // HLSLのGoalGlowCbと同じ並び。GPUへ16バイト単位で渡す。
    struct GlowParameters
    {
        // x：秒数、y：光の強さ、z：周囲の光の倍率、w：表面から光を広げる距離。
        Vector4 animation{ 0.0f, 0.8f, 1.0f, 2.5f };
        // 輪郭の向きを調べるための、カメラのワールド座標。
        Vector4 eyePosition{ 0.0f, 0.0f, 0.0f, 1.0f };
    };
    GlowParameters m_glowParameters;
    ModelRender m_glowRender; // リンゴの輪郭と、周囲の柔らかい光を重ねる。

    const Player* m_player = nullptr;
    const Stage* m_stage = nullptr;
    bool m_isCollected = false;
};
