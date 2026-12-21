Shader "Abyss/Relic" {
 Properties { _Grain("Grain",2D)="gray" {} }
 SubShader {
 Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
 Pass {
 Cull Off
 HLSLPROGRAM
 #pragma target 3.0
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
 TEXTURE2D(_Grain);
 SAMPLER(sampler_Grain);
 float4 _VaultScale;
 struct Input {float3 pos:POSITION; float3 n:NORMAL; half4 color:COLOR;};
 struct Output {
    float4 pos:SV_POSITION;
    half4 color:COLOR;
    float3 normal:TEXCOORD0;
    float2 uv:TEXCOORD1;
    half3 glow:TEXCOORD2;
 };
 // Two repeating rows of fire bowls. Falloff is evaluated per vertex.
 float3 bowls(float x,float y,float z,float start) {
    float i=round((x-start)*.25);
    float3 d=float3(x-start-i*4,y-1,z);
    float flicker=1+.09*sin(_Time.y*6+i*13);
    return lerp(float3(1,.43,.12),float3(.17,.54,1),frac(i*.5)*2)*flicker/(.62+dot(d,d)*.7);
 }
 Output vert(Input v) {
    Output o;
    float3 p=TransformObjectToWorld(v.pos);
    o.pos=TransformWorldToHClip(p);
    o.normal=TransformObjectToWorldNormal(v.n);
    o.color=v.color;
    o.uv=v.pos.xz+float2(.46,.87)*v.pos.y;
    float2 q=p.xz/max(_VaultScale.xy,.01);
    o.glow=bowls(q.x,p.y,q.y-6.27,0)+bowls(-q.y,p.y,q.x-8.27,2);
    return o;
 }
 half4 frag(Output i, FRONT_FACE_TYPE front:FRONT_FACE_SEMANTIC):SV_Target {
    half3 n=SafeNormalize(i.normal)*IS_FRONT_VFACE(front,1,-1);
    half3 v=UNITY_MATRIX_V[2].xyz;
    Light sun=GetMainLight();
    half3 l=sun.direction;
    half metal=step(.3,i.color.a);
    half emit=step(.8,i.color.a);
    half grit=SAMPLE_TEXTURE2D(_Grain,sampler_Grain,i.uv*.76).r-.5;
    half diffuse=saturate(dot(n,l)*.73+.27);
    half rim=1-saturate(dot(v,n));
    half spec=pow(saturate(dot(n,SafeNormalize(l+v))),lerp(12,42,metal));
    half3 base=i.color.rgb*(1+grit*lerp(1.05,.46,metal));
    half3 col=base*(half3(.31,.38,.54)+sun.color*diffuse*.57+i.glow*1.65);
    col*=lerp(half3(1,1,1),half3(1.35,.64,.58),_VaultScale.z*.6);
    col+=half3(.12,.015,.18)*_VaultScale.w*rim;
    col+=half3(.55,.76,1)*rim*rim*(.16+.32*metal);
    col+=spec*(.05+.65*metal)*(1+grit);
    col=lerp(col,i.color.rgb*1.23+half3(.07,.04,.11),emit);
    #ifndef UNITY_COLORSPACE_GAMMA
    col=SRGBToLinear(max(col,0));
    #endif
    return half4(col,1);
 }
 ENDHLSL
 }
 }
}
