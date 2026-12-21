/* Lossless lighting-table decoding, outside the module's static region. */
#pragma once
#include "tc_switch.h"

static inline bool tc_unpack_bytes(const uint8_t *src, size_t size, uint8_t *dst, size_t capacity)
{
    size_t in = 0, out = 0;
    while (in < size)
    {
        const uint8_t token = src[in++];
        if (token < 128)
        {
            const size_t count = (size_t)token + 1;
            if (count > size - in || count > capacity - out)
                return false;
            for (size_t i = 0; i < count; ++i)
                dst[out++] = src[in++];
        }
        else
        {
            const size_t count = (size_t)(token & 127) + 3;
            if (size - in < 2 || count > capacity - out)
                return false;
            const size_t distance = src[in] | ((size_t)src[in + 1] << 8);
            in += 2;
            if (!distance || distance > out)
                return false;
            for (size_t i = 0; i < count; ++i, ++out)
                dst[out] = dst[out - distance];
        }
    }
    return out == capacity;
}

static inline uint16_t tc_packed_u16(const uint8_t *p)
{
    return (uint16_t)(p[0] | ((uint16_t)p[1] << 8));
}

static inline bool tc_expand_entries(const uint8_t *raw, size_t size, size_t dictionary, tc_entry *entries,
                                     uint32_t count, uint32_t cycles)
{
    if (dictionary > size / 6)
        return false;
    size_t at = dictionary * 6;
    uint32_t written = 0;
    while (at < size)
    {
        if (size - at < 3)
            return false;
        const uint8_t cycle = raw[at++], rs = raw[at++], n = raw[at++];
        if (!n || n > count - written || (size_t)n * 2 > size - at)
            return false;
        for (unsigned i = 0; i < n; ++i)
        {
            const uint16_t index = tc_packed_u16(raw + at);
            at += 2;
            if (index >= dictionary)
                return false;
            const uint8_t *d = raw + 6u * index;
            const tc_entry e = {tc_packed_u16(d), cycle, rs, tc_packed_u16(d + 2), tc_packed_u16(d + 4)};
            if (!tc_fits(e, cycles) || e.mod_half == e.game_half)
                return false;
            entries[written++] = e;
        }
    }
    return written == count;
}
