// Direct C implementation of the Astra 3 schedule. The only architecture-specific
// operations are compiler intrinsics. The target uses the same SysV x64 ABI.
#include "race.h"
#include <immintrin.h>
#include <string.h>

// Eight residues and two arithmetic mappings for multiplication modulo 30.
// These tables contain no sieve state or prime list.
static const uint8_t residue[8] = {1, 7, 11, 13, 17, 19, 23, 29};
static const uint8_t offsets[8][16] = {
    {1, 0, 7, 0, 11, 0, 13, 0, 17, 0, 19, 0, 23, 0, 29, 0},
    {13, 3, 1, 0, 23, 5, 19, 4, 11, 2, 7, 1, 29, 6, 17, 3},
    {11, 4, 17, 6, 1, 0, 23, 8, 7, 2, 29, 10, 13, 4, 19, 6},
    {7, 3, 19, 8, 17, 7, 1, 0, 29, 12, 13, 5, 11, 4, 23, 9},
    {23, 13, 11, 6, 13, 7, 29, 16, 1, 0, 17, 9, 19, 10, 7, 3},
    {19, 12, 13, 8, 29, 18, 7, 4, 23, 14, 1, 0, 17, 10, 11, 6},
    {17, 13, 29, 22, 7, 5, 11, 8, 19, 14, 23, 17, 1, 0, 13, 9},
    {29, 28, 23, 22, 19, 18, 17, 16, 13, 12, 11, 10, 7, 6, 1, 0},
};
static const uint8_t products[8][16] = {
    {0, 1, 0, 2, 0, 4, 0, 8, 0, 16, 0, 32, 0, 64, 0, 128},
    {0, 2, 1, 32, 2, 16, 3, 1, 3, 128, 4, 8, 5, 4, 6, 64},
    {0, 4, 2, 16, 4, 1, 4, 64, 6, 2, 6, 128, 8, 8, 10, 32},
    {0, 8, 3, 1, 4, 64, 5, 32, 7, 4, 8, 2, 9, 128, 12, 16},
    {0, 16, 3, 128, 6, 2, 7, 4, 9, 32, 10, 64, 13, 1, 16, 8},
    {0, 32, 4, 8, 6, 128, 8, 2, 10, 64, 12, 1, 14, 16, 18, 4},
    {0, 64, 5, 4, 8, 8, 9, 128, 13, 1, 14, 16, 17, 32, 22, 2},
    {0, 128, 6, 64, 10, 32, 12, 16, 16, 8, 18, 4, 22, 2, 28, 1},
};
static const uint8_t mask_at[30] = {
    0, 1, 1, 1, 1, 1, 1, 3, 3, 3, 3, 7, 7, 15, 15,
    15, 15, 31, 31, 63, 63, 63, 63, 127, 127, 127, 127, 127, 127, 255
};
static const uint8_t columns[64] = {
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
    16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31,
    32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47,
    48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63,
};

enum { STRIDE = 4608, LISTS = 2048, QUEUE = 4096, SLAB = 240 };
typedef struct { unsigned prime, period; } Tile;
typedef struct {
    const uint8_t *row;
    unsigned p, b;
    uint64_t lo, hi;
} Job;

_Static_assert(sizeof(Job) == 32 && QUEUE + 411 * sizeof(Job) <= WORK_BYTES, "queue");
_Static_assert(19968 + 32 <= WORK_BYTES, "dense scratch");

static inline uint64_t get64(const uint8_t *address) {
    uint64_t value;
    memcpy(&value, address, sizeof(value));
    return value;
}

static inline unsigned step(unsigned phase, unsigned stride, unsigned period) {
    phase += stride;
    return phase >= period ? phase - period : phase;
}

static Tile tile(uint8_t *dst, unsigned bit, int prefix) {
    unsigned slot = bit % 8, b = bit / 8;
    unsigned p = 30 * b + residue[slot], period = p;
    while (period < 64) period += p;
    __m128i coeff = _mm_loadu_si128((const __m128i *)offsets[slot]);
    __m128i v = _mm_maddubs_epi16(_mm_set1_epi16((short)(256 + b)), coeff);
    uint16_t k[8];
    _mm_storeu_si128((__m128i *)k, v);
    memset(dst, 0, 320);
    for (unsigned pos = 0; pos < (prefix ? 8 : period + 64); pos += p) {
        #pragma clang loop unroll(full)
        for (unsigned j = 0; j < 8; j++) dst[pos+k[j]] |= 1u << j;
    }
    return (Tile){p, period};
}

static inline void project(uint8_t *restrict out, unsigned len, const uint8_t *restrict w,
                           const unsigned period[4], unsigned sweep) {
    unsigned phase[4] = {0}, pos = 0;
    __mmask64 use = sweep ? UINT64_MAX : 0;
    for (; pos + 128 <= len; pos += 128) {
        #pragma clang loop unroll(full)
        for (unsigned j = 0; j < 128; j += 64) {
            __m512i x = _mm512_maskz_loadu_epi8(use, out+pos+j);
            #pragma clang loop unroll(full)
            for (unsigned k = 0; k < 4; k++)
                x = _mm512_or_si512(x, _mm512_loadu_si512(w+STRIDE*k+phase[k]+j));
            _mm512_store_si512(out+pos+j, x);
        }
        #pragma clang loop unroll(full)
        for (unsigned k = 0; k < 4; k++) phase[k] = step(phase[k], 128, period[k]);
    }
    for (unsigned j = 0; pos+j < len; j += 64) {
        __mmask64 valid = _bzhi_u64(UINT64_MAX, len-pos-j);
        __m512i x = _mm512_maskz_loadu_epi8(use & valid, out+pos+j);
        for (unsigned k = 0; k < 4; k++)
            x = _mm512_or_si512(x, _mm512_loadu_si512(w+STRIDE*k+phase[k]+j));
        _mm512_mask_storeu_epi8(out+pos+j, valid, x);
    }
}

static void dense(uint8_t *restrict out, unsigned len, uint8_t *restrict w) {
    uint8_t *a = w+18944, *b = w+19456, *plan = w+19968;
    uint64_t first = 0;
    for (unsigned i = 1; i <= 3; i++) {
        tile(a, i, 1);
        first |= get64(a);
    }
    first ^= 15;
    if (len <= 8) {
        memcpy(out, &first, len);
        return;
    }
    uint64_t live = ~first;
    for (unsigned i = 0; i < 32; i++) {
        plan[i] = (uint8_t)_tzcnt_u64(live);
        live = _blsr_u64(live);
    }
    for (unsigned sweep = 0; sweep < 4; sweep++) {
        unsigned periods[4];
        for (unsigned k = 0; k < 4; k++) {
            unsigned i = sweep + 4*k;
            Tile u = tile(a, plan[i], 0);
            Tile v = tile(b, plan[31-i], 0);
            periods[k] = u.prime * v.prime;
            unsigned x = 0, y = 0;
            for (unsigned j = 0; j < periods[k] + 128; j += 64) {
                __m512i z = _mm512_or_si512(_mm512_loadu_si512(a+x), _mm512_loadu_si512(b+y));
                _mm512_store_si512(w+k*STRIDE+j, z);
                x = step(x, 64, u.period);
                y = step(y, 64, v.period);
            }
        }
        project(out, len, w, periods, sweep);
    }
    memcpy(out, &first, sizeof first);
}

static inline uint64_t spread(unsigned val) {
    return _pdep_u64(val, UINT64_C(0x0101010101010101));
}

static void compact(uint8_t *restrict w, const uint8_t *restrict a, unsigned base) {
    for (unsigned t = 0; t < 8; t++) memset(w+LISTS+256*t, base == 0, 4);
    uint64_t counts = UINT64_C(0x0404040404040404);
    for (unsigned b = 0; b < SLAB; b++) {
        memcpy(w+8*b, &counts, sizeof counts);
        counts += spread(~a[b]);
    }
    __m512i indices = _mm512_loadu_si512(columns);
    // The last load has sixteen spare columns. Ranks cap all subsequent reads.
    for (unsigned b = 0; b < 256; b += 64) {
        __m512i active = _mm512_xor_si512(_mm512_loadu_si512(a+b), _mm512_set1_epi32(-1));
        uint64_t start = get64(w+8*b);
        for (int t = 7; t >= 0; t--) {
            unsigned dest = (start >> (8*t)) & 255;
            __mmask64 mask = _mm512_movepi8_mask(active);
            __m512i packed = _mm512_maskz_compress_epi8(mask, indices);
            _mm512_storeu_si512(w+LISTS+256*t+dest, packed);
            active = _mm512_add_epi8(active, active);
        }
        indices = _mm512_add_epi8(indices, _mm512_set1_epi8(64));
    }
}

static unsigned jobs(uint8_t *restrict w, const uint8_t *restrict out,
                     unsigned limit, unsigned base) {
    unsigned count = 0;
    for (unsigned b = 5; ; b++) {
        unsigned alive = out[b] ^ 255u;
        for (unsigned f = alive; f; f = _blsr_u32(f)) {
            unsigned j = _tzcnt_u32(f), p = 30*b + residue[j];
            unsigned q = limit/p;
            if (q < p || q < base*30) return count;
            q -= base*30;
            if (q > 7199) q = 7199;
            unsigned col = q/30;
            uint64_t hi = get64(w+col*8) + spread(~out[base+col] & mask_at[q%30]);
            uint64_t lo = base ? get64(w) : get64(w+b*8) + spread(_bzhi_u32(alive, j));
            Job job = {products[j], p, b, lo, hi};
            memcpy(w+QUEUE+sizeof(Job)*count, &job, sizeof job);
            count++;
        }
    }
}

static void mark(uint8_t *restrict out, const uint8_t *restrict w,
                 unsigned base, unsigned count) {
    for (unsigned i = 0; i < count; i++) {
        Job x;
        memcpy(&x, w+QUEUE+i*sizeof x, sizeof x);
        #pragma clang loop unroll(full)
        for (unsigned t = 0; t < 8; t++) {
            size_t lo = (x.lo >> (8*t)) & 255;
            size_t hi = (x.hi >> (8*t)) & 255;
            if (hi <= lo) continue;
            const uint8_t *q = w+LISTS+256*t;
            uint8_t *dst = out + (base*x.p + x.b*residue[t] + x.row[2*t]);
            uint8_t bit = x.row[2*t+1];
            // Four slots of padding make a final group of three safe.
            #pragma clang loop unroll(disable)
            do {
                dst[x.p*q[hi-1]] |= bit;
                dst[x.p*q[hi-2]] |= bit;
                dst[x.p*q[hi-3]] |= bit;
                hi -= 3;
            } while (hi > lo);
        }
    }
}

void ABI sieve(uint8_t *restrict out, uint32_t limit, size_t bytes, uint8_t *restrict w) {
    out = __builtin_assume_aligned(out, 64);
    w = __builtin_assume_aligned(w, 64);
    dense(out, (unsigned)bytes, w);
    if (limit < 150*150) return;
    for (unsigned base = (limit / (150*7200))*SLAB; ; base -= SLAB) {
        compact(w, out+base, base);
        unsigned count = jobs(w, out, limit, base);
        mark(out, w, base, count);
        if (base == 0) return;
    }
}
