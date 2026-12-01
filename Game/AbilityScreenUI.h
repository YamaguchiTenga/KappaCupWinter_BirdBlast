#pragma once
#include "UIBase.h"

class Player;

// SPEED・POWER発動中に、ゲーム画面を薄暗くするUI。
class AbilityScreenUI : public UIBase
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

private:
    SpriteRender m_darkenRender;
    Player* m_player = nullptr;
    //元画像の透明度に掛ける倍率。
    float m_darkenOpacity = 0.5f;
    //現在の透明度。発動・解除の途中でも、この値から滑らかに変える
    float m_currentDarkenOpacity = 0.0f;
    //通常の明るさと最大の暗さを切り替える時間
    float m_fadeDuration = 0.3f;
};
