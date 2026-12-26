// Controls only. Always use the same ABI and two calls, with the same split
// between dense and sparse work for all four combinations.
#include "race.h"

void ABI dense(uint8_t *, uint32_t, size_t, uint8_t *);
void ABI sparse(uint8_t *, uint32_t, size_t, uint8_t *);

void ABI sieve(uint8_t *out, uint32_t limit, size_t bytes, uint8_t *work)
{
    if (limit < 150u * 150u) {
        dense(out, limit, bytes, work);
        return;
    }
    // Stop factor discovery at 149. Retain the actual full output length.
    dense(out, 149u * 149u, bytes, work);
    sparse(out, limit, bytes, work);
}
