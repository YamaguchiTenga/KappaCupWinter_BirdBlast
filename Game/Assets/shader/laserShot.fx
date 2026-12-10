// AI制作：通常レーザー用の非ライティング・加算描画。
cbuffer ModelCb : register(b0)
{
    float4x4 mWorld;
    float4x4 mView;
    float4x4 mProj;
};
cbuffer LaserVisualCb : register(b1)
{
    // x: 発射からの秒数、y: 輪の寿命。C++のVisualParametersと同じ並び。
    float4 timeAndDuration;
    float4 eyePosition;
};
struct VSInput
{
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0;
};
struct PSInput
{
    float4 position : SV_POSITION;
    float3 worldPosition : TEXCOORD0;
    float3 normal : TEXCOORD1;
    float2 layer : TEXCOORD2;
};
PSInput VSMain(VSInput input)
{
    PSInput output;
    float3 p = input.position;
    float age = timeAndDuration.x;
    if (input.uv.x >= 4.0 && input.uv.x < 6.0)
    {
        // 発射方向に垂直な輪を、発射位置に置いたまま広げる。
        p.xy *= 0.3 + 0.7 * saturate(age / 0.12);
    }
    else if (input.uv.x >= 6.0)
    {
        p *= 1.0 + saturate(age / 0.045);
    }
    float4 world = mul(mWorld, float4(p, 1.0));
    output.position = mul(mProj, mul(mView, world));
    output.worldPosition = world.xyz;
    output.normal = mul((float3x3)mWorld, input.normal);
    output.layer = input.uv;
    return output;
}
float4 PSMain(PSInput input) : SV_Target0
{
    float tag = input.layer.x;
    float age = timeAndDuration.x;
    float3 colour;
    float strength = 1.0;
    if (tag < 0.5) colour = float3(1.15, 1.18, 1.2);
    else if (tag < 1.5) colour = float3(0.95, 0.68, 0.025);
    else if (tag < 2.5)
    {
        colour = float3(0.035, 0.19, 0.24);
        float3 view = normalize(eyePosition.xyz - input.worldPosition);
        strength = pow(saturate(abs(dot(normalize(input.normal), view))), 0.6);
    }
    else if (tag < 3.5)
    {
        colour = float3(0.6, 0.66, 0.58);
        // 尾の後端ほど薄くする。
        strength = input.layer.y * input.layer.y * 0.75;
    }
    else if (tag < 5.5)
    {
        colour = tag < 4.5 ? float3(0.9, 1.02, 1.04) : float3(0.08, 0.30, 0.38);
        strength = pow(1.0 - saturate(age / timeAndDuration.y), 1.4);
    }
    else
    {
        colour = float3(1.4, 1.25, 0.8);
        strength = pow(1.0 - saturate(age / 0.045), 2.0);
    }
    // このエンジンの加算描画では、RGBを直接足す。
    return float4(colour * strength, 0.0);
}
