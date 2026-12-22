#pragma once

class Stage;

// AI制作：タイトルとリザルトの背景。本物のステージを読み込み、カメラを動かして映す。
// 敵やプレイヤーは出さない（Stageは、プレイヤーがいないときは見た目を出すだけになる）。
class StageBackdrop : public IGameObject
{
public:
    // カメラの動かし方。
    enum class Mode
    {
        FlyThrough,   // タイトル：ステージの前半の上を、決めた道のりで飛ぶ（最後まで来たら最初に戻る）
        Orbit         // リザルト：ゴール（空の庭）の上をゆっくり回る
    };

    ~StageBackdrop();
    bool Start() override;
    void Update() override;

    // NewGOの直後に呼ぶ。呼ばなければFlyThrough。
    void SetMode(Mode mode) { m_mode = mode; }
    // 飛ぶ道のりの最後と最初で、画面を暗くする量（0〜1）。最後から最初へ戻るつなぎ目を隠すのに使う。
    float GetLoopFade() const;

private:
    void UpdateFlyThrough();
    void UpdateOrbit();

    Stage* m_stage = nullptr;
    Mode m_mode = Mode::FlyThrough;
    // 背景を出し始めてからの時間（秒）。
    float m_time = 0.0f;
};
