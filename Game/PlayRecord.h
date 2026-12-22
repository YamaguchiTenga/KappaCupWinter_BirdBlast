#pragma once

// 1回のプレイの記録（クリアタイム・倒した敵の数）。Gameが数え、Resultが表示する。
// GameとResultは別々に作られて消えるので、どちらにも属さない場所に置いておく。
struct PlayRecord
{
    // ステージを遊んだ時間（秒）。演出で止まっている間は数えない。
    float playTime = 0.0f;
    // 倒した敵の数。崖から落とした敵も含める。
    int defeatedCount = 0;
    // ゴールしたか（falseならゲームオーバー）。
    bool isCleared = false;
};

// 記録を取り出す。関数の中のstatic変数なので、プログラムが動いている間ずっと1つだけある。
inline PlayRecord& GetPlayRecord()
{
    static PlayRecord record;
    return record;
}

// ゲームを始めるときに、記録を0に戻す。
inline void ResetPlayRecord()
{
    GetPlayRecord() = PlayRecord();
}
