// AI制作：クリア用リンゴの輪郭の光と、カメラ側を向く柔らかい光・きらめき。
cbuffer ModelCb : register(b0)
{
    float4x4 mWorld;
    float4x4 mView;
    float4x4 mProj;
};
cbuffer GoalGlowCb : register(b1)
{
    // x：秒数、y：光の強さ、z：周囲の光の倍率、w：表面から光を広げる距離。
    float4 animation;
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
    float2 uv : TEXCOORD0;
    float3 worldPosition : TEXCOORD1;
    float3 normal : TEXCOORD2;
};
PSInput VSMain(VSInput input)
{
    PSInput output;
    float4 world = mul(mWorld, float4(input.position, 1.0));
    output.normal = normalize(mul((float3x3)mWorld, input.normal));
    if (input.uv.x > 1.5)
    {
        // リンゴと同じ形を、面の外側へ少しだけ広げる。
        world.xyz += output.normal * animation.w;
        output.position = mul(mProj, mul(mView, world));
    }
    else
    {
        // カメラから見た座標へ移してから左右・上下に広げ、常に正面を向ける。
        float4 center = mul(mView, mul(mWorld, float4(0.0, 0.0, 0.0, 1.0)));
        float pulseSize = 1.0 + 0.045 * sin(animation.x * 2.4);
        center.xy += input.position.xy * animation.z * pulseSize;
        output.position = mul(mProj, center);
    }
    output.worldPosition = world.xyz;
    output.uv = input.uv;
    return output;
}
float Sparkle(float2 p, float2 center, float size)
{
    float2 q = abs((p - center) / size);
    // 中心の丸い光に、縦長・横長の細い光を重ねて4方向の星形にする。
    float core = exp(-dot(q, q) * 13.0);
    float rays = exp(-q.x * q.x * 170.0 - q.y * q.y * 3.5)
               + exp(-q.y * q.y * 170.0 - q.x * q.x * 3.5);
    return core * 0.25 + rays * 0.30;
}
float4 PSMain(PSInput input) : SV_Target0
{
    float pulse = 0.86 + 0.14 * sin(animation.x * 2.4);
    float3 light;
    if (input.uv.x > 1.5)
    {
        float3 toEye = normalize(eyePosition.xyz - input.worldPosition);
        float rim = pow(1.0 - saturate(abs(dot(normalize(input.normal), toEye))), 2.0);
        light = float3(1.0, 0.60, 0.16) * (0.025 + 0.20 * rim) * pulse;
    }
    else
    {
        float2 p = input.uv * 2.0 - 1.0;
        float radius = length(p);
        float halo = pow(saturate(1.0 - radius), 2.3) * 0.42;
        float t = animation.x;
        float stars = Sparkle(p, float2(-0.52, 0.40 + 0.04 * sin(t)), 0.14)
                        * (0.65 + 0.35 * sin(t * 2.1))
                    + Sparkle(p, float2(0.56, -0.12 + 0.05 * sin(t * 1.2)), 0.11)
                        * (0.65 + 0.35 * sin(t * 2.1 + 2.1))
                    + Sparkle(p, float2(0.12, -0.66 + 0.03 * sin(t * 0.8)), 0.12)
                        * (0.65 + 0.35 * sin(t * 2.1 + 4.2));
        light = float3(1.0, 0.70, 0.20) * halo * pulse
              + float3(1.0, 0.92, 0.60) * stars * 0.8;
    }
    // このエンジンの加算描画はRGBを直接足すので、ここで強さを掛ける。
    return float4(light * animation.y, 0.0);
}
