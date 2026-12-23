# Final 422-byte pickup routine

Inference DOOM v2.2.0 · Windows x86 · Ryzen 7 8700F · 23 December 2026

**Across 3,495,009 recorded calls,** the final hand-written routine’s **thread cycles per call were 3.7% lower** and **measured core energy was 9.8% lower** compared with GCC -O3 using the same ESI calling convention. Elapsed time was 3.6% lower. For the 157 successful pickups alone, thread cycles were 6.8% lower and core energy was 3.3% lower.

The copy fits the existing **422-byte** slot exactly. It saves 880 bytes (67.6%) against GCC -O3 ESI and 250 against GCC -Oz ESI. The smallest of all eight game-compatible C builds, Clang -Oz, uses 632 bytes. No version adds a table. The shipped Windows and Apple Silicon code stays unchanged.

The main figures below use the 40-round run on the final copy. A [separate 20-round test](#separate-20-round-test) used a different order. Both were run after the last change to the code. The 20-round test ran first. The [initial comparison](RESULTS.md) and [two controlled experiments](EXPERIMENTS.md) retain their own data. No windows were pooled. The comparisons reuse the same recordings on the same CPU. They test repeatability on this host. Results for new playthroughs or other processors may differ.

## Where the bytes went

GCC showed that the common distance rejection needs no saved integer registers. The new code reads two XY pairs, performs packed single-precision arithmetic, moves the squared Y lane with PSHUFD and adds it to squared X. A distant object falls through to RET after nine instructions. Only close objects need Z, register saves, the ordered item search and the shared refill logic.

In the [controlled comparison](EXPERIMENTS.md), keeping the same packed XY arithmetic and fall-through return while deferring register saves and the base load cut thread cycles by 48.1% and core energy by 49.1% on the recording. The common miss also avoids restoring those registers. That was the largest gain over the original design.

The 419-byte candidate left three unused bytes. Two let us store the timer value 88 directly. One restores a conditional increment, avoiding the item counter write when bit 4 is clear. The private refill logic, 104-byte pickup table, message layout, sound routine, save format and seven-register contract are unchanged from the 419-byte test. The final version requires SSE2. The [422-byte SSE alternative](sse-body.hex) retains the release CPU requirement.

[Literal distance test](xy-nine.hex) · [Search](collect-front.hex) · [Timer](both.hex) · [Counter and branch bytes](holdout.hex) · [Final updates](collect-end.hex) · [Disassembly](balanced.disasm.txt) · [GCC disassembly](esi_sp.disasm.txt)

## Size and executed instructions

| Routine | Bytes | Static insns | Fixups | Miss insns | Full replay | Successful | All types |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 422 | 141 | 8 | 13 | 45,461,754 | 20,330 | 41,220 |
| Astra 422 SSE2 | 422 | 152 | 8 | 9 | 31,479,873 | 17,818 | 33,012 |
| Astra 421 SSE2 | 421 | 153 | 8 | 10 | 34,974,980 | 18,073 | 33,262 |
| Astra 419 SSE2 | 419 | 152 | 8 | 9 | 31,479,971 | 17,916 | 33,012 |
| Astra 422 SSE | 422 | 156 | 8 | 12 | 41,966,821 | 19,538 | 36,762 |
| GCC -O3 ESI | 1302 | 278 | 79 | 10 | 34,981,583 | 22,581 | 43,256 |
| GCC -Oz ESI | 672 | 194 | 39 | 10 | 34,979,879 | 21,710 | 43,070 |
| GCC -Oz | 662 | 192 | 39 | 15 | 52,453,434 | 21,710 | 42,960 |
| GCC -O3 | 1262 | 292 | 73 | 15 | 52,455,917 | 23,326 | 45,770 |
| Clang -Oz | 632 | 180 | 38 | 15 | 52,455,037 | 22,513 | 45,092 |
| Clang -O3 | 1486 | 353 | 104 | 15 | 52,446,888 | 17,718 | 33,072 |
| MSVC /O1 | 682 | 193 | 39 | 20 | 69,929,367 | 23,182 | 46,350 |
| MSVC /O2 | 773 | 205 | 46 | 20 | 69,929,402 | 23,174 | 45,810 |

The 422-byte SSE2 version executes 3,501,710 fewer instructions than GCC -O3 ESI (10.01%) and 13,981,881 fewer than the original (30.76%). The changes to the 419-byte version save a further 98 instructions over the recording. The static count includes private logic and any necessary entry or sound bridge. Fixups are absolute address fields inside the body. The existing 44-byte sound routine is excluded from static size and included in executed totals when called.

All 316 nearby calls, 250 generated collections and 160 spread-out misses were single-stepped per method. We reconstructed the full count using the verified fixed miss path for all 3,494,693 distant objects. The instruction counts exclude the driver. Timed batches and energy readings include the common driver, input restoration and calls. [Sizes](holdout_sizes.csv) · [Traces](holdout_instructions.csv) · [Dynamic totals](holdout_dynamic.csv) · [Per-type counts](holdout_items.csv)

## Measured costs

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 13.008 | 10.868 | 13.138 | 2.667 | 30.176 | 107.046 |
| Astra 422 SSE2 | 40 | 9.007 | 5.433 | 6.601 | 1.333 | 15.228 | 55.804 |
| Astra 419 SSE2 | 40 | 9.007 | 5.438 | 6.606 | 1.332 | 15.222 | 55.820 |
| Astra 421 SSE2 | 40 | 10.007 | 5.431 | 6.598 | 1.330 | 15.006 | 55.674 |
| Astra 422 SSE | 40 | 12.008 | 5.446 | 6.613 | 1.337 | 15.434 | 56.464 |
| GCC -O3 ESI | 40 | 10.009 | 5.641 | 6.848 | 1.383 | 16.894 | 57.843 |
| GCC -Oz ESI | 40 | 10.009 | 7.059 | 8.631 | 1.728 | 18.493 | 69.755 |
| GCC -Oz | 40 | 15.008 | 11.014 | 13.269 | 2.708 | 30.918 | 109.641 |
| GCC -O3 | 40 | 15.009 | 10.987 | 13.255 | 2.689 | 30.921 | 109.489 |
| Clang -Oz | 40 | 15.009 | 10.931 | 13.201 | 2.689 | 30.874 | 108.338 |
| Clang -O3 | 40 | 15.006 | 10.946 | 13.208 | 2.683 | 31.249 | 108.462 |
| MSVC /O1 | 40 | 20.008 | 11.891 | 14.330 | 2.929 | 34.023 | 118.547 |
| MSVC /O2 | 40 | 20.008 | 11.886 | 14.325 | 2.918 | 33.941 | 118.155 |
| Empty driver | 40 | 1.000 | 5.226 | 6.399 | 1.278 | 11.376 | 50.827 |

Each number is a median per call on the complete recording. The empty driver calls a bare return and shows the cost of common work. These costs can overlap with the routine. Subtracting the empty row cannot isolate the latency or energy of a single pickup.

### Choosing a copy

Compared with the 421-byte copy, the 422-byte SSE2 copy changed recorded thread cycles by +0.02% and core energy by +1.60%. For the 157 actual collections the corresponding changes were -2.12% and -2.11%. The full recording is 99.991% distance rejections. The collection test gives each successful event the same weight while excluding misses. The 419-byte copy is the smallest playable version. The SSE-only copy is the choice for machines matching the original minimum CPU requirement.

## Paired comparisons

Each cell gives the median percentage change for the final copy relative to the named control, paired within rounds. Negative values favour the final copy. Brackets give two-sided order-statistic intervals with at least 95% nominal coverage under independent rounds. Differences between displayed medians can differ from the paired estimates. The intervals describe variation on this run. Shared noise and multiple comparisons limit inference.

### Compared with GCC -O3 ESI

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -3.68% [-3.77, -3.54] | -3.62% [-3.86, -3.36] | -9.84% [-10.18, -9.43] | -3.35% [-4.18, -2.87] | 40/40 | 40/40 |
| Repeated misses | -0.35% [-0.76, -0.15] | -0.37% [-0.59, -0.13] | -9.86% [-10.54, -9.47] | -2.03% [-3.47, -0.95] | 34/40 | 40/40 |
| Within XY reach | -8.57% [-8.62, -8.43] | -8.52% [-8.66, -8.25] | -5.10% [-5.68, -4.52] | -7.46% [-8.56, -6.57] | 40/40 | 40/40 |
| Successful pickups | -6.79% [-6.90, -6.56] | -6.95% [-7.45, -6.78] | -3.30% [-3.78, -3.09] | -6.42% [-7.03, -5.77] | 40/40 | 39/40 |
| All 25 types | -9.30% [-9.64, -9.08] | -9.44% [-9.90, -8.88] | -8.78% [-9.54, -7.81] | -7.64% [-8.68, -6.85] | 40/40 | 40/40 |

### Compared with GCC -Oz ESI

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -23.07% [-23.19, -22.87] | -22.94% [-23.19, -22.54] | -17.80% [-18.04, -17.39] | -19.84% [-20.35, -19.50] | 40/40 | 40/40 |
| Repeated misses | -16.46% [-16.54, -16.29] | -16.45% [-16.65, -16.23] | -22.00% [-22.29, -21.11] | -16.28% [-17.66, -15.34] | 40/40 | 40/40 |
| Within XY reach | -3.06% [-3.23, -2.92] | -2.99% [-3.66, -2.48] | -2.97% [-3.49, -2.63] | -2.57% [-3.99, -1.23] | 40/40 | 39/40 |
| Successful pickups | -3.24% [-3.38, -3.12] | -3.37% [-3.96, -3.21] | -2.37% [-2.96, -1.78] | -3.39% [-4.24, -2.97] | 40/40 | 38/40 |
| All 25 types | -21.83% [-22.12, -21.60] | -21.49% [-22.17, -20.92] | -14.13% [-15.17, -12.39] | -20.03% [-20.66, -19.69] | 40/40 | 40/40 |

### Compared with Astra original

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -50.01% [-50.11, -49.90] | -49.94% [-50.39, -49.73] | -49.54% [-49.73, -49.36] | -47.95% [-48.14, -47.60] | 40/40 | 40/40 |
| Repeated misses | -54.74% [-54.93, -54.65] | -54.90% [-55.13, -54.72] | -57.08% [-57.40, -56.90] | -55.12% [-55.59, -54.86] | 40/40 | 40/40 |
| Within XY reach | -10.15% [-10.20, -10.03] | -10.01% [-10.26, -9.87] | -6.97% [-7.24, -6.27] | -9.16% [-9.73, -8.67] | 40/40 | 40/40 |
| Successful pickups | -9.20% [-9.44, -8.94] | -9.27% [-9.59, -8.93] | -5.18% [-5.52, -4.75] | -8.11% [-8.82, -7.18] | 40/40 | 40/40 |
| All 25 types | -26.65% [-26.84, -26.35] | -26.55% [-27.02, -25.87] | -20.28% [-20.89, -19.31] | -24.21% [-24.90, -23.67] | 40/40 | 40/40 |

### Compared with Astra 421 SSE2

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | +0.02% [-0.07, +0.16] | +0.15% [-0.03, +0.41] | +1.60% [+0.98, +2.18] | +0.25% [-0.84, +0.98] | 18/40 | 5/40 |
| Repeated misses | +0.10% [-0.02, +0.21] | +0.05% [-0.49, +0.12] | +6.61% [+6.06, +7.63] | -0.81% [-2.17, +0.34] | 14/40 | 0/40 |
| Within XY reach | -1.46% [-1.77, -1.39] | -1.50% [-1.81, -1.10] | -1.15% [-1.68, -0.56] | -0.98% [-2.48, -0.14] | 40/40 | 33/40 |
| Successful pickups | -2.12% [-2.31, -1.95] | -2.43% [-2.93, -2.09] | -2.11% [-2.58, -1.83] | -2.53% [-2.92, -1.66] | 40/40 | 37/40 |
| All 25 types | -1.52% [-1.84, -1.19] | -1.51% [-1.97, -0.78] | +3.23% [+2.04, +3.75] | -1.82% [-2.85, -1.21] | 37/40 | 6/40 |

### Compared with Astra 419 SSE2

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -0.01% [-0.11, +0.03] | +0.01% [-0.10, +0.21] | -0.03% [-0.66, +0.41] | +0.13% [-0.40, +0.50] | 21/40 | 21/40 |
| Repeated misses | -0.07% [-0.18, +0.08] | -0.06% [-0.16, +0.08] | +0.59% [+0.07, +1.06] | -0.63% [-1.29, -0.24] | 23/40 | 12/40 |
| Within XY reach | -1.14% [-1.30, -1.06] | -1.24% [-1.74, -1.03] | -0.96% [-1.64, -0.40] | -1.02% [-2.09, +0.46] | 39/40 | 31/40 |
| Successful pickups | -1.97% [-2.15, -1.78] | -2.03% [-2.35, -1.91] | -1.67% [-2.01, -1.24] | -1.99% [-3.04, -1.19] | 40/40 | 33/40 |
| All 25 types | -0.60% [-0.80, -0.39] | -0.66% [-1.39, -0.14] | +4.40% [+3.85, +4.92] | -1.17% [-2.51, -0.07] | 32/40 | 3/40 |

### Check the strongest compiler result in each workload

The next table independently chooses the lowest measured median for each metric among all eight C builds with the required register preservation. This is a descriptive comparison. It can select different compilers for speed and energy. We held the [previous C implementation](pickup.c), compiler options and kernel bytes fixed. Rewriting the C source to incorporate the new hand optimisations could change the comparison.

| Workload | C cycle leader | C cycles | Astra cycles | C energy leader | C core nJ | Astra core nJ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | GCC -O3 ESI | 5.641 | 5.433 | GCC -O3 ESI | 16.89 | 15.23 |
| Repeated misses | GCC -O3 ESI | 4.161 | 4.145 | GCC -O3 ESI | 12.16 | 10.98 |
| Within XY reach | GCC -Oz ESI | 49.669 | 48.122 | GCC -Oz ESI | 156.08 | 151.04 |
| Successful pickups | GCC -Oz ESI | 59.003 | 57.133 | GCC -Oz ESI | 179.31 | 175.20 |
| All 25 types | Clang -O3 | 38.901 | 36.365 | Clang -O3 | 112.42 | 107.60 |

### How much could a player notice?

At the observed batch rates, the estimated savings for the 32,014-tick recording are 0.177 ms and 5.82 mJ of core energy compared with GCC -O3 ESI, or 4.661 ms and 52.24 mJ compared with the original. The experiment measures pickup throughput. It does not measure changes to frame rate, total game energy or battery life.

## Separate 20-round test

A fresh process ran the repeat schedule with seed 0x6ab21473. It retained 2,000 of 2,000 scheduled windows, rejected 90 attempts and left 0 missing. The accepted windows covered 153,200,997,480 calls. The identical executable then ran the 40-round schedule in another process. Both schedules matched their counterparts from the initial comparison, with the alignment duplicate replaced by the final routine.

### 20 rounds against GCC -O3 ESI

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -3.60% [-3.70, -3.34] | -3.40% [-3.72, -2.02] | -9.29% [-9.99, -8.66] | -3.89% [-4.88, -2.31] | 20/20 | 20/20 |
| Repeated misses | -0.35% [-0.49, -0.06] | -0.25% [-0.57, +0.27] | -9.56% [-10.29, -8.70] | -0.49% [-1.54, +1.62] | 16/20 | 20/20 |
| Within XY reach | -8.24% [-8.57, -7.78] | -8.54% [-9.52, -8.15] | -6.04% [-6.47, -4.98] | -8.40% [-9.82, -6.92] | 20/20 | 20/20 |
| Successful pickups | -6.83% [-6.99, -6.73] | -6.76% [-7.57, -6.35] | -3.60% [-4.46, -3.18] | -5.02% [-7.47, -3.95] | 20/20 | 20/20 |
| All 25 types | -9.22% [-9.54, -8.93] | -9.34% [-9.90, -8.59] | -9.16% [-10.26, -7.61] | -8.05% [-11.01, -6.20] | 20/20 | 20/20 |

### 20 rounds against GCC -Oz ESI

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -22.90% [-22.99, -22.71] | -22.69% [-23.17, -21.49] | -17.51% [-18.73, -16.71] | -20.30% [-21.31, -18.50] | 20/20 | 20/20 |
| Repeated misses | -16.44% [-16.77, -16.29] | -16.36% [-17.21, -15.34] | -21.55% [-22.21, -20.16] | -15.99% [-16.60, -13.32] | 20/20 | 20/20 |
| Within XY reach | -2.06% [-2.34, -1.74] | -2.12% [-2.53, -1.49] | -2.27% [-2.66, -1.52] | -1.86% [-3.15, -0.27] | 20/20 | 19/20 |
| Successful pickups | -3.23% [-3.61, -2.82] | -3.40% [-3.92, -2.35] | -2.88% [-3.21, -1.96] | -4.17% [-4.90, -1.47] | 20/20 | 20/20 |
| All 25 types | -21.59% [-22.04, -21.11] | -21.34% [-22.47, -20.42] | -13.24% [-16.36, -12.07] | -19.27% [-21.33, -18.49] | 20/20 | 20/20 |

### 20 rounds against Astra original

| Workload | Thread cycles | Elapsed time | Core energy | Package energy | Lower cycles | Lower core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All recorded checks | -50.00% [-50.09, -49.94] | -49.95% [-50.00, -49.25] | -49.40% [-49.83, -49.08] | -48.41% [-48.75, -47.52] | 20/20 | 20/20 |
| Repeated misses | -54.71% [-54.87, -54.60] | -54.59% [-54.77, -54.44] | -56.58% [-57.26, -56.21] | -54.09% [-55.68, -53.31] | 20/20 | 20/20 |
| Within XY reach | -9.88% [-10.19, -9.50] | -10.33% [-11.71, -9.51] | -6.81% [-7.43, -5.60] | -9.65% [-11.76, -8.33] | 20/20 | 20/20 |
| Successful pickups | -9.42% [-9.68, -9.28] | -9.40% [-10.56, -8.53] | -4.38% [-5.13, -3.77] | -7.07% [-9.00, -5.97] | 20/20 | 20/20 |
| All 25 types | -26.47% [-26.70, -26.11] | -26.26% [-26.69, -25.86] | -19.55% [-20.97, -18.98] | -23.79% [-24.83, -22.84] | 20/20 | 20/20 |

[20-round raw windows](holdout.csv) · [Sampling](holdout_sampling.json) · [Medians](holdout_summary.csv) · [Paired results](holdout_paired.csv)

## Does background activity change the comparison?

The primary estimates above keep every accepted pair. We also checked each complete 20-round rotation and applied stricter filters to both sides of each pair. Quiet windows require at least 99% scheduling and less than 5% measured activity on the other logical processor. Matched frequency additionally limits the higher observed frequency to 101% of the lower one. These checks use a subset of the same observations. The remaining number of pairs is shown for each row. With fewer than six pairs we show only the median.

### All recorded checks against GCC -O3 ESI

| Selection | Pairs | Thread cycles | Elapsed time | Core energy | Package energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| 40 rounds, first 20 | 20 | -3.61% [-3.78, -3.53] | -3.67% [-3.98, -3.45] | -10.10% [-10.37, -9.29] | -3.61% [-4.65, -2.68] |
| 40 rounds, second 20 | 20 | -3.74% [-3.96, -3.50] | -3.53% [-4.30, -1.91] | -9.55% [-10.73, -9.14] | -3.26% [-4.69, -2.47] |
| 40 rounds, quiet | 16 | -3.54% [-3.76, -3.38] | -3.55% [-3.81, -3.36] | -9.54% [-10.13, -9.16] | -3.58% [-4.65, -2.23] |
| 40 rounds, quiet and matched | 15 | -3.54% [-3.76, -3.42] | -3.55% [-3.81, -3.45] | -9.56% [-10.13, -9.21] | -3.79% [-4.65, -2.33] |
| Separate 20, quiet | 7 | -3.60% [-4.08, -3.07] | -3.65% [-4.07, -3.05] | -9.62% [-10.58, -8.51] | -4.42% [-13.48, -2.93] |
| Separate 20, quiet and matched | 7 | -3.60% [-4.08, -3.07] | -3.65% [-4.07, -3.05] | -9.62% [-10.58, -8.51] | -4.42% [-13.48, -2.93] |

### Successful pickups against GCC -O3 ESI

| Selection | Pairs | Thread cycles | Elapsed time | Core energy | Package energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| 40 rounds, first 20 | 20 | -6.81% [-6.94, -6.53] | -6.88% [-7.18, -6.54] | -3.46% [-3.81, -3.09] | -7.01% [-7.68, -5.82] |
| 40 rounds, second 20 | 20 | -6.68% [-6.92, -6.27] | -7.22% [-7.96, -6.67] | -3.18% [-3.90, -2.22] | -5.94% [-6.79, -4.62] |
| 40 rounds, quiet | 17 | -6.79% [-6.91, -6.51] | -6.78% [-6.95, -6.49] | -3.16% [-3.80, -2.79] | -6.35% [-7.05, -5.40] |
| 40 rounds, quiet and matched | 17 | -6.79% [-6.91, -6.51] | -6.78% [-6.95, -6.49] | -3.16% [-3.80, -2.79] | -6.35% [-7.05, -5.40] |
| Separate 20, quiet | 8 | -6.77% [-7.89, -6.35] | -6.76% [-7.90, -6.35] | -3.41% [-5.59, -3.08] | -4.77% [-8.73, +9.85] |
| Separate 20, quiet and matched | 8 | -6.77% [-7.89, -6.35] | -6.76% [-7.90, -6.35] | -3.41% [-5.59, -3.08] | -4.77% [-8.73, +9.85] |

[All sensitivity results](sensitivity.csv) · [Calculation](sensitivity.py)

## Verification

The separate playable copy, **DOOM-balanced.exe**, is 8,699,904 bytes. Only the 422-byte slot and eight relocation words may differ. It has 15,680 active machine-code bytes, 4,773 instructions, 1,074 direct branches and calls, 564 code fixups and 50,675 asset fixups. Its SHA-256 is `cb39958b23121cd04d579119ae01d288b060796b9a7df1aac9dcdc520250586b`.

Both the executable and the test harness matched all 32,014 state, audio and rendered frames against the existing reference hashes. The game passed the standalone self-test, save and quickload checks, menu, weapons, Nightmare respawn, intermission, sound and hidden window tests. The separate validation harness checked all 3,495,009 replay snapshots and 274,432 additional cases, including high-word aliases. All seven register sentinels survived. The final benchmark version differs from the successful 24-round test version only in the literal relative displacement to the same sound routine.

[Standalone checks](standalone-balanced.log) · [Snapshot validation](holdout_validation.log) · [Frame hashes](holdout_pixels.json) · [Code fingerprints](holdout_identity.json) · [Harness audit](holdout_audit.log) · [Game audit](game_audit.json)

## Measurement record

The 40-round process used the main schedule (seed 0x3afe2b70) with the alignment duplicate replaced by this 422-byte SSE2 routine. Every method occupied each position twice per workload. Every possible distinct predecessor pair occurred twice within rounds. The run retained 4,000 of 4,000 scheduled windows, rejected 152 attempts and left 0 missing. Accepted windows contained 312,640,264,720 calls with median duration 241 ms. No values are imputed. The paired tables use rounds in which both methods passed the same gates.

The measuring thread ran on logical processor 12. Windows thread cycles tracked a 4.10 GHz reference. The median observed core frequency was 4.97 GHz. Estimated active clocks use frequency, scheduled fraction and elapsed time. The machine did not expose direct per-thread hardware cycle counts. Windows EMI reported energy for physical core 6 and the entire CPU package. Both domains include background activity. Package energy includes core energy. The six direct fastcall tests use different caller obligations and are kept separate.

[Reproduction steps and filters](README.md) · [Raw windows](final40.csv) · [Sample quality](final40_sampling.json) · [Medians and quartiles](final40_summary.csv) · [All comparisons](final40_paired.csv)

## All five workloads

### All recorded checks (3,495,009 calls per pass)

The game-compatible results appear in [measured costs](#measured-costs).

Direct fastcall controls

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 40 | 10.008 | 5.640 | 6.846 | 1.383 | 16.952 | 57.684 |
| GCC -O3 | 40 | 10.009 | 5.641 | 6.846 | 1.382 | 16.968 | 57.803 |
| Clang -Oz | 40 | 10.009 | 5.625 | 6.844 | 1.377 | 15.488 | 57.052 |
| Clang -O3 | 40 | 10.006 | 5.618 | 6.840 | 1.379 | 15.228 | 57.117 |
| MSVC /O1 | 40 | 15.008 | 7.112 | 8.640 | 1.743 | 20.027 | 71.647 |
| MSVC /O2 | 40 | 15.008 | 7.104 | 8.630 | 1.741 | 19.634 | 71.107 |

### Repeated misses (205 calls per pass)

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 13.000 | 9.157 | 11.089 | 2.255 | 25.575 | 84.490 |
| Astra 422 SSE2 | 40 | 9.000 | 4.145 | 5.070 | 1.014 | 10.978 | 37.954 |
| Astra 419 SSE2 | 40 | 9.000 | 4.145 | 5.065 | 1.013 | 10.912 | 38.223 |
| Astra 421 SSE2 | 40 | 10.000 | 4.139 | 5.062 | 1.014 | 10.292 | 38.298 |
| Astra 422 SSE | 40 | 12.000 | 4.145 | 5.065 | 1.017 | 10.842 | 38.676 |
| GCC -O3 ESI | 40 | 10.000 | 4.161 | 5.066 | 1.018 | 12.158 | 38.606 |
| GCC -Oz ESI | 40 | 10.000 | 4.959 | 6.067 | 1.214 | 13.979 | 45.273 |
| GCC -Oz | 40 | 15.000 | 9.220 | 11.105 | 2.269 | 26.388 | 86.912 |
| GCC -O3 | 40 | 15.000 | 9.208 | 11.103 | 2.253 | 26.162 | 86.530 |
| Clang -Oz | 40 | 15.000 | 9.196 | 11.093 | 2.260 | 26.315 | 85.699 |
| Clang -O3 | 40 | 15.000 | 9.186 | 11.090 | 2.244 | 26.212 | 85.480 |
| MSVC /O1 | 40 | 20.000 | 10.067 | 12.129 | 2.462 | 29.309 | 94.650 |
| MSVC /O2 | 40 | 20.000 | 10.067 | 12.131 | 2.464 | 29.141 | 95.137 |
| Empty driver | 40 | 1.000 | 4.130 | 5.061 | 1.009 | 7.870 | 35.475 |

Direct fastcall controls

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 40 | 10.000 | 4.155 | 5.062 | 1.016 | 12.196 | 38.829 |
| GCC -O3 | 40 | 10.000 | 4.156 | 5.062 | 1.021 | 12.183 | 38.786 |
| Clang -Oz | 40 | 10.000 | 4.144 | 5.065 | 1.013 | 10.936 | 38.601 |
| Clang -O3 | 40 | 10.000 | 4.144 | 5.063 | 1.016 | 10.468 | 38.462 |
| MSVC /O1 | 40 | 15.000 | 5.010 | 6.070 | 1.228 | 14.930 | 47.061 |
| MSVC /O2 | 40 | 15.000 | 5.012 | 6.072 | 1.230 | 14.796 | 47.115 |

### Within XY reach (316 calls per pass)

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 97.294 | 53.554 | 64.909 | 13.126 | 161.778 | 501.556 |
| Astra 422 SSE2 | 40 | 87.456 | 48.122 | 58.271 | 11.788 | 151.036 | 456.175 |
| Astra 419 SSE2 | 40 | 87.766 | 48.691 | 58.965 | 11.963 | 152.707 | 462.306 |
| Astra 421 SSE2 | 40 | 88.766 | 48.875 | 59.165 | 11.980 | 152.651 | 462.584 |
| Astra 422 SSE | 40 | 96.535 | 49.408 | 59.837 | 12.092 | 153.928 | 467.820 |
| GCC -O3 ESI | 40 | 109.661 | 52.607 | 63.801 | 12.870 | 159.175 | 493.654 |
| GCC -Oz ESI | 40 | 104.269 | 49.669 | 60.104 | 12.146 | 156.083 | 470.691 |
| GCC -Oz | 40 | 104.554 | 54.193 | 65.617 | 13.288 | 166.780 | 508.026 |
| GCC -O3 | 40 | 112.411 | 53.018 | 64.105 | 12.981 | 161.795 | 500.240 |
| Clang -Oz | 40 | 109.627 | 53.301 | 64.547 | 13.075 | 161.440 | 497.737 |
| Clang -O3 | 40 | 83.839 | 53.118 | 64.343 | 13.038 | 159.636 | 495.832 |
| MSVC /O1 | 40 | 112.364 | 56.904 | 68.885 | 13.983 | 174.756 | 538.935 |
| MSVC /O2 | 40 | 112.475 | 54.451 | 65.854 | 13.301 | 165.801 | 509.860 |
| Empty driver | 40 | 1.000 | 33.781 | 41.380 | 8.259 | 94.518 | 307.068 |

Direct fastcall controls

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 40 | 99.554 | 48.300 | 58.431 | 11.817 | 155.601 | 456.202 |
| GCC -O3 | 40 | 107.411 | 46.714 | 56.522 | 11.478 | 149.193 | 445.269 |
| Clang -Oz | 40 | 104.627 | 47.781 | 57.898 | 11.730 | 148.168 | 453.062 |
| Clang -O3 | 40 | 78.839 | 46.786 | 56.757 | 11.471 | 144.380 | 439.894 |
| MSVC /O1 | 40 | 107.364 | 50.660 | 61.352 | 12.388 | 160.040 | 479.578 |
| MSVC /O2 | 40 | 107.475 | 48.126 | 58.254 | 11.804 | 150.607 | 454.901 |

### Successful pickups (157 calls per pass)

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 129.490 | 62.883 | 76.143 | 15.428 | 184.565 | 587.235 |
| Astra 422 SSE2 | 40 | 113.490 | 57.133 | 69.079 | 13.963 | 175.205 | 537.117 |
| Astra 419 SSE2 | 40 | 114.115 | 58.285 | 70.560 | 14.252 | 178.213 | 550.674 |
| Astra 421 SSE2 | 40 | 115.115 | 58.388 | 70.661 | 14.308 | 178.943 | 549.363 |
| Astra 422 SSE | 40 | 124.446 | 58.564 | 70.855 | 14.333 | 178.603 | 551.929 |
| GCC -O3 ESI | 40 | 143.828 | 61.233 | 74.208 | 15.039 | 180.906 | 573.855 |
| GCC -Oz ESI | 40 | 138.280 | 59.003 | 71.377 | 14.518 | 179.309 | 559.247 |
| GCC -Oz | 40 | 138.280 | 62.887 | 76.031 | 15.368 | 190.593 | 589.438 |
| GCC -O3 | 40 | 148.573 | 61.056 | 73.846 | 15.020 | 183.814 | 572.385 |
| Clang -Oz | 40 | 143.395 | 61.652 | 74.503 | 15.068 | 184.651 | 579.582 |
| Clang -O3 | 40 | 112.854 | 61.484 | 74.405 | 15.082 | 182.078 | 574.400 |
| MSVC /O1 | 40 | 147.656 | 65.742 | 79.517 | 16.169 | 201.679 | 620.187 |
| MSVC /O2 | 40 | 147.605 | 62.833 | 75.951 | 15.403 | 190.700 | 593.385 |
| Empty driver | 40 | 1.000 | 33.999 | 41.630 | 8.323 | 96.359 | 310.093 |

Direct fastcall controls

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 40 | 133.280 | 58.606 | 70.943 | 14.350 | 181.406 | 552.277 |
| GCC -O3 | 40 | 143.573 | 56.430 | 68.186 | 13.856 | 173.706 | 535.362 |
| Clang -Oz | 40 | 138.395 | 57.630 | 69.801 | 14.173 | 173.131 | 541.181 |
| Clang -O3 | 40 | 107.854 | 56.703 | 68.723 | 13.878 | 170.111 | 533.191 |
| MSVC /O1 | 40 | 142.656 | 60.739 | 73.467 | 14.898 | 188.348 | 571.934 |
| MSVC /O2 | 40 | 142.605 | 57.201 | 69.197 | 14.011 | 175.384 | 539.725 |

### All 25 types (250 calls per pass)

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 164.880 | 49.445 | 60.137 | 12.118 | 134.625 | 449.727 |
| Astra 422 SSE2 | 40 | 132.048 | 36.365 | 43.837 | 8.902 | 107.602 | 339.658 |
| Astra 419 SSE2 | 40 | 132.048 | 36.598 | 44.139 | 8.975 | 103.206 | 343.781 |
| Astra 421 SSE2 | 40 | 133.048 | 36.903 | 44.506 | 9.051 | 104.451 | 346.711 |
| Astra 422 SSE | 40 | 147.048 | 37.055 | 44.686 | 9.131 | 105.139 | 349.691 |
| GCC -O3 ESI | 40 | 173.024 | 40.083 | 48.495 | 9.831 | 118.193 | 367.644 |
| GCC -Oz ESI | 40 | 172.280 | 46.406 | 56.378 | 11.347 | 125.735 | 424.639 |
| GCC -Oz | 40 | 171.840 | 48.215 | 58.453 | 11.796 | 126.848 | 441.195 |
| GCC -O3 | 40 | 183.080 | 44.582 | 53.990 | 10.943 | 123.348 | 409.372 |
| Clang -Oz | 40 | 180.368 | 46.155 | 56.046 | 11.297 | 125.588 | 418.836 |
| Clang -O3 | 40 | 132.288 | 38.901 | 46.949 | 9.533 | 112.417 | 361.305 |
| MSVC /O1 | 40 | 185.400 | 53.138 | 64.538 | 13.008 | 152.338 | 486.275 |
| MSVC /O2 | 40 | 183.240 | 46.774 | 56.703 | 11.457 | 130.507 | 427.518 |
| Empty driver | 40 | 1.000 | 6.576 | 8.011 | 1.608 | 19.058 | 60.970 |

Direct fastcall controls

| Method | Samples | Insns/call | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -Oz | 40 | 166.840 | 43.784 | 53.183 | 10.707 | 122.052 | 399.513 |
| GCC -O3 | 40 | 178.080 | 36.730 | 44.298 | 9.015 | 111.780 | 339.967 |
| Clang -Oz | 40 | 175.368 | 39.235 | 47.631 | 9.632 | 112.410 | 358.927 |
| Clang -O3 | 40 | 127.288 | 32.112 | 38.654 | 7.859 | 97.114 | 301.694 |
| MSVC /O1 | 40 | 180.400 | 48.218 | 58.586 | 11.785 | 134.228 | 441.216 |
| MSVC /O2 | 40 | 178.240 | 40.806 | 49.374 | 9.982 | 117.793 | 374.766 |
