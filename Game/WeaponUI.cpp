#include "stdafx.h"
#include "WeaponUI.h"
#include "Player.h"

namespace
{
    const float MedalSize = 170.0f;   // メダルの直径。周りの熱の輪（230）の内側に収まる大きさ。
    const float PopDuration = 0.2f;   // 持ち替えたときに、元の大きさへ戻るまでの時間（秒）。
    const float PopScale = 1.25f;     // 持ち替えた瞬間の大きさ（倍）。
}

bool WeaponUI::Start()
{
    m_player = FindGO<Player>("player");

    // 武器の番号と同じ順に、画像の名前を並べる。
    const char* medalFiles[WeaponCount] = {
        "Assets/UI/Adventure/Medal_Laser.DDS",
        "Assets/UI/Adventure/Medal_Bomb.DDS",
        "Assets/UI/Adventure/Medal_Wind.DDS",
        "Assets/UI/Adventure/Medal_Sword.DDS",
    };
    for (int i = 0; i < WeaponCount; i++)
    {
        m_medalRender[i].Init(medalFiles[i], MedalSize, MedalSize);
        m_medalRender[i].SetPosition(m_position);
        m_medalRender[i].Update();
    }

    if (m_player != nullptr)
    {
        m_selectedWeaponIndex = m_player->GetSelectedWeaponIndex();
    }
    // 始めから演出が終わった状態にしておく。
    m_popTimer = PopDuration;
    return true;
}

void WeaponUI::Update()
{
    if (m_player == nullptr)
    {
        return;
    }

    // 武器が変わったら、大きさの演出を最初からやり直す。
    // 描画でも同じ選択番号を使えるように覚えておく。
    const int selected = m_player->GetSelectedWeaponIndex();
    if (selected != m_selectedWeaponIndex)
    {
        m_selectedWeaponIndex = selected;
        m_popTimer = 0.0f;
    }

    // 経過時間を0〜1の割合にして、大きさをPopScaleから1へ近づける。
    // (1 - t)を2回掛けると、最初は速く、最後はゆっくり戻る動きになる。
    m_popTimer += g_gameTime->GetFrameDeltaTime();
    float t = m_popTimer / PopDuration;
    if (t > 1.0f)
    {
        t = 1.0f;
    }
    const float remain = (1.0f - t) * (1.0f - t);
    const float scale = 1.0f + (PopScale - 1.0f) * remain;

    if (0 <= m_selectedWeaponIndex && m_selectedWeaponIndex < WeaponCount)
    {
        m_medalRender[m_selectedWeaponIndex].SetScale({ scale, scale, 1.0f });
        m_medalRender[m_selectedWeaponIndex].Update();
    }
}

void WeaponUI::Render(RenderContext& rc)
{
    if (!IsVisible())
    {
        return;
    }

    if (0 <= m_selectedWeaponIndex && m_selectedWeaponIndex < WeaponCount)
    {
        m_medalRender[m_selectedWeaponIndex].Draw(rc);
    }
}
