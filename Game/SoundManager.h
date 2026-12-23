#pragma once

namespace nsK2EngineLow
{
    class SoundSource;
}

class SoundManager
{
public:
    //音声バンクへの登録と再生で共通して使う効果音の種類。
    enum class Effect
    {
        Laser = 0,
        PowerLaser = 1,
        BombReady = 2,
        BombThrow = 3,
        BombExplosion = 4,
        AttackHit = 5,
        EnemyDeath = 6,
        WeaponSelected = 7,
        WeaponDecided = 8,
        Notice = 9,
        WeakpointHit = 10,
        Footstep = 11,
        AbilityActivated = 12,
        AbilityDeactivated = 13,
        SwordPowerDash = 14,
        SwordAirSpin = 15,
        SwordGroundSlash = 16,
        // 敵ごとの発射音とプレイヤーのジャンプ・着地音。既存の番号は変えない。
        MushroomShot = 17,
        BatShot = 18,
        GoblinArrowShot = 19,
        PlantSeedShot = 20,
        PlayerJump = 21,
        PlayerLand = 22
    };

    // ステージ用BGMの登録番号。SEの番号とは重ならない番号を使う。
    enum class StageBgm
    {
        Forest = 100,
        Canyon = 101,
    };

    void Initialize();
    // 同じ曲なら再生を続け、違う曲を指定したときだけ切り替える。
    void PlayStageBGM(StageBgm bgm = StageBgm::Forest);
    void StopBGM();
    static void PlaySE(Effect effect);//staticなので他のクラスでincludeするだけで呼べる
private:
    int m_currentBgmId = -1; // 再生中の曲の番号。-1は未再生。同じ曲の再開を防ぐために使う。
    nsK2EngineLow::SoundSource* m_bgm = nullptr;
};
