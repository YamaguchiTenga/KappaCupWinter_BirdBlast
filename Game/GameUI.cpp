#include "stdafx.h"
#include "GameUI.h"
#include "AbilityScreenUI.h"
#include "HeatGaugeUI.h"
#include "WeaponUI.h"
#include "PlayerHpUI.h"
#include"WeaponWheelUI.h"

GameUI::~GameUI()
{
    if (m_abilityScreenUI != nullptr)
    {
        DeleteGO(m_abilityScreenUI);
    }

    // このクラスで生成したヒートゲージUIを破棄する。
    if (m_heatGaugeUI != nullptr)
    {
        DeleteGO(m_heatGaugeUI);
    }

    if (m_weaponUI != nullptr)
    {
        DeleteGO(m_weaponUI);
    }

    if (m_playerHpUI != nullptr)
    {
        DeleteGO(m_playerHpUI);
    }

    if (m_weaponWheelUI != nullptr)
    {
        DeleteGO(m_weaponWheelUI);
    }
}

bool GameUI::Start()
{
    // 生成後の更新・描画はエンジンが呼び出す。
    // 暗転をHPやゲージより先に描くため、最初に生成する。
    m_abilityScreenUI = NewGO<AbilityScreenUI>(0, "abilityScreenUI");
    m_heatGaugeUI = NewGO<HeatGaugeUI>(0, "heatGaugeUI");
    m_weaponUI = NewGO<WeaponUI>(0, "weaponUI");
    m_playerHpUI = NewGO<PlayerHpUI>(0, "playerHpUI");
    m_weaponWheelUI = NewGO<WeaponWheelUI>(0, "weaponWheelUI");

    // HPは左下、武器は右下にまとめて、画面の上はステージを見やすいように空けておく。
    // HPの位置は、左端の宝石の中心。
    m_playerHpUI->SetPosition(Vector3(-880.0f, -465.0f, 0.0f));
    // 武器のメダル・熱の輪・十字の選択は、同じ中心に重ねる（右スティックと同じ右側）。
    const Vector3 weaponCenter{ 735.0f, -325.0f, 0.0f };
    m_weaponUI->SetPosition(weaponCenter);
    m_heatGaugeUI->SetPosition(weaponCenter);
    m_weaponWheelUI->SetPosition(weaponCenter);
    return true;
}

//Gameに呼ばせる
void GameUI::SetWeaponWheelVisible(bool isVisible, float stickX, float stickY)
{
    //ホイールを閉じていて、開こうとする瞬間だけ
    if (isVisible && !m_weaponWheelUI->IsVisible())
    {
        m_weaponWheelUI->InitSelectionWeapon();
    }

    m_weaponWheelUI->SetVisible(isVisible);//表示状態を変更
    // 選択アイコンと状態の旗が重ならないよう、選択中だけ旗を隠す。
    m_heatGaugeUI->SetBannerHidden(isVisible);

    if (isVisible)//表示をtrueにするなら
    {
        m_weaponWheelUI->UpdateSelection(stickX, stickY);//スティックの倒した量を渡す
        // 武器選択中はGame以外の通常更新が止まるため、開く演出だけここから進める。
        m_weaponWheelUI->Update();
    }
}

int GameUI::GetHighlightedWeaponIndex() const
{
    return m_weaponWheelUI->GetHighlightedWeaponIndex();
}