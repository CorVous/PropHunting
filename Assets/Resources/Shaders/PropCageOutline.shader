// PROTOTYPE (branch outline-wire): the hider's own prop in first person as its outline only, not every feature edge.
// Same lines as PropHunt/Cage (a quad per edge, widened on screen, teal core and dark rim, faded near the eye, cut
// above it, never in the third-person view), but each edge also carries the normals of its two faces, and the
// vertex shader drops the edge unless it is on the outline as seen from a viewpoint: one face turned toward it and
// the other away (or the mesh ends there). The viewpoint is the eye pulled back along the view by _Pull metres:
// the eye sits at 0.9 of the prop's height, so on a box it is inside the prop, where every face is turned away and
// nothing would be an outline. _CreaseCos also keeps edges between two faces that both face the viewpoint where
// they meet more sharply than that (cos of the angle; -2 keeps none, pure outline).
// Mesh: position = this end; TEXCOORD1.xyz = the other end, w = the side (-1, +1); TEXCOORD2.xyz = one face's
// normal, w = 1 when the edge has a second face (0: the mesh ends here, always drawn); TEXCOORD3.xyz = the other's.
Shader "PropHunt/CageOutline"
{
    Properties
    {
        _Core ("Core colour", Color) = (0.30, 0.95, 0.85, 1)
        _Rim ("Rim colour", Color) = (0.02, 0.30, 0.27, 1)
        _RimShare ("Rim share of the width", Range(0, 1)) = 0.4
        _WidthPx ("Width in pixels at 720 lines", Float) = 4
        _Keep ("Share kept at full strength", Range(0, 1)) = 0.85
        _KeepBehind ("Share kept behind things", Range(0, 1)) = 0.2
        _FadeNear ("Gone within (m)", Float) = 0.35
        _FadeFar ("Full from (m)", Float) = 0.8
        _EyeMargin ("Cut this far below the eye (m)", Float) = 0.03
        _Pull ("Outline seen from this far behind the eye (m)", Float) = 1.0
        _CreaseCos ("Also keep front creases sharper than (cos)", Float) = -2
    }
    CGINCLUDE
    #include "UnityCG.cginc"
    fixed4 _Core, _Rim;
    float _RimShare, _WidthPx, _Keep, _KeepBehind, _FadeNear, _FadeFar, _EyeMargin, _Pull, _CreaseCos;
    struct appdata
    {
        float4 vertex : POSITION;
        float4 other : TEXCOORD1;
        float4 na : TEXCOORD2;
        float4 nb : TEXCOORD3;
        UNITY_VERTEX_INPUT_INSTANCE_ID
    };
    struct v2f
    {
        float4 pos : SV_POSITION;
        float3 world : TEXCOORD0;
        float side : TEXCOORD1;
        UNITY_VERTEX_OUTPUT_STEREO
    };
    float Small() { return saturate((0.8 - _FadeFar) / 0.15); }
    // is this edge drawn, seen from the pulled-back viewpoint?
    bool Outline(float3 wa, float3 wb, float4 na, float4 nb)
    {
        if (na.w < 0.5) return true;   // the mesh ends here
        float3 fwd = -UNITY_MATRIX_V[2].xyz;   // the camera's forward in the world
        float3 eye = _WorldSpaceCameraPos - fwd * _Pull;
        float3 to = eye - 0.5 * (wa + wb);
        float3 a = normalize(mul((float3x3)unity_ObjectToWorld, na.xyz));
        float3 b = normalize(mul((float3x3)unity_ObjectToWorld, nb.xyz));
        float fa = dot(a, to), fb = dot(b, to);
        if ((fa > 0.0) != (fb > 0.0)) return true;   // one face toward, one away: the outline
        return fa > 0.0 && fb > 0.0 && dot(a, b) < _CreaseCos;
    }
    v2f vert (appdata i)
    {
        v2f o;
        UNITY_SETUP_INSTANCE_ID(i);
        UNITY_INITIALIZE_OUTPUT(v2f, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        o.pos = float4(2.0, 2.0, 2.0, 1.0);   // dropped (outside the view)
        if (abs(_ScreenParams.x - 384.0) < 0.5) return o;   // never in the third-person view
        float3 wa = mul(unity_ObjectToWorld, float4(i.vertex.xyz, 1.0)).xyz;
        float3 wb = mul(unity_ObjectToWorld, float4(i.other.xyz, 1.0)).xyz;
        if (!Outline(wa, wb, i.na, i.nb)) return o;
        float3 a = mul(UNITY_MATRIX_V, float4(wa, 1.0)).xyz, b = mul(UNITY_MATRIX_V, float4(wb, 1.0)).xyz;
        a *= 0.993; b *= 0.993;
        float nearZ = -(_ProjectionParams.y + 0.005);
        if (a.z > nearZ && b.z > nearZ) return o;
        if (a.z > nearZ) { float t = (nearZ - a.z) / (b.z - a.z); a = lerp(a, b, t); wa = lerp(wa, wb, t); }
        if (b.z > nearZ) b = lerp(b, a, (nearZ - b.z) / (a.z - b.z));
        float4 ca = mul(UNITY_MATRIX_P, float4(a, 1.0)), cb = mul(UNITY_MATRIX_P, float4(b, 1.0));
        float2 sa = ca.xy / ca.w * _ScreenParams.xy, sb = cb.xy / cb.w * _ScreenParams.xy;
        float2 d = sb - sa;
        d = dot(d, d) > 1e-6 ? normalize(d) : float2(1.0, 0.0);
        float2 n = float2(-d.y, d.x);
        float hw = 0.5 * _WidthPx * (1.0 + 0.35 * Small()) * _ScreenParams.y / 720.0;
        float2 off = (n * i.other.w - d) * hw;
        ca.xy += off * 2.0 / _ScreenParams.xy * ca.w;
        o.pos = ca;
        o.world = wa;
        o.side = i.other.w;
        return o;
    }
    float Keep(v2f i, float share)
    {
        float dist = distance(i.world, _WorldSpaceCameraPos);
        dist += Small() * max(0.0, _WorldSpaceCameraPos.y - i.world.y);
        return share * saturate((dist - _FadeNear) / max(1e-3, _FadeFar - _FadeNear));
    }
    fixed4 Shade(v2f i) { return abs(i.side) > 1.0 - _RimShare ? _Rim : _Core; }
    ENDCG
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "DisableBatching"="True" "IgnoreProjector"="True" }
        Cull Off
        ZWrite Off
        Blend SrcAlpha OneMinusSrcAlpha
        Pass
        {
            Tags { "LightMode"="Always" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma target 3.0
            fixed4 frag (v2f i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                clip(_WorldSpaceCameraPos.y - _EyeMargin - i.world.y);
                fixed4 c = Shade(i);
                c.a = Keep(i, _Keep);
                return c;
            }
            ENDCG
        }
        Pass
        {
            Tags { "LightMode"="Always" }
            ZTest Greater ZWrite Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma target 3.0
            fixed4 frag (v2f i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                clip(_WorldSpaceCameraPos.y - _EyeMargin - i.world.y);
                fixed4 c = Shade(i);
                c.a = Keep(i, _KeepBehind) * 0.6;
                return c;
            }
            ENDCG
        }
    }
}
