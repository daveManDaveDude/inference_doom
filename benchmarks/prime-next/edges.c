// Target the new schedules using the original independent reference and canaries.
#define main original_race_main
#include "race.c"
#undef main
#ifndef _WIN32
#include <sys/mman.h>
#include <unistd.h>
#endif

// Place the last addressable byte just before an inaccessible page whenever
// the request is a multiple of the 64-byte alignment. Check both directions.
typedef struct {
    uint8_t *start;
    size_t total, page;
} Region;

static Region region(size_t bytes) {
#ifdef _WIN32
    SYSTEM_INFO info;
    GetSystemInfo(&info);
    size_t page = info.dwPageSize;
#else
    size_t page = (size_t)sysconf(_SC_PAGESIZE);
#endif
    size_t total = ((bytes + page - 1)/page + 2)*page;
#ifdef _WIN32
    uint8_t *p = VirtualAlloc(NULL, total, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    DWORD old;
    if (!p || !VirtualProtect(p, page, PAGE_NOACCESS, &old) ||
        !VirtualProtect(p + total - page, page, PAGE_NOACCESS, &old)) fail("guard pages");
#else
    uint8_t *p = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
    if (p == MAP_FAILED || mprotect(p, page, PROT_NONE) ||
        mprotect(p + total - page, page, PROT_NONE)) fail("guard pages");
#endif
    return (Region){p, total, page};
}

static void dispose(Region r) {
#ifdef _WIN32
    if (!VirtualFree(r.start, 0, MEM_RELEASE)) fail("release guard pages");
#else
    if (munmap(r.start, r.total)) fail("release guard pages");
#endif
}

static void around(unsigned center, unsigned radius, const uint8_t *ref) {
    for (unsigned n = center - radius; n <= center + radius && n <= MAX_LIMIT; ++n)
        if (n >= 5) test_case(n, ref);
}

int main(void) {
    uint8_t *ref = reference(MAX_LIMIT);
    const unsigned pivots[] = {210, 240, 150*150, 151*151, 151*151*151,
                               151*157*163, 199*211*229, MAX_LIMIT};
    for (size_t i = 0; i < sizeof(pivots)/sizeof(*pivots); ++i) around(pivots[i], 96, ref);
    // The slab index changes at 150*7200*k. A factor can first reach the
    // next slab at 7200*k + residue, even if the first candidate is dead.
    for (unsigned b = 7200; 150*b <= MAX_LIMIT; b += 7200) {
        around(150*b, 5, ref);
        for (unsigned p = 151; p*b <= MAX_LIMIT; ++p) {
            if (p % 2 == 0 || p % 3 == 0 || p % 5 == 0) continue;
            around(p*b, 1, ref);
            for (unsigned j = 0; j < 8; ++j) around(p*(b + residue[j]), 1, ref);
        }
    }
    printf("Verified %u extra passes at prefix, square, triple product and slab boundaries\n", tests);
    Region output = region(MAX_LIMIT/30+2), scratch = region(WORK_BYTES);
    unsigned guarded = 0;
    for (unsigned bytes = 64; bytes <= MAX_LIMIT/30+2; bytes += 64) {
        for (int end = 0; end < 2; ++end) {
            uint8_t *a = output.start + (end ? output.total-output.page-bytes : output.page);
            uint8_t *w = scratch.start + (end ? scratch.total-scratch.page-WORK_BYTES : scratch.page);
            unsigned n = 30*(bytes-2) + (end ? 29 : 0);
            if (n > MAX_LIMIT) continue;
            memset(w, 0xa5, WORK_BYTES);
            memset(a, 0x5a, bytes);
            sieve(a, n, bytes, w);
            compare(a, ref, n);
            ++guarded;
        }
    }
    printf("Verified %u additional passes with inaccessible guard pages\n", guarded);
    dispose(output);
    dispose(scratch);
    free(ref);
    return 0;
}
