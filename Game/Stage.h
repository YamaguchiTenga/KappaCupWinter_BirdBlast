#pragma once
#include "BattleArea.h"
#include <array>
#include <memory>
#include <vector>

class Player;
class CrumblingFloor;
class WindZone;
class FallingRock;

// ステージの見た目の1タイルの範囲（X・Zの最小と最大）。カメラから遠いタイルを描かないために使う。
struct TileBounds
{
    float minX, maxX, minZ, maxZ;
};

// StageがGameへ渡す注目演出の依頼。2つともステージ内の実際の座標。
struct CameraFocusRequest
{
    Vector3 cameraPosition;
    Vector3 targetPosition;
};

// AI制作：ステージ「巨大な森 → 風見の丘」。
// 小さな鳥が、エサを求めて巨大な森を抜け、その先の風見の丘を越えて、空の庭（ゴール）を目指す。
// 前半の森：1 草むらの小道 → 2 倒木の橋 → 3 根っこの広場（戦闘1）→ 4 キノコの段々 → 5 岩の飛び石
//           → 6 大樹の根元（戦闘2）→ 7 森の出口
// 後半の風見の丘（前のステージをそのまま、奥へずらして置く）：岩の谷間 → 森の谷と小川 → 段々の坂
//           → 村の広場（戦闘3）→ 裏通りと屋根の上 → 谷の橋 → 崖の尾根道 → 遺跡の回廊（戦闘4）
//           → 見張り塔 → 岩の柱渡り → 空の庭（戦闘5・ゴール）
class Stage : public IGameObject
{
public:
    Stage();
    ~Stage();
    bool Start();
    void Update();
    void SetBattleDependencies(Player* player, EnemyManager* enemyManager);
    void Render(RenderContext& rc);
    bool AreBattlesCleared() const;
    // AI制作：木のトンネル（風見の丘の終わり）の入口の範囲に、プレイヤーが入ったか。まだワープしていないときだけtrue。
    bool IsPlayerInWarpTunnel() const;
    // 荒野の谷へ移ったか。Gameが森・丘のBGM1と、谷のBGM2を選ぶために使う。
    bool IsCanyonStage() const;
    // AI制作：荒野の谷へ移す（プレイヤーの移動・落ちたときの戻る地点・空の入れかえ）。画面が真っ暗なときにAreaWarpが呼ぶ。
    void WarpToCanyon();
    // 未処理の演出依頼を1件取り出す。取り出した依頼は一覧から消し、繰り返し再生しない。
    bool TakeClearFocusRequest(CameraFocusRequest& request);
    const Vector3& GetGoalPosition() const { return m_goalPosition; }

private:
    // 風見の丘の見た目の1タイル。モデルと、カメラからの距離を調べるための範囲（X・Z）。
    struct Tile
    {
        std::unique_ptr<ModelRender> model;
        TileBounds bounds{ 0.0f, 0.0f, 0.0f, 0.0f };
    };
    // pathFormatの%dに0からcount-1を入れたファイルを読み込み、tilesに加える。
    void LoadTiles(const char* pathFormat, const TileBounds* bounds, int count, std::vector<Tile>& tiles);
    // カメラから近いタイルだけ描く。
    void DrawTiles(RenderContext& rc, std::vector<Tile>& tiles);
    void InitializeBattles();
    // 12/18：戦闘を1つ作る。Max で置いた目印（StageLevel）があれば、範囲・壁・敵をそれで入れかえる。
    void InitializeBattleArea(int index, const Vector3& entryCenter, const Vector3& entryHalfSize,
        const Vector3& gatePosition, float gateWidth, float gateRotationYDegrees,
        const std::vector<EnemySpawn>& spawns, const BattleArea* prerequisite, bool hasGate);
    void UpdateFallRecovery();
    // くぼ地・谷・小川に落ちたかを調べる。
    bool IsFallenIntoZone(const Vector3& position) const;

    // 森のエリアの数（見た目と当たり判定のモデルの数）。
    static constexpr int ForestAreaCount = 7;
public:
    // 12/17：森の1〜4エリアを奥へずらす量。5・6エリアを外して、4エリア目を7エリア目へじかにつなぐ。
    // （4エリア目の終わり z=16500 → 7エリア目の始まり z=20500）。PlayerのスタートやタイトルのStageBackdropでも使う。
    static constexpr float ForestShiftZ = 4000.0f;
private:
    // 森のエリア（0始まりの番号）を使うか。4・5番（森5・森6）は外した。
    static constexpr bool IsForestAreaUsed(int index) { return index != 4 && index != 5; }
    // 森のエリアを置く位置。1〜4エリア（0〜3番）は奥へずらし、7エリア目はそのまま。
    static Vector3 ForestAreaOffset(int index) { return index < 4 ? Vector3(0.0f, 0.0f, ForestShiftZ) : Vector3::Zero; }
    // 風見の丘のタイルの数。build_stage3.pyが書き出したファイルの数と同じにする。
    static constexpr int SkyHillTileCount = 28;
    // 壁で道をふさぐ主ルートの戦闘の数。配列の先頭から、この数だけが主ルート（森2つ＋風見の丘3つ）。
    static constexpr int MainBattleAreaCount = 5;
    // 寄り道（壁なし）を含めた戦闘の数。
    static constexpr int BattleAreaCount = 22;   // 19番：荒野の谷のゴブリンの拠点（12/16 追加）
    // 落下時に戻る地点の数。
    // 落下時に戻る地点の数。森と風見の丘（29）＋崩れる道の谷（13。CanyonLayout::ReturnPointCount）。あいだに崖登りの2つ。
    static constexpr int ReturnPointCount = 29 + 2 + 13;

    // 森のエリアごとの見た目（カメラに映らないエリアは、モデルごと描画が省かれる）。
    std::array<ModelRender, ForestAreaCount> m_areaRenders;
    // 風見の丘の地形と、建物・段・橋。
    ModelRender m_skyHillTerrainRender;
    ModelRender m_skyHillModelRender;
    // 風見の丘の木や草花のタイル。
    std::vector<Tile> m_skyHillTiles;
    // 当たり判定。森のエリアごと（ForestAreaCount個）＋風見の丘（1個）＋崩れる道の谷（1個）。
    std::array<PhysicsStaticObject, ForestAreaCount + 4> m_physicsStaticObjects;
    // 崖登り（風見の丘の最後。空の庭の奥の段々の崖）。
    ModelRender m_hillClimbRender;
    // 崖登りの小物（岩・茂み・シダ・花・木箱・ツタ・木の橋）。
    ModelRender m_hillClimbPropsRender;
    // 崩れる道の谷：岩の柱と谷底の地形、崩れないブロックをまとめたモデル。
    ModelRender m_canyonTerrainRender;
    ModelRender m_canyonBlocksRender;
    // 谷の小物（枯れ木・岩・小石・枯れ草）と、ゴブリンの拠点（見張り台・小屋・樽・旗など）。
    ModelRender m_canyonPropsRender;
    // 試すときのスタート地点へ移したか（検証用。TestStartで決める）。
    bool m_hasMovedToTestStart = false;
    // 木のトンネル（ワープの入口）の見た目。
    ModelRender m_warpTunnelRender;
    // 荒野の谷へワープしたか（2回ワープしないように）。
    bool m_hasWarpedToCanyon = false;
    Player* m_player = nullptr;
    EnemyManager* m_enemyManager = nullptr;
    SkyCube* sky = nullptr;
    std::array<BattleArea, BattleAreaCount> m_battleAreas;
    // 主ルートの各壁が開いたとき、どこから何を見るかを指定する。
    std::array<CameraFocusRequest, MainBattleAreaCount> m_clearFocusSettings;
    // 全滅した順にためる演出依頼。複数の戦闘が同時に終わっても、1件ずつ見せる。
    std::vector<CameraFocusRequest> m_clearFocusRequests;
    // 落下時に戻る地点。進行順に並べ、近くを通るたびに次の地点へ進める。
    std::array<Vector3, ReturnPointCount> m_returnPoints;
    int m_returnPointIndex = 0;
    // 崩れる床（ギミック）。Startで作り、デストラクタで消す。
    std::vector<CrumblingFloor*> m_crumblingFloors;
    // 谷のギミック（強い風・落ちてくる岩）。Startで作り、デストラクタで消す。
    std::vector<WindZone*> m_windZones;
    std::vector<FallingRock*> m_fallingRocks;
    // 12/18：Max で置いた小物（StageLevel の props）。部品ごとに1つのモデル（2個以上ならインスタンシング描画）。
    struct PropGroup
    {
        std::unique_ptr<ModelRender> render;
        std::vector<int> placements;   // GetStageLevel().props の番号
    };
    std::vector<PropGroup> m_propGroups;
    // 小物の当たり判定と、手で置いた当たり判定の箱（COL_）。
    std::vector<std::unique_ptr<PhysicsStaticObject>> m_levelCollisions;
    void InitializeLevelProps();
    void UpdateLevelProps();
    // ゴールの位置。風見の丘の空の庭の奥（高さ1020）。
    // 谷ができたので、ゴールは谷のいちばん奥の台地（M6）へ移した（元は風見の丘の空の庭 (10000, 1020, 51850)。今はそこに木のトンネルがある）。
    Vector3 m_goalPosition{ 12650.0f, 1620.0f, 69650.0f };   // 12/16：ゴブリンの拠点の奥へ移した
};
