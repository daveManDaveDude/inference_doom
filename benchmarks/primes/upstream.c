// The build extracts the unmodified sieve routines from the pinned source.
// The common driver owns the aligned allocation and lifetime for all builds.
#include "msubra.h"
#include "race.h"

void ABI sieve(uint8_t *out, uint32_t limit, size_t bytes, uint8_t *work)
{
    prime_sieve ps;
    ps.bits = (BitArray){out, limit, bytes, ALLOC_POSIX_ALIGNED};
    build_presieve(work);
    bitarray_reinit(&ps.bits, work);
    prime_sieve_run(&ps);
}
