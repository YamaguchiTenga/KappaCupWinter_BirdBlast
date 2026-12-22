#include "stdafx.h"
#include "StageBackdrop.h"
#include "Stage.h"
#include <cmath>

namespace
{
    // タイトルでカメラが通る点（カメラの位置, 見る点）。巨大な森の前半（草むらの小道→倒木の橋→根っこの広場）。
    // 草の壁（x=±950より外）に入らないよう、草むらの中では x を ±700 以内にしてある。
    const Vector3 FlyPositions[] = {
        Vector3(0.0f, 300.0f, -1200.0f),
        Vector3(-200.0f, 350.0f, 1500.0f),
        Vector3(200.0f, 400.0f, 4500.0f),
        Vector3(900.0f, 500.0f, 6900.0f),
        Vector3(900.0f, 450.0f, 9200.0f),
        Vector3(0.0f, 700.0f, 10200.0f),
        Vector3(0.0f, 900.0f, 12500.0f),
    };
    const Vector3 FlyTargets[] = {
        Vector3(0.0f, 150.0f, 1500.0f),
        Vector3(0.0f, 150.0f, 4000.0f),
        Vector3(0.0f, 100.0f, 6900.0f),
        Vector3(200.0f, 0.0f, 8500.0f),
        Vector3(0.0f, 0.0f, 10500.0f),
        Vector3(0.0f, 100.0f, 12500.0f),
        Vector3(0.0f, 300.0f, 14700.0f),
    };
    const int FlyPointCount = sizeof(FlyPositions) / sizeof(FlyPositions[0]);
    // 点と点の間を何秒で進むか。大きいほどゆっくり。
    const float SecondsPerSegment = 7.0f;
    // 最後から最初へ戻るとき、暗くしておく時間（秒）。
    const float LoopFadeTime = 0.8f;

    // リザルトで回る中心（ゴールの位置）と、回る半径・高さ・速さ。
    const Vector3 OrbitCenter(10000.0f, 1020.0f, 51850.0f);   // ゴール（風見の丘の空の庭の奥）
    const float OrbitRadius = 1600.0f;
    const float OrbitHeight = 700.0f;
    const float OrbitSpeed = 0.12f;   // 1秒に回る角度（ラジアン）。1周は約52秒

    // Catmull-Rom曲線。p1からp2までを、前後の点p0・p3も使ってなめらかにつなぐ。tは0〜1。
    Vector3 CatmullRom(const Vector3& p0, const Vector3& p1, const Vector3& p2, const Vector3& p3, float t)
    {
        const float t2 = t * t;
        const float t3 = t2 * t;
        Vector3 result;
        result.x = 0.5f * (2.0f * p1.x + (-p0.x + p2.x) * t + (2.0f * p0.x - 5.0f * p1.x + 4.0f * p2.x - p3.x) * t2 + (-p0.x + 3.0f * p1.x - 3.0f * p2.x + p3.x) * t3);
        result.y = 0.5f * (2.0f * p1.y + (-p0.y + p2.y) * t + (2.0f * p0.y - 5.0f * p1.y + 4.0f * p2.y - p3.y) * t2 + (-p0.y + 3.0f * p1.y - 3.0f * p2.y + p3.y) * t3);
        result.z = 0.5f * (2.0f * p1.z + (-p0.z + p2.z) * t + (2.0f * p0.z - 5.0f * p1.z + 4.0f * p2.z - p3.z) * t2 + (-p0.z + 3.0f * p1.z - 3.0f * p2.z + p3.z) * t3);
        return result;
    }

    // 点の並びpointsの上を、全体の進み具合progress（0〜区間の数）の位置で取り出す。
    Vector3 SamplePath(const Vector3* points, float progress)
    {
        int index = static_cast<int>(progress);
        if (index > FlyPointCount - 2) index = FlyPointCount - 2;
        const float t = progress - static_cast<float>(index);
        // 端では、前後の点の代わりに端の点そのものを使う。
        const Vector3& p0 = points[index > 0 ? index - 1 : 0];
        const Vector3& p1 = points[index];
        const Vector3& p2 = points[index + 1];
        const Vector3& p3 = points[index + 2 < FlyPointCount ? index + 2 : FlyPointCount - 1];
        return CatmullRom(p0, p1, p2, p3, t);
    }

    float TotalFlyTime()
    {
        return SecondsPerSegment * static_cast<float>(FlyPointCount - 1);
    }
}

StageBackdrop::~StageBackdrop()
{
    if (m_stage != nullptr) DeleteGO(m_stage);
}

bool StageBackdrop::Start()
{
    // プレイヤーと敵の管理を渡さないので、Stageは見た目と空だけを出す。
    m_stage = NewGO<Stage>(0, "stage");
    // ゲーム中のカメラ（GameCamera）と同じ設定にする。
    g_camera3D->SetNear(1.0f);
    g_camera3D->SetFar(30000.0f);
    g_camera3D->SetViewAngle(Math::DegToRad(50.0f));
    Update();
    return true;
}

void StageBackdrop::Update()
{
    m_time += g_gameTime->GetFrameDeltaTime();
    if (m_mode == Mode::FlyThrough) UpdateFlyThrough();
    else UpdateOrbit();
    g_camera3D->Update();
}

void StageBackdrop::UpdateFlyThrough()
{
    // 道のりの最後まで来たら、最初からやり直す。
    const float loopTime = std::fmod(m_time, TotalFlyTime());
    const float progress = loopTime / SecondsPerSegment;
    g_camera3D->SetPosition(SamplePath(FlyPositions, progress));
    g_camera3D->SetTarget(SamplePath(FlyTargets, progress));
}

void StageBackdrop::UpdateOrbit()
{
    const float angle = m_time * OrbitSpeed;
    const Vector3 position(OrbitCenter.x + std::cos(angle) * OrbitRadius, OrbitCenter.y + OrbitHeight,
                           OrbitCenter.z + std::sin(angle) * OrbitRadius);
    g_camera3D->SetPosition(position);
    g_camera3D->SetTarget(OrbitCenter + Vector3(0.0f, 150.0f, 0.0f));
}

float StageBackdrop::GetLoopFade() const
{
    if (m_mode != Mode::FlyThrough) return 0.0f;
    const float total = TotalFlyTime();
    const float loopTime = std::fmod(m_time, total);
    // 最初の数フレームは0にする（タイトルを開いた直後に暗くしない）。
    if (m_time < LoopFadeTime) return 0.0f;
    if (loopTime < LoopFadeTime) return 1.0f - loopTime / LoopFadeTime;              // 最初：明るくしていく
    if (loopTime > total - LoopFadeTime) return (loopTime - (total - LoopFadeTime)) / LoopFadeTime;   // 最後：暗くしていく
    return 0.0f;
}
