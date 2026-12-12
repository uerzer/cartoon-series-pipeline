Shader "Universal Render Pipeline/Custom/ClayStopMotion"
{
    Properties
    {
        _BaseColor("Base Clay Color", Color) = (0.68, 0.38, 0.24, 1.0)
        [MainTexture] _BaseMap("Earthenware Grain (RGB) Cavity (A)", 2D) = "white" {}
        [NoScaleOffset] _BumpMap("Fingerprint & Tool Normal", 2D) = "bump" {}
        _BumpScale("Sculpted Relief Depth", Range(0.0, 3.0)) = 0.85

        [Header(Triplanar Projection)]
        _TriplanarScale("Triplanar Tile Scale", Range(0.2, 12.0)) = 2.2
        _TriplanarSharpness("Triplanar Blend Sharpness", Range(1.0, 12.0)) = 4.0

        [Header(Earthenware Surface)]
        _Roughness("Chalky Matte Roughness", Range(0.5, 1.0)) = 0.94
        _CavityStrength("Pore & Crevice Cavity", Range(0.0, 1.0)) = 0.38
        _GlazeAmount("Ceramic Glaze Sheen", Range(0.0, 1.0)) = 0.0
        _GlazeRoughness("Ceramic Glaze Roughness", Range(0.08, 0.6)) = 0.22
        _SheenAmount("Clay Oil Sheen", Range(0.0, 1.0)) = 0.35
        _SheenColor("Sheen Color", Color) = (1.0, 0.92, 0.82, 1.0)

        [Header(Terracotta Subsurface)]
        _SubsurfaceColor("Terracotta Scatter Color", Color) = (0.92, 0.42, 0.20, 1.0)
        _SubsurfaceWrap("Terminator Scatter Wrap", Range(0.0, 1.0)) = 0.36
        _SubsurfaceIntensity("Subsurface Scatter Intensity", Range(0.0, 2.0)) = 0.48

        [Header(Stop Motion Cadence)]
        _BoilIntensity("Stop-Motion Boil Amplitude", Range(0.0, 0.05)) = 0.0055
        _BoilFrequency("Boil Spatial Frequency", Float) = 7.5
        _StopMotionFPS("Stop-Motion Stepped FPS", Float) = 12.0

        [Header(Emission)]
        [HDR] _EmissionColor("Emission Color", Color) = (0.0, 0.0, 0.0, 1.0)

        [HideInInspector] _Cull("__cull", Float) = 2.0
        [ToggleUI] _ReceiveShadows("Receive Shadows", Float) = 1.0
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Opaque"
            "RenderPipeline" = "UniversalPipeline"
            "Queue" = "Geometry"
            "UniversalMaterialType" = "Lit"
        }
        LOD 300

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        // Shared UnityPerMaterial CBUFFER across all passes for URP SRP Batcher compatibility
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor;
            float4 _BaseMap_ST;
            float4 _SubsurfaceColor;
            float4 _EmissionColor;
            float _BumpScale;
            float _TriplanarScale;
            float _TriplanarSharpness;
            float _Roughness;
            float _CavityStrength;
            float _GlazeAmount;
            float _GlazeRoughness;
            float _SheenAmount;
            float4 _SheenColor;
            float _SubsurfaceWrap;
            float _SubsurfaceIntensity;
            float _BoilIntensity;
            float _BoilFrequency;
            float _StopMotionFPS;
            float _Cull;
            float _ReceiveShadows;
        CBUFFER_END

        // Deterministic 3D value noise for 12 FPS stop-motion clay thumb-rework boil
        float ClayHash3(float3 p)
        {
            p = frac(p * 0.3183099 + 0.1);
            p *= 17.0;
            return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        float ClayNoise3(float3 x)
        {
            float3 p = floor(x);
            float3 w = frac(x);
            float3 u = w * w * (3.0 - 2.0 * w);
            return lerp(
                lerp(lerp(ClayHash3(p + float3(0.0, 0.0, 0.0)), ClayHash3(p + float3(1.0, 0.0, 0.0)), u.x),
                     lerp(ClayHash3(p + float3(0.0, 1.0, 0.0)), ClayHash3(p + float3(1.0, 1.0, 0.0)), u.x), u.y),
                lerp(lerp(ClayHash3(p + float3(0.0, 0.0, 1.0)), ClayHash3(p + float3(1.0, 0.0, 1.0)), u.x),
                     lerp(ClayHash3(p + float3(0.0, 1.0, 1.0)), ClayHash3(p + float3(1.0, 1.0, 1.0)), u.x), u.y), u.z);
        }

        float3 ApplyClayBoil(float3 positionOS, float3 normalOS)
        {
            float fps = max(1.0, _StopMotionFPS);
            float steppedTime = floor(_Time.y * fps) / fps;
            float3 phaseOffset = float3(steppedTime * 1.37, steppedTime * 0.83, steppedTime * 1.91);
            float3 boilCoord = positionOS * _BoilFrequency + phaseOffset;
            float microDisplace = (ClayNoise3(boilCoord) - 0.5) * _BoilIntensity;
            float3 nrm = dot(normalOS, normalOS) > 1e-6 ? normalize(normalOS) : float3(0.0, 1.0, 0.0);
            return positionOS + nrm * microDisplace;
        }
        ENDHLSL

        Pass
        {
            Name "UniversalForward"
            Tags { "LightMode" = "UniversalForward" }

            Cull[_Cull]
            ZWrite On
            ZTest LEqual

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag

            #pragma shader_feature_local _RECEIVE_SHADOWS_OFF
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap);            SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap);            SAMPLER(sampler_BumpMap);

            struct Attributes
            {
                float4 positionOS   : POSITION;
                float3 normalOS     : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS   : SV_POSITION;
                float3 positionWS   : TEXCOORD0;
                float3 posTriOS     : TEXCOORD1;
                float3 normalOS     : TEXCOORD2;
                float3 objAxisScale : TEXCOORD3;
                half   fogFactor    : TEXCOORD4;
                #if defined(REQUIRES_VERTEX_SHADOW_COORD_INTERPOLATOR)
                float4 shadowCoord  : TEXCOORD5;
                #endif
                #if defined(_ADDITIONAL_LIGHTS_VERTEX)
                half3  vertexLight  : TEXCOORD6;
                #endif
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

                // Works identically for MeshRenderer and SkinnedMeshRenderer (pre-skinned OS stream)
                float3 displacedOS = ApplyClayBoil(input.positionOS.xyz, input.normalOS);
                VertexPositionInputs posInputs = GetVertexPositionInputs(displacedOS);

                // Scale-compensated object space prevents stretching on non-uniformly scaled
                // sculpted parts while remaining locked to animated/skinned meshes (zero swimming).
                float3 axisScale = float3(
                    length(UNITY_MATRIX_M._m00_m10_m20),
                    length(UNITY_MATRIX_M._m01_m11_m21),
                    length(UNITY_MATRIX_M._m02_m12_m22)
                );
                axisScale = max(axisScale, float3(1e-4, 1e-4, 1e-4));

                output.positionCS = posInputs.positionCS;
                output.positionWS = posInputs.positionWS;
                output.posTriOS = displacedOS * axisScale;
                output.normalOS = input.normalOS;
                output.objAxisScale = axisScale;
                output.fogFactor = ComputeFogFactor(posInputs.positionCS.z);

                #if defined(REQUIRES_VERTEX_SHADOW_COORD_INTERPOLATOR)
                output.shadowCoord = GetShadowCoord(posInputs);
                #endif

                #if defined(_ADDITIONAL_LIGHTS_VERTEX)
                float3 normalWSVert = TransformObjectToWorldNormal(input.normalOS);
                output.vertexLight = VertexLighting(posInputs.positionWS, normalWSVert);
                #endif

                return output;
            }

            // Oren-Nayar chalky matte earthenware diffuse + warm terracotta subsurface wrap + optional ceramic glaze
            half3 EvaluateClayLight(
                Light light,
                half3 albedo,
                half cavity,
                float3 N,
                float3 V)
            {
                half3 radiance = light.color * (light.distanceAttenuation * light.shadowAttenuation);

                float3 L = normalize(light.direction);
                float NdotL_raw = dot(N, L);
                float NdotL = saturate(NdotL_raw);
                float NdotV = saturate(dot(N, V));

                // Qualitative Oren-Nayar powdery/chalky earthenware microfacet diffuse
                float sigma = _Roughness * 1.05;
                float sigma2 = sigma * sigma;
                float onA = 1.0 - 0.5 * (sigma2 / (sigma2 + 0.33));
                float onB = 0.45 * (sigma2 / (sigma2 + 0.09));

                float3 lProj = L - N * NdotL_raw;
                float3 vProj = V - N * dot(N, V);
                float projLenSq = dot(lProj, lProj) * dot(vProj, vProj);
                float cosPhiDiff = (projLenSq > 1e-5) ? max(0.0, dot(lProj, vProj) * rsqrt(projLenSq)) : 0.0;

                float sinThetaI = sqrt(saturate(1.0 - NdotL * NdotL));
                float sinThetaR = sqrt(saturate(1.0 - NdotV * NdotV));
                float sinAlpha = max(sinThetaI, sinThetaR);
                float tanBeta = min(sinThetaI, sinThetaR) / max(max(NdotL, NdotV), 0.06);
                float orenNayar = NdotL * (onA + onB * cosPhiDiff * sinAlpha * min(tanBeta, 2.2));

                // Warm terracotta / iron-oxide terminator wrap & subtle edge translucency
                float wrapped = saturate((NdotL_raw + _SubsurfaceWrap) / (1.0 + _SubsurfaceWrap));
                float terminatorBand = saturate(wrapped - NdotL);
                float backTrans = pow(saturate(dot(V, -L) * 0.5 + 0.5), 2.0) * saturate(-NdotL_raw + _SubsurfaceWrap) * 0.45;
                half3 bodyTint = lerp(half3(1.0, 1.0, 1.0), albedo, 0.58);
                half3 sss = _SubsurfaceColor.rgb * bodyTint * ((terminatorBand * 0.78 + backTrans) * _SubsurfaceIntensity);

                // Optional ceramic kiln-glaze coat (strictly 0.0 on unglazed matte pottery clay)
                half glazeSpec = 0.0h;
                if (_GlazeAmount > 0.001)
                {
                    float3 H = SafeNormalize(L + V);
                    float NdotH = saturate(dot(N, H));
                    float LdotH = saturate(dot(L, H));
                    float a = max(0.06, _GlazeRoughness * _GlazeRoughness);
                    float a2 = a * a;
                    float denom = NdotH * NdotH * (a2 - 1.0) + 1.0;
                    float D = a2 / max(PI * denom * denom, 1e-4);
                    float F = 0.04 + 0.96 * pow(1.0 - LdotH, 5.0);
                    glazeSpec = half(min(D * F * 0.25, 4.0) * NdotL * _GlazeAmount);
                }

                // Soft oily-fingerprint sheen: real plasticine catches light at grazing angles (2026-12-12 research)
                float sheenFresnel = pow(1.0 - saturate(dot(N, V)), 3.0);
                half3 sheen = _SheenColor.rgb * half(sheenFresnel * wrapped * _SheenAmount * 0.35) * lerp(0.6h, 1.0h, cavity);
                half3 diffuseAndSss = (albedo * (half(orenNayar) * cavity) + sss * cavity + sheen);
                return (diffuseAndSss + glazeSpec) * radiance;
            }

            half4 frag(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);

                float3 safeScale = max(input.objAxisScale, float3(1e-4, 1e-4, 1e-4));
                float3 normTriOS = normalize(input.normalOS / safeScale);

                // Object-space Triplanar blend weights
                float3 blend = pow(abs(normTriOS), max(1.0, _TriplanarSharpness));
                blend /= max(blend.x + blend.y + blend.z, 1e-5);

                // Right-handed Triplanar UVs across all 6 signed axes (+X/-X, +Y/-Y, +Z/-Z)
                float3 p = input.posTriOS * _TriplanarScale;
                float3 axisSign = normTriOS >= 0.0 ? 1.0 : -1.0;
                float2 uvX = float2(-p.z * axisSign.x, p.y) + float2(0.17, 0.31);
                float2 uvY = float2(p.x, -p.z * axisSign.y) + float2(0.53, 0.11);
                float2 uvZ = float2(p.x * axisSign.z, p.y);

                // Triplanar earthenware grain + micro-pit cavity sample
                half4 grainX = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uvX);
                half4 grainY = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uvY);
                half4 grainZ = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uvZ);
                half4 grainTex = grainX * half(blend.x) + grainY * half(blend.y) + grainZ * half(blend.z);

                half3 albedo = _BaseColor.rgb * lerp(half3(0.82h,0.82h,0.82h), grainTex.rgb * 1.6h, 0.45h); // grain is variation, not a black multiplier (batch fix 2026-12-12)
                half cavity = lerp(1.0h, saturate(grainTex.a), half(saturate(_CavityStrength * 1.6))); // AO-ish cavity, matte clay

                // Right-handed Triplanar fingerprint & modeling-tool normal perturbation
                half3 tnormalX = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvX), _BumpScale);
                half3 tnormalY = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvY), _BumpScale);
                half3 tnormalZ = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uvZ), _BumpScale);

                float3 nX = float3(tnormalX.z * normTriOS.x, normTriOS.y + tnormalX.y, normTriOS.z - tnormalX.x * axisSign.x);
                float3 nY = float3(normTriOS.x + tnormalY.x, tnormalY.z * normTriOS.y, normTriOS.z - tnormalY.y * axisSign.y);
                float3 nZ = float3(normTriOS.x + tnormalZ.x * axisSign.z, normTriOS.y + tnormalZ.y, tnormalZ.z * normTriOS.z);

                float3 normalTriOS = normalize(nX * blend.x + nY * blend.y + nZ * blend.z);
                float3 normalWS = NormalizeNormalPerPixel(TransformObjectToWorldNormal(normalTriOS * safeScale));
                float3 viewDirWS = GetWorldSpaceNormalizeViewDir(input.positionWS);

                // Main directional light + URP shadows
                float4 shadowCoord = float4(0.0, 0.0, 0.0, 0.0);
                #if !defined(_RECEIVE_SHADOWS_OFF)
                    #if defined(REQUIRES_VERTEX_SHADOW_COORD_INTERPOLATOR)
                        shadowCoord = input.shadowCoord;
                    #elif defined(MAIN_LIGHT_CALCULATE_SHADOWS)
                        shadowCoord = TransformWorldToShadowCoord(input.positionWS);
                    #endif
                #endif

                Light mainLight = GetMainLight(shadowCoord);
                half3 lighting = EvaluateClayLight(mainLight, albedo, cavity, normalWS, viewDirWS);

                // Full URP Additional Lights loop (Forward & Forward+ cluster light loop compatible)
                #ifdef _ADDITIONAL_LIGHTS
                {
                    InputData inputData = (InputData)0;
                    inputData.positionWS = input.positionWS;
                    inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                    uint pixelLightCount = GetAdditionalLightsCount();
                    LIGHT_LOOP_BEGIN(pixelLightCount)
                        Light addLight = GetAdditionalLight(lightIndex, input.positionWS, half4(1.0, 1.0, 1.0, 1.0));
                        lighting += EvaluateClayLight(addLight, albedo, cavity, normalWS, viewDirWS);
                    LIGHT_LOOP_END
                }
                #endif

                #ifdef _ADDITIONAL_LIGHTS_VERTEX
                    lighting += input.vertexLight * albedo * cavity;
                #endif

                // Soft clay Spherical Harmonics ambient + micro-pore cavity occlusion + HDR emission
                half3 ambient = (SampleSH(normalWS) + half3(0.30h,0.28h,0.26h)) * albedo * (0.92h * cavity); // flat floor: SH is zero in batch renders
                half3 finalColor = lighting + ambient + _EmissionColor.rgb;
                float camDist = length(_WorldSpaceCameraPos - input.positionWS);
                float fogAmt = saturate((camDist - 16.0) / 22.0) * 0.32; // deterministic clay distance fog; URP fog keywords crush batch renders (2026-12-12)
                finalColor = lerp(finalColor, half3(0.13h,0.20h,0.38h), half(fogAmt));

                return half4(finalColor, 1.0h);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }

            ZWrite On
            ZTest LEqual
            ColorMask 0
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #pragma multi_compile_instancing

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;
            float3 _LightPosition;

            struct AttributesShadow
            {
                float4 positionOS   : POSITION;
                float3 normalOS     : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct VaryingsShadow
            {
                float4 positionCS   : SV_POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            VaryingsShadow ShadowVert(AttributesShadow input)
            {
                VaryingsShadow output = (VaryingsShadow)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

                float3 displacedOS = ApplyClayBoil(input.positionOS.xyz, input.normalOS);
                float3 positionWS = TransformObjectToWorld(displacedOS);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);

                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                    float3 lightDirectionWS = normalize(_LightPosition - positionWS);
                #else
                    float3 lightDirectionWS = _LightDirection;
                #endif

                float4 positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, lightDirectionWS));
                output.positionCS = ApplyShadowClamping(positionCS);
                return output;
            }

            half4 ShadowFrag(VaryingsShadow input) : SV_TARGET
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }

            ZWrite On
            ColorMask R
            Cull[_Cull]

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex DepthVert
            #pragma fragment DepthFrag
            #pragma multi_compile_instancing

            struct AttributesDepth
            {
                float4 positionOS   : POSITION;
                float3 normalOS     : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct VaryingsDepth
            {
                float4 positionCS   : SV_POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            VaryingsDepth DepthVert(AttributesDepth input)
            {
                VaryingsDepth output = (VaryingsDepth)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

                float3 displacedOS = ApplyClayBoil(input.positionOS.xyz, input.normalOS);
                output.positionCS = TransformObjectToHClip(displacedOS);
                return output;
            }

            half4 DepthFrag(VaryingsDepth input) : SV_TARGET
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
                return 0;
            }
            ENDHLSL
        }
    }
    FallBack "Universal Render Pipeline/Lit"
}