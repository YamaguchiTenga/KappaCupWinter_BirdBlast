#pragma once
#include "stdafx.h"

class CameraFocusController
{
public:
    //現在の視点と演出で見せたい視点を受け取って移動を開始する。
    void StartFocus(
        const Vector3& currentCameraPosition,
        const Vector3& currentTargetPosition,
        const Vector3& focusCameraPosition,
        const Vector3& focusTargetPosition);

    //経過時間から、移動途中のカメラ位置と注視点を更新する。
    void Update(float deltaTime);

    //カメラ位置と注視点を移動させる。
    void UpdateMove(float deltaTime);

    //対象を見せる待機時間を進める。
    void UpdateWait(float deltaTime);

    //行きの出発点を移動先にして、戻り移動を開始する。
    void StartReturn();

    //注目演出中かどうか
    bool IsFocusing() const
    {
        return m_isFocusing;
    }

    //演出用カメラを置く座標を返す
    const Vector3& GetCameraPosition() const
    {
        return m_cameraPosition;
    }

    //演出用カメラが見る座標を返す
    const Vector3& GetTargetPosition() const
    {
        return m_targetPosition;
    }

private:
    //演出用カメラを置く座標。演出中にGameCameraへ渡すために覚える
    Vector3 m_cameraPosition = Vector3::Zero;
    //演出用カメラが見る座標。扉など見せたい対象へカメラを向けるために覚える
    Vector3 m_targetPosition = Vector3::Zero;
    //移動開始時の座標
    Vector3 m_startCameraPosition = Vector3::Zero;
    Vector3 m_startTargetPosition = Vector3::Zero;
    //移動先の座標
    Vector3 m_focusCameraPosition = Vector3::Zero;
    Vector3 m_focusTargetPosition = Vector3::Zero;
    //移動開始からの経過秒数。移動が何割終わったかを求める。
    float m_moveElapsed = 0.0f;
    //移動にかける秒数。
    float m_moveDuration = 1.0f;
    //注目演出中ならtrue
    bool m_isFocusing = false;
    //到着した対象を見せている間はtrue。
    //移動せずに待機時間を進めるために使う。
    bool m_isWaiting = false;
    //元の視点へ戻っている間はtrue。
    bool m_isReturning = false;
    //対象を見せ始めてからの経過秒数。
    float m_waitElapsed = 0.0f;
    //到着後に対象を見せる秒数。
    float m_waitDuration = 1.5f;
};
