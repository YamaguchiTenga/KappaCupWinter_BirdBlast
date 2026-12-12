#pragma once
//カメラの1区間分の設定
struct CameraSetting
{
    //この区間の道の始点
    Vector3 startPosition = Vector3::Zero;
    //この区間の道の終点
    Vector3 endPosition = Vector3::Zero;

    //注視点からカメラまでの位置。どこから撮るかを決めるために使う。
    Vector3 cameraOffset{ 0.0f, 650.0f, -1300.0f };

    //プレイヤーから注視点までのずらし量。どこを見るかを決めるために使う。
    Vector3 targetOffset{ 0.0f, 150.0f, 0.0f };

    // カメラが向く水平方向へ、注視点を何単位進めるか。区間ごとの構図に使う。
    float lookAhead = 100.0f;
};

class FixedCameraController
{
public:
    void Initialize();

    // 切り替え途中も含め、現在画面に反映する設定を返す。
    const CameraSetting& GetCurrentSetting() const
    {
        return m_displaySetting;
    }

    //プレイヤーの位置から使用する区間を選ぶ
    void Update(const Vector3& playerPosition, float deltaTime);;

private:
    void SelectSection(const Vector3& playerPosition);
    void StartTransition();
    void UpdateTransition(float deltaTime);

    //登録する区間の数。設定配列の要素数と、調べる回数を揃えるために使う。
    static constexpr int CameraSettingCount = 7;
    //全区間のカメラ設定を持つ配列。位置の比較と、選ばれた設定の取得に使う
    CameraSetting m_cameraSettings[CameraSettingCount];
    //現在選ばれている区間の配列番号。
    int m_currentSettingIndex = 0;
    //現在画面に反映する設定。少しずつ値を変更するために持つ。
    CameraSetting m_displaySetting;
    //切り替え開始時の設定
    CameraSetting m_transitionStartSetting;
    //切り替え開始から経過した秒数
    float m_transitionElapsed = 0.0f;
    //次の設定へ移り終えるまでの秒数
    float m_transitionDuration = 0.8f;
};