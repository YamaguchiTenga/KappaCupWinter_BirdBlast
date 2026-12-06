#include "stdafx.h"
#include "CameraFocusController.h"

void CameraFocusController::StartFocus(
    const Vector3& currentCameraPosition,
    const Vector3& currentTargetPosition,
    const Vector3& focusCameraPosition,
    const Vector3& focusTargetPosition)
{
    //現在の視点を覚える。
    m_startCameraPosition = currentCameraPosition;
    m_startTargetPosition = currentTargetPosition;

    //演出で見せたい視点を移動先として覚える。
    m_focusCameraPosition = focusCameraPosition;
    m_focusTargetPosition = focusTargetPosition;

    //表示用の座標も出発点に合わせ、瞬間移動を防ぐ。
    m_cameraPosition = currentCameraPosition;
    m_targetPosition = currentTargetPosition;

    m_moveElapsed = 0.0f;
    m_isFocusing = true;
    m_isWaiting = false;
    m_isReturning = false;
    m_waitElapsed = 0.0f;
}

void CameraFocusController::UpdateMove(float deltaTime)
{
    //演出中なら
    if (!m_isFocusing)
    {
        return;
    }

    //経過秒数を増やす
    m_moveElapsed += deltaTime;

    //移動にかける秒数が終わったら
    if (m_moveElapsed > m_moveDuration)
    {
        //経過秒数を保つ
        m_moveElapsed = m_moveDuration;
    }

    //移動が何割終わったか
    const float moveRatio = m_moveElapsed / m_moveDuration;

    // 出発点から移動先までのベクトルに割合を掛け、
    // 出発点へ足して、現在表示する座標を求める。
    m_cameraPosition =
        m_startCameraPosition //出発点
        + (m_focusCameraPosition - m_startCameraPosition)//移動先
        * moveRatio;//秒数で求めている、何割終わったかを掛ける

    //注視点も同じ割合で移動させる。
    m_targetPosition =
        m_startTargetPosition
        + (m_focusTargetPosition - m_startTargetPosition) 
        * moveRatio;
}

void CameraFocusController::Update(float deltaTime)
{
    //演出中
    if (!m_isFocusing)
    {
        return;
    }

    //対象を見せている間は、移動せず待機時間を進める
    if (m_isWaiting)
    {
        UpdateWait(deltaTime);
        return;
    }

    //カメラを動かす
    UpdateMove(deltaTime);

    //移動先へ到着した秒数になったら
    if (m_moveElapsed >= m_moveDuration)
    {
        //かつ元の視点に戻っているか
        if (m_isReturning)
        {
            //元の視点へ戻り終えたので、演出を終了する。
            m_isFocusing = false;
        }
        //移動先が元の視点じゃなかったら対象を見せるための移動
        else
        {
            //対象へ到着したのでtrueにしてしばらく見せる。
            m_isWaiting = true;
            //対象を見せ始めるので、待機の経過秒数を0にする。
            m_waitElapsed = 0.0f;
        }
    }
}

void CameraFocusController::UpdateWait(float deltaTime)
{
    //待機の経過秒数を増やす
    m_waitElapsed += deltaTime;
    //待機が終わった秒数になったら
    if (m_waitElapsed >= m_waitDuration)
    {
        //元の視点に戻る処理を呼ぶ
        StartReturn();
    }
}

void CameraFocusController::StartReturn()
{
    //行きの出発点を、戻りの移動先として保存する。
    //この後開始位置を上書きするため先に保存する。
    m_focusCameraPosition = m_startCameraPosition;
    m_focusTargetPosition = m_startTargetPosition;

    //今表示している視点(呼び出すタイミング的には移動先)を、
    //戻り移動の出発点にする。
    m_startCameraPosition = m_cameraPosition;
    m_startTargetPosition = m_targetPosition;

    //移動の経過を0にし、戻る移動を開始する
    m_moveElapsed = 0.0f;
    m_isWaiting = false;
    m_isReturning = true;
}