#pragma once

class Player;

// AI制作：強い風が吹く範囲（ギミック）。
// 「静か → 吹く前の予兆 → 吹く → 静か」をくり返す。吹いている間、範囲に入ったプレイヤーを一定の向きに押す。
// 風の強さは「世界の時間の速さ」に合わせるので、SPEED中は弱くなる（敵がスローになるのと同じ）。
// Stageが生成・削除する。
class WindZone : public IGameObject
{
public:
    // center：範囲の中心。halfSize：範囲の半分の大きさ（x, y, z）。範囲は軸にそろった箱。
    // direction：吹く向き（水平。長さは1にそろえる）。strength：1秒あたりにプレイヤーを押す距離。
    // phase：最初の状態の経過時間（ずらすと、複数の風が同時に吹かない）。
    void Initialize(const Vector3& center, const Vector3& halfSize, const Vector3& direction, float strength, float phase);

    void Update() override;

private:
    // 風の状態。静か → 予兆 → 吹く → 静か …… をくり返す。
    enum class State
    {
        Calm,      // 静か：押さない
        Warning,   // 予兆：少しだけ砂ぼこりを出して、もうすぐ吹くことを知らせる。まだ押さない
        Blowing,   // 吹く：範囲の中のプレイヤーを押す。吹きはじめと終わりは強さをなめらかに変える
    };

    // プレイヤーが範囲の中にいるか。
    bool IsPlayerInside() const;
    // 範囲の中のランダムな位置に、風の砂ぼこりを出す。
    void SpawnDust(float scale);
    // 今の強さ（0〜1）。吹いている間だけ0より大きい。
    float GetPower() const;

    Vector3 m_center = Vector3::Zero;
    Vector3 m_halfSize = Vector3::One;
    Vector3 m_direction = Vector3(1.0f, 0.0f, 0.0f);
    float m_strength = 0.0f;

    State m_state = State::Calm;
    // 今の状態になってからの経過時間（世界の時間）。
    float m_stateTime = 0.0f;
    // 次の砂ぼこりを出すまでの時間。
    float m_dustTimer = 0.0f;
    // 砂ぼこりの位置を決める乱数の種。
    unsigned int m_randomSeed = 12345;

    Player* m_player = nullptr;
};
