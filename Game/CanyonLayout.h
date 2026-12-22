#pragma once
// 自動生成：Assets/modelData/Floor/Canyon/Tools/build_canyon.py が書き出す。手で書きかえないこと。
// 新エリア「崩れる道の谷」の配置。座標は谷の原点から見た値（Stage.cppのCanyonOffsetを足して使う）。
namespace CanyonLayout
{
    // 崩れるブロックの上面の中心。
    const Vector3 CrumblingBlocks[] = {
        Vector3(0.0f, 0.0f, 900.0f),
        Vector3(-200.0f, 0.0f, 1100.0f),
        Vector3(0.0f, 0.0f, 1100.0f),
        Vector3(200.0f, 0.0f, 1100.0f),
        Vector3(-200.0f, 0.0f, 1300.0f),
        Vector3(200.0f, 0.0f, 1300.0f),
        Vector3(-200.0f, 0.0f, 1500.0f),
        Vector3(0.0f, 0.0f, 1500.0f),
        Vector3(200.0f, 0.0f, 1500.0f),
        Vector3(0.0f, 0.0f, 1700.0f),
        Vector3(700.0f, 0.0f, 2400.0f),
        Vector3(900.0f, 0.0f, 2400.0f),
        Vector3(1100.0f, 0.0f, 2400.0f),
        Vector3(1300.0f, 0.0f, 2400.0f),
        Vector3(1500.0f, 0.0f, 2400.0f),
        Vector3(1700.0f, 0.0f, 2400.0f),
        Vector3(1900.0f, 0.0f, 2400.0f),
        Vector3(700.0f, 0.0f, 2600.0f),
        Vector3(1100.0f, 0.0f, 2600.0f),
        Vector3(1300.0f, 0.0f, 2600.0f),
        Vector3(1700.0f, 0.0f, 2600.0f),
        Vector3(1900.0f, 0.0f, 2600.0f),
        Vector3(700.0f, 0.0f, 2800.0f),
        Vector3(900.0f, 0.0f, 2800.0f),
        Vector3(1100.0f, 0.0f, 2800.0f),
        Vector3(1300.0f, 0.0f, 2800.0f),
        Vector3(1500.0f, 0.0f, 2800.0f),
        Vector3(1700.0f, 0.0f, 2800.0f),
        Vector3(1900.0f, 0.0f, 2800.0f),
        Vector3(2800.0f, 0.0f, 3600.0f),
        Vector3(2600.0f, 0.0f, 3800.0f),
        Vector3(2800.0f, 0.0f, 3800.0f),
        Vector3(2400.0f, 0.0f, 4000.0f),
        Vector3(2600.0f, 0.0f, 4000.0f),
        Vector3(2200.0f, 0.0f, 4200.0f),
        Vector3(2400.0f, 0.0f, 4200.0f),
        Vector3(2200.0f, 0.0f, 4400.0f),
        Vector3(2200.0f, 0.0f, 4600.0f),
        Vector3(2400.0f, 0.0f, 4600.0f),
        Vector3(2600.0f, 0.0f, 4600.0f),
        Vector3(2600.0f, 0.0f, 4800.0f),
        Vector3(2800.0f, 0.0f, 4800.0f),
        Vector3(2800.0f, 0.0f, 5000.0f),
    };
    constexpr int CrumblingBlockCount = 43;
    // 落ちたときに戻る地点（台地の上。進む順）。
    const Vector3 ReturnPoints[] = {
        Vector3(0.0f, 0.0f, -250.0f),
        Vector3(100.0f, 0.0f, 2600.0f),
        Vector3(2900.0f, 0.0f, 2700.0f),
        Vector3(2700.0f, 0.0f, 5950.0f),
        Vector3(4200.0f, -120.0f, 6200.0f),
        Vector3(5800.0f, -360.0f, 6200.0f),
        Vector3(7600.0f, -360.0f, 7400.0f),
        Vector3(7600.0f, -120.0f, 9800.0f),
        Vector3(5600.0f, 120.0f, 9800.0f),
        Vector3(4300.0f, 120.0f, 8200.0f),
        Vector3(2700.0f, 0.0f, 8200.0f),
        Vector3(2510.0f, 235.8f, 9820.0f),
        Vector3(2650.0f, 600.0f, 12100.0f),
    };
    constexpr int ReturnPointCount = 13;
    // 強い風の範囲。
    struct Wind { Vector3 center; Vector3 halfSize; Vector3 direction; float strength; float phase; };
    const Wind Winds[] = {
        { Vector3(0.0f, 150.0f, 1300.0f), Vector3(450.0f, 300.0f, 600.0f), Vector3(1.0f, 0.0f, 0.0f), 380.0f, 0.0f },
    };
    // 落ちてくる岩（地面の位置、最初の待ち時間）。
    struct Rock { Vector3 groundPosition; float startDelay; };
    const Rock Rocks[] = {
        { Vector3(2800.0f, 0.0f, 2450.0f), 0.0f },
        { Vector3(3080.0f, 0.0f, 2800.0f), 1.3f },
        { Vector3(2750.0f, 0.0f, 3120.0f), 2.6f },
        { Vector3(2510.0f, 526.3f, 11200.0f), 0.5f },
        { Vector3(2510.0f, 410.5f, 10650.0f), 1.1f },
        { Vector3(2510.0f, 294.7f, 10100.0f), 1.6f },
        { Vector3(2510.0f, 178.9f, 9550.0f), 2.2f },
        { Vector3(2510.0f, 63.2f, 9000.0f), 2.7f },
    };
    // 動く床は使わず、build_canyon_fixed_route.pyで固定の岩道を追加する。
    // 試すときのスタート地点。ワープしたあとも、ここに出る。
    // 12/17：真後ろ（z −450）に枯れ木があり、近づけたカメラ（区間29）をさえぎるので、少し左前（x −300）へずらした。
    const Vector3 StartPosition = Vector3(-300.0f, 0.0f, -200.0f);
}
