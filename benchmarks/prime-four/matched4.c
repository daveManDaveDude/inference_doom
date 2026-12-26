// C11 + intrinsics. build4.py extracts the wheel, rank lists, job queue and
// single-job slab loop verbatim from prime-comparison/matched.c into shared.h.
#include "shared.h"

enum { PLAN = 28608, TILES = 28672, SPAN = 320, META = 33792 };
_Static_assert(META == TILES + 16 * SPAN && WORK_BYTES == META + 192, "scratch");
static const uint16_t starts[8] = {0, 1664, 4032, 6784, 10240, 14528, 18880, 23680};

static Tile seed(uint8_t *dst, unsigned bit, int prefix) {
    unsigned slot = bit & 7, b = bit / 8;
    unsigned p = 30*b + residue[slot], period = p;
    while (period < 64) period += p;
    __m128i row = _mm_loadu_si128((const __m128i *)offsets[slot]);
    __m128i k = _mm_maddubs_epi16(_mm_set1_epi16((short)(256 + b)), row);
    uint16_t where[8];
    _mm_storeu_si128((__m128i *)where, k);
    memset(dst, 0, SPAN);
    for (unsigned pos = 0; pos < (prefix ? 8 : period + 64); pos += p) {
        #pragma clang loop unroll(full)
        for (unsigned j = 0; j < 8; j++) {
            if (p >= 17) dst[pos+where[j]] = 1u << j;
            else dst[pos+where[j]] |= 1u << j;
        }
    }
    return (Tile){p, period};
}

static void reflect(uint8_t *restrict dst, const uint8_t *restrict a,
                    const uint8_t *restrict b, unsigned x, unsigned y, unsigned span) {
    // Divisibility is unchanged by replacing n with 30*span-n.
    const __m512i reverse = _mm512_sub_epi8(_mm512_set1_epi8(63), _mm512_loadu_si512(columns));
    const __m512i bits = _mm512_set1_epi64((long long)UINT64_C(0x8040201008040201));
    unsigned left = 0, right = span, u = 0, v = 0;
    do {
        right -= 64;
        __m512i z = _mm512_or_si512(_mm512_loadu_si512(a+u), _mm512_loadu_si512(b+v));
        _mm512_store_si512(dst+left, z);
        __m512i mirror = _mm512_gf2p8affine_epi64_epi8(_mm512_permutexvar_epi8(reverse, z), bits, 0);
        _mm512_storeu_si512(dst+right, mirror);
        u = step(u, 64, x);
        v = step(v, 64, y);
        left += 64;
    } while (left < right);
    memcpy(dst+span, dst, 128);
}

static inline __attribute__((always_inline)) void
project(uint8_t *restrict out, unsigned len, const uint8_t *restrict w,
        const unsigned periods[8], int accumulate) {
    __m128i phase = _mm_setzero_si128();
    const __m128i origin = _mm_loadu_si128((const __m128i *)starts);
    const __m128i period = _mm_packus_epi32(_mm_loadu_si128((const __m128i *)periods),
                                            _mm_loadu_si128((const __m128i *)(periods+4)));
    unsigned pos = 0;
    for (; pos+128 <= len; pos += 128) {
        uint16_t at[8];
        _mm_storeu_si128((__m128i *)at, _mm_add_epi16(phase, origin));
        #pragma clang loop unroll(full)
        for (unsigned j = 0; j < 128; j += 32) {
            __m256i z = accumulate ? _mm256_load_si256((const __m256i *)(out+pos+j))
                                   : _mm256_setzero_si256();
            #pragma clang loop unroll(full)
            for (unsigned i = 0; i < 8; ++i) {
                const uint8_t *p = w + at[i] + j;
                z = _mm256_or_si256(z, _mm256_loadu_si256((const __m256i *)p));
            }
            _mm256_store_si256((__m256i *)(out+pos+j), z);
        }
        phase = _mm_add_epi16(phase, _mm_set1_epi16(128));
        phase = _mm_min_epu16(phase, _mm_sub_epi16(phase, period));
    }
    uint16_t at[8];
    _mm_storeu_si128((__m128i *)at, _mm_add_epi16(phase, origin));
    for (unsigned j = 0; pos+j < len; j += 64) {
        __mmask64 mask = _bzhi_u64(UINT64_MAX, len-pos-j);
        __m512i z = _mm512_maskz_loadu_epi8(accumulate ? mask : 0, out+pos+j);
        #pragma clang loop unroll(full)
        for (unsigned i = 0; i < 8; ++i)
            z = _mm512_or_si512(z, _mm512_loadu_si512(w + at[i] + j));
        _mm512_mask_storeu_epi8(out+pos+j, mask, z);
    }
}

static void dense(uint8_t *restrict out, unsigned len, uint8_t *restrict w) {
    uint8_t *plan = w + PLAN;
    uint64_t prefix = 0;
    for (unsigned bit = 1; bit <= 3; bit++) {
        seed(plan, bit, 1);
        prefix |= get64(plan);
    }
    prefix ^= 15;
    if (len <= 8) {
        memcpy(out, &prefix, len);
        return;
    }
    uint64_t live = ~prefix;
    for (unsigned i = 0; i < 32; i++) {
        plan[i] = (uint8_t)_tzcnt_u64(live);
        live = _blsr_u64(live);
    }
    for (unsigned sweep = 0; sweep < 2; sweep++) {
        unsigned span[8], x[8], y[8];
        for (unsigned i = 0; i < 8; i++) {
            unsigned j = sweep + 2*i;
            uint8_t *a = w + TILES + 2*i*SPAN;
            Tile u = seed(a, plan[j], 0);
            Tile v = seed(a+SPAN, plan[31-j], 0);
            span[i] = u.prime * v.prime;
            x[i] = u.period;
            y[i] = v.period;
        }
        for (unsigned i = 0; i < 8; i++) {
            const uint8_t *a = w + TILES + 2*i*SPAN;
            reflect(w+starts[i], a, a+SPAN, x[i], y[i], span[i]);
        }
        if (sweep) project(out, len, w, span, 1);
        else project(out, len, w, span, 0);
    }
    memcpy(out, &prefix, 8);
}

#ifdef AUTO_GAPS
static inline void
#else
static inline __attribute__((always_inline)) void
#endif
paired(uint8_t *restrict out, const uint8_t *restrict w, Job a, Job b, unsigned gap) {
    #ifndef AUTO_ROWS
    #pragma clang loop unroll(full)
    #endif
    for (unsigned t = 0; t < 8; t++) {
        unsigned lo = (a.lo >> (8*t)) & 255;
        unsigned top = (a.hi >> (8*t)) & 255;
        unsigned h = (b.hi >> (8*t)) & 255;
        uint8_t *x = out + a.b*residue[t] + a.row[2*t];
        uint8_t *y = out + b.b*residue[t] + b.row[2*t];
        uint8_t m = a.row[2*t+1], n = b.row[2*t+1];
        const uint8_t *q = w + LISTS + 256*t;
        while (top > h) x[a.p*q[--top]] |= m;
        // The lower padding is legal here because both factors fit in slab zero.
        #pragma clang loop unroll(disable)
        do {
            #pragma clang loop unroll(full)
            for (unsigned j = 1; j <= 3; j++) {
                unsigned c = q[h-j], first = a.p*c;
                x[first] |= m;
                y[first + gap*c] |= n;
            }
            h -= 3;
        } while (h > lo);
    }
}

static void low_slab(uint8_t *restrict out, const uint8_t *restrict w, unsigned count) {
    for (unsigned i = 0; i < count; i++) {
        Job a, b;
        memcpy(&a, w + QUEUE + i*sizeof a, sizeof a);
        if (i+1 < count) {
            memcpy(&b, w + QUEUE + (i+1)*sizeof b, sizeof b);
            switch (b.p - a.p) {
            case 2:  paired(out, w, a, b, 2);  i++; continue;
            case 4:  paired(out, w, a, b, 4);  i++; continue;
            case 6:  paired(out, w, a, b, 6);  i++; continue;
            case 8:  paired(out, w, a, b, 8);  i++; continue;
            case 10: paired(out, w, a, b, 10); i++; continue;
            case 12: paired(out, w, a, b, 12); i++; continue;
            }
        }
        #pragma clang loop unroll(full)
        for (unsigned t = 0; t < 8; t++) {
            unsigned lo = (a.lo >> (8*t)) & 255, hi = (a.hi >> (8*t)) & 255;
            const uint8_t *q = w + LISTS + 256*t;
            uint8_t *dst = out + a.b*residue[t] + a.row[2*t];
            while (hi > lo) {
                #pragma clang loop unroll(full)
                for (unsigned j = 1; j <= 3; ++j) dst[a.p*q[hi-j]] |= a.row[2*t+1];
                hi -= 3;
            }
        }
    }
}

void ABI sieve(uint8_t *restrict out, uint32_t limit, size_t bytes, uint8_t *restrict w) {
    out = __builtin_assume_aligned(out, 64);
    w = __builtin_assume_aligned(w, 64);
    dense(out, (unsigned)bytes, w);
    if (limit < 150*150) return;
    for (unsigned base = limit/(150*7200)*SLAB; ; base -= SLAB) {
        compact(w, out+base, base);
        unsigned count = jobs(w, out, limit, base);
        if (base) mark(out, w, base, count);
        else {
            low_slab(out, w, count);
            return;
        }
    }
}
