/*!
 * @brief	熱ゲージ（輪の形）用のスプライトシェーダー。
 *          武器のメダルを囲む輪を、左下から時計回りに、熱の量だけ描く。
 *          真下の左右30度ぶんは、状態の旗を置くための切れ目にしてある（画像も透明）。
 */

cbuffer cb : register(b0){
    float4x4 mvp;//スプライトの頂点を画面に描くための座標変換。
    float4 mulColor;//画像の色に掛ける調整色。C++側でOVERHEATの点滅に使う。
};

//C++から受け取る値。HeatGaugeUIのm_fillRatioが入る。
cbuffer HeatRingParams : register(b1)
{
    float fillRatio; //ゲージの表示割合。0で空、1でマックス。
};

struct VSInput{
	float4 pos : POSITION;
	float2 uv  : TEXCOORD0;
};

struct PSInput{
	float4 pos : SV_POSITION;
	float2 uv  : TEXCOORD0;
};

Texture2D<float4> colorTexture : register(t0);
sampler Sampler : register(s0);

static const float PI = 3.14159265f;
//真下から左右に空ける角度（ラジアン）。30度。
static const float GapAngle = PI / 6.0f;

PSInput VSMain(VSInput In)
{
	PSInput psIn;
	psIn.pos = mul( mvp, In.pos );
	psIn.uv = In.uv;
	return psIn;
}

float4 PSMain( PSInput In ) : SV_Target0
{
    //画像の真ん中から、いま描いている点への向き。UVは下に行くほどyが大きい。
    float2 direction = In.uv - float2(0.5f, 0.5f);

    //真下を0として、時計回り（下→左→上→右）に増える角度を求める。
    //例：左は90度、上は180度、右は270度。
    float angle = atan2(-direction.x, direction.y);
    if (angle < 0.0f)
    {
        angle += PI * 2.0f; //右半分はマイナスになるので、一周ぶん足して0～360度にそろえる。
    }

    //切れ目を除いた範囲（30度～330度）を、0～1の割合に直す。
    float arcRatio = (angle - GapAngle) / (PI * 2.0f - GapAngle * 2.0f);
    clip(fillRatio - arcRatio); //熱の量より先の部分は描かない。

    float4 color = colorTexture.Sample(Sampler, In.uv) * mulColor;
    //熱が少ないうちは黄色、たまるほど赤に近づける。
    float3 heatColor = lerp(
        float3(1.0f, 0.85f, 0.2f),
        float3(1.0f, 0.15f, 0.05f),
        saturate(fillRatio)
    );
    color.rgb *= heatColor;
    return color;
}

float4 PSMainGamma( PSInput In ) : SV_Target0
{
	float4 color = colorTexture.Sample(Sampler, In.uv) * mulColor;
	color.xyz =  pow(max( color.xyz, 0.0001f ), 1.0f/2.2f);
	return color;
}
