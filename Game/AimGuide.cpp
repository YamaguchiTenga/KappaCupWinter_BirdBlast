#include "stdafx.h"
#include "AimGuide.h"
#include <cmath>

bool AimGuide::Start()
{
    //まずは既存モデルで予測位置を確認
    m_modelRender.Init("Assets/modelData/Bullets/PlayerSphere.tkm");
    m_lineModelRender.Init("Assets/modelData/Bullets/AimLine.tkm");

    for (int i = 0; i < m_TrajectoryPointCount; i++)
    {
        m_trajectoryModels[i].Init("Assets/modelData/Bullets/PlayerSphere.tkm");
    }
    return true;
}

void AimGuide::Render(RenderContext& rc)
{
    if (!m_isVisible)
    {
        return;
    }

    if (m_drawLine)
    {
        m_lineModelRender.Draw(rc);
        return;
    }

    Actor::Render(rc);

    for (int i = 0; i < m_visibleTrajectoryCount;i++)
    {
        m_trajectoryModels[i].Draw(rc);
    }
}

void AimGuide::SetLine(const Vector3& start, const Vector3& end)
{
    //点を並べる軌道表示ではなく、1本の線を描く方にする
    m_drawLine = true;

    //始点と終点を受け取る
    m_lineStart = start;
    m_lineEnd = end;

    //始点と終点を足して半分にすると、2点のちょうど中央になる
    //線モデルは中心を基準に伸びるので、ここをモデルの配置位置にする
    Vector3 lineCenter = (start + end) * 0.5f;

    // 終点から始点を引くと、始点から終点への向きと距離を持つベクトルになる。
    Vector3 lineOffset = end - start;
    //始点から終点までのベクトルの長さを出す
    float lineLength = lineOffset.Length();

    //線モデルの正面（ローカルの+Z方向）を、終点の方向へ回す設定を作る
    Quaternion lineRotation;

    //XとZだけを使い、上下の高さを除いた水平方向の距離を求める
    //sqrtfは平方根。XとZの二乗を足して平方根を取るのは三平方の定理。これで水平距離を出す
    float horizontalLength = sqrtf(lineOffset.x * lineOffset.x + lineOffset.z * lineOffset.z);

    // 高低差Yと水平距離から、水平方向に対して何度傾いているかを求める。
    // pitchは上下の傾き。atan2fの戻り値の単位は「度」ではなくラジアン。
    float pitch = atan2f(lineOffset.y, horizontalLength);

    // まずX軸まわりに回して、線を上下へ傾ける。
    // この座標系では+Zを上へ向ける回転が負になるため、-pitchを渡す。
    // SetRotationXはラジアンを受け取るので、度への変換は不要。
    lineRotation.SetRotationX(-pitch);

    // 次に、左右の向きだけを表すY軸まわりの回転を用意する。
    Quaternion yawRotation;
    // lineOffsetのX・Zから左右の角度を求める。上下のYはここでは使わない。
    yawRotation.SetRotationYFromDirectionXZ(lineOffset);

    // 上下に傾けてから左右へ回す順序になるよう、2つの回転を合成する。
    // ここではベクトルではなく、lineRotationに保存した回転の設定を変更する。
    lineRotation.Multiply(yawRotation);

    //線の太さ
    const float lineWidth = 2.0f;
    // 位置＝2点の中央、回転＝上下と左右を合わせた向き。
    // X・Yの拡大率で太さを、Zの拡大率で線の長さを設定する。
    m_lineModelRender.SetTRS(lineCenter, lineRotation, Vector3(lineWidth, lineWidth, lineLength));

    // 設定した位置・回転・拡大率を、描画で使うモデルの行列へ反映する。
    m_lineModelRender.Update();
}
