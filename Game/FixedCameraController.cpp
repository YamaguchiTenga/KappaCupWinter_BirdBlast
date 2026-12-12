#include "stdafx.h"
#include "FixedCameraController.h"

void FixedCameraController::Initialize()
{
    // 検証用のRouteCamera.csvに保存された、主ルート全7区間の構図を使う。
    m_cameraSettings[0].startPosition = Vector3(0.0000f, 0.0000f, -1550.0000f);
    m_cameraSettings[0].endPosition = Vector3(0.0000f, 360.0000f, 5100.0000f);
    m_cameraSettings[0].cameraOffset = Vector3(31.4237f, 663.4874f, -1292.7855f);
    m_cameraSettings[0].targetOffset = Vector3(9.6454f, -488.7041f, 0.0000f);
    m_cameraSettings[0].lookAhead = 147.2000f;

    m_cameraSettings[1].startPosition = Vector3(0.0000f, 360.0000f, 5100.0000f);
    m_cameraSettings[1].endPosition = Vector3(4200.0000f, 360.0000f, 5100.0000f);
    m_cameraSettings[1].cameraOffset = Vector3(-900.0000f, 750.0000f, -1100.0000f);
    m_cameraSettings[1].targetOffset = Vector3(0.0000f, 150.0000f, 0.0000f);
    m_cameraSettings[1].lookAhead = 200.0000f;

    m_cameraSettings[2].startPosition = Vector3(4200.0000f, 360.0000f, 5100.0000f);
    m_cameraSettings[2].endPosition = Vector3(4200.0000f, 900.0000f, 13800.0000f);
    m_cameraSettings[2].cameraOffset = Vector3(0.0000f, 650.0000f, -1300.0000f);
    m_cameraSettings[2].targetOffset = Vector3(0.0000f, 150.0000f, 0.0000f);
    m_cameraSettings[2].lookAhead = 200.0000f;

    m_cameraSettings[3].startPosition = Vector3(4200.0000f, 900.0000f, 13800.0000f);
    m_cameraSettings[3].endPosition = Vector3(-1800.0000f, 900.0000f, 13800.0000f);
    m_cameraSettings[3].cameraOffset = Vector3(900.0000f, 750.0000f, -1100.0000f);
    m_cameraSettings[3].targetOffset = Vector3(0.0000f, 150.0000f, 0.0000f);
    m_cameraSettings[3].lookAhead = 200.0000f;

    m_cameraSettings[4].startPosition = Vector3(-1800.0000f, 900.0000f, 13800.0000f);
    m_cameraSettings[4].endPosition = Vector3(-1800.0000f, 1500.0000f, 19900.0000f);
    m_cameraSettings[4].cameraOffset = Vector3(0.0000f, 750.0000f, -1300.0000f);
    m_cameraSettings[4].targetOffset = Vector3(0.0000f, 150.0000f, 0.0000f);
    m_cameraSettings[4].lookAhead = 200.0000f;

    m_cameraSettings[5].startPosition = Vector3(-1800.0000f, 1500.0000f, 19900.0000f);
    m_cameraSettings[5].endPosition = Vector3(4500.0000f, 1500.0000f, 19900.0000f);
    m_cameraSettings[5].cameraOffset = Vector3(0.0000f, 1100.0000f, -1500.0000f);
    m_cameraSettings[5].targetOffset = Vector3(0.0000f, 150.0000f, 0.0000f);
    m_cameraSettings[5].lookAhead = 200.0000f;

    m_cameraSettings[6].startPosition = Vector3(4500.0000f, 1500.0000f, 19900.0000f);
    m_cameraSettings[6].endPosition = Vector3(4500.0000f, 1000.0000f, 30500.0000f);
    m_cameraSettings[6].cameraOffset = Vector3(-1387.5818f, 418.4757f, -109.4693f);
    m_cameraSettings[6].targetOffset = Vector3(1039.1625f, -121.3791f, 0.0000f);
    m_cameraSettings[6].lookAhead = -280.0385f;

    m_currentSettingIndex = 0;

    //最初は設定0をそのまま表示
    m_displaySetting = m_cameraSettings[0];
    m_transitionStartSetting = m_displaySetting;

    //最初は切り替えが完了した状態として始める
    m_transitionElapsed = m_transitionDuration;
}

void FixedCameraController::Update(const Vector3& playerPosition, float deltaTime)
{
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

void FixedCameraController::SelectSection(const Vector3& playerPosition)
{
    //区間からプレイヤーまでの距離の二乗を覚える変数
    float nearestDistanceSquared = 0.0f;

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
            m_currentSettingIndex = i;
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

    //切り替えが何割終わったか
    const float transitionRatio = m_transitionElapsed / m_transitionDuration;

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
