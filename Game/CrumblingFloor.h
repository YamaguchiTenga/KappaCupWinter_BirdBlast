#pragma once
#include <memory>

class Player;

// 乗ると揺れはじめ、少したつと崩れて落ちるレンガのブロック。しばらくすると元の場所に戻る。
// 時間は敵と同じ「世界の時間」で進むので、SPEED中は揺れ・落下・復活がすべてゆっくりになる。
// → SPEEDを使えば、普段は間に合わない長い崩れる道も渡りきれる。
// Stageが生成・削除する。
class CrumblingFloor : public IGameObject
{
public:
    // 置く場所を決めて、モデルと当たり判定を作る。NewGOの直後に1回だけ呼ぶ。
    // topCenter：床の上面の中心（プレイヤーが立つ面）。
    void Initialize(const Vector3& topCenter);

    void Update() override;
    void Render(RenderContext& rc) override;

private:
    // 床の状態。待機 → 揺れ → 落下 → 復活待ち → 待機 …… をくり返す。
    enum class State
    {
        Idle,       // 待機：プレイヤーが乗るのを待つ
        Shaking,    // 揺れ：乗られてから崩れるまで。タイマーを進め、だんだん強く震わせる
        Falling,    // 落下：当たり判定を消し、見た目だけ下へ落とす
        Waiting,    // 復活待ち：見えない状態で時間を待ち、元の場所に戻す
    };

    // 状態ごとの処理。deltaTimeはSPEEDで遅くなった「世界の時間」。
    void UpdateIdle();
    void UpdateShaking(float deltaTime);
    void UpdateFalling(float deltaTime);
    void UpdateWaiting(float deltaTime);

    // プレイヤーがこの床の上に立っているか。
    bool IsPlayerStandingOn() const;
    // 床があった場所にプレイヤーが重なっているか（重なっている間は復活させない）。
    bool IsPlayerInsideSpace() const;

    // 当たり判定を作る／消す。
    void CreateCollision();
    void RemoveCollision();
    // 見た目のモデルを、上面の中心がpositionになる位置へ動かす。
    void MoveModel(const Vector3& position);

    // 見た目（レンガを積んだ立方体。Assets/modelData/Floor/Gimmick/Tools/build_brick_block.py で作る）。
    ModelRender m_modelRender;
    // 当たり判定の形を読み込むためだけのモデル。描画はしない。
    ModelRender m_collisionModel;
    // プレイヤーが乗れる当たり判定。落下中と復活待ちの間は消しておく。
    std::unique_ptr<PhysicsStaticObject> m_physicsStaticObject;

    // 上面の中心（元の位置）。復活するとここに戻る。
    Vector3 m_homePosition = Vector3::Zero;
    // 落下中の今の位置と、落ちる速さ（下向きが正）。
    Vector3 m_fallPosition = Vector3::Zero;
    float m_fallSpeed = 0.0f;

    State m_state = State::Idle;
    // 今の状態になってからの経過時間（世界の時間）。
    float m_stateTime = 0.0f;
    // 床の上にいるプレイヤー。最初のUpdateで探す。
    Player* m_player = nullptr;
};
