#pragma once
#include"UIBase.h"

class Player;

//熱ゲージ。武器のメダルを囲む輪が、熱がたまるにつれて黄色→赤に染まっていく。
//SPEED / POWER / OVERHEAT のときは、メダルの上に色違いの旗を出して状態を知らせる。
//m_position には、メダルの中心を入れる（GameUIが決める）。
class HeatGaugeUI : public UIBase
{
public:
	bool Start() override;
	void Update() override;
	void Render(RenderContext& rc)override;

	//武器を選んでいる間は、上に出る十字のアイコンと重なるので旗を隠す。
	void SetBannerHidden(bool isHidden)
	{
		m_isBannerHidden = isHidden;
	}
private:
	//旗の種類。どれも出さないときはNone。
	enum class BannerType
	{
		None,
		Speed,
		Power,
		Overheat,
	};

	Player* m_player = nullptr;
	float m_fillRatio = 0.0f;//ゲージの表示割合。0で空、1でマックス
	float m_time = 0.0f;//OVERHEATの点滅に使う、経過時間
	BannerType m_bannerType = BannerType::None;
	bool m_isBannerHidden = false;
private:
	SpriteRender m_trackRender;//輪の空の部分（暗い木の色）
	SpriteRender m_fillRender;//熱の色で染まる輪
	SpriteRender m_speedBannerRender;//青い旗
	SpriteRender m_powerBannerRender;//金色の旗
	SpriteRender m_overheatBannerRender;//赤い旗
	FontRender m_bannerText;
};
