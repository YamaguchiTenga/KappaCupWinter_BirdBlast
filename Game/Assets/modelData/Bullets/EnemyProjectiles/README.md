# 敵弾モデル（AI制作）

キノコ：黄緑の胞子。コウモリ：紫の大小2本の音波リング。
外部のモデル・画像は使わず、形状と色を生成しています。
ゲーム座標はYが高さ、+Zが進行方向です。原点が弾の命中判定の中心です。
TKMとDDSがゲーム用、OBJとMTLはBlender等で確認するためのものです。
PythonとNumPyでGenerateEnemyProjectiles.pyを実行すると再生成できます。
EnemyBullet.cppで選択し、当たり判定・威力・弾速は既存の処理を使用します。
