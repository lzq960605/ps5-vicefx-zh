"""Writes native/one/gfxtext.h: the text of the Graphics settings tab (title, section, row names and notes).

  python -I native/tools/gen_gfxtext.py native/one/gfxrows.json native/one/gfxtext.h

gfxrows.json = each graphics setting with the label hashes of its row, read from the eboot's own tables (01.002.001:
the member records at 0xab7567b.. in member order, each one's attribute getter at 0x8b15e30..). The names, offsets and
defaults are the public list in HSgod's unlocker, issue 20 (OverkillLabs3), matched record for record by type and
default: all 108 agree - and 107 of them by the record's own name hash, joaat of the name with a small first letter
("record", "member_hash" in the file)."""
import json, re, sys

rows = json.load(open(sys.argv[1]))
ACR = {"Hdr": "HDR", "Taa": "TAA", "Fsr": "FSR", "Bvh": "BVH", "Lod": "LOD", "Rt": "RT", "Ssro": "SSRO", "Vrs": "VRS",
       "Gpu": "GPU", "Fps": "FPS", "Ssr": "SSR", "Msaa": "MSAA", "Pom": "POM", "Sim": "Sim", "Res": "Res"}
OVER = {"pOMQuality": "POM Quality", "DeepsurfaceQuality": "Deep Surface Quality",
        "DirectionalScreenSpaceShadowQuality": "Sun Screen Space Shadow Quality",
        "VolumetricsRaymarchResolutionUnclamped": "Volumetrics Raymarch Res Unclamped",
        "DirectionalShadowQuality": "Sun Shadow Quality", "RtDirectionalShadows": "RT Sun Shadows",
        "Taa": "TAA Quality", "Tessellation": "Tessellation Quality"}


def pretty(n):
    if n in OVER:
        return OVER[n]
    n = re.sub(r"Enabled$", "", n)
    w = re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+", n.replace("_", " "))
    return " ".join(ACR.get(x.capitalize() if x.isupper() else x, ACR.get(x, x)) for x in w)


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; h = (h + (h << 15)) & 0xffffffff
    return h


KIND = {"bool": "on / off", "quality": "quality level", "mode": "scaling ratio", "uint": "number", "int": "number",
        "float": "number"}
ZH_NAMES = {
    "Graphics Settings": "图形设置",
    "Video": "视频",
    "Advanced Graphics": "高级图形",
    "Graphics": "图形",
    "Adapter": "显卡适配器",
    "Output": "显示输出",
    "Triple Buffered": "三重缓冲",
    "VSync": "垂直同步",
    "Ambient Lighting Quality": "环境光照质量",
    "Anisotropic Filtering": "各向异性过滤",
    "Desired FPS": "目标帧率",
    "Sun Shadow Quality": "太阳阴影质量",
    "FSR Quality": "FSR 质量",
    "Global Illumination Quality": "全局光照质量",
    "Graphics Quality Preset": "画质预设",
    "Hair Quality": "头发质量",
    "Lighting Quality": "光照质量",
    "Local Shadow Quality": "局部阴影质量",
    "Mirror Quality": "镜面质量",
    "Particle Quality": "粒子质量",
    "Reflection Quality": "反射质量",
    "Subsurface Scatter Quality": "次表面散射质量",
    "TAA Quality": "TAA 质量",
    "Tessellation Quality": "曲面细分质量",
    "Texture Quality": "纹理质量",
    "Volumetrics Quality": "体积效果质量",
    "Water Quality": "水体质量",
    "Async Compute": "异步计算",
    "Alpha Transmission": "透明光线透射",
    "BVH Quality": "光追包围盒质量",
    "Damage Models": "损伤模型",
    "Decal Quality": "贴花质量",
    "Deep Surface Quality": "深层表面质量",
    "Sun Screen Space Shadow Quality": "太阳屏幕空间阴影质量",
    "FSR Sharpen": "FSR 锐化",
    "Fur Display Quality": "毛皮显示质量",
    "Grass LOD": "草地细节层级",
    "Hair GPU Memory Budget": "头发显存预算",
    "Hair Simulation Quality": "头发模拟质量",
    "LOD Scale": "细节层级比例",
    "Texture Streaming Quality": "纹理流送质量",
    "Lens Flares Res Div Exponent": "镜头光斑分辨率系数",
    "Motion Blur": "动态模糊",
    "Particle Lighting Quality": "粒子光照质量",
    "Ped Max Texture Quality": "人物纹理质量上限",
    "Ped Prop Max Texture Quality": "人物道具纹理质量上限",
    "POM Quality": "视差遮蔽贴图质量",
    "RT Sun Shadows": "光追太阳阴影",
    "RT Local Shadows": "光追局部阴影",
    "RT LOD Light Shadows": "光追远景光源阴影",
    "RT Dynamic Shadows": "光追动态阴影",
    "Scaling Mode": "缩放模式",
    "Scattering Volume Quality": "体积散射质量",
    "Shadow Alpha Shadow Quality": "透明阴影质量",
    "Shadow Alpha Tinted Shadows": "带色透明阴影",
    "Shadow Grass Shadows": "草地阴影",
    "Shadow Long Shadows": "长阴影",
    "Shadow Particle Shadows": "粒子阴影",
    "Shadow Soft Shadows": "柔和阴影",
    "Sharpen": "锐化",
    "Sharpen Intensity": "锐化强度",
    "Terrain Quality": "地形质量",
    "Terrain Shadow Quality": "地形阴影质量",
    "Tree Quality": "树木质量",
    "Tree Tessellation": "树木曲面细分",
    "Vehicle LOD Bias": "载具细节偏移",
    "Volumetrics Lighting Quality": "体积光照质量",
    "Volumetrics Raymarch Quality": "体积光线步进质量",
    "Volumetrics Raymarch Res Unclamped": "体积步进分辨率不限",
    "Water Lighting Quality": "水体光照质量",
    "Water Reflection Res X": "水面反射横向分辨率",
    "Water Reflection Res Y": "水面反射纵向分辨率",
    "Water Reflection SSR": "水面屏幕空间反射",
    "Water Reflection Quality": "水面反射质量",
    "Water Refraction Quality": "水面折射质量",
    "Water Simulation Quality": "水体模拟质量",
    "Water Surface Wave Sim Quality": "水面波浪模拟质量",
    "Water Tessellation Quality": "水面曲面细分质量",
    "World Height Shadow Quality": "世界高度阴影质量",
    "Map MSAA": "地图多重采样抗锯齿"
}
out, seen = [], {}


def add(h, text, why):
    if text in ZH_NAMES:
        text = ZH_NAMES[text]
    elif " - " in text:
        field, note = text.split(" - ", 1)
        note = (note.replace("the graphics adapter (a PC setting)", "显卡适配器（PC 参数）")
                    .replace("the display output (a PC setting)", "显示输出（PC 参数）")
                    .replace("on / off", "开关").replace("quality level", "质量等级")
                    .replace("scaling ratio", "缩放比例").replace("number", "数值")
                    .replace(", default ", "，默认值：").replace("0 to 2", "0 至 2"))
        text = out[-1][1] + "：" + note
    else:
        raise ValueError("Missing graphics translation: " + text)
    assert 0 < len(text.encode("utf-8")) < 180 and all(ord(c) >= 32 for c in text) and '"' not in text and "\\" not in text, text
    assert h not in seen, (hex(h), text, seen.get(h))
    seen[h] = text
    out.append((h, text, why))


TAB = joaat("ps5fg_gfx_tab")
add(TAB, "Graphics Settings", "the tab's title (ours: GX_TAB_TITLE; owner, 2026-12-11: \"Graphics Settings\", not MVFG as on 12-09)")
# the page's three sections, as the Pro showed them top to bottom (2026-12-09): the video settings' struct (order 3),
# the advanced graphics settings' struct (order 2), the graphics settings' rows (order 1)
add(0x28a43c76, "Video", "the section of the video settings' rows (their struct's own attribute, getter 0x8b19230)")
add(0xe195934b, "Advanced Graphics", "the section of the advanced graphics rows (their struct's, getter 0x8b191f0)")
add(0x9a46cdb1, "Graphics", "the section of the fwGraphicsSettings rows")
# the video settings (fwVideoSettingsBase: UiOverlay, UiResolution, AdapterIndex, OutputIndex, RefreshRate,
# ResolutionFullscreen, TripleBuffered, FrameRateLimit, VSync - issue 20's names; adapterIndex and outputIndex are
# confirmed by their records' name hashes, the rest by their order and types): title, note, name, what the note says.
# Only the four a console shows: Refresh Rate (title 0x6bf143e4), Fullscreen Resolution (0xb287b54a) and Frame Rate Limit
# (0xb427dc53) are not rows there, and the text has to fit the game's data padding.
VIDEO = [(0xff7f05de, 0xd56256b3, "Adapter", "AdapterIndex - the graphics adapter (a PC setting)"),
         (0x51b058b3, 0x18ec72d6, "Output", "OutputIndex - the display output (a PC setting)"),
         (0x43998925, 0xd06f3e3c, "Triple Buffered", "TripleBuffered - on / off"),
         (0xfb0e70c2, 0x690e11f7, "VSync", "VSync - 0 to 2")]
for t, d, name, note in VIDEO:
    add(t, name, "Video." + note.split(" ")[0])
    add(d, note, "its note")
OWN = {"LensFlaresScreenResDivExponent": "Lens Flares Res Div Exponent"}
n = 0
titles = []  # the rows whose setting has no title label of its own: (the member's data = its record - 0x18, our label)
for r in rows:
    shown = (r["struct"] == "fwGraphicsSettings" and r["page"] == "7a62ca2d") or (r["struct"] != "fwGraphicsSettings" and r["page"] == "-")
    if not shown:
        continue
    short = "Graphics" if r["struct"] == "fwGraphicsSettings" else "AdvancedGraphics"
    if r["title"] == "-":
        if r["name"] == "ImposterQuality":  # not a row on the Pro (2026-12-09: Tree Tessellation, then Vehicle LOD Bias)
            continue
        h = joaat("ps5fg_gfx_" + r["name"])
        add(h, OWN.get(r["name"], pretty(r["name"])), "%s.%s (+%#x): no title label of its own, ours (GX_TITLE)" % (short, r["name"], r["off"]))
        titles.append((int(r["record"], 16) - 0x18, h, r["name"]))
        n += 1
        continue
    add(int(r["title"], 16), pretty(r["name"]), "%s.%s (+%#x)" % (short, r["name"], r["off"]))
    if r["desc"] != "-":
        add(int(r["desc"], 16), "%s - %s, default %s" % (r["name"], KIND[r["type"]], r["default"]), "its note")
    n += 1
L = ["/* gfxtext.h - GENERATED by native/tools/gen_gfxtext.py from native/one/gfxrows.json (not run by the build).",
     " * The text of the Graphics settings tab (gfxtab.inc): the console's text files hold none of these labels, so the tab's",
     " * rows came up without names. Each line: the label's hash as the game asks for it, the text, what it is. The row names",
     " * are the game's own names for its settings, spaced; a row's note names the setting, its kind and the default its",
     " * definition holds. %d rows. */" % n,
     "#define GX_TAB_TITLE 0x%08xu /* joaat(\"ps5fg_gfx_tab\"): a label of ours, the tab's title */" % TAB,
     "static const struct gx_text {", "    uint32_t hash;", "    const char *text;", "} GX_TEXT[] = {"]
for h, t, why in out:
    L.append("    {0x%08xu, \"%s\"}, /* %s */" % (h, t, why))
L.append("};")
L.append("#define GX_NTEXT (sizeof(GX_TEXT) / sizeof(GX_TEXT[0]))")
L += ["/* the rows whose setting has no title label in the game's definitions: the member's data (its record - 0x18, what a",
      " * row's member object points at) and the label of ours it gets (gfxtab_build.h: the title fallback) */",
      "static const struct gx_title {", "    uint32_t member;", "    uint32_t hash;", "} GX_TITLE[] = {"]
for m, h, name in titles:
    L.append("    {0x%08xu, 0x%08xu}, /* %s */" % (m, h, name))
L.append("};")
L.append("#define GX_NTITLE (sizeof(GX_TITLE) / sizeof(GX_TITLE[0]))")
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print(n, "rows,", len(out), "labels,", sum(len(t.encode("utf-8")) + 1 for _, t, _ in out), "bytes of text; tab title hash %08x" % TAB)
for h, t, why in out[:3] + [o for o in out if "its note" not in o[2]][3:]:
    print("  %08x %-36s %s" % (h, t, why))
