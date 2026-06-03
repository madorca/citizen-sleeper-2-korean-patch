using System;
using System.IO;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;

public static class BuildKoreanTmpFontBundle
{
    private const string BundleName = "cs2_ko_tmp_font.bundle";
    private const string FontAssetPath = "Assets/Generated/CS2_Korean_NanumGothic.asset";

    public static void Build()
    {
        var sourceFont = GetArg("-sourceFont");
        var outputDir = GetArg("-outputDir");
        if (string.IsNullOrEmpty(sourceFont) || !File.Exists(sourceFont))
        {
            throw new FileNotFoundException("Pass -sourceFont pointing to NanumGothic-Regular.ttf", sourceFont);
        }
        if (string.IsNullOrEmpty(outputDir))
        {
            throw new ArgumentException("Pass -outputDir for the built AssetBundle.");
        }

        Directory.CreateDirectory("Assets/Fonts");
        Directory.CreateDirectory("Assets/Generated");
        Directory.CreateDirectory(outputDir);

        var importedFontPath = "Assets/Fonts/NanumGothic-Regular.ttf";
        File.Copy(sourceFont, importedFontPath, true);
        AssetDatabase.ImportAsset(importedFontPath, ImportAssetOptions.ForceUpdate);

        var font = AssetDatabase.LoadAssetAtPath<Font>(importedFontPath);
        if (font == null)
        {
            throw new InvalidOperationException("Unity failed to import the source font.");
        }

        var fontAsset = TMP_FontAsset.CreateFontAsset(
            font,
            40,
            3,
            GlyphRenderMode.SDFAA,
            8192,
            8192,
            AtlasPopulationMode.Dynamic,
            true);

        fontAsset.name = "CS2 Korean NanumGothic SDF";
        fontAsset.atlasPopulationMode = AtlasPopulationMode.Dynamic;
        fontAsset.isMultiAtlasTexturesEnabled = true;
        fontAsset.fallbackFontAssetTable.Clear();

        AssetDatabase.CreateAsset(fontAsset, FontAssetPath);
        foreach (var texture in fontAsset.atlasTextures.Where(item => item != null))
        {
            AssetDatabase.AddObjectToAsset(texture, fontAsset);
        }
        AssetDatabase.SaveAssets();
        AssetDatabase.ImportAsset(FontAssetPath, ImportAssetOptions.ForceUpdate);

        var importer = AssetImporter.GetAtPath(FontAssetPath);
        importer.assetBundleName = BundleName;
        importer.SaveAndReimport();

        BuildPipeline.BuildAssetBundles(
            outputDir,
            BuildAssetBundleOptions.ChunkBasedCompression,
            EditorUserBuildSettings.activeBuildTarget);

        var bundlePath = Path.Combine(outputDir, BundleName);
        if (!File.Exists(bundlePath))
        {
            throw new FileNotFoundException("AssetBundle build did not produce the expected bundle.", bundlePath);
        }

        Debug.Log("Built Korean TMP font AssetBundle: " + bundlePath);
    }

    private static string GetArg(string name)
    {
        var args = Environment.GetCommandLineArgs();
        for (var index = 0; index < args.Length - 1; index++)
        {
            if (args[index] == name)
            {
                return args[index + 1];
            }
        }
        return "";
    }
}
