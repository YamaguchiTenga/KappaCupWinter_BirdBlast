#pragma once
#include"UIBase.h"

class Player;

//右スティックを倒して選択中の間だけ出す、武器選択の十字アイコン。
//右下の武器のメダルから、上・下・右・左に武器の丸が飛び出すように出てくる。
//倒している方向の武器は、羊皮紙の丸＋色付きアイコンにして少し大きく出す。
//m_position には、メダルの中心を入れる（GameUIが決める）。
class WeaponWheelUI : public UIBase
{
public:
	bool Start() override;
	void Update() override;
	void Render(RenderContext& rc)override;

	//開いた瞬間に呼ばれる。強調する武器を今の武器にして、飛び出す演出を最初から始める。
	void InitSelectionWeapon();

	void UpdateSelection(float stickX, float stickY);

	//選択した武器を返す
	int GetHighlightedWeaponIndex()
	{
		return m_highlightedWeaponIndex;
	}
private:
	//丸の位置と大きさを、飛び出す演出の進み具合に合わせて更新する。
	void UpdateLayout();

	const Player* m_player = nullptr;
	static constexpr int m_weaponCount = 3;//配列のサイズに使うにはconstではなくこの書き方
	SpriteRender m_weapon[m_weaponCount];
	SpriteRender m_selectedWeapon[m_weaponCount];
	SpriteRender m_emptySlotRender;//左の空き枠。近接武器ができたらここに入れる

	int m_highlightedWeaponIndex = 0;
	float m_openTimer = 0.0f;//開いてからの経過時間
};
