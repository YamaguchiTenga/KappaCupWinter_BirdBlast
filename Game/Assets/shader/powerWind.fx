// AI制作：下が細く上へ広がる、白い螺旋の竜巻。鳥は帯の隙間から見え隠れする。
// 不透明な殻や加算発光は使わず、実際の隙間と高速の流れで風を見せる。
cbuffer ModelCb : register(b0)
{
    float4x4 mWorld;
    float4x4 mView;
    float4x4 mProj;
};
cbuffer WindCb : register(b1)
{
    float4 wind; // x：経過秒数、y：発動時の表示割合。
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
    float layer = floor(input.uv.x);
    float3 p = input.position;
    float heightRatio = saturate((p.y + 48.0) / 249.6);
    // 層ごとに速さを変え、全体が一枚の物体として回っている印象を避ける。
    float angle = -wind.x * (22.0 + layer * 1.4);
    float s = sin(angle), c = cos(angle);
    p.xz = float2(p.x * c - p.z * s, p.x * s + p.z * c);
    // 上へ行くほど波打つ。輪郭を丸く崩し、筒や殻のような硬さを減らす。
    float around = atan2(p.z, p.x);
    float wobble = 1.0 + (0.025 + 0.035 * heightRatio) * sin(around * 3.0 - wind.x * 7.0 + layer);
    p.xz *= wobble;
    p.y += sin(around * 4.0 - wind.x * 9.0) * heightRatio * 4.0;
    // 発動直後は細い風から広がる。完全表示後は大きさを変えない。
    p.xz *= 0.6 + 0.4 * wind.y;
    output.position = mul(mProj, mul(mView, mul(mWorld, float4(p, 1.0))));
    output.uv = input.uv;
    return output;
}
float4 PSMain(PSInput input) : SV_Target0
{
    float layer = floor(input.uv.x);
    float along = frac(input.uv.x);
    float across = input.uv.y;
    float edge = smoothstep(0.0, 0.13, across) * (1.0 - smoothstep(0.87, 1.0, across));
    float ends = smoothstep(0.0, 0.035, along) * (1.0 - smoothstep(0.94, 1.0, along));
    // 白い帯の中を細い流れが走る。明暗は控えめにして点滅を避ける。
    float streak = 0.5 + 0.5 * sin(along * 80.0 - wind.x * 16.0 + across * 4.0);
    float center = 1.0 - abs(across * 2.0 - 1.0);
    float3 colour = lerp(float3(0.60, 0.81, 0.87), float3(0.94, 0.98, 1.0), center * 0.8 + streak * 0.2);
    float opacity = 0.93 * edge * ends * (0.90 + 0.10 * streak);
    if (layer >= 2.0) opacity *= 0.85;
    return float4(colour, opacity * wind.y);
}
