/*!
 * @brief	歩く鳥のシート（4列×3行に12コマ並べた画像）から、1コマだけを切り出して描くスプライトシェーダー。
 *          ロード画面で、鳥が画面を歩いていく演出に使う（LoadingBirdParade）。
 */

cbuffer cb : register(b0){
    float4x4 mvp;       //スプライトの頂点を画面に描くための座標変換。
    float4 mulColor;    //画像の色に掛ける調整色。透明度（a）でフェードと残像の薄さを決める。
};

//C++から受け取る値。LoadingBirdParade::SheetParamsと同じ並び。
cbuffer SheetParams : register(b1)
{
    float frame;        //描くコマの番号（0～11）。
    float columns;      //シートの列の数（4）。
    float rows;         //シートの行の数（3）。
    float padding;      //16バイトにそろえるための空き。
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

PSInput VSMain(VSInput In)
{
	PSInput psIn;
	psIn.pos = mul( mvp, In.pos );
	psIn.uv = In.uv;
	return psIn;
}

float4 PSMain( PSInput In ) : SV_Target0
{
    //コマの番号から、シートの中の列と行を求める。
    float index = floor(frame + 0.5f);
    float column = fmod(index, columns);
    float row = floor(index / columns);
    //スプライト全体のUV（0～1）を、そのコマの範囲に縮めて移す。
    float2 uv = (float2(column, row) + In.uv) / float2(columns, rows);
    return colorTexture.Sample(Sampler, uv) * mulColor;
}
