// Independent C control for the Astra schedule. Use the same wheel coefficients,
// wide OR loop and eight simultaneous streams. No inline assembly.
#include "race.h"
#include <immintrin.h>
#include <string.h>

#ifndef CUTOFF
#define CUTOFF 167
#endif
_Static_assert(CUTOFF <= 239, "Only the first eight wheel bytes are restored");

static const uint8_t residue[] = {1,7,11,13,17,19,23,29};
static const uint8_t coefficients[8][16] = {
    {0,0, 6,0, 10,0, 12,0, 16,0, 18,0, 22,0, 28,0},
    {6,2, 24,6, 16,4, 12,3, 4,1, 0,0, 22,5, 10,2},
    {0,0, 6,2, 20,7, 12,4, 26,9, 18,6, 2,0, 8,2},
    {24,11, 6,3, 4,2, 18,8, 16,7, 0,0, 28,12, 10,4},
    {6,4, 24,14, 26,15, 12,7, 14,8, 0,0, 2,1, 20,11},
    {0,0, 24,15, 10,6, 18,11, 4,2, 12,7, 28,17, 22,13},
    {24,19, 6,5, 14,11, 18,14, 26,20, 0,0, 8,6, 20,15},
    {0,0, 24,23, 20,19, 18,17, 14,13, 12,11, 8,7, 2,1},
};

typedef struct {
    unsigned used, period[4], phase[4];
    uint8_t *tiles;
} Batch;

static inline void project(uint8_t *out, unsigned bytes, Batch *batch)
{
    // All smaller multiples are already covered, except the factors themselves.
    // The first 8 bytes contain all the factors up to 239.
    uint64_t prefix;
    memcpy(&prefix, out, sizeof(prefix));
    for (unsigned i = batch->used; i < 4; ++i) {
        memset(batch->tiles + i*768, 0, 512);
        batch->period[i] = 256;
        batch->phase[i] = 0;
    }
    unsigned pos = 0;
    for (; pos + 256 <= bytes; pos += 256) {
        #pragma GCC unroll 4
        for (unsigned j = 0; j < 256; j += 64) {
            __m512i value = _mm512_load_si512(out+pos+j);
            #pragma GCC unroll 4
            for (unsigned i = 0; i < 4; ++i)
                value = _mm512_or_si512(value, _mm512_loadu_si512(
                    batch->tiles + i*768 + batch->phase[i] + j));
            _mm512_store_si512(out+pos+j, value);
        }
        for (unsigned i = 0; i < 4; ++i) {
            batch->phase[i] += 256;
            if (batch->phase[i] >= batch->period[i]) batch->phase[i] -= batch->period[i];
        }
    }
    for (unsigned j = 0; pos+j < bytes; j += 64) {
        unsigned left = bytes-pos-j;
        __mmask64 mask = left >= 64 ? UINT64_MAX : (UINT64_C(1) << left)-1;
        __m512i value = _mm512_maskz_loadu_epi8(mask, out+pos+j);
        for (unsigned i = 0; i < 4; ++i)
            value = _mm512_or_si512(value, _mm512_loadu_si512(
                batch->tiles + i*768 + batch->phase[i] + j));
        _mm512_mask_storeu_epi8(out+pos+j, mask, value);
    }
    if (out != batch->tiles - 17024) memcpy(out, &prefix, sizeof(prefix));
    batch->used = 0;
}

static inline void mark(uint8_t *restrict out, unsigned bytes, unsigned b, unsigned slot,
                        Batch *batch)
{
    unsigned p = 30*b + residue[slot], start = p*p / 30;
    unsigned remaining = bytes - start;
    uint8_t *dst = out + start;
    __m128i coeff = _mm_loadu_si128((const __m128i *)coefficients[slot]);
    __m128i offsets = _mm_maddubs_epi16(_mm_set1_epi16((short)(256+b)), coeff);
    uint16_t k[8];
    _mm_storeu_si128((__m128i *)k, offsets);
    if (p > CUTOFF) {
        while (remaining >= p) {
            #pragma GCC unroll 8
            for (unsigned j = 0; j < 8; ++j) dst[k[j]] |= 1u << j;
            dst += p;
            remaining -= p;
        }
        #pragma GCC unroll 8
        for (unsigned j = 0; j < 8; ++j)
            if (k[j] < remaining) dst[k[j]] |= 1u << j;
        return;
    }
    uint8_t *tile = batch->tiles + 768 * batch->used;
    memset(tile, 0, 256);
    #pragma GCC unroll 8
    for (unsigned j = 0; j < 8; ++j) tile[k[j]] |= 1u << j;
    unsigned period = p;
    for (;;) {
        // Snapshot before any overlapping store. The valid prefix doubles.
        __m512i block[4];
        for (unsigned i = 0; i < 4; ++i) block[i] = _mm512_load_si512(tile + i*64);
        for (unsigned i = 0; i < 4; ++i) _mm512_storeu_si512(tile + period + i*64, block[i]);
        if (period >= 256) break;
        period *= 2;
    }
    batch->period[batch->used] = period;
    batch->phase[batch->used] = p - p * residue[slot] / 30;
    if (++batch->used == 4) project(out, bytes, batch);
}

void ABI sieve(uint8_t *out, uint32_t limit, size_t bytes, uint8_t *work)
{
    Batch batch = {.tiles = work + 17024};
    memset(work, 0, 17024);
    for (unsigned i = 1; i <= 4; ++i) mark(work, 17017, 0, i, &batch);
    // Replace the first byte only. Bytes 1..7 must retain multiples of 7,11,13,17.
    work[0] = 0x1e;
    for (size_t pos = 0; pos < bytes; pos += 17017)
        memcpy(out+pos, work, bytes-pos < 17017 ? bytes-pos : 17017);
    out[0] = 1;
    for (unsigned b = 0; b < bytes; ++b) {
        unsigned candidates = b ? (out[b] ^ 255u) : 0xe0;
        while (candidates) {
            unsigned slot = _tzcnt_u32(candidates);
            candidates = _blsr_u32(candidates);
            unsigned p = b*30 + residue[slot];
            if (p*p > limit || p > CUTOFF) {
                if (batch.used) project(out, (unsigned)bytes, &batch);
                if (p*p > limit) return;
            }
            mark(out, (unsigned)bytes, b, slot, &batch);
        }
    }
}
