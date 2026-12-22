#pragma once

class Stage;
class GameCamera;

// AI制作：エリアのあいだのワープ演出。ロード画面は挟まず、暗転と演出だけでつなぐ。
// 流れ：暗くなる（ほかは止める） → 真っ暗なあいだに移動・空の入れかえ・カメラ合わせ → 明るくなる → エリア名を出す
// 例：風見の丘の木のトンネルに入る → 荒野の谷に出る。ボスの部屋へ入るときも、同じ仕組みを使う予定。
// Gameが作り、毎フレームTickを呼ぶ（Gameはポーズ中も動くので、ほかを止めていても演出は進む）。
class AreaWarp : public IGameObject
{
public:
    // 使うものを渡す。NewGOの直後に1回だけ呼ぶ。
    void Init(Stage* stage, GameCamera* camera);
    // 演出を始める。すでに演出中なら何もしない。
    void Begin();
    // 演出を進める。Gameが毎フレーム呼ぶ。
    void Tick(float deltaTime);
    // 演出中か。
    bool IsPlaying() const { return m_phase != Phase::Idle; }
    // ほかのもの（プレイヤー・敵など）を止めておく間か。暗くなっていく間だけ止める。
    // 真っ暗になってからは止めない（新しい空などのStartを動かすため。真っ暗なので動いても見えない）。
    bool IsPausingGame() const { return m_phase == Phase::FadeOut; }

    void Render(RenderContext& rc) override;

private:
    enum class Phase
    {
        Idle,      // 何もしていない
        FadeOut,   // 暗くなっていく
        Hold,      // 真っ暗。最初のフレームで移動などをまとめて行う
        FadeIn,    // 明るくなっていく
        ShowName,  // エリア名を出して、消す（このときはもう遊べる）
    };
    void ChangePhase(Phase next);
    // 画面全体の黒の濃さ（0〜1）を決める。
    void SetFadeAlpha(float alpha);

    SpriteRender m_fade;       // 画面全体を覆う黒い板
    SpriteRender m_areaName;   // エリア名の文字（「荒野の谷」）
    Stage* m_stage = nullptr;
    GameCamera* m_camera = nullptr;
    Phase m_phase = Phase::Idle;
    // 今の段階になってからの時間（本当の時間。SPEEDの影響は受けない）。
    float m_time = 0.0f;
    float m_fadeAlpha = 0.0f;
    float m_nameAlpha = 0.0f;
};
