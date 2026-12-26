// Shared timing, allocation and verification. Compile separately, without LTO.
#include "race.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#include <malloc.h>
#include <intrin.h>
#else
#include <sched.h>
#include <time.h>
#endif

static void fail(const char *what)
{
    fprintf(stderr, "Failed %s\n", what);
    exit(1);
}

static double now(void)
{
#ifdef _WIN32
    LARGE_INTEGER ticks, freq;
    if (!QueryPerformanceFrequency(&freq) || !QueryPerformanceCounter(&ticks))
        fail("performance counter");
    return (double)ticks.QuadPart / freq.QuadPart;
#else
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) fail("clock");
    return t.tv_sec + 1e-9 * t.tv_nsec;
#endif
}

static void pin(unsigned cpu)
{
#ifdef _WIN32
    if (cpu >= 64 || !SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu))
        fail("CPU affinity");
#else
    cpu_set_t mask;
    CPU_ZERO(&mask);
    if (cpu >= CPU_SETSIZE) fail("CPU number");
    CPU_SET(cpu, &mask);
    if (sched_setaffinity(0, sizeof(mask), &mask)) fail("CPU affinity");
#endif
}

static uint64_t cycles(void)
{
#ifdef _WIN32
    ULONG64 value;
    if (!QueryThreadCycleTime(GetCurrentThread(), &value)) fail("thread cycles");
    return value;
#else
    return 0;  // no Windows thread cycle counter on Linux
#endif
}

static uint8_t *allocate(size_t bytes)
{
#ifdef _WIN32
    void *out = _aligned_malloc(bytes, 64);
    if (!out) fail("allocation");
#else
    void *out;
    if (posix_memalign(&out, 64, bytes)) fail("allocation");
#endif
    return out;
}

static void release(uint8_t *out)
{
#ifdef _WIN32
    _aligned_free(out);
#else
    free(out);
#endif
}

// Classical Eratosthenes, one byte for every integer including evens.
// The only translation to wheel format is here, outside the timer.
static const uint8_t residue[] = {1, 7, 11, 13, 17, 19, 23, 29};
static uint8_t *reference(uint32_t limit)
{
    uint8_t *composite = calloc((size_t)limit + 1, 1);
    uint8_t *packed = calloc(limit / 30 + 2, 1);
    if (!composite || !packed) fail("reference allocation");
    composite[0] = composite[1] = 1;
    for (uint32_t p = 2; p * p <= limit; ++p)
        if (!composite[p])
            for (uint32_t k = p * p; k <= limit; k += p)
                composite[k] = 1;
    for (unsigned i = 0; i <= limit / 30; ++i)
        for (unsigned j = 0; j < 8; ++j) {
            unsigned k = 30 * i + residue[j];
            if (k <= limit) packed[i] |= composite[k] << j;
        }
    free(composite);
    return packed;
}

static void compare(const uint8_t *out, const uint8_t *ref, uint32_t limit)
{
    unsigned whole = limit / 30, mask = 0;
    for (unsigned j = 0; j < 8; ++j)
        if (residue[j] <= limit % 30) mask |= 1u << j;
    if (memcmp(out, ref, whole) || ((out[whole] ^ ref[whole]) & mask)) {
        for (unsigned i = 0; i <= whole; ++i)
            if (out[i] != ref[i]) {
                fprintf(stderr, "limit %u, byte %u, got %02x, reference %02x\n",
                        limit, i, out[i], ref[i]);
                break;
            }
        fail("prime flags");
    }
}

static unsigned count_primes(const uint8_t *out, uint32_t n)
{
    unsigned count = 3;  // 2, 3 and 5, minimum supported limit 5
    for (unsigned i = 0; i <= n / 30; ++i)
        for (unsigned j = 0; j < 8; ++j)
            if (30*i + residue[j] <= n && !(out[i] & (1u << j))) ++count;
    return count;
}

static void check_guard(const uint8_t *p, unsigned fill)
{
    for (unsigned i = 0; i < 64; ++i)
        if (p[i] != fill) fail("buffer canary");
}

static unsigned tests;
static void test_case(uint32_t n, const uint8_t *ref)
{
    size_t bytes = n / 30 + 2;
    uint8_t *out = allocate(64 + bytes + 64);
    _Alignas(64) uint8_t work[64 + WORK_BYTES + 64];
    for (unsigned fill = 0; fill < 256; fill += 255) {
        memset(out, fill, bytes + 128);
        memset(work, fill ^ 255, sizeof(work));
        sieve(out + 64, n, bytes, work + 64);
        compare(out + 64, ref, n);
        check_guard(out, fill);
        check_guard(out + 64 + bytes, fill);
        check_guard(work, fill ^ 255);
        check_guard(work + 64 + WORK_BYTES, fill ^ 255);
        if (n == 1000000 && count_primes(out + 64, n) != 78498) fail("prime count");
        ++tests;
    }
    release(out);
}

static void verify(void)
{
    uint8_t *ref = reference(MAX_LIMIT);
    for (unsigned i = 5; i <= 1024; ++i) test_case(i, ref);
    for (unsigned i = 33; i*i < MAX_LIMIT; ++i) {
        if (i % 2 == 0 || i % 3 == 0 || i % 5 == 0) continue;
        for (unsigned j = i*i-1; j <= i*i+1; ++j) test_case(j, ref);
    }
    const unsigned centers[] = {10000, 100000, 17017*30, 1000000, 2*17017*30};
    for (unsigned i = 0; i < sizeof(centers)/sizeof(*centers); ++i)
        for (unsigned n = centers[i] - 90; n <= centers[i] + 90; ++n) test_case(n, ref);
    uint32_t state = 3167;
    for (unsigned i = 0; i < 256; ++i) {
        state = 1664525u * state + 1013904223u;
        test_case(5 + state % (MAX_LIMIT - 4), ref);
    }
    test_case(MAX_LIMIT, ref);
    free(ref);
    printf("Verified %u passes against Eratosthenes with canaries and two fills\n", tests);
}

static unsigned parse(const char *arg, unsigned lo, unsigned hi)
{
    char *end;
    unsigned long value = strtoul(arg, &end, 10);
    if (*end || end == arg || value < lo || value > hi) fail("argument out of range");
    return (unsigned)value;
}

int main(int argc, char **argv)
{
#ifdef _WIN32
    int leaf[4];
    __cpuid(leaf, 1);
    if (!(leaf[2] & (1u << 27)) || (_xgetbv(0) & 0xe6) != 0xe6)
        fail("OS support for AVX-512");
    __cpuidex(leaf, 7, 0);
    const unsigned required = (1u<<3) | (1u<<5) | (1u<<8) | (1u<<16) | (1u<<30);
    if (((unsigned)leaf[1] & required) != required) fail("AVX-512BW/F, AVX2, BMI1/2");
#else
    if (!__builtin_cpu_supports("avx512bw") || !__builtin_cpu_supports("avx512f") ||
        !__builtin_cpu_supports("avx2") || !__builtin_cpu_supports("bmi") ||
        !__builtin_cpu_supports("bmi2")) fail("CPU features (AVX-512BW/F, AVX2, BMI1/2)");
#endif
    if (argc == 2 && !strcmp(argv[1], "--test")) {
        verify();
        return 0;
    }
    if (argc > 4) fail("usage: program [limit [milliseconds [cpu]]] or --test");
    uint32_t n = argc > 1 ? parse(argv[1], 5, MAX_LIMIT) : 1000000;
    double duration = argc > 2 ? parse(argv[2], 1, 3600000) / 1000.0 : 5.0;
    if (argc > 3) pin(parse(argv[3], 0, 1023));
    size_t bytes = n / 30 + 2;
    _Alignas(64) uint8_t scratch[WORK_BYTES];
    uint8_t *ref = reference(n);
    // The first phase is a warm-up. Keep the final timed output for verification.
    for (unsigned phase = 0; phase < 2; ++phase) {
        uint64_t passes = 0, before = cycles();
        double start = now(), elapsed;
        uint8_t *out;
        do {
            out = allocate(bytes);
            sieve(out, n, bytes, scratch);
            ++passes;
            elapsed = now() - start;
            if (elapsed >= (phase ? duration : 0.2)) break;
            release(out);
        } while (1);
        uint64_t used = cycles() - before;
        compare(out, ref, n);
        unsigned count = count_primes(out, n);
        if (n == 1000000 && count != 78498) fail("prime count");
        if (phase) {
            uint64_t fingerprint = UINT64_C(14695981039346656037);
            for (size_t i = 0; i < bytes; ++i)
                fingerprint = (fingerprint ^ out[i]) * UINT64_C(1099511628211);
            printf("%u,%" PRIu64 ",%.9f,%u,%016" PRIx64 ",%" PRIu64 "\n",
                   n, passes, elapsed, count, fingerprint, used);
        }
        release(out);
    }
    free(ref);
    return 0;
}
