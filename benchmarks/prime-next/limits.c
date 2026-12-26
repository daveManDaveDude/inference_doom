// One arithmetic progression of limits. Use the original Eratosthenes
// reference and compare every in-range wheel bit, outside all timing runs.
#define main original_race_main
#include "race.c"
#undef main

int main(int argc, char **argv) {
    if (argc != 5) fail("expected first last step cpu");
    unsigned first = parse(argv[1], 5, MAX_LIMIT), last = parse(argv[2], first, MAX_LIMIT);
    unsigned step = parse(argv[3], 1, 1024), cpu = parse(argv[4], 0, 1023);
    pin(cpu);
    uint8_t *ref = reference(last);
    uint8_t *out = allocate(last/30 + 2 + 128);
    _Alignas(64) uint8_t work[WORK_BYTES + 128];
    unsigned count = 0, final = 0;
    for (unsigned n = first; n <= last; n += step) {
        const size_t bytes = n/30 + 2;
        unsigned fill = (n ^ count ^ (n >> 8)) & 255;
        memset(out, fill, bytes+128);
        memset(work, fill ^ 255, sizeof(work));
        sieve(out+64, n, bytes, work+64);
        compare(out+64, ref, n);
        check_guard(out, fill);
        check_guard(out+64+bytes, fill);
        check_guard(work, fill ^ 255);
        check_guard(work+64+WORK_BYTES, fill ^ 255);
        ++count;
        final = n;
    }
    release(out);
    free(ref);
    printf("%u,%u,%u,%u,%u\n", first, final, step, cpu, count);
    return 0;
}
