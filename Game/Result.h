#pragma once
#include "MenuInput.h"
#include "SoundManager.h"

class StageBackdrop;
class Game;

// AI制作：リザルト画面。通常は終了時のステージを背景として残し、
// クリアタイム・倒した敵の数・ランクを出す。「もう一度」と「タイトルへ」を選べる。
class Result : public IGameObject
{
public:
    ~Result();
    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

    // ゲームオーバーで来たときに、NewGOの直後に呼ぶ。
    void SetGameOver() { m_isGameOver = true; }

    // NewGOの直後に渡す。背景用ステージを読み直さず、このGameを終了まで残す。
    void UseGameBackground(Game* game) { m_backgroundGame = game; }

private:
    enum Item
    {
        Item_Retry,
        Item_ToTitle,
        Item_Count
    };
    enum Rank
    {
        Rank_S,
        Rank_A,
        Rank_B,
        Rank_Count
    };
    // 記録からランクを決める。
    Rank DecideRank() const;
    // 数字を、出てきてからの時間に合わせて0から数え上げて表示する。
    void UpdateNumbers();

    bool m_isGameOver = false;
    StageBackdrop* m_backdrop = nullptr;
    // 背景として停止しているGame。Resultを閉じるとき、一緒に削除する。
    Game* m_backgroundGame = nullptr;
    SpriteRender m_backgroundDarken; // 結果の文字より後ろで、ステージだけを暗くする板。
    SoundManager m_soundManager;
    SpriteRender m_head;          // 「STAGE CLEAR!」か「GAME OVER」
    SpriteRender m_panel;         // 記録を書く板（見出しの文字は画像に入っている）
    SpriteRender m_rank[Rank_Count];
    SpriteRender m_buttonOn[Item_Count];
    SpriteRender m_buttonOff[Item_Count];
    SpriteRender m_hint;
    SpriteRender m_fade;
    FontRender m_timeText;
    FontRender m_countText;
    FontRender m_noRankText;      // ゲームオーバーのときにランクの所へ出す「-」
    MenuInput m_menuInput;
    Rank m_rankResult = Rank_B;
    int m_selected = Item_Retry;
    // 開いてからの時間（秒）。数字の数え上げやランクの出方に使う。
    float m_time = 0.0f;
    // 決定してから暗くなるまでの時間（秒）。負ならまだ決めていない。
    float m_leaveTimer = -1.0f;
};
