#pragma once
#include <map>
#include <string>
#include <vector>
#include "EnemySpawner.h"

// AI制作（12/18）：3ds Max で置いた「置き場所の目印」を、レベルファイル（tkl）から読む。
// ファイル：Assets/level/StageLevel.tkl（Max の K2 書き出しで、ダミー「StageLevel」を Save Level したもの）。
// ファイルがないときは何も読まず、ゲームは今までどおりコードに書いた値を使う。
// 目印の名前の決まり（StageMax/MaxでのステージXXX.md と StageMax/tools/max/make_markers_ms.py にも同じ説明がある）：
//   RP_000        落ちたときに戻る地点（番号はコードの戻る地点の番号。今ある番号の位置だけ動かせる）
//   CAM_07_S/_E   カメラの区間7の始点と終点（区間の見え方の設定はコードのまま）
//   BA_00         戦闘の範囲（箱。拡大率×100 が半分の大きさ）   BA_00_GATE  壁の位置（横の拡大率×200 が壁の幅）
//   EN_00_Mushroom_0  戦闘0で出る敵。種類は Mushroom / Plant / GoblinArcher / Bat。1つでもあれば、その戦闘の敵はこれで全部入れかえ
//   FALL_00       落ちたら戻す範囲（箱。1つでもあれば全部入れかえ。箱の中心の高さより下へ落ちたら戻す）
//   GOAL          ゴール
//   CB_00 / ROCK_00 / WIND_00  谷の崩れるブロック・落石・強い風（1つでもあれば、その種類は全部入れかえ）
//   （12/18 追加）小物：名前が「部品の名前#何でも」（例：Rock_Medium_1#003）。Assets/modelData/Props/部品の名前.tkm を置く。
//        部品の名前_COL.tkm があれば、同じ位置・向き・大きさで、その簡単な形の当たり判定も作る。
//   （12/18 追加）COL_何でも  手で置く当たり判定の箱（描かない）。200×200×200 の箱を拡大・回転したもの。
class StageLevel
{
public:
    struct Box
    {
        Vector3 center;
        Vector3 halfSize;
    };
    struct Battle
    {
        bool hasArea = false;
        Box area;
        bool hasGate = false;
        Vector3 gatePosition;
        float gateWidth = 0.0f;
        std::vector<EnemySpawn> spawns;   // 空なら、コードの敵のまま
    };

    // ファイルを読む。ないときは false（何も変えない）。
    bool Load(const char* filePath);
    bool IsLoaded() const { return m_isLoaded; }

    // 番号 → 位置。
    std::map<int, Vector3> returnPoints;
    std::map<int, Vector3> cameraStarts;
    std::map<int, Vector3> cameraEnds;
    std::map<int, Battle> battles;
    std::map<int, Box> fallZones;
    std::map<int, Vector3> crumblingBlocks;
    std::map<int, Vector3> fallingRocks;
    std::map<int, Box> winds;
    bool hasGoal = false;
    Vector3 goal;

    // 小物（見た目＋簡単な当たり判定）と、手で置く当たり判定の箱。
    struct Placement
    {
        std::string model;   // 部品の名前（Props の tkm の名前。箱のときは空）
        Vector3 position;
        Quaternion rotation;
        Vector3 scale;
    };
    std::vector<Placement> props;
    std::vector<Placement> collisionBoxes;

private:
    bool m_isLoaded = false;
};

// ゲーム全体で1つ。最初に呼んだときに Assets/level/StageLevel.tkl を読む（ないときは空のまま）。
StageLevel& GetStageLevel();
