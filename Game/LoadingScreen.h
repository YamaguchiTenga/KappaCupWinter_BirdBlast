#pragma once
#include "LoadingBirdParade.h"

// AI制作：ロード画面。画面を切り替えるときは、すべてこれを通す（タイトル→ゲーム、ゲーム→リザルトなど）。
//
// このエンジンは、ステージの読み込み中（次の画面のStart）に1フレーム分止まる。
// 止まっている間は画面が更新されないので、先にロード画面を出してから読み込みを始める。
// そうすると、止まっている間もロード画面が表示されたままになる。
//
// 流れ：①前の画面の上で暗くする → ②前の画面を消し、ロード画面を出す → ③次の画面を作る（ここで読み込む）
//       → ④ステージの準備ができたら、ロード画面を消して次の画面を見せる
class LoadingScreen : public IGameObject
{
public:
    // 次に出す画面。
    enum class Next
    {
        Title,
        Game,
        Result
    };

    // ロード画面を始める。
    // previous：前の画面。暗くなったあとでロード画面が消す。すでに自分で消した場合はnullptr。
    // isAlreadyBlack：前の画面が自分で真っ黒にしてから呼ぶときはtrue（すぐにロード画面を出す）。
    static void Begin(Next next, IGameObject* previous, bool isAlreadyBlack);

    bool Start() override;
    void Update() override;
    void Render(RenderContext& rc) override;

private:
    enum class Phase
    {
        FadeIn,     // ①前の画面の上で暗くしている
        Show,       // ②ロード画面を出して、前の画面が消えるのを待っている
        Wait,       // ③次の画面を作り、準備ができるのを待っている
        FadeOut     // ④ロード画面を消している
    };
    // 次の画面を作る。
    void SpawnNext();
    // 次の画面のステージが読み込み終わったか。
    bool IsNextReady() const;
    // 全体の透明度を決める（1で見える、0で消える）。
    void SetAlpha(float alpha);

    Next m_next = Next::Game;
    IGameObject* m_previous = nullptr;
    Phase m_phase = Phase::FadeIn;
    // 今の段階に入ってからの時間（秒）とフレーム数。
    float m_phaseTime = 0.0f;
    int m_phaseFrames = 0;
    // ロード画面が出てからの時間（秒）。メダルを跳ねさせるのに使う。
    float m_time = 0.0f;
    float m_alpha = 0.0f;

    SpriteRender m_background;   // 画面全体の背景（暗くするのもこれで行う）
    SpriteRender m_logo;
    SpriteRender m_nowLoading;
    // ロード画面に並べる武器アイコンの数。配列と初期化・更新の回数をそろえる。
    static constexpr int MedalCount = 4;
    SpriteRender m_medals[MedalCount];
    // 画面を歩いていく鳥たち。
    LoadingBirdParade m_birds;
};
