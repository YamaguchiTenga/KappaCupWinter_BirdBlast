#pragma once

class Player;

//SPEED中に、プレイヤー（鳥）の通った跡へ青白い残像を残す。
//
//しくみ：
//・少し時間がたつごとに、その瞬間のプレイヤーの「骨の姿勢」を写し取り、残像の1体に覚えさせる。
//・残像は写し取った姿勢のまま止まり、だんだん透明になって消える。
//・残像は、光の計算をしない専用シェーダー（afterImage.fx）で、半透明に描く。
//　輪郭（カメラから見て横を向いている面）ほど明るく、濃くして、残像らしく見せる。
class PlayerAfterImage : public IGameObject
{
public:
	bool Start() override;
	void Update() override;
	void Render(RenderContext& rc) override;

private:
	//シェーダー（afterImage.fx の AfterImageCb）へ送る値。
	//GPUへ送るデータは16バイト単位でそろえる決まりがあるので、Vector4で並べる。
	struct ShaderParameters
	{
		Vector4 color;     // rgb：残像の色、a：濃さ（0で見えない）
		Vector4 eyePos;    // xyz：カメラの位置（輪郭を光らせる計算に使う）
	};

	//残像1体分のデータ。
	struct Ghost
	{
		ModelRender modelRender;   // 残像の見た目。
		Skeleton skeleton;         // 写し取った姿勢を覚えておく骨。
		ShaderParameters parameters;
		Vector3 position;          // 写し取ったときの位置（画面外かどうかの判定に使う）。
		Quaternion rotation;
		Vector3 scale;
		float age = 0.0f;          // 写し取ってからの経過時間（秒）。
		bool isActive = false;     // 今、表示しているか。
	};

	//今のプレイヤーの姿勢を、次の残像へ写し取る。
	void Capture();
	// 最後に写した姿勢と比べ、どれかの骨の位置が一定以上変わったか。
	bool HasPoseChanged() const;

	static const int GhostCount = 6;  // 同時に出せる残像の数。

	const Player* m_player = nullptr;
	Ghost m_ghosts[GhostCount];
	int m_nextGhostIndex = 0;          // 次に上書きする残像の番号。古いものから順に使い回す（リングバッファ）。
	float m_captureTimer = 0.0f;       // 前に写し取ってからの経過時間。
	bool m_hasCapturedPose = false; // 比較できる姿勢を記録済みか。SPEEDを解除したらfalseに戻す。
};
