#include "stdafx.h"
#include "FixedCameraController.h"
#include "StageLevel.h"
#include <cmath>

namespace
{
    // 12/16 検証：見下ろす角度の倍率（1.0で元のまま）。カメラ全体を低くするために使う。
    const float CameraPitchScale = 0.45f;
    // 12/17 検証：注視点からカメラまでの距離を、各区間の設定値の75％にする。
    // 角度の倍率も0.65から0.45へ下げ、鳥に近く、低い位置から見る構図にする。
    const float CameraDistanceScale = 0.75f;
}

Vector3 FixedCameraController::MakeCameraOffset(float yawDegrees, float pitchDegrees, float distance)
{
    // 向き（yaw）と見下ろす角度（pitch）と距離から、注視点→カメラのずらし量を作る。
    // yaw：カメラが向く水平な向き。0でZの正の向き（奥）、90でXの正の向き（右）を向く。
    // pitch：見下ろす角度。0で真横から、90で真上から。
    // 次の数値例は、距離と角度の倍率を掛ける前の基準値。
    // 例：yaw 0・pitch 25・距離1450 → 注視点の後ろ（Zの負）へ約1314、上へ約613。
    // 12/16 検証：全体的にカメラを低くして、プレイヤーの高さに近づける。
    // 区間ごとの見下ろす角度に、この倍率をかける（例：30度 → 13.5度）。区間ごとの数値は書きかえずに試せる。
    // 元の区間設定は残し、全区間の距離をこの倍率でまとめて調整する。
    distance *= CameraDistanceScale;
    const float yaw = Math::DegToRad(yawDegrees);
    const float pitch = Math::DegToRad(pitchDegrees * CameraPitchScale);
    const float horizontal = distance * std::cos(pitch);
    return Vector3(
        -std::sin(yaw) * horizontal,
        distance * std::sin(pitch),
        -std::cos(yaw) * horizontal);
}

void FixedCameraController::Initialize()
{
    // AI制作：新しいステージ「風見の丘と古い見張り塔」のカメラ。配置元：SkyHillStage/Tools/build_stage3.pyのCAMERAS。
    // カメラを先に決め、カメラ側の地形を低くしてあるので、カメラと鳥の間に地形が入らない。
    // プレイヤーに一番近い区間（始点→終点の線分）の設定を使う。
    // targetOffset：プレイヤーから注視点へのずらし量。lookAhead：カメラの向きへ注視点を進める量。
    // 横から映す区間（段々の坂・谷の橋・尾根道・遺跡の回廊）は、注視点を前（奥）ではなく進む向きへずらす。

    // 0：森1 草むらの小道
    m_cameraSettings[0].startPosition = Vector3(0.0f, 0.0f, 3300.0f);
    m_cameraSettings[0].endPosition = Vector3(0.0f, 0.0f, 10400.0f);
    m_cameraSettings[0].cameraOffset = MakeCameraOffset(0.0f, 26.0f, 1500.0f);
    m_cameraSettings[0].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[0].lookAhead = 250.0f;

    // 1：森2 倒木の橋
    m_cameraSettings[1].startPosition = Vector3(0.0f, 0.0f, 10600.0f);
    m_cameraSettings[1].endPosition = Vector3(300.0f, 0.0f, 14000.0f);
    m_cameraSettings[1].cameraOffset = MakeCameraOffset(0.0f, 28.0f, 1500.0f);
    m_cameraSettings[1].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[1].lookAhead = 300.0f;

    // 2：森3 根っこの広場（戦闘）
    m_cameraSettings[2].startPosition = Vector3(0.0f, 0.0f, 14100.0f);
    m_cameraSettings[2].endPosition = Vector3(0.0f, 0.0f, 17100.0f);
    m_cameraSettings[2].cameraOffset = MakeCameraOffset(0.0f, 32.0f, 1800.0f);
    m_cameraSettings[2].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[2].lookAhead = 300.0f;

    // 3：森4 キノコの段々
    m_cameraSettings[3].startPosition = Vector3(0.0f, 0.0f, 17300.0f);
    m_cameraSettings[3].endPosition = Vector3(0.0f, 480.0f, 20400.0f);
    m_cameraSettings[3].cameraOffset = MakeCameraOffset(0.0f, 28.0f, 1600.0f);
    m_cameraSettings[3].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[3].lookAhead = 250.0f;

    // 12/17：森1〜4の区間（0〜3）は、森を奥へずらしたぶん +4000 してある。
    // 4：森5 岩の飛び石 → 森5を外したので使わない（遠くへ置いて、選ばれないようにする）
    m_cameraSettings[4].startPosition = Vector3(0.0f, -100000.0f, -100000.0f);
    m_cameraSettings[4].endPosition = Vector3(0.0f, -100000.0f, -100000.0f);
    m_cameraSettings[4].cameraOffset = MakeCameraOffset(0.0f, 30.0f, 1600.0f);
    m_cameraSettings[4].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[4].lookAhead = 300.0f;

    // 5：森6 大樹の根元（戦闘）
    // 森6を外したので使わない（遠くへ置いて、選ばれないようにする）
    m_cameraSettings[5].startPosition = Vector3(0.0f, -100000.0f, -100000.0f);
    m_cameraSettings[5].endPosition = Vector3(0.0f, -100000.0f, -100000.0f);
    m_cameraSettings[5].cameraOffset = MakeCameraOffset(0.0f, 32.0f, 1800.0f);
    m_cameraSettings[5].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[5].lookAhead = 250.0f;

    // 6：森7 森の出口（下り坂）
    m_cameraSettings[6].startPosition = Vector3(0.0f, 480.0f, 20600.0f);
    m_cameraSettings[6].endPosition = Vector3(0.0f, 0.0f, 23500.0f);
    m_cameraSettings[6].cameraOffset = MakeCameraOffset(0.0f, 28.0f, 1600.0f);
    m_cameraSettings[6].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[6].lookAhead = 300.0f;

    // 7：風見の丘 岩の谷間
    m_cameraSettings[7].startPosition = Vector3(0.0f, 0.0f, 23600.0f);
    m_cameraSettings[7].endPosition = Vector3(0.0f, 0.0f, 27700.0f);
    m_cameraSettings[7].cameraOffset = MakeCameraOffset(0.0f, 26.0f, 1500.0f);
    m_cameraSettings[7].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[7].lookAhead = 250.0f;

    // 8：風見の丘 森の谷と小川
    m_cameraSettings[8].startPosition = Vector3(0.0f, -210.0f, 28000.0f);
    m_cameraSettings[8].endPosition = Vector3(0.0f, 0.0f, 32500.0f);
    m_cameraSettings[8].cameraOffset = MakeCameraOffset(0.0f, 36.0f, 1750.0f);
    m_cameraSettings[8].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[8].lookAhead = 300.0f;

    // 9：風見の丘 段々の坂（横から）
    m_cameraSettings[9].startPosition = Vector3(0.0f, 0.0f, 33100.0f);
    m_cameraSettings[9].endPosition = Vector3(4500.0f, 0.0f, 33100.0f);
    m_cameraSettings[9].cameraOffset = MakeCameraOffset(0.0f, 22.0f, 1750.0f);
    m_cameraSettings[9].targetOffset = Vector3(250.0f, 120.0f, 0.0f);
    m_cameraSettings[9].lookAhead = 0.0f;

    // 10：風見の丘 村の広場
    m_cameraSettings[10].startPosition = Vector3(5700.0f, 420.0f, 32600.0f);
    m_cameraSettings[10].endPosition = Vector3(5700.0f, 420.0f, 34300.0f);
    m_cameraSettings[10].cameraOffset = MakeCameraOffset(0.0f, 32.0f, 1750.0f);
    m_cameraSettings[10].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[10].lookAhead = 300.0f;

    // 11：風見の丘 裏通りと屋根の上
    m_cameraSettings[11].startPosition = Vector3(5700.0f, 420.0f, 34700.0f);
    m_cameraSettings[11].endPosition = Vector3(5700.0f, 420.0f, 36500.0f);
    m_cameraSettings[11].cameraOffset = MakeCameraOffset(0.0f, 34.0f, 1750.0f);
    m_cameraSettings[11].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[11].lookAhead = 250.0f;

    // 12：風見の丘 谷の橋（横から）
    m_cameraSettings[12].startPosition = Vector3(5700.0f, 420.0f, 36800.0f);
    m_cameraSettings[12].endPosition = Vector3(5700.0f, 420.0f, 39400.0f);
    m_cameraSettings[12].cameraOffset = MakeCameraOffset(-90.0f, 18.0f, 1500.0f);
    m_cameraSettings[12].targetOffset = Vector3(0.0f, 120.0f, 250.0f);
    m_cameraSettings[12].lookAhead = 0.0f;

    // 13：風見の丘 崖の尾根道（横から）
    m_cameraSettings[13].startPosition = Vector3(6200.0f, 420.0f, 39800.0f);
    m_cameraSettings[13].endPosition = Vector3(9700.0f, 420.0f, 39800.0f);
    m_cameraSettings[13].cameraOffset = MakeCameraOffset(0.0f, 22.0f, 1650.0f);
    m_cameraSettings[13].targetOffset = Vector3(250.0f, 120.0f, 0.0f);
    m_cameraSettings[13].lookAhead = 0.0f;

    // 14：風見の丘 遺跡の回廊（横から）
    m_cameraSettings[14].startPosition = Vector3(10000.0f, 420.0f, 40200.0f);
    m_cameraSettings[14].endPosition = Vector3(10000.0f, 420.0f, 43700.0f);
    m_cameraSettings[14].cameraOffset = MakeCameraOffset(-90.0f, 20.0f, 1600.0f);
    m_cameraSettings[14].targetOffset = Vector3(0.0f, 120.0f, 250.0f);
    m_cameraSettings[14].lookAhead = 0.0f;

    // 15：風見の丘 見張り塔（回り込み）
    m_cameraSettings[15].startPosition = Vector3(10000.0f, 420.0f, 44000.0f);
    m_cameraSettings[15].endPosition = Vector3(10000.0f, 420.0f, 46100.0f);
    m_cameraSettings[15].cameraOffset = MakeCameraOffset(0.0f, 28.0f, 1500.0f);
    m_cameraSettings[15].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[15].lookAhead = 200.0f;
    // 次の距離・高さは倍率を掛ける前の基準値。実際には下の式で近く・低くする。
    // 回り込み：塔の中心からプレイヤーへの水平な向きに、水平距離850・高さ420の位置へカメラを置く
    m_cameraSettings[15].isOrbit = true;
    m_cameraSettings[15].orbitCenter = Vector3(10000.0f, 0.0f, 45000.0f);
    // 塔を回り込むときも、通常区間と同じ割合で鳥へ近づける。
    m_cameraSettings[15].orbitDistance = 850.0f * CameraDistanceScale;
    m_cameraSettings[15].orbitHeight = 420.0f * CameraPitchScale;   // 回り込みのカメラの高さも同じ割合で低くする
    // 屋上（高さ990以上）では回り込まず、後ろから映す
    m_cameraSettings[15].orbitTopHeight = 990.0f;
    m_cameraSettings[15].orbitBaseOffset = m_cameraSettings[15].cameraOffset;

    // 16：風見の丘 岩の柱渡り
    m_cameraSettings[16].startPosition = Vector3(10000.0f, 1020.0f, 47200.0f);
    m_cameraSettings[16].endPosition = Vector3(10000.0f, 1020.0f, 49800.0f);
    m_cameraSettings[16].cameraOffset = MakeCameraOffset(0.0f, 34.0f, 1600.0f);
    m_cameraSettings[16].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[16].lookAhead = 250.0f;

    // 17：風見の丘 空の庭
    m_cameraSettings[17].startPosition = Vector3(10000.0f, 1020.0f, 50200.0f);
    m_cameraSettings[17].endPosition = Vector3(10000.0f, 1020.0f, 52500.0f);
    m_cameraSettings[17].cameraOffset = MakeCameraOffset(0.0f, 30.0f, 1850.0f);
    m_cameraSettings[17].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[17].lookAhead = 300.0f;

    // 18：崩れる道の谷（荒野。Stage.cppのCanyonOffset = (10000, 1020, 56000) からの位置）
    // カメラは後ろの高いところから大きく見下ろす（約48度）。足もとのブロックと、次の台地が両方見えるように。
    m_cameraSettings[18].startPosition = Vector3(10000.0f, 1020.0f, 55400.0f);
    m_cameraSettings[18].endPosition = Vector3(12700.0f, 1020.0f, 62250.0f);
    m_cameraSettings[18].cameraOffset = MakeCameraOffset(0.0f, 48.0f, 2000.0f);
    m_cameraSettings[18].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[18].lookAhead = 200.0f;

    // 19：落石の坂（崖ぞいの一本道。谷の原点から z=8650〜11600、x=2510）
    // 崖を真横（谷側＝Xの正）から映す。崖が背景になるので、遠くの景色を作らなくて済む。
    // 少しだけ見下ろし、上から落ちてくる岩と地面の印が両方見えるようにする。
    m_cameraSettings[19].startPosition = Vector3(12510.0f, 1020.0f, 64650.0f);
    m_cameraSettings[19].endPosition = Vector3(12510.0f, 1620.0f, 68100.0f);
    m_cameraSettings[19].cameraOffset = MakeCameraOffset(-90.0f, 22.0f, 1700.0f);
    m_cameraSettings[19].targetOffset = Vector3(0.0f, 180.0f, 0.0f);
    m_cameraSettings[19].lookAhead = 0.0f;

    // 20：崖登り（風見の丘の最後。空の庭の奥、X=9000〜11300・Z=52400〜54700）
    // カービィのディスカバリーの崖登りのように、手前の少し高いところから見下ろす（約30度）。
    // 奥の崖が背景になるので、遠くの景色はいらない。道が左右に曲がるので、区間は横（X）に長い線にする。
    m_cameraSettings[20].startPosition = Vector3(9000.0f, 1020.0f, 52650.0f);
    m_cameraSettings[20].endPosition = Vector3(11300.0f, 1020.0f, 52650.0f);
    m_cameraSettings[20].cameraOffset = MakeCameraOffset(0.0f, 30.0f, 1600.0f);
    m_cameraSettings[20].targetOffset = Vector3(0.0f, 150.0f, 0.0f);
    m_cameraSettings[20].lookAhead = 150.0f;

    // 21：荒野の谷 ゴブリンの拠点（落石の坂を登りきった広い台地。谷の原点から z=11600〜13900）
    // 後ろの高いところから見下ろして、広場と見張り台がまとめて見えるようにする。
    m_cameraSettings[21].startPosition = Vector3(12650.0f, 1620.0f, 67800.0f);
    m_cameraSettings[21].endPosition = Vector3(12650.0f, 1620.0f, 69800.0f);
    m_cameraSettings[21].cameraOffset = MakeCameraOffset(0.0f, 36.0f, 1900.0f);
    m_cameraSettings[21].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[21].lookAhead = 250.0f;

    // 検証用：固定道を降り、低い広場を回って、元の落石の坂へ戻る区間。
    m_cameraSettings[22].startPosition = Vector3(12700.0f, 1020.0f, 62250.0f);
    m_cameraSettings[22].endPosition = Vector3(14200.0f, 900.0f, 62200.0f);
    m_cameraSettings[22].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[22].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[22].lookAhead = 100.0f;

    m_cameraSettings[23].startPosition = Vector3(14200.0f, 900.0f, 62200.0f);
    m_cameraSettings[23].endPosition = Vector3(15800.0f, 660.0f, 62200.0f);
    m_cameraSettings[23].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[23].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[23].lookAhead = 100.0f;

    m_cameraSettings[24].startPosition = Vector3(15800.0f, 660.0f, 62200.0f);
    m_cameraSettings[24].endPosition = Vector3(17600.0f, 660.0f, 63400.0f);
    m_cameraSettings[24].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[24].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[24].lookAhead = 100.0f;

    m_cameraSettings[25].startPosition = Vector3(17600.0f, 660.0f, 63400.0f);
    m_cameraSettings[25].endPosition = Vector3(17600.0f, 900.0f, 65800.0f);
    m_cameraSettings[25].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[25].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[25].lookAhead = 100.0f;

    m_cameraSettings[26].startPosition = Vector3(17600.0f, 900.0f, 65800.0f);
    m_cameraSettings[26].endPosition = Vector3(15600.0f, 1140.0f, 65800.0f);
    m_cameraSettings[26].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[26].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[26].lookAhead = 100.0f;

    m_cameraSettings[27].startPosition = Vector3(15600.0f, 1140.0f, 65800.0f);
    m_cameraSettings[27].endPosition = Vector3(14300.0f, 1140.0f, 64200.0f);
    m_cameraSettings[27].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[27].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[27].lookAhead = 100.0f;

    m_cameraSettings[28].startPosition = Vector3(14300.0f, 1140.0f, 64200.0f);
    m_cameraSettings[28].endPosition = Vector3(12700.0f, 1020.0f, 64200.0f);
    m_cameraSettings[28].cameraOffset = MakeCameraOffset(0.0f, 58.0f, 2300.0f);
    m_cameraSettings[28].targetOffset = Vector3(0.0f, 120.0f, 0.0f);
    m_cameraSettings[28].lookAhead = 100.0f;

    // 29：谷へワープしてすぐ（12/17）。トンネルを抜けた直後らしく、鳥のすぐ後ろの低い所から近くを映す。
    // 区間は谷のスタート（CanyonLayout::StartPosition = (-300, 0, -200)）の後ろの短い線。
    // 少し前へ歩くと区間18（谷全体を見下ろすカメラ）のほうが近くなり、1秒かけて引いていく（ズームアウトして景色が見える）。
    // 手前の地面は、build_canyon_start_extension.py でスタートの台地を手前へ伸ばしてある。
    m_cameraSettings[29].startPosition = Vector3(9700.0f, 1020.0f, 55100.0f);
    m_cameraSettings[29].endPosition = Vector3(9700.0f, 1020.0f, 55600.0f);
    m_cameraSettings[29].cameraOffset = MakeCameraOffset(0.0f, 20.0f, 700.0f);
    m_cameraSettings[29].targetOffset = Vector3(0.0f, 100.0f, 0.0f);
    m_cameraSettings[29].lookAhead = 150.0f;

    // 12/18：Max で置いた目印（CAM_番号_S / CAM_番号_E）があれば、その区間の始点と終点を入れかえる。
    // カメラの向き・距離などの見え方は、上のコードの値のまま。
    for (const auto& entry : GetStageLevel().cameraStarts)
        if (0 <= entry.first && entry.first < CameraSettingCount) m_cameraSettings[entry.first].startPosition = entry.second;
    for (const auto& entry : GetStageLevel().cameraEnds)
        if (0 <= entry.first && entry.first < CameraSettingCount) m_cameraSettings[entry.first].endPosition = entry.second;

    m_currentSettingIndex = 0;

    //最初は設定0をそのまま表示
    m_displaySetting = m_cameraSettings[0];
    m_transitionStartSetting = m_displaySetting;

    //最初は切り替えが完了した状態として始める
    m_transitionElapsed = m_transitionDuration;
}

void FixedCameraController::SnapToPosition(const Vector3& playerPosition)
{
    // 一番近い区間を選び、その設定をそのまま表示する（少しずつ切り替える途中を飛ばす）。
    SelectSection(playerPosition);
    m_displaySetting = m_cameraSettings[m_currentSettingIndex];
    m_transitionStartSetting = m_displaySetting;
    m_transitionElapsed = m_transitionDuration;
}

void FixedCameraController::Update(const Vector3& playerPosition, float deltaTime)
{
    // 塔の区間では、回り込むカメラの目標を先に更新する。
    UpdateOrbitSettings(playerPosition, deltaTime);

    // 今回の判定で区間が変わったか確認するため、変更前の番号を覚える。
    const int previousSettingIndex = m_currentSettingIndex;

    SelectSection(playerPosition);

    //選ばれた区間が変わった瞬間
    if (previousSettingIndex != m_currentSettingIndex)
    {
        //切り替えを開始する
        StartTransition();
    }

    UpdateTransition(deltaTime);
}

void FixedCameraController::UpdateOrbitSettings(const Vector3& playerPosition, float deltaTime)
{
    for (int i = 0; i < CameraSettingCount; ++i)
    {
        CameraSetting& setting = m_cameraSettings[i];
        if (!setting.isOrbit)
        {
            continue;
        }

        // 1. 目標のずらし量を決める。
        Vector3 desiredOffset = setting.orbitBaseOffset;
        if (playerPosition.y < setting.orbitTopHeight)
        {
            // 中心からプレイヤーへの水平な向き（外向き）。
            // 例：塔の東側にいれば東向き。カメラはプレイヤーのさらに東に置かれ、西（塔）を向く。
            Vector3 outward = playerPosition - setting.orbitCenter;
            outward.y = 0.0f;
            // 中心のほぼ真上では向きが決まらないので、通常の向きのままにする。
            if (outward.Length() > 1.0f)
            {
                outward.Normalize();
                desiredOffset = outward * setting.orbitDistance;
                desiredOffset.y = setting.orbitHeight;
            }
        }

        // 2. 今のずらし量を、目標へ少しずつ近づける（急に向きが変わらないように）。
        //    1 - e^(-速さ×時間)は、フレームの長さが変わっても同じ速さで近づく割合。
        //    速さ4なら、1秒でおよそ98％近づく。
        const float followSpeed = 4.0f;
        const float ratio = 1.0f - std::exp(-followSpeed * deltaTime);
        setting.cameraOffset = setting.cameraOffset + (desiredOffset - setting.cameraOffset) * ratio;
    }
}

void FixedCameraController::SelectSection(const Vector3& playerPosition)
{
    //区間からプレイヤーまでの距離の二乗を覚える変数
    float nearestDistanceSquared = 0.0f;
    //一番近い区間の番号
    int nearestIndex = m_currentSettingIndex;
    //今の区間からプレイヤーまでの距離の二乗
    float currentDistanceSquared = 0.0f;

    for (int i = 0; i < CameraSettingCount; ++i)
    {
        //選択中の区間
        const CameraSetting& setting = m_cameraSettings[i];

        //区間の始点から終点までのベクトル。区間の向きと長さを表す。
        Vector3 sectionVector = setting.endPosition - setting.startPosition;
        sectionVector.y = 0.0f;
        //区間の長さ
        const float sectionLength = sectionVector.Length();
        //割合を求める式の分母に使う。計算方法に合わせるためにsectionLengthを二乗させる。
        //区間の長さ × 区間の長さ
        const float sectionLengthSquared = sectionLength * sectionLength;




        //始点からプレイヤーまでのベクトル
        Vector3 toPlayer = playerPosition - setting.startPosition;
        toPlayer.y = 0.0f;
        //始点からプレイヤーへのベクトルと区間のベクトルとの内積
        //(始点からプレイヤーまでのベクトル × 区間のベクトル)
        //割合を求める計算の分子として使う。
        const float playerSectionDot = toPlayer.Dot(sectionVector);
        //X方向のみの区間の場合、Y・Z軸の長さは0なので、Dotを使うと、計算の過程で
        //toPlayerのY・Z軸に0を掛けることになり、Xの数値のみが出せる。
        //ここでは、
        //「始点からプレイヤーへ向かうベクトルのうち、
        // 区間の方向と等しい成分の長さ」
        // (始点からプレイヤーの位置が区間の方向と異なるなら、0を掛けられるから)
        // を出して、その値に区間の長さを掛けている。
        //(等しい方向なら、区間の長さが掛けられるから)




        //プレイヤーが区間に沿ってどこまで進んだかの割合
        //x = 始点からプレイヤーへ向かうベクトルのうち、区間の方向の成分の長さ
        //ratio = (x × 区間の長さ)÷(区間の長さ × 区間の長さ)
        //約分によって、x ÷区間の長さになる。
        //長さ1000の区間で、始点から400の位置なら0.4。0が始点、1が終点。
        float ratio = playerSectionDot / sectionLengthSquared;

        //始点より手前にいるならマイナスになる。始点を0に
        if (ratio < 0.0f)
        {
            ratio = 0.0f;
        }
        //終点より先なら1を超える。終点を1に
        else if (ratio > 1.0f)
        {
            ratio = 1.0f;
        }

        //この区間を表しているベクトルに進んでいる割合を掛け、始点に足す
        //プレイヤーが区間のベクトルのうちどこまで進んだかを表す
        const Vector3 closestPosition = setting.startPosition + sectionVector * ratio;
        //区間のベクトルのうちの進んでいる距離の座標からプレイヤーまでの差を表すベクトル。
        //区間からどの軸にどれだけ離れてるかを表す
        Vector3 offset = playerPosition - closestPosition;
        offset.y = 0.0f;

        //Dotでどれだけ離れてるかの2乗を求める
        const float distanceSquared = offset.Dot(offset);

        //distanceSquaredがより小さいものが現在いる区間とする
        //nearestDistanceSquaredが初期化で最初は0なので、更新ができなくなるため、
        //最初だけ無条件で処理が行えるよう、i == 0 ||を入れた
        if (i == 0 ||   distanceSquared < nearestDistanceSquared)
        {
            nearestDistanceSquared = distanceSquared;
            nearestIndex = i;
        }
        // 今の区間までの距離も覚えておく。
        if (i == m_currentSettingIndex)
        {
            currentDistanceSquared = distanceSquared;
        }
    }

    // 一番近い区間が今の区間と違っても、「今の区間より m_sectionSwitchMargin 以上近い」ときだけ切り替える。
    // 2つの区間の境目に立ったとき、毎フレーム行ったり来たりしてカメラが揺れるのを防ぐため。
    // 距離は2乗で比べているので、平方根を取って本当の距離に直してから比べる。
    if (nearestIndex != m_currentSettingIndex)
    {
        const float nearestDistance = std::sqrt(nearestDistanceSquared);
        const float currentDistance = std::sqrt(currentDistanceSquared);
        if (nearestDistance + m_sectionSwitchMargin < currentDistance)
        {
            m_currentSettingIndex = nearestIndex;
        }
    }
}

//切り替えを開始する
void FixedCameraController::StartTransition()
{
    //現在表示している画面から切り替えを開始するために、
    //切り替え開始の設定を、現在表示している画面にする。
    m_transitionStartSetting = m_displaySetting;
    //切り替え開始から経過した秒数を0にする
    m_transitionElapsed = 0.0f;
}

//切り替えを進める
void FixedCameraController::UpdateTransition(float deltaTime)
{
    // 切り替え開始からの経過時間を進める。
    m_transitionElapsed += deltaTime;

    // 設定した秒数を超えないようにする。
    if (m_transitionElapsed > m_transitionDuration)
    {
        m_transitionElapsed = m_transitionDuration;
    }

    //切り替えが何割終わったか（0〜1）
    const float linearRatio = m_transitionElapsed / m_transitionDuration;
    //始めと終わりをゆっくりにする（スムーズステップ）。t×t×(3−2t) は、0と1の近くで変化が小さくなる。
    //例：t=0.1なら0.028、t=0.5なら0.5、t=0.9なら0.972。
    const float transitionRatio = linearRatio * linearRatio * (3.0f - 2.0f * linearRatio);

    //次に表示したい選択中の区間の設定
    const CameraSetting& targetSetting = m_cameraSettings[m_currentSettingIndex];

    //表示用の設定を選択中の区間の設定に変更(コピー)
    m_displaySetting = targetSetting;

    //開始時のカメラの位置から目標までの移動量に割合を掛ける。
    //割合0なら開始位置、1なら目標位置になる。
    m_displaySetting.cameraOffset =
        m_transitionStartSetting.cameraOffset //開始位置
        + (targetSetting.cameraOffset - m_transitionStartSetting.cameraOffset)//現在の位置から目標までの移動量
        * transitionRatio;

    // 注視点も同じ割合で開始時の設定から目標へ動かす。
    m_displaySetting.targetOffset =
        m_transitionStartSetting.targetOffset 
        + (targetSetting.targetOffset -
            m_transitionStartSetting.targetOffset) 
        * transitionRatio;

    // 前を見る量も補間し、区間が変わった瞬間に画面の中心が跳ねるのを防ぐ。
    m_displaySetting.lookAhead = m_transitionStartSetting.lookAhead
        + (targetSetting.lookAhead - m_transitionStartSetting.lookAhead) * transitionRatio;
}
