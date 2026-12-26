#pragma once
#include <stddef.h>
#include <stdint.h>

#define ABI __attribute__((sysv_abi))
#define WORK_BYTES (17024 + 4 * 768)
#define MAX_LIMIT 10000000u

void ABI sieve(uint8_t *out, uint32_t limit, size_t bytes, uint8_t *work);
