# 剣を持ったジャンプ姿勢（AI制作）

Sword_Ready_Player.tkaを土台に、既存のJump_Player.tka・Fall_Player.tkaから両脚・空いている翼・頭・尾の動きを移した。
剣を持つ手（骨格名Hand_L）と背中の銃（Weapon_R）の位置・向きは構えと同じに保つ。
Player::UpdateAnimationで、攻撃中ではないときだけ上昇・落下に合わせて選ぶ。着地後は待機か歩行へ戻す。
剣の空中攻撃・POWER突進は従来の姿勢を優先。通常ジャンプの前回り演出への変更はしていない。

再生成（NumPyを使えるPythonが必要）：

    python GenerateSwordJump.py <プロジェクトのフォルダ> <別の出力先>

出力されたSword_Jump_Player.tkaとSword_Fall_Player.tkaをPlayerフォルダへコピーする。
全フレームの行列が有限であること、剣を持つ手と収納した銃が構えと同じ位置・向きになることを確認済み。
モデルを使った姿勢のプレビューを確認済み。ゲーム内での最終確認は未実施。
