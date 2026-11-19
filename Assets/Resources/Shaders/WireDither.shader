// MOCK-UP (branch wireframe-preview, not for main): the hider's own prop as a sparse wireframe in first person.
// Round two: each edge is a quad widened in screen space, so a line is the same few pixels wide near and far (no wide
// bands streaking past the eye). Its core is the outline's teal and its rim a dark teal, unlit, so it reads on light and
// dark floors alike. An ordered 4x4 Bayer dither keeps _Keep of the pixels at full strength, and fades the line out near
// the eye (gone inside _FadeNear, full from _FadeFar). Nothing above the eye is drawn (_EyeMargin below the camera), nor
// anything above _TopY (world height; for the base-only version). _KeepBehind: share kept where something is in front.
// Mesh: per vertex, position = this end, normal = the other end (both object space), uv = (side -1/+1, 0).
Shader "PropHunt/WireDither"
{
    Properties
    {
        _Color ("Core colour", Color) = (0.30, 0.95, 0.85, 1)
        _Rim ("Rim colour", Color) = (0.02, 0.30, 0.27, 1)
        _RimShare ("Rim share of the width", Range(0, 1)) = 0.4
        _WidthPx ("Width in pixels at 720 lines", Float) = 6
        _Keep ("Share kept at full strength", Range(0, 1)) = 0.85
        _KeepBehind ("Share kept behind things", Range(0, 1)) = 0.2
        _FadeNear ("Gone within (m)", Float) = 0.35
        _FadeFar ("Full from (m)", Float) = 0.8
        _EyeMargin ("Cut this far below the eye (m)", Float) = 0.03
        _TopY ("Cut above this world height", Float) = 10000
    }
    CGINCLUDE
    #include "UnityCG.cginc"
    fixed4 _Color, _Rim;
    float _RimShare, _WidthPx, _Keep, _KeepBehind, _FadeNear, _FadeFar, _EyeMargin, _TopY;
    struct appdata { float4 v : POSITION; float3 other : NORMAL; float2 uv : TEXCOORD0; };
    struct v2f { float4 pos : SV_POSITION; float3 world : TEXCOORD0; float side : TEXCOORD1; };
    float Bayer(float2 px)
    {
        static const float b[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
        uint2 p = uint2(px) & 3;
        return (b[p.y * 4 + p.x] + 0.5) / 16.0;
    }
    v2f vert (appdata i)
    {
        v2f o;
        float3 a = UnityObjectToViewPos(i.v.xyz), b = UnityObjectToViewPos(i.other);
        a *= 0.993; b *= 0.993;   // a little toward the eye, so edges lying on the floor or a wall are not hidden by it
        float nearZ = -(_ProjectionParams.y + 0.005);
        // keep both ends in front of the near plane, so the screen direction is sane
        if (a.z > nearZ && b.z > nearZ) { o.pos = float4(0, 0, -2, 1); o.world = 0; o.side = 0; return o; }
        if (a.z > nearZ) a = lerp(a, b, (nearZ - a.z) / (b.z - a.z));
        if (b.z > nearZ) b = lerp(b, a, (nearZ - b.z) / (a.z - b.z));
        float4 ca = mul(UNITY_MATRIX_P, float4(a, 1)), cb = mul(UNITY_MATRIX_P, float4(b, 1));
        float2 sa = ca.xy / ca.w * _ScreenParams.xy, sb = cb.xy / cb.w * _ScreenParams.xy;
        float2 d = sb - sa; d = dot(d, d) > 1e-6 ? normalize(d) : float2(1, 0);
        float2 n = float2(-d.y, d.x);
        float hw = 0.5 * _WidthPx * _ScreenParams.y / 720.0;
        float2 off = (n * i.uv.x - d) * hw;                   // sideways, and a half width past the end (closed corners)
        ca.xy += off * 2.0 / _ScreenParams.xy * ca.w;         // pixels to clip space
        o.pos = ca;
        o.world = mul(UNITY_MATRIX_I_V, float4(a, 1)).xyz;
        o.side = i.uv.x;
        return o;
    }
    float Keep(v2f i, float share)
    {
        float dist = distance(i.world, _WorldSpaceCameraPos);
        float fade = saturate((dist - _FadeNear) / max(1e-3, _FadeFar - _FadeNear));
        return share * fade;
    }
    void Cut(v2f i)
    {
        clip(_WorldSpaceCameraPos.y - _EyeMargin - i.world.y);
        clip(_TopY - i.world.y);
    }
    fixed4 Shade(v2f i) { return abs(i.side) > 1.0 - _RimShare ? _Rim : _Color; }
    ENDCG
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" }
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            fixed4 frag (v2f i) : SV_Target { Cut(i); clip(Keep(i, _Keep) - Bayer(i.pos.xy)); return Shade(i); }
            ENDCG
        }
        Pass
        {
            ZTest Greater ZWrite Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            fixed4 frag (v2f i) : SV_Target { Cut(i); clip(Keep(i, _KeepBehind) - Bayer(i.pos.xy + 2.0)); return Shade(i); }
            ENDCG
        }
    }
}
