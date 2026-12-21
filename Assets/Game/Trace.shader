Shader "Abyss/Trace" {
 SubShader {
 Tags {"RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent"}
 Pass {
 Blend SrcAlpha OneMinusSrcAlpha
 Cull Off ZWrite Off
 HLSLPROGRAM
 #pragma target 3.0
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 struct Attr { float3 pos:POSITION; half4 color:COLOR; float2 uv:TEXCOORD0; };
 struct Out {float4 pos:SV_POSITION;half4 color:COLOR;float2 uv:TEXCOORD0;};
 Out vert(Attr a) {
    Out o;o.pos=TransformObjectToHClip(a.pos);o.uv=a.uv;o.color=a.color;return o;
 }
 half4 frag(Out i):SV_Target {
    half f=saturate(1-abs(i.uv.y*2-1));
    half3 col=i.color.rgb+smoothstep(.78,1.,f)*.53*step(.25,i.color.r);
    #ifndef UNITY_COLORSPACE_GAMMA
    col=SRGBToLinear(col);
    #endif
    return half4(col,i.color.a*f*f);
 }
 ENDHLSL
 }
 }
}
