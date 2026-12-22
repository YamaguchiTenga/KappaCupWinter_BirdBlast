#pragma once

class Player;

// AI制作：時間で落ちてくる岩（ギミック）。
// 「待つ → 上に岩が現れて揺れる（予告） → 岩が落ちる → 着地 → 待つ」をくり返す。
// 予告では、落ちる場所の地面に砂がぱらぱら落ちる（地面に印は出さない。坂だと印が地面にめりこんで不自然なため）。着地のとき真下にいるとダメージ。
// 時間は世界の時間で進むので、SPEED中は予告も落下もゆっくりになり、見切りやすくなる。
// Stageが生成・削除する。
class FallingRock : public IGameObject
{
public:
    // groundPosition：岩が落ちる地面の位置。startDelay：最初に待つ時間（ずらして同時に落ちないようにする）。
    void Initialize(const Vector3& groundPosition, float startDelay);

    void Update() override;
    void Render(RenderContext& rc) override;

private:
    enum class State
    {
        Waiting,   // 待つ：何も出さない
        Warning,   // 予告：上に岩が現れて揺れ、地面に砂ぼこりが出る
        Falling,   // 落下：岩が上から落ちてくる
        Landed,    // 着地：煙を出し、真下のプレイヤーにダメージ。少し残ってから消える
    };

    void ChangeState(State next);
    // 着地した瞬間に、真下にいるプレイヤーにダメージを与える。
    void HitPlayerIfBelow();

    ModelRender m_rockRender;      // 岩（Quaternius Stylized Nature MegaKit の Rock_Medium_1）

    Vector3 m_groundPosition = Vector3::Zero;
    // 岩の今の高さ（地面から）。
    float m_height = 0.0f;
    float m_fallSpeed = 0.0f;
    State m_state = State::Waiting;
    float m_stateTime = 0.0f;
    // 最初だけ使う待ち時間。
    float m_waitDuration = 0.0f;
    // 岩の向き（落ちるたびに変える）。
    float m_rotationDegrees = 0.0f;
    // 予告の砂ぼこりを次に出すまでの時間。
    float m_dustTimer = 0.0f;

    Player* m_player = nullptr;
};
