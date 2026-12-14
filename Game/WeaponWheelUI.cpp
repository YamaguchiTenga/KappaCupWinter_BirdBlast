#include "stdafx.h"
#include "WeaponWheelUI.h"
#include "Player.h"
#include<cmath>//スティックの倒した量の絶対値を見るため
#include"SoundManager.h"

namespace
{
	const float SlotSize = 76.0f;          // 丸の大きさ。
	const float SlotDistance = 160.0f;     // メダルの中心から丸の中心までの距離。熱の輪（半径115）の外に出る。
	const float HighlightScale = 1.2f;     // 倒している方向の丸の大きさ（倍）。
	const float OpenDuration = 0.12f;      // 飛び出し終わるまでの時間（秒）。

	// 丸の向き。右スティックを倒す方向と同じ並び。0:上(レーザー) 1:下(ボム) 2:右(風) 3:左(剣)。
	const Vector3 SlotDirections[] = {
		{ 0.0f, 1.0f, 0.0f },
		{ 0.0f, -1.0f, 0.0f },
		{ 1.0f, 0.0f, 0.0f },
		{ -1.0f, 0.0f, 0.0f },
	};
}

bool WeaponWheelUI::Start()
{
	m_player = FindGO<Player>("player");


	m_weapon[0].Init("Assets/UI/Adventure/Slot_Laser.DDS", SlotSize, SlotSize);//レーザー
	m_weapon[1].Init("Assets/UI/Adventure/Slot_Bomb.DDS", SlotSize, SlotSize);//ボム
	m_weapon[2].Init("Assets/UI/Adventure/Slot_Wind.DDS", SlotSize, SlotSize);//風
	m_weapon[3].Init("Assets/UI/Adventure/Slot_Sword.DDS", SlotSize, SlotSize);//剣

	m_selectedWeapon[0].Init("Assets/UI/Adventure/Slot_Laser_Selected.DDS", SlotSize, SlotSize);
	m_selectedWeapon[1].Init("Assets/UI/Adventure/Slot_Bomb_Selected.DDS", SlotSize, SlotSize);
	m_selectedWeapon[2].Init("Assets/UI/Adventure/Slot_Wind_Selected.DDS", SlotSize, SlotSize);
	m_selectedWeapon[3].Init("Assets/UI/Adventure/Slot_Sword_Selected.DDS", SlotSize, SlotSize);

	m_openTimer = OpenDuration;
	UpdateLayout();
	return true;
}

void WeaponWheelUI::Update()
{
	if (!IsVisible())
	{
		return;
	}
	m_openTimer += g_gameTime->GetFrameDeltaTime();
	UpdateLayout();
}

void WeaponWheelUI::UpdateLayout()
{
	// 開いてからの時間を0〜1の割合にする。1になったら飛び出し終わり。
	float t = m_openTimer / OpenDuration;
	if (t > 1.0f)
	{
		t = 1.0f;
	}
	// 最初は速く、最後はゆっくり止まる動きにする。例：t=0.5なら0.75まで進んでいる。
	const float eased = 1.0f - (1.0f - t) * (1.0f - t);
	// メダルの近く（距離の半分・大きさ半分）から、決めた位置と大きさまで広がる。
	const float spread = 0.5f + 0.5f * eased;

	for (int i = 0; i < m_weaponCount; i++)
	{
		const Vector3 position = m_position + SlotDirections[i] * (SlotDistance * spread);
		const float scale = spread * (i == m_highlightedWeaponIndex ? HighlightScale : 1.0f);
		m_weapon[i].SetPosition(position);
		m_selectedWeapon[i].SetPosition(position);
		m_weapon[i].SetScale({ scale, scale, 1.0f });
		m_selectedWeapon[i].SetScale({ scale, scale, 1.0f });
		m_weapon[i].Update();
		m_selectedWeapon[i].Update();
	}
}

void WeaponWheelUI::Render(RenderContext& rc)
{
	if (!IsVisible())
	{
		return;
	}
	//右下のメダル周囲にアイコンを出し、全画面を覆う背景は描かない。
	for (int i = 0; i < m_weaponCount; i++)
	{
		//選択中なら色付きが表示されて
		//選択中は羊皮紙の丸を使う。
		if (i == m_highlightedWeaponIndex)
		{
			m_selectedWeapon[i].Draw(rc);
		}
		else//それ以外は木の丸＋白いアイコン
		{
			m_weapon[i].Draw(rc);
		}
	}
}

//武器選択を開いたとき、強調される武器を選んでる武器にする
void WeaponWheelUI::InitSelectionWeapon()
{
	m_highlightedWeaponIndex = m_player->GetSelectedWeaponIndex();
	m_openTimer = 0.0f;
	UpdateLayout();
}

void WeaponWheelUI::UpdateSelection(float stickX, float stickY)
{
	//スティックの倒した量のしきい値
	const float threshold = 0.5f;

	//横と縦に倒した量の絶対値を見る
	if (std::abs(stickX) > std::abs(stickY))//左右の傾きの方が大きかったら
	{
		if (stickX >= threshold)
		{
			if (2 != m_highlightedWeaponIndex)
			{
				SoundManager::PlaySE(SoundManager::Effect::WeaponSelected);
			}
			m_highlightedWeaponIndex = 2;
		}
        else if (stickX <= -threshold)
        {
            if (3 != m_highlightedWeaponIndex)
            {
                SoundManager::PlaySE(SoundManager::Effect::WeaponSelected);
            }
            m_highlightedWeaponIndex = 3; // 左の剣
        }

		return;
	}

	if (stickY >= threshold)//上に量が多い
	{
		if (0 != m_highlightedWeaponIndex)
		{
			SoundManager::PlaySE(SoundManager::Effect::WeaponSelected);
		}
		m_highlightedWeaponIndex = 0; //レーザー
	}
	else if (stickY <= -threshold)
	{
		if (1 != m_highlightedWeaponIndex)
		{
			SoundManager::PlaySE(SoundManager::Effect::WeaponSelected);
		}
		m_highlightedWeaponIndex = 1; //下のボム
	}
}
