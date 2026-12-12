#pragma once
#include "UIBase.h"

class Player;

//画面の左下に出すHP表示。赤い宝石の飾りから、丸い赤いバーが右へ伸びる。
//ダメージを受けると、減った分がしばらく薄い色で残ってから縮む（どれだけ減ったか分かるように）。
//HPが少ないときは、赤いバーがゆっくり点滅する。
class PlayerHpUI : public UIBase
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

private:
    const Player* m_player = nullptr;
    SpriteRender m_gemRender;        // 左端の宝石の飾り。
    SpriteRender m_trackRender;      // バーの減った部分（濃い木の色）。
    SpriteRender m_trailRender;      // ダメージで減った分を、しばらく残して見せる薄い色のバー。
    SpriteRender m_fillRender;       // 残りHPを示す赤いバー。
    FontRender m_hpText;

    float m_trailRatio = 1.0f;       // 薄い色のバーの長さ（0〜1）。
    float m_trailWaitTimer = 0.0f;   // ダメージを受けてから、薄い色のバーが縮み始めるまでの残り時間。
    float m_time = 0.0f;             // 点滅に使う経過時間。
};
