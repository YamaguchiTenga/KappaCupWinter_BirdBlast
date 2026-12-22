// Dedicated, unlit additive material. UV.x identifies the model layer

//パワーレーザー専用の見た目を作るHLSL。通常のライトの明るさは計算しない。

// cbufferはC++からGPUへ渡す値のまとまり
// b0はモデル描画側が設定する行列用の場所
cbuffer ModelCb : register(b0)
{
    // モデル内の座標から、ゲーム世界の座標へ変換する行列。
    float4x4 mWorld;
    // 世界の座標から、カメラを基準にした座標へ変換する行列。
    float4x4 mView;
    // カメラ基準の座標を、画面へ投影するための行列。
    float4x4 mProj;
};
// b1は見た目専用の追加データ。C++のBeamVisualParametersと同じ順番で並べる。
cbuffer BeamCb : register(b1)
{
    // C++のanimationに対応。elapsedTime.xがShowからの経過秒数で、残りの成分は未使用。
    float4 elapsedTime; // x: 経過秒数、y・z・w: 未使用
    // C++から届くカメラ位置。明るさの計算にはxyzだけを使う。
    float4 eyePosition;
};
// 頂点シェーダーへ入るモデルの情報。コロンの後ろは、その値の役割を表す。
struct VSInput
{
    // モデル内の頂点位置。float3はx・y・zの3つの値を持つ。
    float3 position : POSITION;
    // 頂点の法線。モデル表面がどちらへ向いているかを表す。
    float3 normal : NORMAL;
    // このモデルではUVを画像参照ではなく演出データとして使う。
    // xは層の種類、yは流れる部分の初期位置を区別する値。
    float2 uv : TEXCOORD0;
};
// 頂点シェーダーからピクセルシェーダーへ渡す情報。
// 位置や法線などは、描画する三角形の内部でGPUによって補間される。
struct PSInput
{
    // GPUが描画位置として使う特別な出力。
    float4 position : SV_POSITION;
    // ワールド座標。カメラから見た方向を求めるために使う。
    float3 worldPosition : TEXCOORD0;
    // ワールド方向へ変換した法線。ピクセル側で正規化して使う。
    float3 normal : TEXCOORD1;
    // モデルのUVに埋めてある、層の種類と初期位置を引き継ぐ。
    // TEXCOORDという名前でも、画像のUV以外の値を渡してよい。
    float2 layer : TEXCOORD2;
    // モデル内での前後位置。光の始点・終点付近を薄くする計算に使う。
    float localZ : TEXCOORD3;
};
// 頂点ごとに呼ばれる処理。形を少し動かしてから、画面へ表示する座標を求める。
PSInput VSMain(VSInput input)
{
    PSInput output;
    // 元の位置を直接使わず、これから動かす位置としてコピーする。
    float3 p = input.position;
    // UV.xの値を層の識別番号として読み、芯・外側・リングなどで処理を分ける。
    float tag = input.uv.x;
    // C++側で毎フレーム加算される経過時間を、分かりやすい名前で受け取る。
    float time = elapsedTime.x;
    // sinは-1〜1の間で波打つ。1に足すことで、太さを約0.975〜1.025倍に変える。
    // time * 50.0で脈動の速さを、p.z * 0.018で前後位置ごとの波のずれを作る。
    float pulse = 1.0 + 0.025 * sin(time * 50.0 + p.z * 0.018);
    // 芯や周囲の筒に相当する層だけ、XY方向の太さを少し脈動させる。
    if (tag < 3.0)
        p.xy *= pulse;
    // リングなどの流れる層は、Z方向へ動かす。
    if (tag > 4.5)
    {
        // fracは小数部分を取り出す関数。0〜1未満を繰り返す、移動用の割合を作る。
        // UV.yで各部分の初期位置をずらし、time * 2.0で1秒に2周進める。
        float travel = frac(input.uv.y + time * 2.0);
        // 元の割合との差に長さ1000を掛け、モデル内のZ位置を移動させる。
        // 割合が1を超えたら0側へ戻るので、何度も前方へ流れるように見える。
        p.z += (travel - input.uv.y) * 1000.0;
        // 流れる層のうちこの範囲では、奥へ進むほど輪の半径も少し大きくする。
        // 0.78 + travel * 0.35なので、半径の倍率は約0.78〜1.13になる。
        if (tag < 5.5)
            p.xy *= 0.78 + travel * 0.35;
    }
    // 動かした頂点をワールド座標へ変換する。末尾の1は、位置の平行移動も反映するため。
    float4 world = mul(mWorld, float4(p, 1.0));
    // ワールド→カメラ基準→画面への投影、という順番で座標を変換する。
    output.position = mul(mProj, mul(mView, world));
    // ピクセル側で見る方向を計算できるよう、ワールド座標も保存する。
    output.worldPosition = world.xyz;
    // 法線は方向なので、平行移動を含まない行列の3×3部分で変換する。
    output.normal = mul((float3x3)mWorld, input.normal);
    // 形を動かしても層の識別番号は変えず、ピクセル側へ渡す。
    output.layer = input.uv;
    // 変換前のZ位置を渡し、モデルの長さに沿った明るさの調整に使う。
    output.localZ = p.z;
    return output;
}
// 画面上のピクセルごとに呼ばれ、最終的な色を返す。SV_Target0は描画先の色を表す。
float4 PSMain(PSInput input) : SV_Target0
{
    // 頂点側から受け取った層の識別番号で、使う色や明るさを切り替える。
    float tag = input.layer.x;
    // RGB（赤・緑・青）の順で、層ごとの色を入れる。
    float3 colour;
    // 色に掛ける強さ。1ならそのまま、0なら光の色を足さない。
    float strength = 1.0;
    // 中心の白い芯。RGBを同じ値にし、周囲より強い光にする。
    // ここでは1を超える色の値も使い、光の強さを表している。
    if (tag < 0.5)
        colour = float3(1.8, 1.8, 1.8);
    // 芯の周囲の青い層。緑・青を中心にしたRGBで水色系の光を作る。
    else if (tag < 1.5)
        colour = float3(0.009, 0.15, 0.39);
    // さらに外側の薄い青。色の値を小さくし、加算で白くなりすぎるのを抑える。
    else if (tag < 2.5)
        colour = float3(0.0, 0.0175, 0.05);
    // 外側の光は、カメラから見た面の向きによって明るさを変える。
    else if (tag < 4.5)
    {
        // そのピクセルからカメラへの向きを求め、normalizeで長さ1にする。
        float3 viewDirection = normalize(eyePosition.xyz - input.worldPosition);
        // dotは2方向がどれだけそろっているかを調べる内積。
        // 法線を正規化し、absで裏面も同じように扱う。面を正面から見るほど1、横から見るほど0に近い。
        float facing = abs(dot(normalize(input.normal), viewDirection));
        // pow(facing, 2.0)はfacingの二乗。横から見る面を弱めるが、最低0.25は残す。
        strength = 0.25 + 0.75 * pow(facing, 2.0);
        colour = float3(0.06, 0.325, 0.6);
    }
    // 前方へ流れる明るいリングなどの層。移動の端で急に現れたり消えたりしないようにする。
    else if (tag < 5.5)
    {
        colour = float3(0.6, 0.84, 0.96);
        // 頂点側と同じ式で、現在どこまで流れたかの割合を求める。
        float travel = frac(input.layer.y + elapsedTime.x * 2.0);
        // smoothstep(a,b,x)は、xがaからbへ進む間に0から1へ滑らかに変わる。
        // 最初の0〜0.08で明るくし、最後の0.85〜1で暗くする。
        // 2つを掛け、移動の中央では明るく、両端では薄くなるようにする。
        strength = smoothstep(0.0, 0.08, travel) * (1.0 - smoothstep(0.85, 1.0, travel));
    }
    else
    {
        // 残りの流れる光の層は、控えめな青色にする。
        colour = float3(0.075, 0.275, 0.45);
        // saturateは値を0〜1に収める。
        // 始点から60の範囲と、終点1000の手前80の範囲を薄くして、光の端をなじませる。
        strength = saturate(input.localZ / 60.0) * saturate((1000.0 - input.localZ) / 80.0);
    }
    // 青い筒の層にも、見る角度による明るさの調整を追加する。
    if (tag > 0.5 && tag < 2.5)
    {
        // そのピクセルからカメラへの向きを求め、normalizeで長さ1にする。
        float3 viewDirection = normalize(eyePosition.xyz - input.worldPosition);
        // dotは2方向がどれだけそろっているかを調べる内積。
        // 法線を正規化し、absで裏面も同じように扱う。面を正面から見るほど1、横から見るほど0に近い。
        float facing = abs(dot(normalize(input.normal), viewDirection));
        // 正面から見た面は強く、横から見た面は弱くする。
        // 0.7乗で弱まり方を調整し、筒の輪郭が不自然に明るく重なるのを抑える。
        strength *= pow(saturate(facing), 0.7);
    }
    // RGBに強さを掛けて返す。最後の0はアルファ値。
    // C++側がRGBをそのまま足す加算合成に設定しているため、アルファ0でも光は描かれる。
    return float4(colour * strength, 0.0);
}
