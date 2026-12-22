#!/bin/bash
# Run on macOS from the working Unity project, with the Editor closed.
set -eu
root="$(cd "${1:-.}" && pwd)"
unity="${UNITY_EDITOR:-/Applications/Unity/Hub/Editor/6000.3.30f1/Unity.app/Contents/MacOS/Unity}"
[ -x "$unity" ] || { echo "Set UNITY_EDITOR to the Unity executable."; exit 1; }
editor_bin="$(dirname "$unity")"
if [ ! -d "$editor_bin/../PlaybackEngines/WebGLSupport" ] &&
   [ ! -d "$editor_bin/../../../PlaybackEngines/WebGLSupport" ]; then
  echo "Add Web Build Support in Unity Hub."
  exit 1
fi
[ -f "$root/Assets/Editor/Forge.cs" ] && [ -f "$root/Art/Ash.meshbin" ] || { echo "Select the project containing Art and Assets."; exit 1; }
for hero in Ash Frost; do
  test -s "$root/Art/$hero.skinbin" || { echo "Missing Art/$hero.skinbin"; exit 1; }
done
tmp="$(mktemp -d /tmp/abyss-web.XXXXXXXX)"
echo "Build directory: $tmp"
mkdir "$tmp/project"
for folder in Art Assets Packages ProjectSettings; do
  cp -R "$root/$folder" "$tmp/project/"
done
cd "$tmp/project"
# Match the previously tested macOS configuration in the throwaway copy only.
if [[ "$unity" == *6000.3.30f1* ]]; then
  sed -e 's/"17.0.3"/"17.3.0"/' -e '/"com.unity.modules.physics"/i\
 "com.unity.modules.uielements":"1.0.0", "com.unity.ugui":"2.0.0",
' Packages/manifest.json > Packages/patched.json
  mv Packages/patched.json Packages/manifest.json
  printf 'm_EditorVersion: 6000.3.30f1\n' > ProjectSettings/ProjectVersion.txt
fi
cat > Assets/Editor/AbyssCloudBuild.cs <<'CS'
using UnityEditor;
using UnityEditor.Build.Reporting;
public static class AbyssCloudBuild {
    public static void Run() {
        RunChecks.Test();
        Forge.Generate();
        PlayerSettings.productName = "Abyss Wanderer";
        PlayerSettings.bundleVersion = "0.5.3";
        PlayerSettings.WebGL.decompressionFallback = false;
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Disabled;
        var report = BuildPipeline.BuildPlayer(
            new[] {"Assets/Generated/Dungeon.unity"}, "WebGL",
            BuildTarget.WebGL, BuildOptions.None);
        if (report.summary.result != BuildResult.Succeeded)
            throw new System.Exception("Web build failed: " + report.summary.result);
    }
}
CS
"$unity" -batchmode -quit -projectPath "$PWD" -buildTarget WebGL -executeMethod AbyssCloudBuild.Run -logFile "$tmp/build.log" || { tail -60 "$tmp/build.log"; exit 1; }
cd WebGL
test -s index.html
for ext in wasm data loader.js framework.js; do
  find Build -name "*.$ext" -size +0c | grep -q . || { echo "Missing $ext"; exit 1; }
done
mkdir -p Licenses
cp "$root/Docs/GraphicsDemo.md" Licenses/AssetCredits.md
cp "$root/Models/FaceReference/LICENSE" Licenses/MediaPipe-Apache-2.0.txt
cp "$root/Assets/Resources/NanumGothic-OFL.txt" Licenses/NanumGothic-OFL.txt
zip -qr "$tmp/Abyss-Wanderer-v0.5.3-WebGL.zip" .
unzip -tq "$tmp/Abyss-Wanderer-v0.5.3-WebGL.zip"
echo "ZIP: $tmp/Abyss-Wanderer-v0.5.3-WebGL.zip"
