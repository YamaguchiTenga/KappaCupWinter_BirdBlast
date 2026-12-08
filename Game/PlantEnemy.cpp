#include "stdafx.h"
#include "PlantEnemy.h"
#include "SoundManager.h"
#include "EffectManager.h"

void PlantEnemy::InitializeModel()
{
    // 砲台らしい大きさにするため、モデルを縦横奥行きとも3倍にする。
    m_transform.m_scale = Vector3(3.0f, 3.0f, 3.0f);

    m_animationClips[ClosedIdleAnimation].Load("Assets/modelData/Enemy/02/Plant/Plant_Idle.tka");
    m_animationClips[ClosedIdleAnimation].SetLoopFlag(true);
    m_animationClips[OpeningAnimation].Load("Assets/modelData/Enemy/02/Plant/Plant_Open.tka");
    m_animationClips[OpeningAnimation].SetLoopFlag(false);
    m_animationClips[OpenIdleAnimation].Load("Assets/modelData/Enemy/02/Plant/Plant_OpenIdle.tka");
    m_animationClips[OpenIdleAnimation].SetLoopFlag(true);
    m_modelRender.Init("Assets/modelData/Enemy/02/Plant/Plant.tkm", m_animationClips, AnimationCount, enModelUpAxisY);
    m_leftEyeBone = m_modelRender.FindBoneID(L"DEF-eye.L");// 読み込んだモデルから、指定した名前の骨の番号を取得する。
    m_rightEyeBone = m_modelRender.FindBoneID(L"DEF-eye.R");
    
    m_headCollision = NewGO<CollisionObject>(0);
    m_headCollision->CreateSphere(
        m_transform.m_position,
        Quaternion::Identity,
        m_headCollisionRadius);
    // 植物自身が破棄するので、時間経過による自動削除は使わない。
    m_headCollision->SetIsEnableAutoDelete(false);
    m_headCollision->SetIsEnable(false);

    m_modelRender.PlayAnimation(ClosedIdleAnimation);
}

PlantEnemy::~PlantEnemy()
{
    // この植物が生成した頭の判定を、植物の破棄時に削除する。
    if (m_headCollision != nullptr)
    {
        DeleteGO(m_headCollision);
    }
}

void PlantEnemy::Update()
{
    //親の処理で移動・アニメーション・モデルを更新
    //UpdateModelRender()から呼ぶUpdateHeadPosition()で m_headPositionも更新される。
    Enemy::Update();
    UpdateHeadPosition();

    if (m_headCollision == nullptr)
    {
        return;
    }

    //撃破中、または無効になった植物の頭には当てられなくする
    if (!IsActive() || IsDying())
    {
        m_headCollision->SetIsEnable(false);
        return;
    }

    //更新した頭の位置へ球を移動してから判定を有効にする。
    m_headCollision->SetPosition(m_headPosition);
    m_headCollision->SetIsEnable(true);
}

Vector3 PlantEnemy::CalculateMoveVelocity() const
{
    //移動させない
    return Vector3::Zero;
}

void PlantEnemy::Attack(float deltaTime)
{
    // 射撃は見た目を確認してから追加する。
}

void PlantEnemy::UpdateAnimation()
{
    //プレイヤーを見つけた時だけ
    if (!HasNoticedPlayer())
    {
        return;
    }
    //葉を閉じてる時のアニメーションだったら
    if (m_plantAnimation == ClosedIdleAnimation)
    {
        //葉を開くアニメーションに切り替える
        m_modelRender.PlayAnimation(OpeningAnimation, 0.05f);
        m_plantAnimation = OpeningAnimation;
    }
    //葉を開き終わったら
    else if (m_plantAnimation == OpeningAnimation && !m_modelRender.IsPlayingAnimation())
    {
        //葉を開いたまま揺れる待機へ移る。
        m_modelRender.PlayAnimation(OpenIdleAnimation, 0.1f);
        m_plantAnimation = OpenIdleAnimation;
    }
}

void PlantEnemy::UpdateModelRender(const Vector3& renderPosition, float animationSpeed)
{
    Vector3 position = renderPosition;
    position.y -= m_buriedDepth * m_transform.m_scale.y;

    // m_transformの座標や当たり判定を下げず、モデルだけ地面に埋める。
    // 被弾停止や撃破中も、この同じ描画更新を通す。
    Enemy::UpdateModelRender(position, animationSpeed);
}

void PlantEnemy::UpdateHeadPosition()
{
    // どちらかの骨が見つかっていなければ、位置の計算を行わない。
    if (m_leftEyeBone < 0 || m_rightEyeBone < 0)
    {
        return;
    }

    //1本目の骨のワールド行列を取得する
    //どこにあり、どちらを向き、どれだけ拡大されているかが含まれている。
    const Matrix& leftEyeMatrix =  m_modelRender.GetBone(m_leftEyeBone)->GetWorldMatrix();

    // この骨を基準にした原点（0, 0, 0）を用意する。
    Vector3 leftEyePosition = Vector3::Zero;

    //ApplyでleftEyePositionを上書きする
    //Matrixの向き、拡大は掛け算で原点の0に掛けられるので消え、足し算の座標だけが残る
    leftEyeMatrix.Apply(leftEyePosition);

    // 2本目の骨についても、同じ方法でワールド行列を取得する。
    const Matrix& rightEyeMatrix =  m_modelRender.GetBone(m_rightEyeBone)->GetWorldMatrix();

    // 2本目の骨の原点を、ゲーム世界の座標へ変換する。
    Vector3 rightEyePosition = Vector3::Zero;
    rightEyeMatrix.Apply(rightEyePosition);

    //2つの位置のX・Y・Zを、それぞれ足して半分にする。
    //中間の位置を頭の判定を置く位置として覚える。
    m_headPosition = (leftEyePosition + rightEyePosition) * 0.5f;
}

//それぞれの武器から当たり判定を受け取り、頭に当たったかなどを調べる
bool PlantEnemy::IsHitAttack(CollisionObject* attackCollision)
{
    if (attackCollision == nullptr || !IsActive() || IsDying())
    {
        return false;
    }

    //頭に当たったら植物特有の命中として、ダメージを後の処理で変更する
    if (m_headCollision->IsHit(attackCollision))
    {
        return true;
    }

    //頭に当たらなければ、結果を親のものにし、ダメージをそのまま扱う
    return Enemy::IsHitAttack(attackCollision);
}

void PlantEnemy::TakeDamageFromAttack(
    CollisionObject* attackCollision,
    int damage,
    const Vector3& knockbackDirection)
{
    if (attackCollision == nullptr || !IsActive() || IsDying())
    {
        return;
    }

    //頭に当たってたなら
    if (m_headCollision->IsHit(attackCollision))
    {
        //受け取った基本ダメージを、植物の弱点倍率で増やす。
        const int headDamageMultiplier = 3;
        damage *= headDamageMultiplier;

        // 頭への命中SEは、音を登録した後にここで再生する。
        SoundManager::PlaySE(SoundManager::Effect::WeakpointHit);

        // 素材の大きさをゲーム内の単位へ合わせる。見た目を確認して調整する値。
        const float weakpointEffectScale = 40.0f;
        EffectManager::PlayEffect(
            EffectManager::Effect::WeakpointHit,
            m_headPosition,
            Vector3(weakpointEffectScale, weakpointEffectScale, weakpointEffectScale));
    }

    //頭への命中なら増やした値、胴体なら元の値でHPを減らす。
    TakeDamage(damage, knockbackDirection);
}