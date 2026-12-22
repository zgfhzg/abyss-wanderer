Shader "Abyss/Relic" {
 Properties {
   _Grain("Grain",2D)="gray" {}
   _Order("Knight",2D)="white" {}
   _FrostFace("Frost portrait",2D)="white" {}
   _Faces("Wanderer faces",2D)="white" {}
   _Stone("Floor",2D)="gray" {}
   _StoneNormal("Floor normal",2D)="bump" {}
   _StoneARM("Floor AO rough metal",2D)="white" {}
   _Wall("Vault stone",2D)="gray" {}
   _WallNormal("Wall normal",2D)="bump" {}
   _WallARM("Wall AO rough metal",2D)="white" {}
 }
 SubShader {
 Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
 Pass {
 Cull Off
 HLSLPROGRAM
 #pragma target 3.0
 #pragma vertex vert
 #pragma fragment frag
 #pragma multi_compile_fog
 #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
 #pragma multi_compile_fragment _ _SHADOWS_SOFT
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
 TEXTURE2D(_Grain);
 SAMPLER(sampler_Grain);
 TEXTURE2D(_Order);
 SAMPLER(sampler_Order);
 TEXTURE2D(_FrostFace);
 TEXTURE2D(_Faces);
 SAMPLER(sampler_Faces);
 TEXTURE2D(_Stone);
 SAMPLER(sampler_Stone);
 TEXTURE2D(_StoneNormal); TEXTURE2D(_StoneARM);
 TEXTURE2D(_Wall); SAMPLER(sampler_Wall);
 TEXTURE2D(_WallNormal); TEXTURE2D(_WallARM);
 float4 _VaultScale, _CutLight, _PlateTint;
 struct Input {float3 pos:POSITION; float3 n:NORMAL; half4 color:COLOR; float2 atlas:TEXCOORD0;};
 struct Output {
    float4 pos:SV_POSITION;
    half4 color:COLOR;
    float3 normal:TEXCOORD0;
    float2 uv:TEXCOORD1;
    half3 glow:TEXCOORD2;
    float2 atlas:TEXCOORD3;
    half shade:TEXCOORD4;
    float3 world:TEXCOORD5;
    half fog:TEXCOORD6;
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
    // Byte 32 is reserved for the player cloak. Pin the collar to the shoulders.
    if(abs(v.color.a-.12549)<.002) {
        float hem=saturate((1.5-v.pos.y)*.83);
        v.pos.xz+=hem*hem*float2(.068,.045)*sin(3.2*_Time.y+5*v.pos.y+7*v.pos.x);
    }
    // Flame tips and embers share the room mesh. Keep the bowl rim anchored.
    if(v.color.a>.99 && v.color.g>.68 && max(abs(v.pos.x),abs(v.pos.z))>5.9) {
        float k=saturate((v.pos.y-.81)*1.7);
        float phase=dot(v.pos.xz,float2(3.1,4.7))+_Time.y*6.4;
        v.pos.xy+=k*float2(.076*sin(phase),.092*sin(phase*1.42));
    }
    float3 p=TransformObjectToWorld(v.pos);
    o.pos=TransformWorldToHClip(p);
    o.world=p;
    o.fog=ComputeFogFactor(o.pos.z);
    o.normal=TransformObjectToWorldNormal(v.n);
    o.color=v.color;
    o.atlas=v.atlas;
    o.shade=1;
    if(abs(v.color.a-80./255.)<.002) {
        float horizontal=abs(v.pos.x)>8.5 ? -v.pos.z-2 : v.pos.x;
        o.atlas=float2(.75+.48*(frac(horizontal*.25)-.5)*4,.015+.46*saturate((v.pos.y-1.74)/2.24));
    }
    if(abs(v.color.a-64./255.)<.002) {
        o.atlas=v.pos.xz/4.85;
        float2 edge=float2(9,7)-abs(v.pos.xz);
        o.shade=.36+.64*smoothstep(0,2.7,min(edge.x,edge.y));
    }
    if(abs(v.color.a-.62745)<.002)o.color.rgb*=_PlateTint.rgb;
    o.uv=v.pos.xz+float2(.46,.87)*v.pos.y;
    float2 q=p.xz/max(_VaultScale.xy,.01);
    o.glow=bowls(q.x,p.y,q.y-6.27,0)+bowls(-q.y,p.y,q.x-8.27,2);
    float3 delta=p-_CutLight.xyz;
    o.glow+=half3(.49,.12,.95)*(_CutLight.w/(.75+dot(delta,delta)));
    return o;
 }
 half4 frag(Output i, FRONT_FACE_TYPE front:FRONT_FACE_SEMANTIC):SV_Target {
    half3 n=SafeNormalize(i.normal)*IS_FRONT_VFACE(front,1,-1);
    half3 v=UNITY_MATRIX_V[2].xyz;
    Light sun=GetMainLight(TransformWorldToShadowCoord(i.world));
    half3 l=sun.direction;
    half tag=i.color.a*255;
    half metal=step(120,tag);
    half3 pigment=i.color.rgb;
    half wet=0, ao=1;
    if(abs(tag-12)<.5) {
        // The right UV half selects Frost. Both faces share one texture sampler.
        if(i.atlas.x>.5)
            pigment=SAMPLE_TEXTURE2D(_FrostFace,sampler_Faces,float2(i.atlas.x*2-1,i.atlas.y)).rgb;
        else
            pigment=SAMPLE_TEXTURE2D(_Faces,sampler_Faces,i.atlas).rgb;
    } else if(abs(tag-64)<.5) {
        float2 tile=i.world.xz*.39;
        half3 rock=SAMPLE_TEXTURE2D(_Stone,sampler_Stone,tile).rgb;
        half3 normalMap=SAMPLE_TEXTURE2D(_StoneNormal,sampler_Stone,tile).rgb*2-1;
        half3 arm=SAMPLE_TEXTURE2D(_StoneARM,sampler_Stone,tile).rgb;
        n=normalize(n+half3(normalMap.x,0,normalMap.y)*.68);
        ao=lerp(.34,1,arm.r)*i.shade;
        wet=(1-arm.g)*i.shade;
        pigment=rock*half3(.73,.79,.93);
    } else if(abs(tag-72)<.5) {
        bool wall=abs(n.y)<.65;
        float2 tile=(wall?float2(abs(n.x)>abs(n.z)?i.world.z:i.world.x,i.world.y):i.world.xz)*.61;
        half3 map=SAMPLE_TEXTURE2D(_WallNormal,sampler_Wall,tile).rgb*2-1;
        half3 arm=SAMPLE_TEXTURE2D(_WallARM,sampler_Wall,tile).rgb;
        half3 tangent=wall ? (abs(n.x)>abs(n.z)?half3(0,0,1):half3(1,0,0)):half3(1,0,0);
        half3 bitangent=wall?half3(0,1,0):half3(0,0,1);
        n=normalize(n+(map.x*tangent+map.y*bitangent)*.74);
        ao=lerp(.38,1,arm.r);
        pigment=SAMPLE_TEXTURE2D(_Wall,sampler_Wall,tile).rgb*half3(.61,.66,.78);
    } else if(i.atlas.x>.001) {
        half3 fabric=SAMPLE_TEXTURE2D(_Order,sampler_Order,i.atlas).rgb;
        pigment*=fabric*lerp(1.32,1.13,metal);
    }
    half emit=step(.8,i.color.a);
    half grit=SAMPLE_TEXTURE2D(_Grain,sampler_Grain,i.uv*.76).r-.5;
    half diffuse=saturate(dot(n,l)*.73+.27);
    half rim=1-saturate(dot(v,n));
    half spec=pow(saturate(dot(n,SafeNormalize(l+v))),lerp(18,58,metal));
    half3 base=pigment*(1+grit*lerp(.53,.34,metal));
    half masonry=step(.5,1-abs(tag-64))+step(.5,1-abs(tag-72));
    half3 col=base*(half3(.18,.21,.30)*ao+sun.color*diffuse*.66*lerp(.45,1,sun.shadowAttenuation)+i.glow*lerp(1.04,.76,masonry));
    // An uneven shaft of cool light across the arena helps moving silhouettes read.
    float2 shaft=i.world.xz-float2(-1.6,.9);
    half pool=exp2(-dot(shaft,shaft)*.062);
    col+=pigment*half3(.14,.18,.29)*pool;
    col*=lerp(half3(1,1,1),half3(1.35,.64,.58),_VaultScale.z*.6);
    col+=half3(.12,.015,.18)*_VaultScale.w*rim;
    half3 reflection=reflect(-v,n);
    half sky=smoothstep(.12,.36,reflection.y);
    col*=1+metal*(sky*.28-.21);
    half back=saturate(dot(n,half3(.82,.43,.38)));
    col+=half3(.46,.69,1)*rim*rim*(.13+.22*metal+.43*back);
    col+=half3(1,.57,.24)*saturate(-reflection.x)*metal*rim*.22;
    col+=spec*(.025+.54*metal)*(1+grit);
    col+=wet*(i.glow*.16+half3(.05,.07,.105)*sky);
    col=lerp(col,i.color.rgb*1.65+half3(.07,.04,.11),emit);
    if(abs(tag-96)<.5) {
        // The floor seal catches the passing sword light, not a permanent neon ring.
        half pulse=.5+.5*sin(1.48*_Time.y+atan2(i.world.z,i.world.x)*2);
        half energy=saturate((i.glow.b-i.glow.g)*.75+_VaultScale.w*.3);
        col=lerp(half3(.26,.21,.29),half3(.53,.37,.68),.22*pulse+energy);
    }
    if(abs(tag-12)<.5) {
        // Camera-side fill keeps the face readable against the fire bowls.
        col+=pigment*half3(.20,.14,.105)*saturate(dot(v,n));
    }
    #ifndef UNITY_COLORSPACE_GAMMA
    col=SRGBToLinear(max(col,0));
    #endif
    return half4(MixFog(col,i.fog),1);
 }
 ENDHLSL
 }
 UsePass "Universal Render Pipeline/Lit/ShadowCaster"
 }
}
