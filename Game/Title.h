#pragma once
#include "MenuInput.h"
#include "SoundManager.h"

// AI制作：ステージを読み込まず、背景と鳥の画像アニメーションにロゴとメニューを重ねるタイトル画面。
class Title : public IGameObject
{
public:
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

private:
    // メニューの項目。
    enum Item
    {
        Item_Start,
        Item_Quit,
        Item_Count
    };
    // 選んでいる項目に合わせて、ボタンの見た目を切り替える。
    void UpdateButtons();

    // 鳥の画像シートは4列×3行。描くコマ番号を既存のbirdSheet.fxへ渡す。
    struct BirdSheetParams
    {
        float frame = 0.0f;
        float columns = 4.0f;
        float rows = 3.0f;
        float padding = 0.0f; // シェーダー側と同じ16バイトにそろえる。
    };
    BirdSheetParams m_birdSheetParams;
    SpriteRender m_background;
    SpriteRender m_bird;
    SpriteRender m_logo;
    // ボタンは「選ばれている」「選ばれていない」の2枚を持ち、どちらかを描く。
    SpriteRender m_buttonOn[Item_Count];
    SpriteRender m_buttonOff[Item_Count];
    SpriteRender m_hint;
    // 画面全体を黒くする板（タイトルの表示開始と、ゲーム開始時に使う）。
    SpriteRender m_fade;
    // 効果音を鳴らせるように読み込んでおく（ゲーム中と同じ音）。
    SoundManager m_soundManager;
    MenuInput m_menuInput;
    int m_selected = Item_Start;
    // 「はじめる」を押してから暗くなるまでの時間（秒）。負ならまだ押していない。
    float m_startTimer = -1.0f;
    // 開いてからの時間（秒）。ロゴを少し揺らすのに使う。
    float m_time = 0.0f;
};
