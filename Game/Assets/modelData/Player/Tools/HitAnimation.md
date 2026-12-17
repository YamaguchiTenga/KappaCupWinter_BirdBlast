# 被弾アニメーションの組み込み

モーション自体はTinyBirdDuo付属のAnimation/MISC/GetHitOneWeapon.fbxを使用。
現在のゲーム用骨格への変換と、銃を背中へ収納する補正・C++への組み込みはAI実装。
確認用プレビューと同じ骨格変換を使い、元の約0.533秒を0.3秒に短くしている。
TakeDamageの操作不能0.3秒・無敵1秒・ノックバック・攻撃キャンセルは変更していない。
Player::UpdateAnimationの先頭でm_TakingDamageを調べ、被弾中だけ最優先で再生する。
操作不能が終われば通常の姿勢選択へ戻る。死亡・ふらつきはまだ登録していない。

再生成（Blender使用）：

    blender -b --python ConvertPlayerHitAnimation.py -- <プロジェクトのフォルダ> <別の出力先>

出力されたHit_Stowed_Player.tkaをPlayerフォルダへコピーする。
操作不能の長さを変更する場合、変換ツールのoutput_durationも合わせて再生成する。
全48骨・17フレームの行列が有限であることと、銃が背中に固定されることを検証済み。
ゲーム内での最終確認は未実施。
