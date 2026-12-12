// AI実装：SPEED中の残像用シェーダー。光の計算はせず、青白い単色を半透明で描く。
// 輪郭（カメラから見て横を向いている面）ほど明るく濃くして、ふちが光る残像にする。

// エンジンが毎回送ってくる、モデル用の行列。
cbuffer ModelCb : register(b0)
{
    float4x4 mWorld;
    float4x4 mView;
    float4x4 mProj;
};

// PlayerAfterImageから送る値。
cbuffer AfterImageCb : register(b1)
{
    float4 ghostColor; // rgb：色、a：濃さ
    float4 eyePos;     // xyz：カメラの位置
};

// 骨の行列。写し取った姿勢がワールドの位置で入っている。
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
    o.worldPos = worldPos.xyz;
    o.pos = mul(mProj, mul(mView, worldPos));
    o.normal = normalize(mul((float3x3)toWorld, v.normal));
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

float4 PSMain(PSInput i) : SV_Target0
{
    float3 toEye = normalize(eyePos.xyz - i.worldPos);
    // 面がカメラの方を向いているほど1、横を向いているほど0。
    float facing = saturate(abs(dot(normalize(i.normal), toEye)));
    // 輪郭ほど強くなる値。2乗して、ふちだけが光るようにする。
    float rim = pow(1.0f - facing, 2.0f);
    float3 color = ghostColor.rgb * (0.6f + 1.4f * rim);
    float alpha = ghostColor.a * (0.35f + 0.65f * rim);
    return float4(color, alpha);
}
