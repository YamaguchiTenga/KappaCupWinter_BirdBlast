#include "stdafx.h"
#include "PowerLaserVisual.h"

// AI実装：白い芯・水色の光・流れるリングのモデルとシェーダーを初期化する。
bool PowerLaserVisual::Start()
{
    //初期化用の設定用のインスタンス
    ModelInitData visual;
    //読み込みモデルのパスを指定する
    visual.m_tkmFilePath = "Assets/modelData/Bullets/PowerLaser_Energy.tkm";
    //使うHLSLのパスを指定する
    visual.m_fxFilePath = "Assets/shader/powerLaserEnergy.fx";
    //このモデルはYをして扱う
    visual.m_modelUpAxis = enModelUpAxisY;
    //経過時間とカメラ位置など、レーザー専用データの先頭のアドレスを指定する
    //m_visualParametersはHLSLに行き着く(エンジン経由でregister(b1)に渡す)
    visual.m_expandConstantBuffer = &m_visualParameters;
    //レーザー専用のデータのサイズ(データの内容の大きさ)を指定する
    visual.m_expandConstantBufferSize = sizeof(m_visualParameters);
    //今の画面に描かれた色へレーザーの色を足す(Add)設定
    visual.m_alphaBlendMode = AlphaBlendMode_Add;
    //レーザー自身の深度(カメラからどれくらい遠いか)を書き込まないようにする。
    //壁との前後判定は残しつつ、レーザーの芯と周りのリングの光を重ねて見せるため、深度は書き込まない
    visual.m_isDepthWrite = false;
    //モデルの裏面も描く。裏側から見ても消えないようにする。
    visual.m_cullMode = D3D12_CULL_MODE_NONE;
    //上の設定を使い、フォワード描画用のモデルとして初期化する。
    m_modelRender.InitForwardRendering(visual);
    //光の演出なので、レーザー自身から影を発生させない
    m_modelRender.SetShadowCasterFlag(false);
    return true;
}

//発射時に呼ばれる。前回の演出状態をリセットして、新しいレーザーを表示する。
void PowerLaserVisual::Show(const Vector3& position, const Quaternion& rotation)
{
    //受け取った位置と向きを保存
    m_position = position;
    m_rotation = rotation;
    //終了演出で細くなっていても、次の発射では通常の太さへ戻す。
    m_widthRatio = 1.0f;
    //シェーダーへ渡す経過時間を0秒へ戻す
    m_visualParameters.animation.x = 0.0f;
    //表示を許可し、Updateでの更新とRenderでの描画を有効にする
    m_isVisible = true;
}

//PowerLaserBulletの終了演出の残り時間から求めた割合を受け取り、値を変える
void PowerLaserVisual::SetWidthRatio(float ratio)
{
    // 負の太さや通常より大きい太さにならないよう、受け取った値を0〜1に収める。
    if (ratio < 0.0f)
    {
        ratio = 0.0f;
    }
    else if (ratio > 1.0f)
    {
        ratio = 1.0f;
    }
    //調整済みの割合を保存する。実際のモデルの太さは次のUpdateで計算する。
    m_widthRatio = ratio;
}

//照射と終了演出が終わったときに呼ばれ、描画を止める。
void PowerLaserVisual::Hide()
{
    m_isVisible = false;
}

void PowerLaserVisual::Update()
{
    // 非表示なら、時間の加算やモデルの更新を行わずにリターン
    if (!m_isVisible)
    {
        return;
    }
    //経過時間(animation.x)を更新する
    m_visualParameters.animation.x += g_gameTime->GetFrameDeltaTime();
    //現在のカメラ位置を取得する
    const Vector3& eye = g_camera3D->GetPosition();
    //カメラ位置をシェーダーのfloat4に合わせて保存する
    m_visualParameters.eyePosition = Vector4(eye.x, eye.y, eye.z, 1.0f);
    //通常の太さに太さの割合を掛ける
    const float width = BeamWidthScale * m_widthRatio;
    //表示位置・向き・拡大率を設定する。X・Yだけを細くし、Z方向の長さは保つ。
    m_modelRender.SetTRS(m_position, m_rotation, Vector3(width, width, 1.0f));
    //設定した情報を使って描画に必要な情報を更新する
    m_modelRender.Update();
}

void PowerLaserVisual::Render(RenderContext& rc)
{
    //表示中だけDrawを呼ぶ。更新と描画は別なので、非表示時は描画も止める。
    if (m_isVisible)
    {
        m_modelRender.Draw(rc);
    }
}
