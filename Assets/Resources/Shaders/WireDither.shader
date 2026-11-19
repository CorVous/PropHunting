// MOCK-UP (branch wireframe-preview, not for main): the hider's own prop as a sparse wireframe in first person, drawn as
// thin quads in the outline's teal with a screen-door dither (Cor: "dithered of course"): an ordered 4x4 Bayer pattern
// keeps _Keep of the pixels where nothing is in front, and _KeepBehind where something is (ZTest Greater; 0 skips it).
Shader "PropHunt/WireDither"
{
    Properties
    {
        _Color ("Colour", Color) = (0.30, 0.95, 0.85, 1)
        _Keep ("Share kept in view", Range(0, 1)) = 0.45
        _KeepBehind ("Share kept behind things", Range(0, 1)) = 0.15
    }
    CGINCLUDE
    #include "UnityCG.cginc"
    fixed4 _Color;
    float _Keep, _KeepBehind;
    struct v2f { float4 pos : SV_POSITION; };
    v2f vert (float4 v : POSITION) { v2f o; o.pos = UnityObjectToClipPos(v); return o; }
    float Bayer(float2 px)
    {
        static const float b[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
        uint2 p = uint2(px) & 3;
        return (b[p.y * 4 + p.x] + 0.5) / 16.0;
    }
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
            fixed4 frag (v2f i) : SV_Target { clip(_Keep - Bayer(i.pos.xy)); return _Color; }
            ENDCG
        }
        Pass
        {
            ZTest Greater ZWrite Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            fixed4 frag (v2f i) : SV_Target { clip(_KeepBehind - Bayer(i.pos.xy + 2.0)); return _Color; }
            ENDCG
        }
    }
}
