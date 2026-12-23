# How small, fast and energy-efficient is one pickup check?

Inference DOOM v2.2.0 on Windows x86 · AMD Ryzen 7 8700F · 23 December 2026

**Astra used 422 bytes.** The smallest game-compatible C version, Clang -Oz, used 632 bytes. Astra saved 210 bytes (33.2%) at the same interface. Even with the entry adapter removed, the smallest compiler body was 622 bytes. Both read the same 104-byte table.

**GCC -O3 (ESI) used the fewest Windows cycles on the full replay.** The path counts give 34,981,583 executed instructions against Astra’s 45,461,754. The measured thread cycles per check were 5.67 against 10.99. The lowest median core energy came from GCC -O3 (ESI) at 16.94 nJ per check against Astra’s 29.99 nJ, a 43.4% paired reduction.

The comparison includes the same replay loop and state setup on each side. An empty call through that driver measured 5.23 thread cycles and 11.23 nJ per check. Subtracting the empty loop can understate the cost of a fast routine because the processor overlaps work.

**The workload matters.** Only 0.0090% of checks passed the distance test. The cycle advantage for GCC -O3 (ESI) was 48.4% across the full replay and 2.3% on the 157 actual collections. The recordings collected 20 of the 25 types. When every type was collected equally often, Clang -O3 had the lowest median cycle count.

**Practical scale.** The recordings averaged 109.2 checks per simulation tick. Multiplying the measured per-check time difference by this count gives about 0.14 µs per tick, or 4.6 ms across all 32,014 ticks. This scales the batch results for context. The actual game interleaves many other tasks.

I would keep Astra for a tight code budget. For throughput, the most useful lesson is where the routine saves registers. GCC checked the distance first and could return before doing that work. The ESI builds also use different tuning and code placement, so this experiment cannot assign the entire speed difference to one instruction.

## What was verified

Every C build and the original matched all three reference recordings over **32,014 frames**. Each run compared player state, 10,084,410 mono samples and 8,195,584,000 BGRA bytes. All game-compatible builds also passed the seven-register checks and the 504-byte per-call comparisons on 3,495,009 recorded calls, 250 all-item calls and 143,360 additional edge cases. [Route hashes](pixels.json) · [Validation log](validation.log) · [Method and rebuild instructions](README.md)

## Code and instructions

Body bytes include refill and internal alignment. The game column adds the entry and sound bridges where needed. Static counts include those bridges. All builds share 104 bytes of item data and the 44-byte sound queue. Their bytes are excluded below. Executed counts include the sound queue whenever invoked. Each fixup identifies one absolute address field in a body.

| Build | Body bytes | Game bytes | Static instructions | Fixups | Replay executed | 157 collected | 250 all-item |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 422 | 422 | 141 | 8 | 45,461,754 | 20,330 | 41,220 |
| GCC -Oz | 652 | 662 | 192 | 39 | 52,453,434 | 21,710 | 42,960 |
| GCC -O3 | 1,252 | 1,262 | 292 | 73 | 52,455,917 | 23,326 | 45,770 |
| Clang -Oz | 622 | 632 | 180 | 38 | 52,455,037 | 22,513 | 45,092 |
| Clang -O3 | 1,476 | 1,486 | 353 | 104 | 52,446,888 | 17,718 | 33,072 |
| MSVC /O1 | 665 | 682 | 193 | 39 | 69,929,367 | 23,182 | 46,350 |
| MSVC /O2 | 756 | 773 | 205 | 46 | 69,929,402 | 23,174 | 45,810 |
| GCC -Oz (ESI) | 672 | 672 | 194 | 39 | 34,979,879 | 21,710 | 43,070 |
| GCC -O3 (ESI) | 1,302 | 1,302 | 278 | 79 | 34,981,583 | 22,581 | 43,256 |

Astra executes 13 instructions on a distance miss, including the initial register save, a base load and the matching restore. The GCC ESI builds take 10 and save registers only on closer calls. The ordinary GCC and Clang builds take 10 in the function plus 5 in the game adapter. MSVC takes 15 plus 5.

The totals use the one verified instruction path for each of 3,494,693 distance misses, plus native single-stepping of every closer call. A separate pass measured the counters without tracing. [Counting method](README.md#verification-and-counts) · [Routine fingerprints](identity.json)

Clang -O3 expands the ordered scan into separate comparisons. The very first entry, a health bonus, takes 72 instructions in Astra and 77 in Clang. For the final entry, a backpack, the ten-case averages are 314 and 209.6. [All 25 items](items.csv) · [Instruction trace](instructions.csv) · [Code sizes](sizes.csv)

## Throughput and energy

Each row reports medians from 32 scheduled rounds. The run retained 2,560 windows and rejected 107, with 0 missing. It measured 185,919,084,032 calls across all configurations and controls. Each window lasted a median 239 ms.

Windows thread cycles tracked the 4.10 GHz reference clock. The estimated active core clocks account for boost using the observed frequency, a median 4.96 GHz. This machine exposed no direct per-thread hardware cycle counter. Read the two columns separately.

Times, cycles and energies include the common loop and any state setup. The empty row runs that same work with a bare return. Instruction counts cover only the routine and callees. Energy readings are per-call averages over a physical core or the whole CPU package. They include background activity and are not additive.

Within each workload, the second table shows paired percentage changes from Astra and a per-comparison order-statistic interval with at least 95% nominal coverage. Negative means lower. Estimates close to zero can change with alignment, workload or background activity.

### Full replay (3,495,009 calls)

The actual call order across all three recordings. A total of 3,494,693 checks failed the first comparison. Only 316 passed it and 157 collected an item.

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 13.008 | 10.99 | 13.26 | 2.69 | 29.99 | 108.87 |
| GCC -Oz | 15.008 | 11.09 | 13.34 | 2.72 | 31.12 | 111.03 |
| GCC -O3 | 15.009 | 11.09 | 13.35 | 2.71 | 31.19 | 111.12 |
| Clang -Oz | 15.009 | 11.05 | 13.30 | 2.70 | 31.19 | 110.15 |
| Clang -O3 | 15.006 | 11.03 | 13.29 | 2.70 | 31.51 | 109.83 |
| MSVC /O1 | 20.008 | 11.98 | 14.42 | 2.93 | 34.30 | 119.71 |
| MSVC /O2 | 20.008 | 12.00 | 14.45 | 2.93 | 34.39 | 120.00 |
| GCC -Oz (ESI) | 10.009 | 7.08 | 8.65 | 1.73 | 18.62 | 70.38 |
| GCC -O3 (ESI) | 10.009 | 5.67 | 6.87 | 1.39 | 16.94 | 58.04 |
| Empty call | 1.000 | 5.23 | 6.40 | 1.28 | 11.23 | 50.70 |

| C build | Windows cycles vs Astra | Core nJ vs Astra |
| --- | ---: | ---: |
| GCC -Oz | +0.9% [+0.6, +1.0] | +3.5% [+3.0, +4.1] |
| GCC -O3 | +0.9% [+0.5, +1.2] | +4.1% [+3.4, +4.6] |
| Clang -Oz | +0.4% [-0.2, +0.6] | +3.8% [+2.8, +4.7] |
| Clang -O3 | +0.2% [-0.4, +0.6] | +5.0% [+3.5, +5.6] |
| MSVC /O1 | +8.9% [+8.2, +9.2] | +14.3% [+13.5, +15.1] |
| MSVC /O2 | +9.1% [+8.6, +9.3] | +14.4% [+13.8, +15.3] |
| GCC -Oz (ESI) | -35.6% [-35.9, -35.5] | -37.9% [-38.5, -37.6] |
| GCC -O3 (ESI) | -48.4% [-48.6, -48.4] | -43.4% [-43.7, -43.1] |

### Successful gameplay pickups (157 calls)

Only the 157 actual collections. Each call starts from its recorded 504-byte input.

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 129.490 | 62.85 | 75.98 | 15.36 | 183.71 | 587.20 |
| GCC -Oz | 138.280 | 63.00 | 76.18 | 15.42 | 190.92 | 597.98 |
| GCC -O3 | 148.573 | 61.18 | 73.80 | 14.95 | 184.95 | 576.78 |
| Clang -Oz | 143.395 | 61.71 | 74.54 | 15.08 | 184.38 | 582.38 |
| Clang -O3 | 112.854 | 61.69 | 74.56 | 15.08 | 183.06 | 583.17 |
| MSVC /O1 | 147.656 | 65.58 | 79.12 | 16.02 | 200.11 | 623.70 |
| MSVC /O2 | 147.605 | 62.73 | 75.71 | 15.32 | 188.37 | 591.12 |
| GCC -Oz (ESI) | 138.280 | 58.93 | 71.15 | 14.41 | 178.90 | 559.80 |
| GCC -O3 (ESI) | 143.828 | 61.34 | 74.19 | 14.99 | 179.57 | 575.16 |
| Empty call | 1.000 | 34.02 | 41.61 | 8.32 | 96.25 | 312.47 |

| C build | Windows cycles vs Astra | Core nJ vs Astra |
| --- | ---: | ---: |
| GCC -Oz | +0.3% [+0.1, +0.8] | +3.9% [+3.1, +5.4] |
| GCC -O3 | -2.7% [-2.8, -2.3] | +0.6% [-0.1, +1.2] |
| Clang -Oz | -1.8% [-1.9, -1.6] | +0.4% [-0.2, +1.0] |
| Clang -O3 | -1.8% [-2.0, -1.5] | -0.5% [-1.0, +0.2] |
| MSVC /O1 | +4.4% [+4.2, +4.6] | +8.8% [+8.1, +9.5] |
| MSVC /O2 | -0.2% [-0.4, +0.1] | +2.6% [+1.7, +3.5] |
| GCC -Oz (ESI) | -6.2% [-6.5, -5.9] | -2.6% [-3.7, -1.8] |
| GCC -O3 (ESI) | -2.3% [-2.6, -2.2] | -2.0% [-3.3, -1.0] |

### All 25 items (250 calls)

Ten passes through the item table, with each of the five skills appearing twice. The second pass for each skill uses dropped clips and shotguns. All 250 calls succeed. A sequence starts at 40 health and carries inventory forward for 25 pickups.

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 164.880 | 49.41 | 60.02 | 12.07 | 134.46 | 449.46 |
| GCC -Oz | 171.840 | 48.20 | 58.40 | 11.79 | 126.60 | 444.33 |
| GCC -O3 | 183.080 | 44.49 | 53.77 | 10.90 | 123.79 | 412.96 |
| Clang -Oz | 180.368 | 45.83 | 55.49 | 11.20 | 125.94 | 421.47 |
| Clang -O3 | 132.288 | 38.88 | 46.83 | 9.50 | 112.82 | 363.83 |
| MSVC /O1 | 185.400 | 53.14 | 64.40 | 12.98 | 152.83 | 487.53 |
| MSVC /O2 | 183.240 | 46.71 | 56.55 | 11.45 | 131.09 | 432.86 |
| GCC -Oz (ESI) | 172.280 | 46.52 | 56.45 | 11.37 | 123.70 | 430.45 |
| GCC -O3 (ESI) | 173.024 | 39.99 | 48.27 | 9.77 | 118.61 | 371.50 |
| Empty call | 1.000 | 6.56 | 7.98 | 1.60 | 19.27 | 61.08 |

| C build | Windows cycles vs Astra | Core nJ vs Astra |
| --- | ---: | ---: |
| GCC -Oz | -2.5% [-2.8, -2.1] | -5.7% [-6.4, -5.1] |
| GCC -O3 | -9.9% [-10.2, -9.7] | -7.9% [-9.1, -7.2] |
| Clang -Oz | -7.3% [-7.7, -7.0] | -6.2% [-7.7, -5.0] |
| Clang -O3 | -21.3% [-21.5, -21.1] | -16.0% [-16.9, -15.4] |
| MSVC /O1 | +7.6% [+7.4, +7.9] | +14.0% [+12.9, +15.5] |
| MSVC /O2 | -5.7% [-6.1, -5.4] | -2.5% [-4.1, -1.3] |
| GCC -Oz (ESI) | -5.8% [-5.9, -5.5] | -7.5% [-8.8, -6.8] |
| GCC -O3 (ESI) | -19.1% [-19.4, -18.9] | -12.4% [-13.1, -11.1] |

### Nearby gameplay attempts (316 calls)

All 316 checks that passed the first comparison, including 159 rejections. Each starts from a recorded snapshot.

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 97.294 | 53.82 | 64.98 | 13.16 | 162.33 | 513.56 |
| GCC -Oz | 104.554 | 54.35 | 65.71 | 13.28 | 166.82 | 512.78 |
| GCC -O3 | 112.411 | 53.31 | 64.32 | 13.03 | 163.24 | 508.85 |
| Clang -Oz | 109.627 | 53.48 | 64.66 | 13.07 | 161.59 | 504.61 |
| Clang -O3 | 83.839 | 53.48 | 64.71 | 13.06 | 159.87 | 501.09 |
| MSVC /O1 | 112.364 | 57.05 | 68.91 | 13.94 | 174.56 | 539.61 |
| MSVC /O2 | 112.475 | 54.65 | 66.00 | 13.37 | 166.26 | 517.71 |
| GCC -Oz (ESI) | 104.269 | 49.78 | 60.12 | 12.16 | 155.04 | 476.44 |
| GCC -O3 (ESI) | 109.661 | 52.83 | 63.95 | 12.91 | 159.56 | 496.49 |
| Empty call | 1.000 | 34.06 | 41.70 | 8.32 | 95.17 | 313.76 |

| C build | Windows cycles vs Astra | Core nJ vs Astra |
| --- | ---: | ---: |
| GCC -Oz | +1.1% [+0.6, +1.5] | +2.4% [+1.2, +3.3] |
| GCC -O3 | -1.0% [-1.5, -0.6] | -0.1% [-0.6, +1.1] |
| Clang -Oz | -0.5% [-0.8, -0.3] | -0.5% [-1.7, -0.0] |
| Clang -O3 | -0.5% [-1.0, -0.3] | -1.8% [-2.7, -0.7] |
| MSVC /O1 | +6.1% [+5.8, +6.2] | +6.9% [+6.1, +8.8] |
| MSVC /O2 | +1.6% [+1.2, +1.8] | +1.9% [+0.8, +2.8] |
| GCC -Oz (ESI) | -7.5% [-7.9, -7.3] | -5.0% [-6.0, -4.0] |
| GCC -O3 (ESI) | -1.8% [-2.1, -1.5] | -2.0% [-3.4, -0.5] |

### Repeated distance misses (205 calls)

A real sweep of 205 unique objects beginning at call 1,636,858, using one-based indexing. The loop can reuse the same state because all calls reject and leave every byte unchanged.

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 13.000 | 9.49 | 11.46 | 2.32 | 25.92 | 88.16 |
| GCC -Oz | 15.000 | 9.54 | 11.50 | 2.33 | 27.06 | 90.12 |
| GCC -O3 | 15.000 | 9.55 | 11.50 | 2.34 | 27.22 | 90.16 |
| Clang -Oz | 15.000 | 9.50 | 11.45 | 2.32 | 26.87 | 89.19 |
| Clang -O3 | 15.000 | 9.53 | 11.47 | 2.34 | 27.16 | 89.82 |
| MSVC /O1 | 20.000 | 10.34 | 12.46 | 2.53 | 29.40 | 96.59 |
| MSVC /O2 | 20.000 | 10.35 | 12.47 | 2.53 | 29.36 | 97.33 |
| GCC -Oz (ESI) | 10.000 | 4.97 | 6.07 | 1.21 | 14.16 | 45.88 |
| GCC -O3 (ESI) | 10.000 | 4.22 | 5.13 | 1.03 | 12.58 | 39.62 |
| Empty call | 1.000 | 4.13 | 5.06 | 1.01 | 7.91 | 35.44 |

| C build | Windows cycles vs Astra | Core nJ vs Astra |
| --- | ---: | ---: |
| GCC -Oz | +0.5% [+0.0, +1.1] | +4.1% [+2.9, +5.0] |
| GCC -O3 | +0.8% [+0.3, +1.0] | +4.8% [+4.0, +5.9] |
| Clang -Oz | +0.1% [-0.3, +0.5] | +3.6% [+2.8, +4.7] |
| Clang -O3 | +0.3% [-0.0, +0.9] | +4.3% [+3.2, +5.7] |
| MSVC /O1 | +9.0% [+8.4, +9.4] | +13.2% [+12.4, +13.9] |
| MSVC /O2 | +9.0% [+8.5, +9.5] | +13.0% [+12.6, +14.3] |
| GCC -Oz (ESI) | -47.6% [-47.8, -47.5] | -45.6% [-45.8, -45.2] |
| GCC -O3 (ESI) | -55.5% [-55.7, -55.4] | -51.4% [-52.1, -51.1] |

## Cost of the calling convention

The following controls pass the object in ECX and omit the entry adapter. The caller would have to accept normal fastcall register clobbers. The ESI builds above already accept the exact game interface. Each MSVC sound call still includes its two-instruction bridge.

### Full replay (3,495,009 calls)

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 10.008 | 5.66 | 6.87 | 1.39 | 17.08 | 58.31 |
| GCC -O3 | 10.009 | 5.68 | 6.88 | 1.39 | 17.10 | 58.49 |
| Clang -Oz | 10.009 | 5.65 | 6.86 | 1.38 | 15.58 | 57.73 |
| Clang -O3 | 10.006 | 5.63 | 6.84 | 1.38 | 15.30 | 57.47 |
| MSVC /O1 | 15.008 | 7.16 | 8.69 | 1.75 | 20.24 | 72.19 |
| MSVC /O2 | 15.008 | 7.13 | 8.65 | 1.74 | 19.76 | 71.81 |

### Successful gameplay pickups (157 calls)

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 133.280 | 58.41 | 70.62 | 14.27 | 180.44 | 551.13 |
| GCC -O3 | 143.573 | 56.31 | 67.92 | 13.76 | 172.87 | 533.32 |
| Clang -Oz | 138.395 | 57.81 | 69.91 | 14.12 | 172.35 | 545.81 |
| Clang -O3 | 107.854 | 56.64 | 68.54 | 13.84 | 169.72 | 536.83 |
| MSVC /O1 | 142.656 | 60.63 | 73.24 | 14.83 | 187.87 | 575.77 |
| MSVC /O2 | 142.605 | 57.09 | 68.95 | 13.95 | 174.29 | 541.44 |

### All 25 items (250 calls)

| Build | Instructions / call | Windows cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 166.840 | 43.85 | 53.21 | 10.75 | 122.69 | 403.77 |
| GCC -O3 | 178.080 | 36.76 | 44.27 | 9.00 | 113.25 | 343.29 |
| Clang -Oz | 175.368 | 39.13 | 47.43 | 9.62 | 112.19 | 360.59 |
| Clang -O3 | 127.288 | 31.99 | 38.49 | 7.81 | 96.74 | 300.41 |
| MSVC /O1 | 180.400 | 48.29 | 58.65 | 11.80 | 135.36 | 446.08 |
| MSVC /O2 | 178.240 | 40.52 | 49.02 | 9.93 | 118.38 | 374.57 |

## Data and interpretation

Use [summary.csv](summary.csv) for medians, quartiles and paired differences from the empty call. [paired.csv](paired.csv) has the interval endpoints. [dynamic.csv](dynamic.csv) breaks down body, sound and adapter instructions. [confirmed.csv](confirmed.csv) retains all accepted and rejected windows. [sampling.json](sampling.json) summarises the clocks, power and sampling duration.

The common loop can overlap work with the tested routine. Subtracting its empty cost gives an incremental throughput estimate, with the largest relative uncertainty for very fast code. The numbers do not predict whole-game frame rate, battery life or performance on Apple Silicon.
