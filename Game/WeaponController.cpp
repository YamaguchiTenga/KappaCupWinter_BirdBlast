#include "stdafx.h"
#include <utility>//std::moveを使うためのもの
#include "WeaponController.h"

// 各武器の実物を生成するため、派生クラスの定義が必要。
// h側ではWeaponの配列で所有するため、各派生クラスの前方宣言は不要。
#include "LaserWeapon.h"
#include"BombWeapon.h"
#include "EnemyManager.h"
#include"WindWeapon.h"
#include "SwordWeapon.h"

void WeaponController::Initialize(BulletManager* bulletManager)
{
	// 既存のEnemyManagerを取得し、照準で必要な武器へ渡す。
	auto enemyManager = FindGO<EnemyManager>("enemyManager");

	//レーザーを作る
	auto laserWeapon = std::make_unique<LaserWeapon>();//autoでstd::unique_ptr<LaserWeapon>型を省略している

	//PlayerのStartからInitializeへ渡されたBulletManagerのポインターを、
	//武器へ渡し、発射の依頼先として覚えさせる。
	laserWeapon->SetBulletManager(bulletManager);
	// 短押し射撃で補正先の敵を探せるよう、敵一覧を渡す。
	laserWeapon->SetEnemyManager(enemyManager);

	//配列の0番へ所有権を移す。管理と削除の責任ごと渡す
	m_weapons[0] = std::move(laserWeapon);

	//ボム
	auto bombWeapon = std::make_unique<BombWeapon>();
	bombWeapon->SetBulletManager(bulletManager);
	bombWeapon->SetEnemyManager(enemyManager);
	m_weapons[1] = std::move(bombWeapon);

	auto windWeapon = std::make_unique<WindWeapon>();
	windWeapon->Initialize(enemyManager);
	m_weapons[2] = std::move(windWeapon);

	// 左の4枠目は剣。敵一覧を渡し、武器自身が接触判定を調べる。
	auto swordWeapon = std::make_unique<SwordWeapon>();
	swordWeapon->Initialize(enemyManager);
	m_weapons[3] = std::move(swordWeapon);
}

void WeaponController::Update(float deltaTime, float cooldownRate)
{
	for (auto& weapon : m_weapons)//ここのautoはstd::unique_ptr<Weapon>への参照
	{
		if (weapon)//中身がnullptrじゃなければ
		{
			weapon->Update(deltaTime, cooldownRate);//WeaponのUpdateを読んで、全ての武器共通の処理を行う
		}
	}
}	

WeaponAttackResult WeaponController::HandleAttack(const WeaponAttackContext& context)
{
	auto& weapon = m_weapons[m_selectedWeaponIndex];//選択番号に対応する配列の要素を参照する。

	if (weapon)
	{
		// 待ち時間中は構え・照準・構え音の処理へ進めず、前の構えも解除する。
		if (!weapon->CanStartAttack() && !weapon->ShouldUpdateDuringCooldown())
		{
			weapon->AttackCansel();
			return WeaponAttackResult::None;
		}
		return weapon->HandleAttack(context);
	}

	return WeaponAttackResult::None;
}

bool WeaponController::CanStartAttack() const
{
	const auto& weapon = m_weapons[m_selectedWeaponIndex];
	if (weapon)
	{
		return weapon->CanStartAttack();
	}
	return false;
}

//風が使われてるかどうか。親クラスの関数がfalseを返すようになっているので、overrideしている風以外はfalseになる
bool WeaponController::IsWindActive() const
{
	const auto& weapon = m_weapons[m_selectedWeaponIndex];

	if (weapon != nullptr)
	{
		return weapon->IsWindActive();
	}

	return false;
}

bool WeaponController::IsMovementAndRotationLocked() const
{
	for (const auto& weapon : m_weapons)
	{
		if (weapon && weapon->IsMovementAndRotationLocked())
		{
			return true; //どれか1つでも制限中なら、playerから移動を制限する。
		}
	}

	return false;
}

bool WeaponController::IsMoveInputLocked() const
{
	const auto& weapon = m_weapons[m_selectedWeaponIndex];

	if (weapon)//nullptrじゃないなら
	{
		return weapon->IsMoveInputLocked();//それぞれの武器のm_wasAttackHeldの状態を返す
	}

	return false;
}

void WeaponController::SelectWeapon(int index)
{
	const auto& weapon = m_weapons[m_selectedWeaponIndex];

	if (!m_weapons[index])//この枠には武器が登録されていない
	{
		return; 
	}
	if (index == m_selectedWeaponIndex)//同じ武器なら切り替えない
	{
		return;
	}

	weapon->OnDeselected();
	m_selectedWeaponIndex = index;
}

void WeaponController::AttackCansel()
{
	const auto& weapon = m_weapons[m_selectedWeaponIndex];

	if (weapon)//nullptrじゃないなら
	{
		weapon->AttackCansel();
	}

}
// 選択中の武器が要求した移動と、攻撃アニメーションの状態をPlayerへ渡す。
Vector3 WeaponController::GetAttackMoveVelocity(float deltaTime) const
{
    const auto& weapon = m_weapons[m_selectedWeaponIndex];
    if (weapon != nullptr) return weapon->GetAttackMoveVelocity(deltaTime);
    return Vector3::Zero;
}

WeaponAnimationState WeaponController::GetAnimationState() const
{
	//選択中の武器を入れる
    const auto& weapon = m_weapons[m_selectedWeaponIndex];
	//その武器が存在してるなら
	if (weapon != nullptr)
	{
		//アニメーションの状態を取得する
		//WeaponAnimationStateの中身を受け取っている
		return weapon->GetAnimationState();
	}
	//もし存在してなければ、初期値の攻撃状態無し、が使われる
    return {};
}
