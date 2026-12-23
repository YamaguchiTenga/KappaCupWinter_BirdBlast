#include "stdafx.h"
#include "SoundManager.h"
#include "sound/SoundEngine.h"

void SoundManager::Initialize()
{
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::Laser), "Assets/SE/Laser.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::PowerLaser), "Assets/SE/PowerLaser.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::BombReady), "Assets/SE/BombReady.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::BombThrow), "Assets/SE/BombThrow.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::BombExplosion), "Assets/SE/BombExplosion.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::AttackHit), "Assets/SE/AttackHit.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::EnemyDeath), "Assets/SE/EnemyDeath.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::WeaponSelected), "Assets/SE/WeaponSelected.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::WeaponDecided), "Assets/SE/WeaponDecided.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::Notice), "Assets/SE/Notice.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::WeakpointHit), "Assets/SE/WeakpointHit_Audiostock10633.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::Footstep), "Assets/SE/Footstep_Audiostock805950_Low.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::AbilityActivated), "Assets/SE/AbilityActivate_Audiostock60298.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::AbilityDeactivated), "Assets/SE/AbilityDeactivate_Audiostock150311.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::SwordPowerDash), "Assets/SE/SwordPowerDash_Audiostock1215936.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::SwordAirSpin), "Assets/SE/SwordAirSpin_Audiostock1618895_2x.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::SwordGroundSlash), "Assets/SE/SwordGroundSlash_Audiostock1534687.wav");
    // 検証用から移した効果音。実際に発射・ジャンプ・着地したときに呼び分ける。
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::MushroomShot), "Assets/SE/MushroomShot.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::BatShot), "Assets/SE/BatShot.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::GoblinArrowShot), "Assets/SE/GoblinArrowShot.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::PlantSeedShot), "Assets/SE/PlantSeedShot.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::PlayerJump), "Assets/SE/PlayerJump.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(Effect::PlayerLand), "Assets/SE/PlayerLand.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(StageBgm::Forest), "Assets/BGM/BGM1.wav");
    g_soundEngine->ResistWaveFileBank(static_cast<int>(StageBgm::Canyon), "Assets/BGM/BGM2.wav");
}

void SoundManager::PlayStageBGM(StageBgm bgm)
{
    const int bgmId = static_cast<int>(bgm);
    // 同じBGMの指定は毎フレーム届く。再生成せず、現在の続きから流す。
    if (m_bgm != nullptr && m_currentBgmId == bgmId)
    {
        return;
    }
    // 次の曲が登録されていないときは、現在の曲を止めずにそのままにする。
    if (!g_soundEngine->GetWaveFileBank().FindWaveFile(bgmId))
    {
        return;
    }

    StopBGM();
    m_bgm = NewGO<SoundSource>(0);
    m_bgm->Init(bgmId);
    m_bgm->SetVolume(0.35f);
    m_bgm->Play(true);
    m_currentBgmId = bgmId;
}

void SoundManager::StopBGM()
{
    if (m_bgm == nullptr)
    {
        return;
    }

    m_bgm->Stop();
    DeleteGO(m_bgm);
    m_bgm = nullptr;
    m_currentBgmId = -1;
}

void SoundManager::PlaySE(Effect effect)
{
    const int soundId = static_cast<int>(effect);//enum classはintにならないので変換
    if (!g_soundEngine->GetWaveFileBank().FindWaveFile(soundId))
    {
        return;
    }

    //発射ごとに再生する。ループしない音は再生終了後にエンジンが破棄する。
    auto* sound = NewGO<SoundSource>(0);
    sound->Init(soundId);
    // 足音は検証用と同じ音量にする。ほかの効果音の音量には影響させない。
    if (effect == Effect::Footstep)
    {
        sound->SetVolume(0.5f);
    }
    sound->Play(false);
}
