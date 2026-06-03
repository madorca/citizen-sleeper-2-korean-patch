using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;

using BepInEx;
using TMPro;
using UnityEngine;
using UnityEngine.TextCore;
using UnityEngine.TextCore.LowLevel;

namespace CitizenSleeper2KoreanPatch
{
    [BepInPlugin(PluginGuid, PluginName, PluginVersion)]
    public sealed class CitizenSleeper2KoreanFontLoader : BaseUnityPlugin
    {
        public const string PluginGuid = "kr.patch.citizensleeper2.fontloader";
        public const string PluginName = "Citizen Sleeper 2 Korean Font Loader";
        public const string PluginVersion = "0.1.0";

        private static readonly string[] BundleFileNames =
        {
            "cs2_ko_tmp_font",
            "cs2_ko_tmp_font.bundle",
            "arialuni_sdf_u2019",
        };

        private static readonly string[] FontFileNames =
        {
            "NanumGothic-Regular.ttf",
            "NanumGothic.ttf",
        };

        private static readonly string[] FontFamilyNames =
        {
            "NanumGothic",
            "Nanum Gothic",
            "Noto Sans KR",
            "Malgun Gothic",
        };

        private const string HangulProbe = "가나다라마바사아자차카타파하한글";
        private const uint FrPrivate = 0x10;

        private TMP_FontAsset koreanFallback;

        [DllImport("gdi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern int AddFontResourceEx(string lpszFilename, uint fl, IntPtr pdv);

        private IEnumerator Start()
        {
            yield return null;
            InstallFallbackFont();
        }

        private void InstallFallbackFont()
        {
            koreanFallback = LoadKoreanFontAsset();
            if (koreanFallback == null)
            {
                Logger.LogWarning("No Korean TMP font bundle was found. Hangul may render as missing glyph boxes.");
                return;
            }

            var patchedFontAssets = 0;
            AddToGlobalFallbacks(koreanFallback);

            foreach (var fontAsset in Resources.FindObjectsOfTypeAll<TMP_FontAsset>())
            {
                if (fontAsset == null || fontAsset == koreanFallback)
                {
                    continue;
                }

                if (AddFallback(fontAsset, koreanFallback))
                {
                    patchedFontAssets++;
                }
            }

            var refreshedTexts = 0;
            foreach (var text in Resources.FindObjectsOfTypeAll<TMP_Text>())
            {
                if (text == null)
                {
                    continue;
                }

                if (text.font != null && AddFallback(text.font, koreanFallback))
                {
                    patchedFontAssets++;
                }

                text.SetAllDirty();
                text.ForceMeshUpdate(false, true);
                refreshedTexts++;
            }

            Logger.LogInfo(
                $"Installed Korean TMP fallback '{koreanFallback.name}'. " +
                $"Patched font assets: {patchedFontAssets}, refreshed texts: {refreshedTexts}.");
        }

        private TMP_FontAsset LoadKoreanFontAsset()
        {
            var dynamicFont = LoadDynamicFontAsset();
            if (dynamicFont != null)
            {
                return dynamicFont;
            }

            return LoadKoreanFontAssetFromBundle();
        }

        private TMP_FontAsset LoadDynamicFontAsset()
        {
            foreach (var root in FontSearchRoots())
            {
                foreach (var fileName in FontFileNames)
                {
                    var path = Path.Combine(root, fileName);
                    if (!File.Exists(path))
                    {
                        continue;
                    }

                    try
                    {
                        var added = AddFontResourceEx(path, FrPrivate, IntPtr.Zero);
                        Logger.LogInfo("Registered private font file '" + path + "' result=" + added);
                    }
                    catch (Exception ex)
                    {
                        Logger.LogWarning("Failed to register private font file '" + path + "': " + ex);
                    }

                    var directFontAsset = CreateTmpFontAsset(new Font(path), "font file '" + path + "'");
                    if (directFontAsset != null)
                    {
                        return directFontAsset;
                    }
                }
            }

            foreach (var familyName in FontFamilyNames)
            {
                var fontAsset = CreateTmpFontAsset(Font.CreateDynamicFontFromOSFont(familyName, 40), "OS font '" + familyName + "'");
                if (fontAsset != null)
                {
                    return fontAsset;
                }
            }

            return null;
        }

        private TMP_FontAsset CreateTmpFontAsset(Font font, string sourceDescription)
        {
            if (font == null)
            {
                return null;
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

            if (fontAsset == null)
            {
                return null;
            }

            fontAsset.name = "CS2 Korean " + font.name + " SDF";
            fontAsset.atlasPopulationMode = AtlasPopulationMode.Dynamic;
            fontAsset.isMultiAtlasTexturesEnabled = true;

            string missing;
            if (fontAsset.TryAddCharacters(HangulProbe, out missing) && string.IsNullOrEmpty(missing))
            {
                Logger.LogInfo("Created dynamic Korean TMP font from " + sourceDescription + " as '" + fontAsset.name + "'.");
                return fontAsset;
            }

            Logger.LogWarning("Dynamic TMP font from " + sourceDescription + " did not cover the Hangul probe. Missing: " + missing);
            return null;
        }

        private TMP_FontAsset LoadKoreanFontAssetFromBundle()
        {
            foreach (var root in FontSearchRoots())
            {
                foreach (var fileName in BundleFileNames)
                {
                    var path = Path.Combine(root, fileName);
                    if (!File.Exists(path))
                    {
                        continue;
                    }

                    var loaded = LoadFontAssetFromBundle(path);
                    if (loaded != null)
                    {
                        return loaded;
                    }
                }
            }

            return null;
        }

        private static string[] FontSearchRoots()
        {
            return new[]
            {
                Path.Combine(Paths.PluginPath, "CitizenSleeper2KoreanPatch", "fonts"),
                Path.Combine(Paths.GameRootPath, "CitizenSleeper2KoreanPatch", "fonts"),
                Paths.GameRootPath,
            };
        }

        private TMP_FontAsset LoadFontAssetFromBundle(string path)
        {
            try
            {
                var bundle = AssetBundle.LoadFromFile(path);
                if (bundle == null)
                {
                    Logger.LogWarning($"Failed to load AssetBundle: {path}");
                    return null;
                }

                var fonts = bundle.LoadAllAssets<TMP_FontAsset>();
                var selected = fonts.FirstOrDefault();
                if (selected == null)
                {
                    Logger.LogWarning($"AssetBundle contains no TMP_FontAsset: {path}");
                    bundle.Unload(false);
                    return null;
                }

                Logger.LogInfo($"Loaded Korean TMP font '{selected.name}' from {path}");
                return selected;
            }
            catch (Exception ex)
            {
                Logger.LogWarning($"Failed to load Korean TMP font bundle '{path}': {ex}");
                return null;
            }
        }

        private static void AddToGlobalFallbacks(TMP_FontAsset fallback)
        {
            if (TMP_Settings.fallbackFontAssets == null)
            {
                return;
            }

            if (!TMP_Settings.fallbackFontAssets.Contains(fallback))
            {
                TMP_Settings.fallbackFontAssets.Add(fallback);
            }
        }

        private static bool AddFallback(TMP_FontAsset target, TMP_FontAsset fallback)
        {
            if (target.fallbackFontAssetTable == null)
            {
                return false;
            }

            if (target.fallbackFontAssetTable.Contains(fallback))
            {
                return false;
            }

            target.fallbackFontAssetTable.Add(fallback);
            return true;
        }
    }
}
