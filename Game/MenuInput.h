#pragma once

// タイトルとリザルトのメニューで使う、上下の選択の入力。
// 十字キーと左スティックのどちらでも動かせる。スティックは倒した瞬間に1つだけ動く（倒しっぱなしで連続しない）。
class MenuInput
{
public:
    // 毎フレーム1回呼ぶ。戻り値：上なら-1、下なら+1、動かしていなければ0。
    int UpdateMove()
    {
        int move = 0;
        if (g_pad[0]->IsTrigger(enButtonUp)) move = -1;
        if (g_pad[0]->IsTrigger(enButtonDown)) move = 1;
        // スティック：一度戻す（0.3より小さくする）まで、次の入力を受け付けない。
        const float stickY = g_pad[0]->GetLStickYF();
        if (!m_isStickHeld)
        {
            if (stickY > 0.6f) { move = -1; m_isStickHeld = true; }
            else if (stickY < -0.6f) { move = 1; m_isStickHeld = true; }
        }
        else if (stickY > -0.3f && stickY < 0.3f)
        {
            m_isStickHeld = false;
        }
        return move;
    }

private:
    // スティックを倒したままか。
    bool m_isStickHeld = false;
};
