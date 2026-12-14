#pragma once
#include "UIBase.h"

class Player;

//画面の右下に、いま持っている武器を大きなメダルで出す。
//武器を持ち替えた瞬間は、メダルを少し大きくしてから元の大きさに戻し、変わったことを分かりやすくする。
//m_position には、メダルの中心を入れる（GameUIが決める）。
class WeaponUI : public UIBase
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

private:
    static const int WeaponCount = 4; // 0:レーザー 1:ボム 2:風 3:剣

    Player* m_player = nullptr;
    int m_selectedWeaponIndex = 0;
    float m_popTimer = 0.0f; // 持ち替えてからの経過時間。大きさの演出に使う。

    SpriteRender m_medalRender[WeaponCount];
};
