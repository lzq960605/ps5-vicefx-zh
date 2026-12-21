/* Simplified Chinese display strings. Keep internal names and settings unchanged. */
#pragma once
#include <string.h>
#include <stdint.h>
#include "menu_zh_data.h"

/* The menu starts in English. The pad and worker share this display-only preference. */
static bool g_md_zh_enabled = false;
static inline void md_zh_set(bool enabled)
{
    __atomic_store_n(&g_md_zh_enabled, enabled, __ATOMIC_RELEASE);
}
static inline bool md_zh_enabled()
{
    return __atomic_load_n(&g_md_zh_enabled, __ATOMIC_ACQUIRE);
}
static const char *md_zh(const char *text)
{
    if (!md_zh_enabled())
        return text;
    uint64_t hash = 14695981039346656037ull;
    size_t length = 0;
    for (const unsigned char *p = (const unsigned char *)text; *p; ++p, ++length)
    {
        const unsigned char c = *p >= 'A' && *p <= 'Z' ? *p + 32 : *p;
        hash = (hash ^ c) * 1099511628211ull;
    }
    size_t lo = 0, hi = sizeof(md_zh_index) / sizeof(md_zh_index[0]);
    while (lo < hi)
    {
        const size_t mid = lo + (hi - lo) / 2;
        if (md_zh_index[mid].hash < hash)
            lo = mid + 1;
        else
            hi = mid;
    }
    if (lo < sizeof(md_zh_index) / sizeof(md_zh_index[0]) &&
        md_zh_index[lo].hash == hash && md_zh_index[lo].length == length)
        return md_zh_blob + md_zh_index[lo].offset;
    return text;
}

// Translate display-only strings assembled from runtime values. Capture values
// in order and preserve file names, units, custom preset names and unknown data.
static const char *md_zh_dynamic(const char *text, char *out, size_t cap)
{
    if (!md_zh_enabled())
        return text;
    const char *fixed = md_zh(text);
    if (fixed != text)
        return fixed;
    static const struct { const char *en; const char *zh; } patterns[] = {
        {"Game: {}. Now: {}.{}", "原版：{}，当前：{}。{}"},
        {"Game: {}.{}", "原版：{}。{}"},
        {"Held at {} by Lighter shadows.", "轻量阴影已锁定为{}。"},
        {"The game’s value {} is outside {}: left alone.", "游戏原值 {} 超出 {}，保留原值。"},
        {"Own choices here: {} of {} rows.", "已自定义：{} / {} 项。"},
        {"Written at this launch: {} of {} rows.", "本次应用：{} / {} 项。"},
        {"Skipped while VI-Patch's {} is on.", "VI-Patch 的 {} 启用时跳过。"},
        {"No room: switch off {} first.", "空间不足，请先关闭 {}。"},
        {"Cannot be used: {}", "不可用：{}"},
        {"Not applied at this launch: {}", "本次未应用：{}"},
        {"Switched off (it was not applied: {})", "已关闭（未应用：{}）"},
        {"No room with VI-Patch's {}: it goes OFF.", "与 VI-Patch 的 {} 空间冲突，已关闭。"},
        {"No room with VI-Patch's picks: {} of them go OFF.", "空间不足，关闭 {} 项 VI-Patch 补丁。"},
        {"VI-Patch's \"{}\" is built into this mod.", "此插件已内置 VI-Patch 的 \"{}\"。"},
        {"New in this file (not known to this menu): \"{}\"", "文件中的新项目：\"{}\""},
        {"From {}.", "来源：{}。"},
        {"Recommended for this {} and {}:", "为当前 {} 和 {} 推荐："},
        {"Yours, from /data/viceFx/ps5-fg-presets/{}:", "自定义预设：{}"},
        {"Sets {}", "设置 {}"},
        {"Now: {}x{}, {}.{}", "当前：{}x{}，{}。{}"},
        {"Now: {}x{} → {}x{}.{}", "当前：{}x{} 至 {}x{}。{}"},
        {"Locked: launched at {}x{}, no upscale step.", "锁定：启动分辨率 {}x{}，无超分阶段。"},
        {"Locked: no FSR4 chain for {}x{} → {}x{}.", "锁定：不支持 {}x{} 至 {}x{} 的 FSR4 超分。"},
        {"No chain for {}x{} → {}x{}: GAME TAA shows.", "不支持 {}x{} 至 {}x{}，使用游戏 TAA。"},
        {"Could not write {}.", "无法写入 {}。"},
        {"The Preset row is full ({} of yours): take one out of", "预设已满（{} 个自定义预设），请先删除一个。"},
        {"Takes the {} own choice{} out of the file; its other", "从文件中移除 {} 项自定义选择{}。"},
        {"Saved as /data/viceFx/ps5-fg-presets/{}: the", "已保存预设：{}"},
        {"Preset row has it as {}.", "预设名称为 {}。"},
        {"MY PRESET {}", "我的预设 {}"},
        {"OFF. Cross: back to {}", "关闭，叉键恢复 {}"},
        {"Lens {}: {}", "镜头 {}：{}"},
        {"{} of {}: {}", "{} / {}：{}"},
        {"{} of {}", "{} / {}"},
        {"{} ON", "{} 项开启"},
        {"{} REAL  {} TOTAL", "{} 真实帧  {} 总帧率"}
    };
    for (const auto &pattern : patterns)
    {
        char values[6][256] = {};
        unsigned count = 0;
        const char *source = text;
        const char *part = pattern.en;
        bool matched = true;
        while (const char *slot = strstr(part, "{}"))
        {
            const size_t prefix = (size_t)(slot - part);
            if (strncmp(source, part, prefix) != 0 || count == 6)
            {
                matched = false;
                break;
            }
            source += prefix;
            part = slot + 2;
            const char *next = strstr(part, "{}");
            const size_t delimiter_size = next ? (size_t)(next - part) : strlen(part);
            char delimiter[128];
            if (delimiter_size >= sizeof(delimiter) || (next && !delimiter_size))
            {
                matched = false;
                break;
            }
            memcpy(delimiter, part, delimiter_size);
            delimiter[delimiter_size] = 0;
            const char *end = delimiter_size ? strstr(source, delimiter) : source + strlen(source);
            if (!end || (size_t)(end - source) >= sizeof(values[0]))
            {
                matched = false;
                break;
            }
            memcpy(values[count], source, (size_t)(end - source));
            values[count++][end - source] = 0;
            source = end;
        }
        if (!matched || strcmp(source, part) != 0)
            continue;
        size_t used = 0;
        unsigned index = 0;
        part = pattern.zh;
        while (*part)
        {
            if (part[0] == '{' && part[1] == '}')
            {
                if (index >= count)
                    break;
                const char *value = md_zh(values[index++]);
                const size_t n = strlen(value);
                if (used + n >= cap)
                    break;
                memcpy(out + used, value, n);
                used += n;
                part += 2;
            }
            else
            {
                if (used + 1 >= cap)
                    break;
                out[used++] = *part++;
            }
        }
        if (!*part && index == count && used < cap)
        {
            out[used] = 0;
            return out;
        }
    }
    return text;
}
