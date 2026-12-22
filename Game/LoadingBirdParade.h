#pragma once

// AI制作：ロード画面で、プレイヤーの鳥が1羽ずつ、画面の左から右へ歩いていく演出。
// 画面の外まで歩いて行ったら、次の鳥（通常・パワー・スピードのどれかをランダムに選ぶ）が左から出てくる。
// LoadingScreenが持ち、毎フレームUpdateとDrawを呼ぶ。
//
// 鳥の絵は、3Dモデルの歩くアニメーションを横から描いた12コマを、1枚のシートにまとめたもの
// （Assets/UI/Loading/BirdWalk_*.DDS。作り方は Tools/render_walk.py と make_sheets.py）。
// シェーダー（birdSheet.fx）で、そのときのコマだけを切り出して描く。
class LoadingBirdParade
{
public:
    // 鳥の種類。
    enum Kind
    {
        Kind_Normal,
        Kind_Power,   // 赤い鳥
        Kind_Speed,   // 青い鳥。速く歩き、後ろに残像が出る
        Kind_Count
    };

    // 画像を読み込む。LoadingScreen::Startで1回だけ呼ぶ。
    void Init();
    // 鳥を動かす。canSpawnがfalseの間は、次の鳥を出さない（今いる鳥は歩き続ける）。
    void Update(float deltaTime, bool canSpawn);
    // 全体の透明度（0〜1）。ロード画面のフェードに合わせる。
    void SetAlpha(float alpha) { m_alpha = alpha; }
    void Draw(RenderContext& rc);

private:
    // シェーダーへ送る値。birdSheet.fxのSheetParamsと同じ並び（16バイト）。
    struct SheetParams
    {
        float frame = 0.0f;
        float columns = 4.0f;
        float rows = 3.0f;
        float padding = 0.0f;
    };
    // 種類ごとに1つずつ枠を用意する（画面に出るのは、いつも1羽だけ）。
    static constexpr int SlotCount = Kind_Count;
    // スピードの鳥の後ろに出す残像の数。
    static constexpr int GhostCount = 2;
    struct Slot
    {
        Kind kind = Kind_Normal;
        bool isWalking = false;
        float x = 0.0f;          // 画面の横の位置（真ん中が0）
        float y = 0.0f;          // 画面の縦の位置
        float speed = 0.0f;      // 1秒に進む量（ピクセル）
        float animTime = 0.0f;   // 歩くアニメーションの時間（秒）
        SpriteRender body;
        SheetParams bodyParams;
        // 残像（スピードの鳥だけ使う）。
        SpriteRender ghosts[GhostCount];
        SheetParams ghostParams[GhostCount];
    };
    // 種類をランダムに選んで、横の位置startXから歩かせ始める。
    void Spawn(float startX);
    // 枠の絵（本体と残像）を、位置・コマ・透明度に合わせて更新する。
    void UpdateSprites(Slot& slot);

    Slot m_slots[SlotCount];
    // 今歩いている鳥の枠の番号。-1なら誰も歩いていない。
    int m_current = -1;
    float m_alpha = 1.0f;
};
