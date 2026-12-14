// AI制作：剣の太い斬撃の弧、突進の刃・風、命中時の星形火花。
// 当たり判定は持たず、SwordVisualから渡された攻撃の秒数に同期して描く。
cbuffer ModelCb : register(b0) { float4x4 mWorld; float4x4 mView; float4x4 mProj; };
cbuffer SwordFxCb : register(b1) { float4 fx; }; // x:秒数 y:濃さ z:種類 w:POWER命中か。
struct VSInput { float3 position : POSITION; float2 uv : TEXCOORD0; };
struct PSInput { float4 position : SV_POSITION; float2 uv : TEXCOORD0; };
PSInput VSMain(VSInput input)
{
    PSInput output;
    float3 p = input.position;
    if (fx.z > 3.5)
    {
        // 火花は一瞬で大きく出て、細くなりながら消える。
        float growth = 0.6 + 0.7 * saturate(fx.x / 0.035);
        p *= growth;
        float a = fx.x * 2.5;
        p.xy = float2(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a));
    }
    else if (fx.z > 2.5)
    {
        float layer = floor(input.uv.x);
        if (layer > 1.5)
        {
            // 短い稲妻だけを小さく揺らす。長い平行な帯にはしない。
            p.x += sin(fx.x * 70.0 + input.position.z * 0.08) * 2.0;
            p.y += cos(fx.x * 65.0 + input.position.x * 0.08) * 2.0;
        }
        else if (layer > 0.5)
        {
            float travel = saturate((fx.x - 0.04) / 0.09);
            p.xy *= 0.35 + 1.1 * travel;
        }
        // 中央の残光は真っすぐに収束させ、蛇行させない。
    }
    output.position = mul(mProj, mul(mView, mul(mWorld, float4(p, 1.0))));
    output.uv = input.uv;
    return output;
}
float4 PSMain(PSInput input) : SV_Target0
{
    float along = frac(input.uv.x);
    float across = input.uv.y;
    float edge = smoothstep(0.0, 0.12, across) * (1.0 - smoothstep(0.88, 1.0, across));
    float center = 1.0 - abs(across * 2.0 - 1.0);
    float3 colour = lerp(float3(0.88, 0.94, 0.97), float3(1.0, 1.0, 1.0), center);
    float alpha = 0.0;
    if (fx.z < 1.5)
    {
        float endTime = fx.z < 0.5 ? 0.20 : 0.30;
        float head = saturate((fx.x - 0.04) / (endTime - 0.04));
        // 刃より先の部分は描かず、直前に通った部分だけを太い弧として残す。
        float behind = head - along;
        float trail = smoothstep(-0.005, 0.015, behind) * (1.0 - smoothstep(0.28, 0.52, behind));
        float fade = 1.0 - smoothstep(endTime, endTime + 0.09, fx.x);
        // 厚みのある空中の輪は面が重なるため、地上の弧より薄くする。
        float strength = fx.z < 0.5 ? 0.32 : 0.20;
        alpha = edge * trail * fade * strength;
    }
    else if (fx.z < 2.5)
    {
        float active = smoothstep(0.02, 0.05, fx.x) * (1.0 - smoothstep(0.26, 0.31, fx.x));
        // 細い白い芯の周囲にだけ黄色を残し、剣先の速さを強調する。
        colour = lerp(float3(1.0, 0.77, 0.10), float3(1.0, 1.0, 0.95), pow(center, 0.5));
        alpha = edge * active * 0.66;
    }
    else if (fx.z < 3.5)
    {
        float layer = floor(input.uv.x);
        float active = smoothstep(0.03, 0.055, fx.x) * (1.0 - smoothstep(0.26, 0.31, fx.x));
        if (layer > 1.5)
        {
            // 鳥の周囲に散る短い稲妻。白芯と黄色のふちで見せる。
            float flicker = 0.75 + 0.25 * sin(fx.x * 80.0 + along * 17.0);
            colour = lerp(float3(1.0, 0.75, 0.04), float3(1.0, 1.0, 0.88), center);
            alpha = edge * active * flicker * 0.80;
        }
        else if (layer > 0.5)
        {
            colour = float3(1.0, 0.94, 0.58);
            alpha = edge * smoothstep(0.03, 0.045, fx.x) * (1.0 - smoothstep(0.07, 0.14, fx.x)) * 0.50;
        }
        else
        {
            // 後ろへ一本だけ伸び、先端へ細く消える残光。
            colour = lerp(float3(1.0, 0.83, 0.22), float3(1.0, 1.0, 0.95), center);
            alpha = edge * sin(along * 3.141593) * active * (1.0 - along * 0.55) * 0.42;
        }
    }
    else
    {
        // 命中の星も白を基調にし、先端にだけ少し暖かい色を残す。
        float radius = saturate(length(input.uv - 0.5) * 2.0);
        colour = lerp(float3(1.0, 1.0, 1.0), float3(1.0, 0.91 + 0.04 * (1.0 - fx.w), 0.78), radius);
        alpha = (1.0 - smoothstep(0.035, 0.18, fx.x)) * 0.70;
    }
    return float4(colour, saturate(alpha * fx.y));
}
