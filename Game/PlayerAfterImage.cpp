#include "stdafx.h"
#include "PlayerAfterImage.h"
#include "Player.h"

namespace
{
	const char* PlayerModelPath = "Assets/modelData/Player/Player_WithGunMount.tkm";
	const char* PlayerSkeletonPath = "Assets/modelData/Player/Player_WithGunMount.tks";

	const float CaptureInterval = 0.05f;   // 何秒ごとに写し取るか。
	const float GhostLifeTime = 0.3f;      // 残像が消えるまでの時間（秒）。
	const float StartAlpha = 0.5f;         // 写し取った直後の濃さ。
	const float MinBoneMoveDistance = 5.0f; // 前回記録した位置から、どれかの骨がこの距離以上動いたら写す。
	const Vector3 GhostColor{ 0.45f, 0.8f, 1.0f }; // 青白い色。
}

bool PlayerAfterImage::Start()
{
	m_player = FindGO<Player>("player");

	for (int i = 0; i < GhostCount; i++)
	{
		Ghost& ghost = m_ghosts[i];

		//写し取った姿勢を入れておく骨を、プレイヤーと同じ骨格ファイルから作る。
		ghost.skeleton.Init(PlayerSkeletonPath);
		//「アニメーションで動かす骨」として扱う。こうすると、Updateのときに
		//骨ごとの行列をそのまま使ってくれるので、写し取ったワールド行列を入れるだけで姿勢を再現できる。
		ghost.skeleton.SetMarkPlayAnimation();

		ModelInitData initData;
		initData.m_tkmFilePath = PlayerModelPath;
		initData.m_fxFilePath = "Assets/shader/afterImage.fx";
		initData.m_vsEntryPointFunc = "VSMain";
		initData.m_vsSkinEntryPointFunc = "VSMainSkin"; // 骨で動くモデル用の頂点シェーダー。
		initData.m_psEntryPointFunc = "PSMain";
		initData.m_modelUpAxis = enModelUpAxisZ;        // プレイヤーと同じく、Zが上のモデル。
		initData.m_skeleton = &ghost.skeleton;         // この骨の姿勢で描く。
		initData.m_expandConstantBuffer = &ghost.parameters;
		initData.m_expandConstantBufferSize = sizeof(ghost.parameters);
		initData.m_alphaBlendMode = AlphaBlendMode_Trans; // 透明度を見て、後ろの景色と混ぜる。
		initData.m_isDepthWrite = false;                // 残像同士や本体を隠さないよう、深度は書かない。
		ghost.modelRender.InitForwardRendering(initData);
		ghost.modelRender.SetShadowCasterFlag(false);   // 残像から影は落とさない。

		ghost.parameters.color = Vector4(GhostColor.x, GhostColor.y, GhostColor.z, 0.0f);
	}
	return true;
}

void PlayerAfterImage::Capture()
{
	Ghost& ghost = m_ghosts[m_nextGhostIndex];
	//次はひとつ先の残像を使う。最後まで行ったら0番に戻る。
	m_nextGhostIndex = (m_nextGhostIndex + 1) % GhostCount;

	//プレイヤーの骨のワールド行列を、そのまま残像の骨へ写す。
	const int boneCount = ghost.skeleton.GetNumBones();
	for (int bone = 0; bone < boneCount; bone++)
	{
		ghost.skeleton.SetBoneLocalMatrix(bone, m_player->GetBoneWorldMatrix(bone));
	}
	//写した行列はすでにワールドの位置なので、単位行列（何も動かさない行列）を掛けて確定させる。
	ghost.skeleton.Update(g_matIdentity);

	ghost.position = m_player->GetPosition();
	ghost.rotation = m_player->GetRotation();
	ghost.scale = m_player->GetScale();
	ghost.age = 0.0f;
	ghost.isActive = true;
	m_hasCapturedPose = true;
}

bool PlayerAfterImage::HasPoseChanged() const
{
	// SPEEDを使い始め、まだ比較する姿勢がなければ、最初の1体を記録する。
	if (!m_hasCapturedPose)
	{
		return true;
	}

	// 次に書き込む番号の1つ前が、最後に記録した残像。0の前は配列の末尾に戻す。
	const int lastIndex = (m_nextGhostIndex + GhostCount - 1) % GhostCount;
	const Ghost& lastGhost = m_ghosts[lastIndex];
	for (int bone = 0; bone < lastGhost.skeleton.GetNumBones(); ++bone)
	{
		// それぞれの骨の原点を変換し、ステージ内の実際の座標を取り出す。
		Vector3 currentPosition = Vector3::Zero;
		m_player->GetBoneWorldMatrix(bone).Apply(currentPosition);
		Vector3 previousPosition = Vector3::Zero;
		lastGhost.skeleton.GetBone(bone)->GetWorldMatrix().Apply(previousPosition);
		if ((currentPosition - previousPosition).Length() >= MinBoneMoveDistance)
		{
			return true;
		}
	}
	return false;
}

void PlayerAfterImage::Update()
{
	if (m_player == nullptr)
	{
		return;
	}
	const float deltaTime = g_gameTime->GetFrameDeltaTime();

	//SPEED中は記録間隔を空け、前回から骨の位置が一定以上変わったときに写し取る。
	if (m_player->GetAbilityController().IsSpeedActive())
	{
		m_captureTimer += deltaTime;
		if (m_captureTimer >= CaptureInterval && HasPoseChanged())
		{
			m_captureTimer = 0.0f;
			Capture();
		}
	}
	else
	{
		//SPEEDが始まった瞬間にすぐ1体目を出せるよう、時間をためておく。
		m_captureTimer = CaptureInterval;
		m_hasCapturedPose = false;
	}

	//残像を古くしていき、だんだん透明にする。SPEEDが終わっても、出ている残像は最後まで消えていく。
	const Vector3 cameraPosition = g_camera3D->GetPosition();
	for (Ghost& ghost : m_ghosts)
	{
		if (!ghost.isActive)
		{
			continue;
		}
		ghost.age += deltaTime;
		if (ghost.age >= GhostLifeTime)
		{
			ghost.isActive = false;
			continue;
		}
		//経過時間の割合（0〜1）に合わせて、濃さをStartAlphaから0へ下げる。
		const float remain = 1.0f - ghost.age / GhostLifeTime;
		ghost.parameters.color.w = StartAlpha * remain;
		ghost.parameters.eyePos = Vector4(cameraPosition.x, cameraPosition.y, cameraPosition.z, 1.0f);

		//位置は、画面に映っているかの判定のために渡す（姿勢は骨に入っている）。
		ghost.modelRender.SetTRS(ghost.position, ghost.rotation, ghost.scale);
		ghost.modelRender.Update();
	}
}

void PlayerAfterImage::Render(RenderContext& rc)
{
	for (Ghost& ghost : m_ghosts)
	{
		if (ghost.isActive)
		{
			ghost.modelRender.Draw(rc);
		}
	}
}
