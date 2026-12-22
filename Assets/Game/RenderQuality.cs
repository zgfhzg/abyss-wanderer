using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Abyss {
/// Runtime graphics settings for the existing camera. Uses the same models and hit markers.
public sealed class RenderQuality {
    readonly Camera camera;
    readonly UniversalRenderPipelineAsset pipeline;
    public bool Full { get; private set; }
    public bool TouchInterface { get; }

#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] static extern int AbyssPrimaryTouch();
#endif

    public RenderQuality(Camera camera) {
        this.camera = camera;
        pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
#if UNITY_WEBGL && !UNITY_EDITOR
        TouchInterface = AbyssPrimaryTouch() != 0;
#else
        TouchInterface = Application.isMobilePlatform;
#endif
        Apply(PlayerPrefs.GetInt("Abyss.Graphics", TouchInterface ? 0 : 1) != 0);
    }

    public void Toggle() {
        Apply(!Full);
        PlayerPrefs.SetInt("Abyss.Graphics", Full ? 1 : 0);
        PlayerPrefs.Save();
    }

    void Apply(bool full) {
        Full = full;
        camera.allowHDR = full;
        camera.GetUniversalAdditionalCameraData().renderPostProcessing = full;
        if (pipeline) {
            pipeline.renderScale = full ? 1f : .74f;
            pipeline.shadowDistance = full ? 44f : 0f;
        }
    }
}
}
