#include "stdafx.h"
#include "LoadingBirdParade.h"
#include <cstdlib>
#include <ctime>

namespace
{
    const char* SheetFiles[] = {
        "Assets/UI/Loading/BirdWalk_Normal.DDS",
        "Assets/UI/Loading/BirdWalk_Power.DDS",
        "Assets/UI/Loading/BirdWalk_Speed.DDS",
    };
    const float BirdSize = 220.0f;          // 画面に描く大きさ（ピクセル）
    const float FrameCount = 12.0f;         // シートのコマの数
    // 画面の左右の外（ここから出てきて、ここで消える）。画面の幅は1920なので、半分の960より外。
    const float StartX = -1100.0f;
    const float EndX = 1100.0f;
    // 歩く高さの範囲（画面の下のほう）。
    const float MinY = -420.0f;
    const float MaxY = -150.0f;
    // 歩く速さ（1秒に進むピクセル）と、歩くアニメーション1周の時間（秒）。
    const float NormalSpeed = 300.0f;
    const float NormalCycle = 0.55f;
    const float FastSpeed = 680.0f;         // スピードの鳥
    const float FastCycle = 0.30f;
    // 残像：本体からどれだけ後ろに、どれだけ薄く出すか。
    const float GhostSpacing = 70.0f;
    const float GhostAlpha[] = { 0.45f, 0.2f };

    float RandomRange(float min, float max)
    {
        return min + (max - min) * (static_cast<float>(std::rand()) / static_cast<float>(RAND_MAX));
    }

    // シートの1コマを描くスプライトを作る。paramsは毎フレームシェーダーへ送られる。
    template <class Params>
    void InitSheetSprite(SpriteRender& sprite, const char* file, Params* params)
    {
        SpriteInitData initData{};
        initData.m_ddsFilePath[0] = file;
        initData.m_width = static_cast<UINT>(BirdSize);
        initData.m_height = static_cast<UINT>(BirdSize);
        initData.m_alphaBlendMode = AlphaBlendMode_Trans;
        initData.m_fxFilePath = "Assets/shader/birdSheet.fx";
        initData.m_expandConstantBuffer = params;
        initData.m_expandConstantBufferSize = sizeof(*params);
        sprite.Init(initData);
    }
}

void LoadingBirdParade::Init()
{
    // 乱数の種を、起動するたびに変える（最初の1回だけ）。
    static bool isSeeded = false;
    if (!isSeeded)
    {
        std::srand(static_cast<unsigned int>(std::time(nullptr)));
        isSeeded = true;
    }
    for (int i = 0; i < SlotCount; ++i)
    {
        Slot& slot = m_slots[i];
        slot.kind = static_cast<Kind>(i);   // 枠の番号＝種類
        InitSheetSprite(slot.body, SheetFiles[slot.kind], &slot.bodyParams);
        if (slot.kind == Kind_Speed)
        {
            for (int g = 0; g < GhostCount; ++g)
            {
                InitSheetSprite(slot.ghosts[g], SheetFiles[Kind_Speed], &slot.ghostParams[g]);
            }
        }
    }
    // ロード画面はすぐ消えることもあるので、最初の1羽は画面の左のほうから歩き始める。
    Spawn(RandomRange(-850.0f, -450.0f));
}

void LoadingBirdParade::Spawn(float startX)
{
    // 通常・パワー・スピードから、ランダムに1つ選ぶ。
    m_current = std::rand() % SlotCount;
    Slot& slot = m_slots[m_current];
    slot.isWalking = true;
    slot.x = startX;
    slot.y = RandomRange(MinY, MaxY);
    slot.speed = slot.kind == Kind_Speed ? FastSpeed : NormalSpeed;
    slot.animTime = RandomRange(0.0f, 1.0f);   // 歩き出しの足の位置をばらけさせる
}

void LoadingBirdParade::Update(float deltaTime, bool canSpawn)
{
    // 誰も歩いていなければ、次の鳥を左の画面外から出す。
    if (m_current < 0)
    {
        if (!canSpawn) return;
        Spawn(StartX);
    }
    Slot& slot = m_slots[m_current];
    slot.x += slot.speed * deltaTime;
    slot.animTime += deltaTime;
    // 右の画面外まで行ったら（残像も見えなくなったら）、この鳥は終わり。次のフレームで次の鳥を出す。
    if (slot.x > EndX + GhostSpacing * GhostCount)
    {
        slot.isWalking = false;
        m_current = -1;
        return;
    }
    UpdateSprites(slot);
}

void LoadingBirdParade::UpdateSprites(Slot& slot)
{
    const float cycle = slot.kind == Kind_Speed ? FastCycle : NormalCycle;
    // 1周の時間の中での進み具合から、描くコマを決める（0〜11）。
    float phase = slot.animTime / cycle;
    phase -= static_cast<float>(static_cast<int>(phase));
    const float frame = static_cast<float>(static_cast<int>(phase * FrameCount));

    slot.bodyParams.frame = frame;
    slot.body.SetPosition(Vector3(slot.x, slot.y, 0.0f));
    slot.body.SetMulColor(Vector4(1.0f, 1.0f, 1.0f, m_alpha));
    slot.body.Update();
    if (slot.kind != Kind_Speed) return;
    for (int g = 0; g < GhostCount; ++g)
    {
        // 残像は少し前のコマにして、走っている感じを出す。
        float ghostFrame = frame - static_cast<float>(g + 1) * 2.0f;
        if (ghostFrame < 0.0f) ghostFrame += FrameCount;
        slot.ghostParams[g].frame = ghostFrame;
        slot.ghosts[g].SetPosition(Vector3(slot.x - GhostSpacing * (g + 1), slot.y, 0.0f));
        // 残像は少し青白く、薄くする。
        slot.ghosts[g].SetMulColor(Vector4(0.7f, 0.9f, 1.0f, GhostAlpha[g] * m_alpha));
        slot.ghosts[g].Update();
    }
}

void LoadingBirdParade::Draw(RenderContext& rc)
{
    if (m_current < 0) return;
    Slot& slot = m_slots[m_current];
    // 残像を先に描き、本体を上に重ねる。
    if (slot.kind == Kind_Speed)
    {
        for (int g = GhostCount - 1; g >= 0; --g) slot.ghosts[g].Draw(rc);
    }
    slot.body.Draw(rc);
}
