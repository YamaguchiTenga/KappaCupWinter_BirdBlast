// AI制作：体表の薄い赤と輪郭の光で、体の内側から力がにじむ見た目を作る。
// 通常のモデル描画は残し、その上に半透明で重ねる。強い加算発光は使わない。
cbuffer ModelCb : register(b0)
{
    float4x4 mWorld;
    float4x4 mView;
    float4x4 mProj;
};
cbuffer AuraCb : register(b1)
{
    float4 animation;   // x：秒数、y：濃さ、z：外へ広げる距離、w：体表0／外側1。
    float4 eyePosition; // xyz：カメラ位置。
};
StructuredBuffer<float4x4> g_boneMatrix : register(t3);

struct VSInput
{
    float4 pos : POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0;
    float3 tangent : TANGENT;
    float3 biNormal : BINORMAL;
    int4 indices : BLENDINDICES0;
    float4 weights : BLENDWEIGHT0;
};

struct PSInput
{
    float4 pos : SV_POSITION;
    float3 normal : NORMAL;
    float3 worldPos : TEXCOORD0;
};

// 頂点に付いている最大4本の骨の行列を、重みの割合で混ぜる。
float4x4 CalcSkinMatrix(VSInput v)
{
    float4x4 skinning = 0;
    float w = 0.0f;
    [unroll]
    for (int i = 0; i < 3; i++)
    {
        skinning += g_boneMatrix[v.indices[i]] * v.weights[i];
        w += v.weights[i];
    }
    // 4本目は、重みの合計が1になるよう残りを使う。
    skinning += g_boneMatrix[v.indices[3]] * (1.0f - w);
    return skinning;
}

PSInput VSCore(VSInput v, float4x4 toWorld)
{
    PSInput o;
    float4 worldPos = mul(toWorld, v.pos);
    // 骨で変形した後、面の外向きにだけ広げる。距離はワールド座標で指定する。
    float3 worldNormal = normalize(mul((float3x3)toWorld, v.normal));
    worldPos.xyz += worldNormal * animation.z;
    o.worldPos = worldPos.xyz;
    o.pos = mul(mProj, mul(mView, worldPos));
    o.normal = worldNormal;
    return o;
}

// 骨で動くモデル用（プレイヤーはこちらを使う）。
PSInput VSMainSkin(VSInput v)
{
    return VSCore(v, CalcSkinMatrix(v));
}

// 骨のないモデル用（エンジンが用意を求めるので置いておく）。
PSInput VSMain(VSInput v)
{
    return VSCore(v, mWorld);
}

float4 PSMain(PSInput input) : SV_Target0
{
    float3 toEye = normalize(eyePosition.xyz - input.worldPos);
    float facing = saturate(abs(dot(normalize(input.normal), toEye)));
    // 面を正面から見る部分は薄く、輪郭へ近づくほど光を強くする。
    float rim = pow(1.0 - facing, 2.0);
    // 約1.6秒で1周する穏やかな脈動。0まで消したり、急に白く光らせたりしない。
    float pulse = 0.86 + 0.14 * sin(animation.x * 4.0);
    float alpha;
    float3 color;
    if (animation.w < 0.5)
    {
        // 体の中心にもごく薄く赤を重ね、元の模様は透かして残す。
        alpha = 0.055 + 0.20 * rim;
        color = float3(0.95, 0.07, 0.025);
    }
    else
    {
        // 少し外へ広げた面は、輪郭付近だけ表示する。
        alpha = 0.42 * rim;
        color = float3(1.0, 0.22, 0.06);
    }
    return float4(color, alpha * animation.y * pulse);
}
