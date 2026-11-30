// AI実装：POWER中の暴風。灰色がかった水色を半透明で重ね、発光は加算しない。
cbuffer ModelCb : register(b0)
{
    float4x4 mWorld;
    float4x4 mView;
    float4x4 mProj;
};
cbuffer WindCb : register(b1)
{
    float4 wind; // x: elapsed seconds, y: visibility
};
struct VSInput
{
    float3 position : POSITION;
    float2 uv : TEXCOORD0;
};
struct PSInput
{
    float4 position : SV_POSITION;
    float2 uv : TEXCOORD0;
};
PSInput VSMain(VSInput input)
{
    PSInput output;
    float3 p = input.position;
    float layer = floor(input.uv.x);
    float angle = wind.x * (7.0 + layer * 0.22);
    if (layer < 0.5)
    {
        angle = wind.x * 5.0;
    }
    else if (layer >= 11.0)
    {
        angle = wind.x * 1.8;
    }
    float s = sin(angle), c = cos(angle);
    p.xz = float2(p.x * c - p.z * s, p.x * s + p.z * c);
    if (layer < 11.0)
    {
        float t = saturate((p.y + 42.0) / 320.0);
        // 上部ほど少し揺れる。中心の鳥の位置は動かさない。
        p.x += sin(wind.x * 5.0 + t * 4.0) * t * 7.0;
        p.z += cos(wind.x * 4.0 + t * 5.0) * t * 6.0;
    }
    output.position = mul(mProj, mul(mView, mul(mWorld, float4(p, 1.0))));
    output.uv = input.uv;
    return output;
}
float4 PSMain(PSInput input) : SV_Target0
{
    float layer = floor(input.uv.x);
    float along = frac(input.uv.x);
    float across = input.uv.y;
    float edge = smoothstep(0.0, 0.24, across) * (1.0 - smoothstep(0.76, 1.0, across));
    float3 colour;
    float opacity;
    if (layer < 0.5)
    {
        float strata = 0.5 + 0.5 * sin(across * 110.0 + along * 8.0 - wind.x * 17.0);
        colour = lerp(float3(0.10, 0.15, 0.18), float3(0.24, 0.32, 0.35), strata);
        opacity = (0.12 + strata * 0.06) * edge;
    }
    else if (layer < 11.0)
    {
        float ends = smoothstep(0.0, 0.07, along) * (1.0 - smoothstep(0.84, 1.0, along));
        float centre = 1.0 - abs(across * 2.0 - 1.0);
        colour = lerp(float3(0.24, 0.34, 0.38), float3(0.42, 0.52, 0.56), centre);
        opacity = 0.52 * edge * ends;
        if (layer >= 9.0)
        {
            opacity *= 1.15;
        }
    }
    else
    {
        // 明るい区間を外側から中心へ送って、吸い込み方向を表す。
        float packet = pow(saturate(0.5 + 0.5 * cos((along * 2.0 - wind.x * 2.5) * 6.283185)), 3.0);
        float ends = sin(along * 3.141593);
        colour = float3(0.45, 0.58, 0.62);
        opacity = (0.06 + 0.24 * packet) * edge * ends;
    }
    return float4(colour, opacity * wind.y);
}
