#include "stdafx.h"
#include "Stage.h"
#include "EnemyManager.h"
#include "Player.h"
#include "PlayRecord.h"
#include "CrumblingFloor.h"
#include "CanyonLayout.h"
#include "WindZone.h"
#include "FallingRock.h"
#include "StageLevel.h"
#include <cmath>
#include <map>
#include <string>
#include <cstdio>

namespace
{
    // ===== 前半：巨大な森（エリア1〜7） =====
    // エリアごとのモデル。%dにエリアの番号（1〜7）が入る。
    // 見た目：Quaternius Stylized Nature MegaKit（CC0）の部品を巨大にして並べたもの（配置：AI制作。StageMax/tools/gf/design.py）。
    // 12/17：ステージが長いという指摘で、森の5・6エリア（岩の飛び石・大樹の根元）を外した。
    // 森の1〜4エリアを奥（Z+）へ ForestShiftZ だけずらして、4エリア目の台地の奥（高さ480）を、
    // 7エリア目（森の出口の下り坂）の始まり（高さ480）へじかにつなぐ。7エリア目と風見の丘から先は動かさない。
    // 森の1〜4エリアにある物（戦闘・戻る地点・カメラの区間・落ちる所・タイトルの背景）も同じだけずらしてある。
    const char* AreaModelPathFormat = "Assets/modelData/Floor/GiantForest/GiantForest_Area%d.tkm";
    // 当たり判定：地面のコピー、見えない壁、足場（石・キノコ・倒木の上面の箱）。
    const char* AreaCollisionPathFormat = "Assets/modelData/Floor/GiantForest/GiantForest_Area%dCollision.tkm";

    // ===== 後半：風見の丘（前のステージをそのまま使う） =====
    // 生成スクリプトは SkyHillStage/Tools/build_stage3.py。森の出口から入る細い道（z -2600〜-300）を足してある。
    // 地形・配置：AI制作。木・岩・草花：Quaternius Stylized Nature MegaKit（CC0）。
    // 家・塔・段・橋：Quaternius Medieval Village MegaKit / Fantasy Props MegaKit（CC0）。
    const char* SkyHillTerrainPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageTerrain.tkm";
    const char* SkyHillModelPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStage.tkm";
    // 木や草花。横・奥4000ごとの「タイル」に分けてある。%dにタイルの番号（0から）が入る。
    const char* SkyHillPropsPathFormat = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageProps_%d.tkm";
    const char* SkyHillCollisionPath = "Assets/modelData/Floor/SkyHillStage/DiscoveryStageCollision.tkm";
    // 風見の丘のモデルを置く位置。モデルの中の座標は元のステージのままなので、奥（+Z）へ26200ずらして、
    // 風見の丘の入口（元の z -2600）を、森の出口の端（z 23600）に合わせる。
    // 下の戦闘・戻る地点・カメラなどの座標は、すでにこの分をずらした値で書いてある。
    const Vector3 SkyHillOffset(0.0f, 0.0f, 26200.0f);

    // 風見の丘のタイルの範囲（X・Zの最小と最大。ずらしたあとの座標）。TileBoundsはStage.hで定義。
    const TileBounds SkyHillTileBounds[] =
    {
        { -3733.8f, 226.6f, 23500.2f, 27750.7f }, // 0
        { 79.7f, 4327.6f, 23620.7f, 27530.5f }, // 1
        { -3584.4f, 202.2f, 27268.3f, 31659.5f }, // 2
        { 190.0f, 4465.9f, 27397.5f, 31828.9f }, // 3
        { 4628.8f, 8328.8f, 29615.7f, 32073.1f }, // 4
        { 7871.4f, 8607.8f, 30502.9f, 31449.7f }, // 5
        { -3822.1f, 416.2f, 31392.8f, 35690.7f }, // 6
        { -206.9f, 4094.5f, 31687.8f, 35829.9f }, // 7
        { 4221.3f, 8578.6f, 31181.5f, 35604.6f }, // 8
        { 8034.5f, 9792.2f, 31752.0f, 35169.6f }, // 9
        { -726.7f, 226.1f, 35713.7f, 36369.4f }, // 10
        { 365.9f, 4383.1f, 35310.1f, 39494.4f }, // 11
        { 4092.5f, 8454.0f, 35837.9f, 39687.2f }, // 12
        { 8135.1f, 12448.5f, 35592.7f, 39656.6f }, // 13
        { 12278.8f, 13379.3f, 38481.8f, 39718.2f }, // 14
        { 2909.8f, 4399.9f, 39792.8f, 42194.7f }, // 15
        { 4126.0f, 8209.2f, 39296.0f, 42947.1f }, // 16
        { 8015.1f, 12575.9f, 39502.5f, 43513.7f }, // 17
        { 11703.4f, 13499.9f, 39415.6f, 43861.4f }, // 18
        { 5859.7f, 8299.5f, 43338.3f, 47517.8f }, // 19
        { 7732.4f, 12256.1f, 43206.7f, 48030.1f }, // 20
        { 12122.0f, 13768.9f, 44255.8f, 47300.9f }, // 21
        { 5018.8f, 8620.6f, 47541.0f, 51786.8f }, // 22
        { 7889.8f, 12584.1f, 47387.6f, 51696.1f }, // 23
        { 11618.5f, 13835.3f, 47329.7f, 51730.2f }, // 24
        { 5836.3f, 8688.1f, 51507.8f, 53917.0f }, // 25
        { 7591.2f, 12383.7f, 51218.2f, 54217.4f }, // 26
        { 11904.4f, 13907.8f, 51348.7f, 54377.1f }, // 27
    };
    // カメラからこれより遠いタイルは描かない（霧や地形の陰で見えない距離）。
    const float TileDrawDistance = 9000.0f;

    // カメラ（XZ）からタイルの範囲までの水平な距離。範囲の中なら0。
    float DistanceToTile(const Vector3& cameraPosition, const TileBounds& bounds)
    {
        // 範囲の外側にはみ出した量（中なら0）。
        float dx = 0.0f;
        if (cameraPosition.x < bounds.minX) dx = bounds.minX - cameraPosition.x;
        else if (cameraPosition.x > bounds.maxX) dx = cameraPosition.x - bounds.maxX;
        float dz = 0.0f;
        if (cameraPosition.z < bounds.minZ) dz = bounds.minZ - cameraPosition.z;
        else if (cameraPosition.z > bounds.maxZ) dz = cameraPosition.z - bounds.maxZ;
        return std::sqrt(dx * dx + dz * dz);
    }

    // 試験用：false にすると敵を一体も出さない（戦闘は始まらず、壁も出ず、ゴールはいつでも取れる）。
    // ステージの形やカメラだけを確かめたいときに使う。本番では true に戻す。
    const bool EnemiesEnabled = true;
    // 戦闘区域で、入口・出口の壁を閉じて閉じこめるか（12/16）。
    // 方針：閉じこめる戦闘は終盤（敵の拠点など）だけにする。今はすべて壁なしで、敵はいるが倒さなくても進める。
    // falseのときは、前の戦闘を終えていなくても次の戦闘の敵が出る。ゴールやワープにも戦闘の条件を付けない。
    const bool BattleGatesEnabled = false;

    // 崩れるブロックを置く場所（ブロックの上面の中心。ブロックは幅200・高さ200）。お試しとして、スタート地点（z=-300）の少し先に並べる。
    // 1個目は低め（上面の高さ80）にして飛び乗り、2個目からは上面の高さ150で一列に渡る。ブロックどうしのすき間は60。
    // 本配置するときは、この表を書きかえる。
    // ----- 新エリア「崩れる道の谷」（荒野） -----
    // 風見の丘のゴール（10000, 1020, 51850）のさらに奥に置く。今はまだ道でつないでいない。
    // モデルと配置は Assets/modelData/Floor/Canyon/Tools/build_canyon.py が作る（配置は CanyonLayout.h）。
    const Vector3 CanyonOffset(10000.0f, 1020.0f, 56000.0f);
    const char* CanyonTerrainPath = "Assets/modelData/Floor/Canyon/CanyonTerrain.tkm";
    const char* CanyonBlocksPath = "Assets/modelData/Floor/Canyon/CanyonBlocks.tkm";
    const char* CanyonCollisionPath = "Assets/modelData/Floor/Canyon/CanyonCollision.tkm";
    const char* CanyonPropsPath = "Assets/modelData/Floor/Canyon/CanyonProps.tkm";
    // ----- 崖登り（風見の丘の最後。空の庭の奥。カービィのディスカバリーの崖登りを参考にした） -----
    // 段になった岩の柱（上面は草、側面は灰色の岩の層）を、左右に曲がりながら奥へ登る。途中に木の橋。
    // モデルは Assets/modelData/Floor/Climb/Tools/build_climb.py が作る。ワールド座標そのままなので、原点に置く。
    const char* HillClimbPath = "Assets/modelData/Floor/Climb/HillClimb.tkm";
    const char* HillClimbCollisionPath = "Assets/modelData/Floor/Climb/HillClimbCollision.tkm";
    const char* HillClimbPropsPath = "Assets/modelData/Floor/Climb/HillClimbProps.tkm";

    // ----- 木のトンネル（崖を登りきった頂上。くぐると荒野の谷へワープする） -----
    // 原点＝入口の真ん中の地面。トンネルは奥（Zの正）へ伸びる。頂上の高さは2125（1020＋85×13）。
    const Vector3 WarpTunnelOrigin(10250.0f, 2125.0f, 54500.0f);
    const char* WarpTunnelPath = "Assets/modelData/Floor/Warp/WarpTunnel.tkm";
    const char* WarpTunnelCollisionPath = "Assets/modelData/Floor/Warp/WarpTunnelCollision.tkm";
    // ワープが始まる範囲（入口から少し入ったところ）。原点からのずれと、半分の大きさ。
    const Vector3 WarpTriggerOffset(0.0f, 100.0f, 230.0f);
    const Vector3 WarpTriggerHalfSize(200.0f, 250.0f, 130.0f);

    // 検証用：ゲームを始めたときに、どこから始めるか。
    enum class TestStart
    {
        Normal,        // ふつう（森の入口から）
        TunnelFront,   // 崖登りの登り口から（崖登りとワープを試す）
        Canyon,        // 荒野の谷のスタートから
    };
    const TestStart TestStartMode = TestStart::Normal;
    // 崖登りの戻る地点（段の上のテラス）。風見の丘の戻る地点（29個）のあとに並べる。
    const Vector3 ClimbReturnPoints[] = {
        Vector3(10450.0f, 1360.0f, 53150.0f),  // 木の橋を渡った先の柱（S6）
        Vector3(10380.0f, 1700.0f, 53860.0f),  // 折り返したあとの柱（S10）
    };
    constexpr int ClimbFirstReturnPoint = 29;
    constexpr int ClimbReturnPointCount = 2;
    // 谷の戻る地点は、崖登りのあとに並べる。
    constexpr int CanyonFirstReturnPoint = ClimbFirstReturnPoint + ClimbReturnPointCount;
    static_assert(CanyonFirstReturnPoint + CanyonLayout::ReturnPointCount <= 44, "Stage.hのReturnPointCountを増やすこと");

    const Vector3 CrumblingFloorPositions[] = {
        Vector3(0.0f, 80.0f, 100.0f),
        Vector3(0.0f, 150.0f, 360.0f),
        Vector3(0.0f, 150.0f, 620.0f),
        Vector3(0.0f, 150.0f, 880.0f),
        Vector3(0.0f, 150.0f, 1140.0f),
    };

    // 落ちたら戻す範囲（X・Z）と、その高さ。範囲の中でこの高さより下にいたら、戻る地点へ移す。
    struct FallZone
    {
        float minX, maxX, minZ, maxZ, fallHeight;
    };
    const FallZone FallZones[] =
    {
        // 森 森2 倒木の下のくぼ地（ふだんは柵で入れない。念のため）。12/17：森を奥へずらしたぶん（+4000）
        { -4200.0f, 4200.0f, 11100.0f, 13000.0f, -250.0f },
        // 森5 岩の飛び石の下は、森5を外したのでなくした（12/17）
        // 風見の丘 谷の橋の下の谷（橋の上面420より300下）
        { 4100.0f, 8200.0f, 37650.0f, 38750.0f, 120.0f },
        // 風見の丘 森の谷の小川（谷の床-210より200下）
        { -1100.0f, 1100.0f, 30300.0f, 30600.0f, -410.0f },
    };
}

Stage::Stage()
{
    // 12/18：Max で置いたゴールの目印があれば、その位置にする（GoalItem が Start で読むので、ここで決めておく）。
    if (GetStageLevel().hasGoal) m_goalPosition = GetStageLevel().goal;
}

Stage::~Stage()
{
    if (sky != nullptr) DeleteGO(sky);
    for (CrumblingFloor* floor : m_crumblingFloors) DeleteGO(floor);
    for (WindZone* wind : m_windZones) DeleteGO(wind);
    for (FallingRock* rock : m_fallingRocks) DeleteGO(rock);
}

bool Stage::Start()
{
    sky = NewGO<SkyCube>(0, "sky");
    sky->SetType(enSkyCubeType_DayToon_2);
    sky->SetScale(1500.0f);
    sky->SetLuminance(0.8f);
    // プレイヤーがいないとき（タイトルやリザルトの背景）は、空をカメラに合わせる。
    sky->SetPosition(m_player != nullptr ? m_player->GetPosition() : g_camera3D->GetPosition());

    // ----- 巨大な森 -----
    char path[256];
    for (int i = 0; i < ForestAreaCount; ++i)
    {
        // 12/17：外したエリア（5・6）は読み込まない。1〜4エリアは奥へずらして置く。
        if (!IsForestAreaUsed(i)) continue;
        const Vector3 areaOffset = ForestAreaOffset(i);
        // 見た目。レイトレーシング（環境光・映り込み）にも登録される。
        sprintf_s(path, AreaModelPathFormat, i + 1);
        m_areaRenders[i].Init(path, nullptr, 0, enModelUpAxisY);
        m_areaRenders[i].SetPosition(areaOffset);
        m_areaRenders[i].Update();

        // 当たり判定を読むためだけのモデル。描かないので、レイトレにも登録しない。
        sprintf_s(path, AreaCollisionPathFormat, i + 1);
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(path, nullptr, 0, enModelUpAxisY);
        collisionModel.SetPosition(areaOffset);
        collisionModel.Update();
        m_physicsStaticObjects[i].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }

    // ----- 風見の丘（奥へずらして置く） -----
    // 地形（草地と崖。陰影をなめらかにするため、建物とは別のモデル）と、建物・段・橋。
    m_skyHillTerrainRender.Init(SkyHillTerrainPath, nullptr, 0, enModelUpAxisY);
    m_skyHillTerrainRender.SetPosition(SkyHillOffset);
    m_skyHillTerrainRender.Update();
    m_skyHillModelRender.Init(SkyHillModelPath, nullptr, 0, enModelUpAxisY);
    m_skyHillModelRender.SetPosition(SkyHillOffset);
    m_skyHillModelRender.Update();
    // 木や草花のタイル。画面の外や遠くのタイルは描かない。
    LoadTiles(SkyHillPropsPathFormat, SkyHillTileBounds, SkyHillTileCount, m_skyHillTiles);
    {
        // 当たり判定。平らな床と、歩ける範囲を囲む見えない壁、段・足場・橋・家の箱。
        // 位置をずらしたモデルのワールド行列を渡すので、当たり判定も同じだけずれる。
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(SkyHillCollisionPath, nullptr, 0, enModelUpAxisY);
        collisionModel.SetPosition(SkyHillOffset);
        collisionModel.Update();
        m_physicsStaticObjects[ForestAreaCount].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }

    // ----- 崩れる道の谷（荒野。風見の丘のさらに奥） -----
    // 地形（岩の柱と谷底。地層の縞の色）と、崩れないブロックをまとめたモデル。
    m_canyonTerrainRender.Init(CanyonTerrainPath, nullptr, 0, enModelUpAxisY);
    m_canyonTerrainRender.SetPosition(CanyonOffset);
    m_canyonTerrainRender.Update();
    // ブロックは三角形が多いので、レイトレーシング（映り込み）には登録しない。
    m_canyonBlocksRender.SetRaytracingWorld(false);
    m_canyonBlocksRender.Init(CanyonBlocksPath, nullptr, 0, enModelUpAxisY);
    m_canyonBlocksRender.SetPosition(CanyonOffset);
    m_canyonBlocksRender.Update();
    // 小物とゴブリンの拠点。三角形が多いので、レイトレーシング（映り込み）には登録しない。
    // 拠点の建物（見張り台・小屋・樽の山・荷車・柵）の当たり判定は、CanyonCollision.tkm に入っている。
    m_canyonPropsRender.SetRaytracingWorld(false);
    m_canyonPropsRender.Init(CanyonPropsPath, nullptr, 0, enModelUpAxisY);
    m_canyonPropsRender.SetPosition(CanyonOffset);
    m_canyonPropsRender.Update();
    {
        // 当たり判定：地形はそのままの形、崩れないブロックは箱。
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(CanyonCollisionPath, nullptr, 0, enModelUpAxisY);
        collisionModel.SetPosition(CanyonOffset);
        collisionModel.Update();
        m_physicsStaticObjects[ForestAreaCount + 1].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }

    // ----- 崖登り（地層の縞の段々の崖と岩棚） -----
    m_hillClimbRender.Init(HillClimbPath, nullptr, 0, enModelUpAxisY);
    m_hillClimbRender.Update();
    // 小物は三角形が多いので、レイトレーシング（映り込み）には登録しない（風見の丘の小物と同じ）。
    m_hillClimbPropsRender.SetRaytracingWorld(false);
    m_hillClimbPropsRender.Init(HillClimbPropsPath, nullptr, 0, enModelUpAxisY);
    m_hillClimbPropsRender.Update();
    {
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(HillClimbCollisionPath, nullptr, 0, enModelUpAxisY);
        collisionModel.Update();
        m_physicsStaticObjects[ForestAreaCount + 3].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }

    // ----- 木のトンネル（Quaternius の木と茂みを組み合わせたもの。Warp/Tools/build_tunnel.py） -----
    m_warpTunnelRender.Init(WarpTunnelPath, nullptr, 0, enModelUpAxisY);
    m_warpTunnelRender.SetPosition(WarpTunnelOrigin);
    m_warpTunnelRender.Update();
    {
        // 当たり判定：左右の木の列と奥の壁。通路の中は歩ける。
        ModelRender collisionModel;
        collisionModel.SetRaytracingWorld(false);
        collisionModel.Init(WarpTunnelCollisionPath, nullptr, 0, enModelUpAxisY);
        collisionModel.SetPosition(WarpTunnelOrigin);
        collisionModel.Update();
        m_physicsStaticObjects[ForestAreaCount + 2].CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().GetWorldMatrix());
    }

    // 12/18：Max で置いた小物と当たり判定の箱（Assets/level/StageLevel.tkl がないときは何もない）。
    InitializeLevelProps();

    // 試験用に敵をオフにしているときは、戦闘（敵・壁）を作らない。
    if (EnemiesEnabled) InitializeBattles();

    // 崩れる床。プレイヤーがいないとき（タイトルやリザルトの背景）は作らない。
    if (m_player != nullptr)
    {
        //for (const Vector3& position : CrumblingFloorPositions)
        //{
        //    CrumblingFloor* floor = NewGO<CrumblingFloor>(0, "crumblingFloor");
        //    floor->Initialize(position);
        //    m_crumblingFloors.push_back(floor);
        //}
        // 谷の崩れるブロック。
        // 12/18：Max で置いた目印（CB_番号）が1つでもあれば、崩れるブロックはその目印の位置だけにする。
        const StageLevel& level = GetStageLevel();
        std::vector<Vector3> blockPositions;
        if (!level.crumblingBlocks.empty())
            for (const auto& entry : level.crumblingBlocks) blockPositions.push_back(entry.second);
        else
            for (const Vector3& position : CanyonLayout::CrumblingBlocks) blockPositions.push_back(CanyonOffset + position);
        for (const Vector3& position : blockPositions)
        {
            CrumblingFloor* floor = NewGO<CrumblingFloor>(0, "crumblingFloor");
            floor->Initialize(position);
            m_crumblingFloors.push_back(floor);
        }
        // 谷のギミック。配置はCanyonLayout.h（build_canyon.pyのWINDS・ROCKS・PLATFORMS）。
        // 風（WIND_番号）と落石（ROCK_番号）も、目印が1つでもあれば目印の位置にする。
        // 風の向き・強さ、落石の最初の待ち時間は、同じ番号のコードの値を使う（番号がコードより多いときは決まった値）。
        constexpr int WindCount = sizeof(CanyonLayout::Winds) / sizeof(CanyonLayout::Winds[0]);
        constexpr int RockCount = sizeof(CanyonLayout::Rocks) / sizeof(CanyonLayout::Rocks[0]);
        if (!level.winds.empty())
        {
            for (const auto& entry : level.winds)
            {
                const int index = entry.first;
                const StageLevel::Box& box = entry.second;
                const bool known = 0 <= index && index < WindCount;
                WindZone* zone = NewGO<WindZone>(0, "windZone");
                zone->Initialize(box.center, box.halfSize,
                    known ? CanyonLayout::Winds[index].direction : Vector3(1.0f, 0.0f, 0.0f),
                    known ? CanyonLayout::Winds[index].strength : 380.0f,
                    known ? CanyonLayout::Winds[index].phase : 0.0f);
                m_windZones.push_back(zone);
            }
        }
        else
        {
            for (const CanyonLayout::Wind& wind : CanyonLayout::Winds)
            {
                WindZone* zone = NewGO<WindZone>(0, "windZone");
                zone->Initialize(CanyonOffset + wind.center, wind.halfSize, wind.direction, wind.strength, wind.phase);
                m_windZones.push_back(zone);
            }
        }
        if (!level.fallingRocks.empty())
        {
            for (const auto& entry : level.fallingRocks)
            {
                const int index = entry.first;
                const Vector3& position = entry.second;
                const float delay = (0 <= index && index < RockCount) ? CanyonLayout::Rocks[index].startDelay : 0.6f * index;
                FallingRock* falling = NewGO<FallingRock>(0, "fallingRock");
                falling->Initialize(position, delay);
                m_fallingRocks.push_back(falling);
            }
        }
        else
        {
            for (const CanyonLayout::Rock& rock : CanyonLayout::Rocks)
            {
                FallingRock* falling = NewGO<FallingRock>(0, "fallingRock");
                falling->Initialize(CanyonOffset + rock.groundPosition, rock.startDelay);
                m_fallingRocks.push_back(falling);
            }
        }
    }

    // 落下時に戻る地点（進行順）。森 → 風見の丘。風見の丘の岩の柱は1本ごとに地点がある。
    // 森と風見の丘の戻る地点。std::arrayへ { } でまとめて入れると、数が配列の大きさと合わないときに
    // コンパイルエラーになる（谷の分だけ配列を大きくしたため）。いったん普通の配列に書いて、1つずつ写す。
    const Vector3 baseReturnPoints[ClimbFirstReturnPoint] = {
        Vector3(0.0f, 20.0f, 3700.0f), // 森1 草むらの入り口（12/17：以下、森1〜4は+4000ずらした）
        Vector3(0.0f, 20.0f, 7000.0f), // 森1 なかほど
        Vector3(0.0f, 20.0f, 10400.0f), // 森1 奥（倒木の手前）
        Vector3(61.9f, 56.7f, 11898.8f), // 森2 倒木の真ん中
        Vector3(0.0f, 20.0f, 14300.0f), // 森3 根っこの広場の入り口
        Vector3(0.0f, 20.0f, 17500.0f), // 森4 キノコの段々の下
        Vector3(0.0f, 500.0f, 19400.0f), // 森4 上の台地
        // 12/17：森5・6を外したので、この2つは次の「森7 森の出口の上」と同じ場所にしてある（番号をずらさないため）。
        Vector3(0.0f, 500.0f, 20800.0f), // （元は森5 2つ目の岩）
        Vector3(0.0f, 500.0f, 20800.0f), // （元は森6 大樹の根元の入り口）
        Vector3(0.0f, 500.0f, 20800.0f), // 森7 森の出口の上
        Vector3(0.0f, 19.3f, 23000.0f), // 森7 森の出口の下
        Vector3(0.0f, 0.0f, 25900.0f), // 風見の丘の戻る地点1
        Vector3(0.0f, -210.0f, 28900.0f), // 風見の丘の戻る地点2
        Vector3(0.0f, -210.0f, 30900.0f), // 風見の丘の戻る地点3
        Vector3(0.0f, 0.0f, 32500.0f), // 風見の丘の戻る地点4
        Vector3(900.0f, 0.0f, 33100.0f), // 風見の丘の戻る地点5
        Vector3(4100.0f, 420.0f, 33100.0f), // 風見の丘の戻る地点6
        Vector3(5700.0f, 420.0f, 34700.0f), // 風見の丘の戻る地点7
        Vector3(5700.0f, 420.0f, 36800.0f), // 風見の丘の戻る地点8
        Vector3(5700.0f, 420.0f, 39200.0f), // 風見の丘の戻る地点9
        Vector3(7300.0f, 420.0f, 39800.0f), // 風見の丘の戻る地点10
        Vector3(8800.0f, 420.0f, 39820.0f), // 風見の丘の戻る地点11
        Vector3(10000.0f, 420.0f, 40300.0f), // 風見の丘の戻る地点12
        Vector3(10000.0f, 1020.0f, 45000.0f), // 風見の丘の戻る地点13
        Vector3(10000.0f, 1020.0f, 47450.0f), // 風見の丘の戻る地点14
        Vector3(10450.0f, 1020.0f, 48200.0f), // 風見の丘の戻る地点15
        Vector3(9900.0f, 1020.0f, 48950.0f), // 風見の丘の戻る地点16
        Vector3(10250.0f, 1020.0f, 49700.0f), // 風見の丘の戻る地点17
        Vector3(10000.0f, 1020.0f, 50500.0f) // 風見の丘の戻る地点18
    };
    for (int i = 0; i < ClimbFirstReturnPoint; ++i)
    {
        m_returnPoints[i] = baseReturnPoints[i];
    }
    for (int i = 0; i < ClimbReturnPointCount; ++i)
    {
        m_returnPoints[ClimbFirstReturnPoint + i] = ClimbReturnPoints[i];
    }
    // 谷の戻る地点（台地の上）。風見の丘の戻る地点のあとに並べる。
    for (int i = 0; i < CanyonLayout::ReturnPointCount; ++i)
    {
        m_returnPoints[CanyonFirstReturnPoint + i] = CanyonOffset + CanyonLayout::ReturnPoints[i];
    }
    // 12/18：Max で置いた戻る地点の目印（RP_番号）があれば、その番号の位置を入れかえる。
    for (const auto& entry : GetStageLevel().returnPoints)
        if (0 <= entry.first && entry.first < ReturnPointCount) m_returnPoints[entry.first] = entry.second;
    return true;
}

bool Stage::IsCanyonStage() const
{
    // 検証用に谷から始める場合は、開始位置へ移す前からBGM2を選ぶ。
    // トンネル手前から始める場合は、まだ丘なのでBGM1を続ける。
    if (!m_hasMovedToTestStart && TestStartMode == TestStart::Canyon)
    {
        return true;
    }
    // 暗転中にWarpToCanyon()がtrueにする。座標ではなく、谷へ移った状態で曲を選ぶ。
    return m_hasWarpedToCanyon;
}

bool Stage::IsPlayerInWarpTunnel() const
{
    if (m_player == nullptr || m_hasWarpedToCanyon) return false;
    // ふつうに遊ぶときは、主ルートの戦闘（空の庭を含む）を全部終えてからでないとワープしない。
    // 試すとき（TestStartがNormal以外）は、戦闘を飛ばしてもワープできる。
    if (TestStartMode == TestStart::Normal && !AreBattlesCleared()) return false;
    const Vector3 offset = m_player->GetPosition() - (WarpTunnelOrigin + WarpTriggerOffset);
    return std::abs(offset.x) < WarpTriggerHalfSize.x
        && std::abs(offset.y) < WarpTriggerHalfSize.y
        && std::abs(offset.z) < WarpTriggerHalfSize.z;
}

void Stage::WarpToCanyon()
{
    m_hasWarpedToCanyon = true;
    // 12/17：前のエリア（森・風見の丘・ワープのトンネル・崖登り）の当たり判定を外す。
    // 谷は丘のすぐ北隣にあり、手前へ伸ばした谷のスタートの台地が、崖登りの頂上や奥の崖の判定と重なるため。
    // 谷から前のエリアへ戻ることはないので、外したままでよい（見た目もRenderで描いていない）。
    // 番号：0〜ForestAreaCount−1 が森、ForestAreaCount が風見の丘、+1 が谷（残す）、+2 がトンネル、+3 が崖登り。
    for (int i = 0; i < ForestAreaCount; ++i) m_physicsStaticObjects[i].Release();
    m_physicsStaticObjects[ForestAreaCount].Release();
    m_physicsStaticObjects[ForestAreaCount + 2].Release();
    m_physicsStaticObjects[ForestAreaCount + 3].Release();
    // プレイヤーを谷のスタートへ。落ちたときの戻る地点も谷の最初にする。
    m_returnPointIndex = CanyonFirstReturnPoint;
    m_player->ReturnToStagePoint(CanyonOffset + CanyonLayout::StartPosition);
    // 12/17：スタート時は、進む方向（谷の奥＝Z+。カメラから見て正面の奥）を向かせる。
    m_player->FaceDirection(Vector3(0.0f, 0.0f, 1.0f));
    // 空を夕焼け（明け方トゥーン）に入れかえる。
    // SkyCubeは、作ったあとでSetTypeを呼んでも絵が変わらない（作るときに絵を決めている）ので、作り直す。
    // 作り直すと少し時間がかかるが、画面が真っ暗なときに呼ぶので見えない。
    if (sky != nullptr) DeleteGO(sky);
    sky = NewGO<SkyCube>(0, "sky");
    sky->SetType(enSkyCubeType_SunriseToon);
    sky->SetScale(1500.0f);
    sky->SetLuminance(0.8f);
    sky->SetPosition(m_player->GetPosition());
}

void Stage::InitializeBattleArea(int index, const Vector3& entryCenter, const Vector3& entryHalfSize,
    const Vector3& gatePosition, float gateWidth, float gateRotationYDegrees,
    const std::vector<EnemySpawn>& spawns, const BattleArea* prerequisite, bool hasGate)
{
    // 12/18：Max で置いた目印があれば、その戦闘の範囲・壁・敵を入れかえてから作る。
    // BA_番号（範囲の箱）、BA_番号_GATE（壁の位置と幅）、EN_番号_種類_n（敵。1つでもあれば敵は全部入れかえ）。
    Vector3 center = entryCenter, halfSize = entryHalfSize, gate = gatePosition;
    float width = gateWidth;
    std::vector<EnemySpawn> enemies = spawns;
    const auto found = GetStageLevel().battles.find(index);
    if (found != GetStageLevel().battles.end())
    {
        const StageLevel::Battle& battle = found->second;
        if (battle.hasArea) { center = battle.area.center; halfSize = battle.area.halfSize; }
        if (battle.hasGate) { gate = battle.gatePosition; width = battle.gateWidth; }
        if (!battle.spawns.empty()) enemies = battle.spawns;
    }
    m_battleAreas[index].Initialize(center, halfSize, gate, width, gateRotationYDegrees, enemies, prerequisite, hasGate);
}

void Stage::InitializeBattles()
{
    // 配置元：森は design.py、風見の丘は build_stage3.py（どちらもAI制作）。
    // 先頭のMainBattleAreaCount個が主ルート（壁あり）。前の主ルートをクリアしないと次は始まらない。
    // 残りは寄り道や道中の敵（壁なし）。素通りもでき、ゴールの条件には含めない。
    // 0：森 根っこの広場（戦闘1）。左右の平たい石（高さ140）の上にアーチャー
    InitializeBattleArea(0, Vector3(0.0f, 0.0f, 15600.0f), Vector3(1300.0f, 600.0f, 1250.0f),
        Vector3(0.0f, 0.0f, 17150.0f), 2600.0f, 0.0f,
        {
            { Vector3(-800.0f, 143.0f, 16500.0f), EnemyType::GoblinArcher },
            { Vector3(800.0f, 143.0f, 16500.0f), EnemyType::GoblinArcher },
            { Vector3(-500.0f, 3.0f, 15200.0f), EnemyType::Mushroom },
            { Vector3(500.0f, 3.0f, 15300.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 3.0f, 15800.0f), EnemyType::Mushroom },
            { Vector3(-300.0f, 3.0f, 16200.0f), EnemyType::Mushroom },
            { Vector3(350.0f, 3.0f, 16150.0f), EnemyType::Plant },
        }, nullptr, BattleGatesEnabled);

    // 1：森 大樹の根元（戦闘2）。奥の3つの平たい石（高さ620）の上にアーチャー
    // 12/17：森6を外したので作らない。作らない戦闘は始まらず、ゴールの条件からも外す（AreBattlesCleared）。
    if (false) InitializeBattleArea(1, Vector3(0.0f, 480.0f, 19400.0f), Vector3(1450.0f, 600.0f, 1100.0f),
        Vector3(0.0f, 480.0f, 20540.0f), 2900.0f, 0.0f,
        {
            { Vector3(-950.0f, 623.0f, 19900.0f), EnemyType::GoblinArcher },
            { Vector3(950.0f, 623.0f, 19900.0f), EnemyType::GoblinArcher },
            { Vector3(0.0f, 623.0f, 20250.0f), EnemyType::GoblinArcher },
            { Vector3(-500.0f, 483.0f, 19100.0f), EnemyType::Mushroom },
            { Vector3(500.0f, 483.0f, 19300.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 483.0f, 19700.0f), EnemyType::Mushroom },
            { Vector3(400.0f, 483.0f, 18800.0f), EnemyType::Plant },
        }, BattleGatesEnabled ? &m_battleAreas[0] : nullptr, BattleGatesEnabled);

    // 2：風見の丘 村の広場。奥の見張り台（高さ+140）にアーチャー。木箱の段差から登るか、風で落とすか、ボムを投げ込む
    InitializeBattleArea(2, Vector3(5700.0f, 420.0f, 33400.0f), Vector3(1050.0f, 600.0f, 950.0f),
        Vector3(5700.0f, 420.0f, 34450.0f), 800.0f, 0.0f,
        {
            { Vector3(5000.0f, 563.0f, 34100.0f), EnemyType::GoblinArcher },
            { Vector3(6400.0f, 563.0f, 34100.0f), EnemyType::GoblinArcher },
            { Vector3(5350.0f, 423.0f, 33100.0f), EnemyType::Mushroom },
            { Vector3(6050.0f, 423.0f, 33100.0f), EnemyType::Mushroom },
            { Vector3(5700.0f, 423.0f, 33500.0f), EnemyType::Mushroom },
            { Vector3(5250.0f, 423.0f, 33650.0f), EnemyType::Mushroom },
            { Vector3(6200.0f, 423.0f, 33650.0f), EnemyType::Plant },
        }, BattleGatesEnabled ? &m_battleAreas[0] : nullptr, BattleGatesEnabled);   // 12/17：1番を外したので0番のあと

    // 3：風見の丘 遺跡の回廊。奥の遺跡の上（高さ+140）にアーチャーが3体。出口の壁が閉じる
    InitializeBattleArea(3, Vector3(10000.0f, 420.0f, 42100.0f), Vector3(450.0f, 700.0f, 1800.0f),
        Vector3(10000.0f, 420.0f, 43800.0f), 900.0f, 0.0f,
        {
            { Vector3(9725.0f, 563.0f, 40925.0f), EnemyType::GoblinArcher },
            { Vector3(9725.0f, 563.0f, 42025.0f), EnemyType::GoblinArcher },
            { Vector3(9725.0f, 563.0f, 43125.0f), EnemyType::GoblinArcher },
            { Vector3(10150.0f, 423.0f, 41400.0f), EnemyType::Mushroom },
            { Vector3(10100.0f, 423.0f, 42500.0f), EnemyType::Mushroom },
            { Vector3(10200.0f, 423.0f, 43450.0f), EnemyType::Mushroom },
            { Vector3(10250.0f, 423.0f, 42000.0f), EnemyType::Plant },
        }, BattleGatesEnabled ? &m_battleAreas[2] : nullptr, BattleGatesEnabled);

    // 4：風見の丘 空の庭（最後の戦闘）。奥の遺跡の上にアーチャー、周りにコウモリ。入ると入口の壁が閉じる
    InitializeBattleArea(4, Vector3(10000.0f, 1020.0f, 51200.0f), Vector3(1250.0f, 700.0f, 1050.0f),
        Vector3(10000.0f, 1020.0f, 50130.0f), 700.0f, 0.0f,
        {
            { Vector3(9000.0f, 1163.0f, 51550.0f), EnemyType::GoblinArcher },
            { Vector3(11000.0f, 1163.0f, 51550.0f), EnemyType::GoblinArcher },
            { Vector3(9750.0f, 1163.0f, 52120.0f), EnemyType::GoblinArcher },
            { Vector3(10250.0f, 1163.0f, 52120.0f), EnemyType::GoblinArcher },
            { Vector3(9700.0f, 1023.0f, 50950.0f), EnemyType::Mushroom },
            { Vector3(10300.0f, 1023.0f, 50950.0f), EnemyType::Mushroom },
            // 木のトンネルの入口の前をふさがないよう、少し手前に置く（元は z=51400）。
            { Vector3(10000.0f, 1023.0f, 51000.0f), EnemyType::Plant },
            { Vector3(9500.0f, 1470.0f, 51450.0f), EnemyType::Bat },
            { Vector3(10500.0f, 1470.0f, 51450.0f), EnemyType::Bat },
        }, BattleGatesEnabled ? &m_battleAreas[3] : nullptr, BattleGatesEnabled);

    // 19：荒野の谷 ゴブリンの拠点（12/16 追加）。見張り台の上にアーチャー2体、広場にキノコと植物、上をコウモリ。
    // 座標は谷の原点（CanyonOffset = (10000, 1020, 56000)）からの位置を足したもの。拠点の上面の高さは 1020＋600＝1620。
    // 今は壁なし（BattleGatesEnabled）。終盤の閉じこめる戦闘にするときは、ここを壁ありにする。
    InitializeBattleArea(19, Vector3(12650.0f, 1620.0f, 68750.0f), Vector3(1300.0f, 700.0f, 1150.0f),
        Vector3(12650.0f, 1620.0f, 67650.0f), 900.0f, 0.0f,
        {
            { Vector3(11950.0f, 1943.0f, 69450.0f), EnemyType::GoblinArcher },   // 左の見張り台の上（高さ300＋床20）
            { Vector3(13450.0f, 1943.0f, 69350.0f), EnemyType::GoblinArcher },   // 右の見張り台の上
            { Vector3(12400.0f, 1623.0f, 68500.0f), EnemyType::Mushroom },
            { Vector3(12900.0f, 1623.0f, 68300.0f), EnemyType::Mushroom },
            { Vector3(12700.0f, 1623.0f, 69000.0f), EnemyType::Mushroom },
            { Vector3(12650.0f, 1623.0f, 69400.0f), EnemyType::Plant },
            { Vector3(12300.0f, 2070.0f, 68900.0f), EnemyType::Bat },
            { Vector3(13000.0f, 2070.0f, 68900.0f), EnemyType::Bat },
        }, nullptr, BattleGatesEnabled);

    // 検証用の固定道：低い広場と、登り直した先の広場。壁で閉じこめず、通過もできる。
    InitializeBattleArea(20, CanyonOffset + Vector3(5800.0f, -360.0f, 6200.0f), Vector3(950.0f, 600.0f, 850.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { CanyonOffset + Vector3(5630.0f, -357.0f, 6130.0f), EnemyType::Mushroom },
            { CanyonOffset + Vector3(5900.0f, -357.0f, 6360.0f), EnemyType::Mushroom },
            { CanyonOffset + Vector3(6200.0f, -177.0f, 5800.0f), EnemyType::GoblinArcher },
            { CanyonOffset + Vector3(7550.0f, 43.0f, 7400.0f), EnemyType::Bat },
        }, nullptr, false);
    InitializeBattleArea(21, CanyonOffset + Vector3(7600.0f, -120.0f, 9550.0f), Vector3(900.0f, 600.0f, 650.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { CanyonOffset + Vector3(7380.0f, -117.0f, 9800.0f), EnemyType::Mushroom },
            { CanyonOffset + Vector3(7760.0f, -117.0f, 9950.0f), EnemyType::Mushroom },
            { CanyonOffset + Vector3(5600.0f, 123.0f, 9800.0f), EnemyType::Plant },
        }, nullptr, false);

    // 5：森 草むらのなかほど。キノコ3体
    InitializeBattleArea(5, Vector3(0.0f, 0.0f, 7000.0f), Vector3(900.0f, 600.0f, 700.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-300.0f, 3.0f, 6900.0f), EnemyType::Mushroom },
            { Vector3(300.0f, 3.0f, 7100.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 3.0f, 7400.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 6：森 草むらの奥。キノコの群れのまわり
    InitializeBattleArea(6, Vector3(0.0f, 0.0f, 9700.0f), Vector3(900.0f, 600.0f, 600.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-400.0f, 3.0f, 9300.0f), EnemyType::Mushroom },
            { Vector3(450.0f, 3.0f, 9400.0f), EnemyType::Mushroom },
            { Vector3(-150.0f, 3.0f, 9100.0f), EnemyType::Mushroom },
            { Vector3(650.0f, 3.0f, 10100.0f), EnemyType::Plant },
        }, nullptr, false);

    // 7：森 倒木の橋。コウモリが渡るのをじゃまする
    InitializeBattleArea(7, Vector3(61.9f, 0.0f, 11900.0f), Vector3(1000.0f, 800.0f, 1400.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-323.1f, 450.0f, 11500.0f), EnemyType::Bat },
            { Vector3(506.9f, 450.0f, 12600.0f), EnemyType::Bat },
        }, nullptr, false);

    // 8：森 キノコの段々の上の台地。キノコ3体、下に植物
    InitializeBattleArea(8, Vector3(0.0f, 480.0f, 19400.0f), Vector3(1250.0f, 700.0f, 1500.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-500.0f, 483.0f, 19500.0f), EnemyType::Mushroom },
            { Vector3(100.0f, 483.0f, 19900.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 483.0f, 20200.0f), EnemyType::Mushroom },
            { Vector3(700.0f, 3.0f, 17600.0f), EnemyType::Plant },
        }, nullptr, false);

    // 9：森 岩の飛び石。コウモリと、向こう岸のキノコ
    // 12/17：森5を外したので作らない。
    if (false) InitializeBattleArea(9, Vector3(0.0f, 480.0f, 17500.0f), Vector3(1500.0f, 800.0f, 1300.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-400.0f, 930.0f, 16900.0f), EnemyType::Bat },
            { Vector3(400.0f, 930.0f, 17500.0f), EnemyType::Bat },
            { Vector3(0.0f, 930.0f, 18000.0f), EnemyType::Bat },
            { Vector3(-400.0f, 483.0f, 18500.0f), EnemyType::Mushroom },
            { Vector3(400.0f, 483.0f, 18650.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 10：森7 森の出口。下り坂のキノコ
    InitializeBattleArea(10, Vector3(0.0f, 200.0f, 22200.0f), Vector3(1300.0f, 800.0f, 1200.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-400.0f, -1.1f, 22900.0f), EnemyType::Mushroom },
            { Vector3(400.0f, -77.7f, 23100.0f), EnemyType::Mushroom },
            { Vector3(0.0f, 222.0f, 21900.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 11：風見の丘 森の谷。キノコだけの小さな戦闘（素通りできる）
    InitializeBattleArea(11, Vector3(0.0f, -210.0f, 29400.0f), Vector3(1050.0f, 600.0f, 850.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-300.0f, -207.0f, 29400.0f), EnemyType::Mushroom },
            { Vector3(300.0f, -207.0f, 29550.0f), EnemyType::Mushroom },
            { Vector3(0.0f, -207.0f, 29850.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 12：風見の丘 小川の向こう岸。上の段にキノコ、岸に植物（素通りできる）
    InitializeBattleArea(12, Vector3(0.0f, -210.0f, 31250.0f), Vector3(1050.0f, 600.0f, 650.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(-500.0f, 3.0f, 31750.0f), EnemyType::Mushroom },
            { Vector3(450.0f, 3.0f, 31750.0f), EnemyType::Mushroom },
            { Vector3(0.0f, -207.0f, 30950.0f), EnemyType::Plant },
        }, nullptr, false);

    // 13：風見の丘 段々の坂。段の上にキノコ、いちばん上に植物（素通りできる）
    InitializeBattleArea(13, Vector3(2700.0f, 0.0f, 33100.0f), Vector3(1500.0f, 900.0f, 520.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(1900.0f, 143.0f, 32950.0f), EnemyType::Mushroom },
            { Vector3(2150.0f, 143.0f, 33300.0f), EnemyType::Mushroom },
            { Vector3(3000.0f, 283.0f, 33000.0f), EnemyType::Mushroom },
            { Vector3(4000.0f, 423.0f, 33250.0f), EnemyType::Plant },
        }, nullptr, false);

    // 14：風見の丘 村の裏通り。屋上にアーチャー、通りにキノコ（素通りできる）
    InitializeBattleArea(14, Vector3(5750.0f, 420.0f, 35800.0f), Vector3(1150.0f, 700.0f, 900.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(4900.0f, 633.0f, 35550.0f), EnemyType::GoblinArcher },
            { Vector3(4900.0f, 633.0f, 36200.0f), EnemyType::GoblinArcher },
            { Vector3(5900.0f, 423.0f, 35400.0f), EnemyType::Mushroom },
            { Vector3(6100.0f, 423.0f, 36000.0f), EnemyType::Mushroom },
            { Vector3(5700.0f, 423.0f, 36450.0f), EnemyType::Mushroom },
        }, nullptr, false);

    // 15：風見の丘 谷の橋。コウモリ（素通りできる）
    InitializeBattleArea(15, Vector3(5700.0f, 420.0f, 38100.0f), Vector3(700.0f, 900.0f, 700.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(5450.0f, 840.0f, 37900.0f), EnemyType::Bat },
            { Vector3(5950.0f, 870.0f, 38400.0f), EnemyType::Bat },
        }, nullptr, false);

    // 16：風見の丘 崖の尾根道。キノコとコウモリ。手前は壁のない谷なので、風で吹き飛ばすと落とせる（素通りできる）
    InitializeBattleArea(16, Vector3(8000.0f, 420.0f, 39800.0f), Vector3(1900.0f, 700.0f, 380.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(7300.0f, 423.0f, 39800.0f), EnemyType::Mushroom },
            { Vector3(7900.0f, 423.0f, 39800.0f), EnemyType::Mushroom },
            { Vector3(8800.0f, 423.0f, 39820.0f), EnemyType::Mushroom },
            { Vector3(8300.0f, 870.0f, 39700.0f), EnemyType::Bat },
            { Vector3(9300.0f, 870.0f, 39750.0f), EnemyType::Bat },
        }, nullptr, false);

    // 17：風見の丘 見張り塔。足場の上にキノコ、屋上にアーチャー、周りにコウモリ（素通りできる）
    InitializeBattleArea(17, Vector3(10000.0f, 420.0f, 45000.0f), Vector3(1250.0f, 1000.0f, 1150.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(10520.0f, 663.0f, 45540.0f), EnemyType::Mushroom },
            { Vector3(9480.0f, 843.0f, 45520.0f), EnemyType::Mushroom },
            { Vector3(10000.0f, 1023.0f, 44850.0f), EnemyType::GoblinArcher },
            { Vector3(9450.0f, 870.0f, 44200.0f), EnemyType::Bat },
        }, nullptr, false);

    // 18：風見の丘 岩の柱渡り。ジャンプの途中をコウモリがじゃまする（素通りできる）
    InitializeBattleArea(18, Vector3(10100.0f, 1020.0f, 48600.0f), Vector3(700.0f, 700.0f, 1300.0f),
        Vector3::Zero, 0.0f, 0.0f,
        {
            { Vector3(10300.0f, 1400.0f, 47900.0f), EnemyType::Bat },
            { Vector3(9800.0f, 1400.0f, 49300.0f), EnemyType::Bat },
        }, nullptr, false);

    // 壁が開いたときに見せる視点（主ルートの順）。開いた出口や、ゴールを映す。
    m_clearFocusSettings = {
        CameraFocusRequest{ Vector3(0.0f, 1100.0f, 15200.0f), Vector3(0.0f, 150.0f, 17400.0f) },   // 12/17：+4000
        CameraFocusRequest{ Vector3(0.0f, 1500.0f, 19000.0f), Vector3(0.0f, 300.0f, 21800.0f) },
        CameraFocusRequest{ Vector3(5700.0f, 1320.0f, 32600.0f), Vector3(5700.0f, 570.0f, 34000.0f) },
        CameraFocusRequest{ Vector3(11500.0f, 1420.0f, 43100.0f), Vector3(10000.0f, 570.0f, 44100.0f) },
        CameraFocusRequest{ Vector3(10000.0f, 2020.0f, 50250.0f), Vector3(10000.0f, 1170.0f, 51650.0f) }
    };
}

void Stage::LoadTiles(const char* pathFormat, const TileBounds* bounds, int count, std::vector<Tile>& tiles)
{
    for (int i = 0; i < count; ++i)
    {
        char tilePath[160];
        sprintf_s(tilePath, pathFormat, i);
        Tile tile;
        tile.model = std::make_unique<ModelRender>();
        // レイトレーシングには登録する（登録しないと、そのモデルの環境光・映り込みの色がおかしくなる）。
        tile.model->Init(tilePath, nullptr, 0, enModelUpAxisY);
        // 風見の丘のタイルなので、ほかの風見の丘のモデルと同じだけ奥へずらす。
        tile.model->SetPosition(SkyHillOffset);
        tile.model->Update();
        tile.bounds = bounds[i];
        tiles.push_back(std::move(tile));
    }
}

void Stage::DrawTiles(RenderContext& rc, std::vector<Tile>& tiles)
{
    const Vector3& cameraPosition = g_camera3D->GetPosition();
    for (Tile& tile : tiles)
    {
        // 遠いタイルは描かない。画面の外のタイルは、エンジンが自動で描かない。
        if (DistanceToTile(cameraPosition, tile.bounds) > TileDrawDistance) continue;
        tile.model->Draw(rc);
    }
}

void Stage::SetBattleDependencies(Player* player, EnemyManager* enemyManager)
{
    m_player = player;
    m_enemyManager = enemyManager;
}

bool Stage::IsFallenIntoZone(const Vector3& position) const
{
    // 12/18：Max で置いた目印（FALL_番号）が1つでもあれば、そちらを使う（箱の中で、箱の中心の高さより下にいたら落ちた）。
    const StageLevel& level = GetStageLevel();
    if (!level.fallZones.empty())
    {
        for (const auto& entry : level.fallZones)
        {
            const StageLevel::Box& box = entry.second;
            if (std::abs(position.x - box.center.x) < box.halfSize.x && std::abs(position.z - box.center.z) < box.halfSize.z
                && position.y < box.center.y)
                return true;
        }
        return false;
    }
    for (const FallZone& zone : FallZones)
    {
        const bool insideX = zone.minX < position.x && position.x < zone.maxX;
        const bool insideZ = zone.minZ < position.z && position.z < zone.maxZ;
        if (insideX && insideZ && position.y < zone.fallHeight) return true;
    }
    return false;
}

void Stage::UpdateFallRecovery()
{
    const Vector3 position = m_player->GetPosition();
    const Vector3& returnPoint = m_returnPoints[m_returnPointIndex];
    // 戻る地点より900以上下に落ちたか、くぼ地・谷・小川に落ちたら、戻る地点へ移す。
    // 風見の丘の尾根道（高さ420）や岩の柱（高さ1020）から落ちたときも、この判定で戻る。
    if (position.y < returnPoint.y - 900.0f || IsFallenIntoZone(position))
    {
        // ステージの落下対策のみ。HPペナルティ・回復・スコアは追加しない。
        m_player->ReturnToStagePoint(returnPoint);
        return;
    }
    if (!m_player->IsOnGround()) return;
    // 次の地点の近く（水平480以内、高さの差100以内）を地面に立って通ったら、そこを新しい戻る地点にする。
    for (int i = m_returnPointIndex + 1; i < ReturnPointCount; ++i)
    {
        const Vector3 offset = position - m_returnPoints[i];
        if (offset.x * offset.x + offset.z * offset.z < 480.0f * 480.0f && std::abs(offset.y) < 100.0f)
            m_returnPointIndex = i;
    }
}

void Stage::InitializeLevelProps()
{
    const StageLevel& level = GetStageLevel();
    // 部品ごとにまとめる（同じ部品はインスタンシングで1回に描く）。
    std::map<std::string, std::vector<int>> byModel;
    for (int i = 0; i < static_cast<int>(level.props.size()); ++i) byModel[level.props[i].model].push_back(i);
    for (auto& entry : byModel)
    {
        const std::string path = "Assets/modelData/Props/" + entry.first + ".tkm";
        const int count = static_cast<int>(entry.second.size());
        PropGroup group;
        group.render = std::make_unique<ModelRender>();
        group.placements = entry.second;
        // 小物は数が多いので、レイトレーシング（映り込み）には登録しない（ほかの小物と同じ）。
        group.render->SetRaytracingWorld(false);
        // 部品は「Y が上」で作ってある（build_props.py）。2個以上ならインスタンシング描画。
        group.render->Init(path.c_str(), nullptr, 0, enModelUpAxisY, true, count);
        if (count == 1)
        {
            const StageLevel::Placement& one = level.props[group.placements[0]];
            group.render->SetTRS(one.position, one.rotation, one.scale);
            group.render->Update();
        }
        // 当たり判定：部品の名前_COL.tkm があれば、置いた数だけ同じ位置・向き・大きさで作る。
        const std::string colPath = "Assets/modelData/Props/" + entry.first + "_COL.tkm";
        FILE* file = fopen(colPath.c_str(), "rb");
        if (file != nullptr)
        {
            fclose(file);
            ModelRender collisionModel;
            collisionModel.SetRaytracingWorld(false);
            collisionModel.Init(colPath.c_str(), nullptr, 0, enModelUpAxisY);
            for (int index : group.placements)
            {
                const StageLevel::Placement& one = level.props[index];
                auto physics = std::make_unique<PhysicsStaticObject>();
                physics->CreateFromModel(collisionModel.GetModel(), collisionModel.GetModel().CalcWorldMatrix(one.position, one.rotation, one.scale));
                m_levelCollisions.push_back(std::move(physics));
            }
        }
        m_propGroups.push_back(std::move(group));
    }
    // 手で置いた当たり判定の箱（COL_）。200×200×200 の箱（Props/ColBox.tkm）を、置いた大きさ・向きにする。
    if (!level.collisionBoxes.empty())
    {
        ModelRender boxModel;
        boxModel.SetRaytracingWorld(false);
        boxModel.Init("Assets/modelData/Props/ColBox.tkm", nullptr, 0, enModelUpAxisY);
        for (const StageLevel::Placement& box : level.collisionBoxes)
        {
            auto physics = std::make_unique<PhysicsStaticObject>();
            physics->CreateFromModel(boxModel.GetModel(), boxModel.GetModel().CalcWorldMatrix(box.position, box.rotation, box.scale));
            m_levelCollisions.push_back(std::move(physics));
        }
    }
}

void Stage::UpdateLevelProps()
{
    // インスタンシング描画の小物は、毎フレーム置き場所を渡す（K2のMapChipRenderと同じ）。
    const StageLevel& level = GetStageLevel();
    for (PropGroup& group : m_propGroups)
    {
        if (group.placements.size() <= 1) continue;
        int instanceNo = 0;
        for (int index : group.placements)
        {
            const StageLevel::Placement& one = level.props[index];
            group.render->UpdateInstancingData(instanceNo++, one.position, one.rotation, one.scale);
        }
    }
}

void Stage::Update()
{
    UpdateLevelProps();
    // タイトルやリザルトの背景として使うとき（プレイヤーがいない）は、空をカメラに合わせるだけ。
    if (m_player == nullptr)
    {
        sky->SetPosition(g_camera3D->GetPosition());
        return;
    }
    if (!m_player->IsStart() || m_enemyManager == nullptr || !m_enemyManager->IsStart()) return;
    // 検証用：最初の1回だけ、決めたスタート地点へ移す。
    if (!m_hasMovedToTestStart)
    {
        m_hasMovedToTestStart = true;
        if (TestStartMode == TestStart::TunnelFront)
        {
            // 崖登りの登り口（空の庭の奥の平らな岩）。戻る地点は風見の丘の最後にする。
            m_returnPointIndex = ClimbFirstReturnPoint - 1;
            m_player->ReturnToStagePoint(Vector3(10760.0f, 1020.0f, 52450.0f));
        }
        else if (TestStartMode == TestStart::Canyon)
        {
            WarpToCanyon();
        }
    }
    UpdateFallRecovery();
    sky->SetPosition(m_player->GetPosition());
    // 試験用に敵をオフにしているときは、戦闘の処理をしない。
    if (!EnemiesEnabled) return;
    // 谷底へ落ちた敵（尾根道から吹き飛ばした敵など）が残り、戦闘の壁が永久に開かなくなることを防ぐ。
    for (Enemy* enemy : m_enemyManager->GetEnemies())
        if (enemy != nullptr && enemy->IsStart() && enemy->IsActive() && enemy->GetPosition().y < -800.0f)
        {
            enemy->Deactivate();
            // 落とした敵も、倒した数に入れる。
            GetPlayRecord().defeatedCount++;
        }
    const Vector3& position = m_player->GetPosition();
    const float deltaTime = g_gameTime->GetFrameDeltaTime();
    for (int i = 0; i < BattleAreaCount; ++i)
    {
        BattleArea& area = m_battleAreas[i];
        // 更新前の状態と比べ、今回初めてクリアした区間だけを検出する。
        const bool wasCleared = area.IsCleared();
        area.Update(position, *m_enemyManager, deltaTime);

        if (BattleGatesEnabled && i < MainBattleAreaCount && !wasCleared && area.IsCleared())
        {
            // 壁のある主ルートだけ依頼する。壁のない寄り道は演出を挟まない。
            m_clearFocusRequests.push_back(m_clearFocusSettings[i]);
        }
    }
}

void Stage::Render(RenderContext& rc)
{
    // 12/17：谷へワープしたあとは、森・風見の丘・崖登り・ワープのトンネルを描かない。
    // 谷は丘のすぐ北隣に置いてあり、谷のスタートのカメラが丘の頂上とトンネルの中に入ってしまうため。
    // 描かなければ、カメラが重なっていても見えない。描く量も減るので、処理も軽くなる。
    // 当たり判定は残すが、カメラは当たり判定を使わず、プレイヤーも谷から丘へは戻れないので問題ない。
    if (!m_hasWarpedToCanyon)
    {
        for (int i = 0; i < ForestAreaCount; ++i)
            if (IsForestAreaUsed(i)) m_areaRenders[i].Draw(rc);
        m_skyHillTerrainRender.Draw(rc);
        m_skyHillModelRender.Draw(rc);
        DrawTiles(rc, m_skyHillTiles);
        m_hillClimbRender.Draw(rc);
        m_hillClimbPropsRender.Draw(rc);
        m_warpTunnelRender.Draw(rc);
    }
    // 12/18：Max で置いた小物。
    for (PropGroup& group : m_propGroups) group.render->Draw(rc);
    m_canyonTerrainRender.Draw(rc);
    m_canyonBlocksRender.Draw(rc);
    m_canyonPropsRender.Draw(rc);
    if (!EnemiesEnabled) return;
    for (BattleArea& area : m_battleAreas) area.Render(rc);
}

bool Stage::AreBattlesCleared() const
{
    // 試験用に敵をオフにしているときは、いつでもゴールできる。
    if (!EnemiesEnabled) return true;
    // 壁なし（閉じこめない）のときは、戦闘の条件を付けない。
    if (!BattleGatesEnabled) return true;
    // 寄り道の敵は任意。主ルートの全滅を確認する。
    for (int i = 0; i < MainBattleAreaCount; ++i)
    {
        if (i == 1) continue;   // 12/17：森6の戦闘は外した
        if (!m_battleAreas[i].IsCleared()) return false;
    }
    return true;
}

bool Stage::TakeClearFocusRequest(CameraFocusRequest& request)
{
    if (m_clearFocusRequests.empty())
    {
        return false;
    }

    // 依頼があるときだけ呼び出し元へ座標を渡し、その依頼を処理済みにする。
    request = m_clearFocusRequests.front();
    m_clearFocusRequests.erase(m_clearFocusRequests.begin());
    return true;
}
