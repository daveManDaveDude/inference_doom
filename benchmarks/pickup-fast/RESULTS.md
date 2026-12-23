# Can hand-written x86 beat GCC inside 422 bytes?

Inference DOOM v2.2.0 · Windows x86 · AMD Ryzen 7 8700F · 23 December 2026

**[Final 422-byte copy and fresh comparison](FOLLOWUP.md)**  The fourth version keeps the nine-instruction miss and improves successful pickups. Against GCC -O3 (ESI), thread cycles changed by -3.7% and core energy by -9.8% across the recording. Among successful pickups the changes were -6.8% and -3.3%. These 40 new rounds and their separate 20-round check are independent of the initial measurements.

## Initial comparison

**Yes on the recorded calls.** Compared with the 1,302-byte GCC -O3 build using the game’s ESI interface, the 421-byte copy’s **thread cycle count was 3.6% lower** and **core energy per call was 11.1% lower**. Elapsed time was 3.9% lower. All three alternatives fit the existing slot. The original game stays untouched.

Against the original 422-byte routine, thread cycles were 50.0% lower and core energy was 50.4% lower. The 419-byte alternative executed 31,479,971 instructions, 10.0% fewer than GCC -O3 (ESI) and 30.8% fewer than the original.

## The same 3,495,009 calls

| Routine | Bytes | Static insns | Executed insns | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 422 | 141 | 45,461,754 | 10.959 | 2.690 | 30.72 | 113.56 |
| GCC -O3 (ESI) | 1302 | 278 | 34,981,583 | 5.672 | 1.400 | 17.10 | 60.67 |
| GCC -Oz (ESI) | 672 | 194 | 34,979,879 | 7.098 | 1.737 | 18.88 | 73.26 |
| Astra 421 (SSE2) | 421 | 153 | 34,974,980 | 5.472 | 1.339 | 15.21 | 58.42 |
| Astra 419 (SSE2) | 419 | 152 | 31,479,971 | 5.466 | 1.338 | 15.56 | 58.96 |
| Astra 422 (SSE) | 422 | 156 | 41,966,821 | 5.485 | 1.352 | 15.77 | 59.77 |
| Astra 421 (aligned) | 421 | 153 | 34,974,980 | 5.466 | 1.339 | 15.26 | 58.83 |

All times, cycles and energies are medians per call including the common driver and input staging. The empty driver measured 5.232 thread cycles, 1.280 ns and 11.41 nJ on the core. The instruction totals count the routine and callees alone. The percentage comparisons use within-round ratios, so they can differ slightly from ratios of displayed medians.

## What changed

| Distance miss | Instructions | Instruction bytes | Register saves | Miss exit |
| --- | ---: | ---: | ---: | ---: |
| [Astra original](astra.disasm.txt) | 13 | 48 | PUSHAD | Taken JA |
| [GCC -O3 (ESI)](esi_sp.disasm.txt) | 10 | 51 | None | Taken JA |
| [Astra 421 (SSE2)](fast.disasm.txt) | 10 | 39 | None | Fall through |
| [Astra 419 (SSE2)](nine.disasm.txt) | 9 | 37 | None | Fall through |
| [Astra 422 (SSE)](sse.disasm.txt) | 12 | 43 | None | Fall through |

A distance miss accounts for 3,494,693 of the recorded calls. The byte sum covers only instructions on that path, including the return. It is independent of how many cache lines the CPU actually reads.

The GCC lesson was to delay saving integer registers. A distance miss now returns before the first push. The main copy also loads each XY pair together, squares both components with single-precision SIMD and lets a miss fall through to RET. For close objects it starts the Z and ID loads early, saves only the six registers it changes, searches two rows per loop and shares the refill logic. The same 25 records are searched in the same order. [Annotated literal bytes](body.hex) · [Exact disassembly](fast.disasm.txt)

The 419-byte version changes just the shuffle in the distance test. One PSHUFD replaces MOVAPS and SHUFPS. That removes exactly 3,495,009 executed instructions across this replay. Its median core energy was 15.56 nJ per call versus 15.21 nJ for the 421-byte version. The 422-byte SSE alternative retains the release’s CPU instruction-set requirement. The other two require SSE2.

## How repeatable was the result?

Each cell is the paired median percentage change from GCC -O3 (ESI), followed by a two-sided order-statistic interval with at least 95% nominal coverage. Negative means less. The primary comparison uses the 421-byte version on the full recording. Other comparisons explore sensitivity to placement, workload and instruction choice.

| Routine | Thread cycles | Elapsed time | Core energy | Package energy |
| --- | ---: | ---: | ---: | ---: |
| Astra original | +93.0% [+92.3, +93.6] | +92.9% [+92.2, +93.9] | +79.7% [+78.2, +80.3] | +86.1% [+83.1, +88.1] |
| Astra 421 (SSE2) | -3.6% [-3.8, -3.4] | -3.9% [-4.9, -3.5] | -11.1% [-11.8, -10.3] | -3.5% [-5.4, -2.1] |
| Astra 419 (SSE2) | -3.8% [-4.0, -3.6] | -3.9% [-4.5, -3.5] | -9.6% [-10.1, -9.1] | -4.0% [-5.5, -1.9] |
| Astra 422 (SSE) | -3.4% [-3.5, -3.2] | -3.3% [-3.8, -2.6] | -8.5% [-8.8, -7.8] | -2.6% [-4.1, -1.6] |
| Astra 421 (aligned) | -3.7% [-3.9, -3.5] | -3.9% [-4.2, -3.5] | -10.7% [-11.7, -10.3] | -3.5% [-4.8, -2.0] |

The 421-byte copy used fewer thread cycles in 40 of 40 pairs and less core energy in 40 of 40. The aligned copy starts on the same 64 KiB boundary as GCC. The other entries reproduce the release’s offset within that boundary. The two 421-byte versions have identical instruction paths.

Comparing the two SSE2 shuffles directly, the 419-byte version changed thread cycles by -0.13% [-0.38, +0.12] and core energy by +1.52% [+0.43, +2.60] relative to the 421-byte version. One fewer executed instruction per call does not guarantee a proportional saving in either metric.

## Does it hold for actual collections?

Only 316 checks got past the initial XY test. Of those, 157 succeeded. The recordings collected 20 distinct types. The all-item test collects each of the 25 types ten times. The miss loop repeats a single 205-call block with no intervening state changes.

| Cases | Calls per pass | 421 thread cycles | GCC thread cycles | 421 core nJ | GCC core nJ | Paired cycles | Paired core energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full recording | 3,495,009 | 5.472 | 5.672 | 15.21 | 17.10 | -3.58% [-3.81, -3.39] | -11.1% [-11.8, -10.3] |
| Repeated misses | 205 | 4.155 | 4.185 | 10.49 | 12.54 | -0.40% [-0.61, -0.25] | -16.2% [-16.8, -16.0] |
| Within XY reach | 316 | 49.097 | 53.108 | 154.56 | 161.04 | -7.47% [-7.66, -7.34] | -4.3% [-4.8, -3.9] |
| Recorded collections | 157 | 58.591 | 61.661 | 181.13 | 181.17 | -4.95% [-5.14, -4.83] | -0.1% [-0.6, +0.6] |
| All 25 types | 250 | 37.124 | 40.287 | 104.97 | 119.66 | -7.90% [-8.27, -7.54] | -11.8% [-12.7, -11.5] |

**Recorded collections**  The comparison favours the 421-byte copy for thread cycles and elapsed time. The interval includes zero for core energy.

**All 25 types**  The comparison favours the 421-byte copy for thread cycles, elapsed time and core energy.

**Repeated misses**  The comparison favours the 421-byte copy for thread cycles, elapsed time and core energy.

The fastest C setting can change by workload. The table below independently selects the lowest median among the eight game-compatible C builds for each metric.

| Cases | C cycle leader | Cycles | C energy leader | Core nJ |
| --- | ---: | ---: | ---: | ---: |
| Full recording | GCC -O3 (ESI) | 5.672 | GCC -O3 (ESI) | 17.10 |
| Repeated misses | GCC -O3 (ESI) | 4.185 | GCC -O3 (ESI) | 12.54 |
| Within XY reach | GCC -Oz (ESI) | 49.805 | GCC -Oz (ESI) | 156.35 |
| Recorded collections | GCC -Oz (ESI) | 59.238 | GCC -Oz (ESI) | 179.55 |
| All 25 types | Clang -O3 | 39.215 | Clang -O3 | 113.83 |

The tougher comparison for successful pickups is GCC -Oz (ESI). For just those 157 cases the 421-byte copy changed thread cycles by -1.07% [-1.56, -0.68] and core energy by +0.84% [-0.08, +1.48]. On all 25 item types, the same copy changed thread cycles by -5.20% [-5.54, -4.96] and core energy by -7.67% [-8.04, -6.96] against Clang -O3.

## What it means in a game

At these median batch rates, the 421-byte version saves about 0.211 ms and 6.60 mJ of measured core energy across 32,014 ticks compared with GCC -O3 (ESI). Compared with the original it saves about 4.72 ms and 54.20 mJ. These are scale estimates for pickup checks. Rendering, audio mixing and the rest of the game run between calls in real play. No whole-game FPS or battery-life improvement was measured.

A small, stable routine that dominates a measured workload is a reasonable place to test hand-written code. Here the clearest benefit is fitting the same slot while improving the cost of a frequent rejection. The code depends on a specific data layout, item table and instruction set. Future variants need the same equivalence checks and measurements on their target CPUs.

[Controlled follow-up tests](EXPERIMENTS.md) isolate the register saves and exit branch, then compare the timer and counter writes on successful pickups. These runs have separate data and are excluded from the primary estimates.

## Independent repeat

A separate process ran 20 more rounds with seed 0x6ab21473, placing each method in every position once per workload. It retained 1,999 samples and rejected 75 attempts. The number of missing samples was 1. The table uses this second run alone. No samples are pooled or substituted into the main run. [Raw repeat](repeat.csv) · [Repeat medians](repeat_summary.csv) · [All repeat comparisons](repeat_paired.csv)

| Routine on recorded calls | Pairs | Thread cycles | Elapsed time | Core energy | Package energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| Astra 421 (SSE2) | 20 | -3.73% [-3.92, -3.57] | -3.73% [-4.11, -3.57] | -11.19% [-11.54, -10.68] | -3.45% [-4.34, -2.86] |
| Astra 419 (SSE2) | 20 | -3.79% [-4.27, -3.57] | -3.79% [-4.26, -2.73] | -9.33% [-10.44, -8.14] | -4.35% [-5.38, -1.23] |
| Astra 422 (SSE) | 20 | -3.44% [-3.79, -3.20] | -3.27% [-3.66, -1.91] | -8.22% [-8.97, -7.22] | -1.99% [-3.36, +0.42] |
| Astra 421 (aligned) | 20 | -3.65% [-4.05, -3.47] | -3.60% [-3.89, -3.37] | -10.92% [-11.36, -10.34] | -3.25% [-4.19, -1.93] |

| 421-byte version | Pairs | Thread cycles | Elapsed time | Core energy |
| --- | ---: | ---: | ---: | ---: |
| Full recording | 20 | -3.73% [-3.92, -3.57] | -3.73% [-4.11, -3.57] | -11.19% [-11.54, -10.68] |
| Repeated misses | 20 | -0.48% [-0.69, -0.19] | -0.23% [-0.90, +1.29] | -15.67% [-17.33, -14.12] |
| Within XY reach | 20 | -7.46% [-7.60, -7.41] | -7.47% [-8.03, -7.40] | -4.56% [-5.08, -3.92] |
| Recorded collections | 20 | -4.88% [-5.09, -4.56] | -4.88% [-5.95, -4.25] | -1.73% [-3.04, -1.06] |
| All 25 types | 20 | -7.62% [-8.22, -7.50] | -7.57% [-8.90, -7.16] | -11.95% [-12.36, -10.95] |

Missing after the retry limit in the repeat run were the following cases. MSVC /O2 (direct), repeated misses, round 1.

In this repeat the 419-byte routine changed thread cycles by -0.14% [-0.42, +0.28] and core energy by +1.17% [+0.59, +2.96] relative to the 421-byte routine on the full recording.

## Equivalence and size

The four standalone game copies, the initial 13 harness configurations and the [final test routine](holdout_pixels.json) matched the original state, PCM and BGRA hashes for 32,014 frames. The four playable copies also passed the original quickload, save-byte, controls, audio, intermission, Nightmare, hidden window and screen checks. The snapshot tests covered every replay call, 250 synthetic pickups, 143,360 deterministic edge cases, all 65,536 low-word identifiers and 65,536 high-word aliases. [Full instructions](README.md) · [Frame hashes](pixels.json) · [Register and state checks](validation.log) · [Kernel fingerprints](identity.json)

Each game copy is 8,699,904 bytes. Only the 422-byte pickup slot and its eight HIGHLOW records differ. The shorter routines leave explicit padding inside the slot, keeping all following code at its existing address. Each EXE has 564 code relocations and 50,675 asset relocations. [Complete disassembly audit](game_audit.json) · [File hashes](standalone.json)

| Game | Active code bytes | Static instructions | Direct branches and calls | Unused slot bytes |
| --- | ---: | ---: | ---: | ---: |
| Original | 15,680 | 4,762 | 1,073 | 0 |
| Astra 421 (SSE2) | 15,679 | 4,774 | 1,073 | 1 |
| Astra 419 (SSE2) | 15,677 | 4,773 | 1,073 | 3 |
| Astra 422 (SSE) | 15,680 | 4,777 | 1,072 | 0 |
| Astra 422 (SSE2) | 15,680 | 4,773 | 1,074 | 0 |

Body bytes include private refill logic and internal alignment. Game bytes add entry and sound adapters. The 104-byte table and the shared 44-byte sound queue are identical and excluded. The dynamic counts include those sound instructions whenever reached. Each static instruction is counted once even if it runs many times. [All sizes](sizes.csv) · [Per-type instructions](items.csv) · [Executed totals](dynamic.csv)

| Build | Body B | Game B | Static insns | Fixups | Miss insns | Full replay | 157 collected | 250 all-item |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 422 | 422 | 141 | 8 | 13 | 45,461,754 | 20,330 | 41,220 |
| Astra 421 (SSE2) | 421 | 421 | 153 | 8 | 10 | 34,974,980 | 18,073 | 33,262 |
| Astra 419 (SSE2) | 419 | 419 | 152 | 8 | 9 | 31,479,971 | 17,916 | 33,012 |
| Astra 422 (SSE) | 422 | 422 | 156 | 8 | 12 | 41,966,821 | 19,538 | 36,762 |
| Astra 421 (aligned) | 421 | 421 | 153 | 8 | 10 | 34,974,980 | 18,073 | 33,262 |
| GCC -O3 (ESI) | 1302 | 1302 | 278 | 79 | 10 | 34,981,583 | 22,581 | 43,256 |
| GCC -Oz (ESI) | 672 | 672 | 194 | 39 | 10 | 34,979,879 | 21,710 | 43,070 |
| GCC -O3 | 1252 | 1262 | 292 | 73 | 15 | 52,455,917 | 23,326 | 45,770 |
| GCC -Oz | 652 | 662 | 192 | 39 | 15 | 52,453,434 | 21,710 | 42,960 |
| Clang -O3 | 1476 | 1486 | 353 | 104 | 15 | 52,446,888 | 17,718 | 33,072 |
| Clang -Oz | 622 | 632 | 180 | 38 | 15 | 52,455,037 | 22,513 | 45,092 |
| MSVC /O2 | 756 | 773 | 205 | 46 | 20 | 69,929,402 | 23,174 | 45,810 |
| MSVC /O1 | 665 | 682 | 193 | 39 | 20 | 69,929,367 | 23,182 | 46,350 |

The smallest game-compatible C build was Clang -Oz at 632 bytes. The 421-byte copy saves 211 bytes (33.4%) against it and 881 bytes (67.7%) against GCC -O3 (ESI). The original used compact PUSHAD and POPAD instructions. Saving individual registers on the less frequent path raises the static count even as the routine gets shorter.

## Measurement record

The main test scheduled 40 rounds with 20 methods in each of five workloads. 3,999 windows passed and 254 attempts were rejected. The run had 1 missing sample. Accepted windows covered 288,967,388,112 calls and lasted a median 235 ms. Rejected attempts stay in the raw data. Comparisons use rounds with two accepted samples. [Raw observations](confirmed.csv) · [Summary](summary.csv) · [Paired comparisons](paired.csv) · [Sampling](sampling.json)

The five-attempt limit was reached for Astra 422 (SSE) (game), recorded collections, round 7. Round numbering here starts at one.

Windows thread cycles tracked a 4.10 GHz reference clock on this machine. The median measured CPU frequency was 4.94 GHz. Estimated core clocks use elapsed time, measured frequency and scheduled fraction. The host did not expose direct per-thread PMU cycle counts. The energy meters measure physical core 6 and the entire CPU package. Both include background activity. The package includes the core, so the two readings must be kept separate.

The tables below give per-call medians. Thread cycles, estimated clocks, elapsed time and energy include the same driver and workload setup. The empty row uses a bare return. The six direct rows omit the register-preserving entry adapter and use a different caller contract. The fastest measured changes can be small relative to loop and staging costs.

### Full recording

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 13.008 | 10.959 | 13.157 | 2.690 | 30.72 | 113.56 |
| Astra 421 (SSE2) | 40 | 10.007 | 5.472 | 6.620 | 1.339 | 15.21 | 58.42 |
| Astra 419 (SSE2) | 40 | 9.007 | 5.466 | 6.602 | 1.338 | 15.56 | 58.96 |
| Astra 422 (SSE) | 40 | 12.008 | 5.485 | 6.622 | 1.352 | 15.77 | 59.77 |
| Astra 421 (aligned) | 40 | 10.007 | 5.466 | 6.614 | 1.339 | 15.26 | 58.83 |
| GCC -O3 (ESI) | 40 | 10.009 | 5.672 | 6.859 | 1.400 | 17.10 | 60.67 |
| GCC -Oz (ESI) | 40 | 10.009 | 7.098 | 8.637 | 1.737 | 18.88 | 73.26 |
| GCC -O3 | 40 | 15.009 | 11.053 | 13.246 | 2.706 | 31.26 | 114.26 |
| GCC -Oz | 40 | 15.008 | 11.081 | 13.266 | 2.714 | 31.14 | 114.53 |
| Clang -O3 | 40 | 15.006 | 11.012 | 13.198 | 2.698 | 31.67 | 114.87 |
| Clang -Oz | 40 | 15.009 | 11.026 | 13.213 | 2.709 | 31.53 | 114.88 |
| MSVC /O2 | 40 | 20.008 | 11.984 | 14.350 | 2.941 | 34.39 | 124.37 |
| MSVC /O1 | 40 | 20.008 | 11.975 | 14.340 | 2.934 | 34.27 | 124.72 |
| Empty driver | 40 | 1.000 | 5.232 | 6.398 | 1.280 | 11.41 | 53.17 |

Direct fastcall controls

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 | 40 | 10.009 | 5.675 | 6.856 | 1.393 | 17.21 | 60.23 |
| GCC -Oz | 40 | 10.008 | 5.668 | 6.846 | 1.389 | 17.21 | 61.44 |
| Clang -O3 | 40 | 10.006 | 5.646 | 6.838 | 1.382 | 15.44 | 59.67 |
| Clang -Oz | 40 | 10.009 | 5.653 | 6.846 | 1.384 | 15.80 | 60.69 |
| MSVC /O2 | 40 | 15.008 | 7.151 | 8.641 | 1.752 | 20.06 | 75.27 |
| MSVC /O1 | 40 | 15.008 | 7.152 | 8.651 | 1.754 | 20.32 | 73.21 |

### Repeated misses

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 13.000 | 9.266 | 11.135 | 2.265 | 26.19 | 89.67 |
| Astra 421 (SSE2) | 40 | 10.000 | 4.155 | 5.068 | 1.015 | 10.49 | 40.15 |
| Astra 419 (SSE2) | 40 | 9.000 | 4.164 | 5.067 | 1.018 | 11.15 | 40.49 |
| Astra 422 (SSE) | 40 | 12.000 | 4.176 | 5.072 | 1.021 | 11.16 | 40.80 |
| Astra 421 (aligned) | 40 | 10.000 | 4.161 | 5.067 | 1.018 | 10.82 | 40.05 |
| GCC -O3 (ESI) | 40 | 10.000 | 4.185 | 5.065 | 1.022 | 12.54 | 40.96 |
| GCC -Oz (ESI) | 40 | 10.000 | 4.989 | 6.073 | 1.221 | 14.38 | 47.69 |
| GCC -O3 | 40 | 15.000 | 9.353 | 11.190 | 2.288 | 26.65 | 92.47 |
| GCC -Oz | 40 | 15.000 | 9.358 | 11.196 | 2.296 | 26.69 | 92.83 |
| Clang -O3 | 40 | 15.000 | 9.318 | 11.173 | 2.285 | 26.50 | 91.97 |
| Clang -Oz | 40 | 15.000 | 9.304 | 11.166 | 2.273 | 26.85 | 90.90 |
| MSVC /O2 | 40 | 20.000 | 10.207 | 12.228 | 2.494 | 29.47 | 99.85 |
| MSVC /O1 | 40 | 20.000 | 10.213 | 12.236 | 2.495 | 29.66 | 99.63 |
| Empty driver | 40 | 1.000 | 4.138 | 5.066 | 1.012 | 7.91 | 36.81 |

Direct fastcall controls

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 | 40 | 10.000 | 4.188 | 5.066 | 1.024 | 12.56 | 41.20 |
| GCC -Oz | 40 | 10.000 | 4.184 | 5.072 | 1.027 | 12.57 | 41.86 |
| Clang -O3 | 40 | 10.000 | 4.168 | 5.066 | 1.019 | 10.80 | 40.79 |
| Clang -Oz | 40 | 10.000 | 4.168 | 5.068 | 1.019 | 11.29 | 40.51 |
| MSVC /O2 | 40 | 15.000 | 5.052 | 6.078 | 1.235 | 15.11 | 50.09 |
| MSVC /O1 | 40 | 15.000 | 5.047 | 6.075 | 1.234 | 15.22 | 50.50 |

### Within XY reach

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 97.294 | 53.881 | 64.808 | 13.190 | 164.43 | 541.84 |
| Astra 421 (SSE2) | 40 | 88.766 | 49.097 | 59.027 | 12.010 | 154.56 | 490.57 |
| Astra 419 (SSE2) | 40 | 87.766 | 48.843 | 58.839 | 11.961 | 154.32 | 476.35 |
| Astra 422 (SSE) | 40 | 96.535 | 49.685 | 59.725 | 12.158 | 156.66 | 491.48 |
| Astra 421 (aligned) | 40 | 88.766 | 49.116 | 59.046 | 12.016 | 154.54 | 494.66 |
| GCC -O3 (ESI) | 40 | 109.661 | 53.108 | 63.868 | 12.982 | 161.04 | 522.42 |
| GCC -Oz (ESI) | 40 | 104.269 | 49.805 | 59.769 | 12.181 | 156.35 | 500.72 |
| GCC -O3 | 40 | 112.411 | 53.387 | 64.192 | 13.123 | 163.23 | 524.51 |
| GCC -Oz | 40 | 104.554 | 54.494 | 65.435 | 13.321 | 168.08 | 540.19 |
| Clang -O3 | 40 | 83.839 | 53.498 | 64.413 | 13.136 | 162.37 | 521.47 |
| Clang -Oz | 40 | 109.627 | 53.809 | 64.623 | 13.179 | 164.75 | 536.85 |
| MSVC /O2 | 40 | 112.475 | 54.719 | 65.729 | 13.414 | 166.36 | 541.08 |
| MSVC /O1 | 40 | 112.364 | 57.166 | 68.665 | 13.970 | 176.02 | 568.70 |
| Empty driver | 40 | 1.000 | 33.914 | 41.349 | 8.303 | 96.91 | 325.56 |

Direct fastcall controls

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 | 40 | 107.411 | 46.885 | 56.314 | 11.462 | 150.93 | 470.23 |
| GCC -Oz | 40 | 99.554 | 48.486 | 58.256 | 11.872 | 156.54 | 482.72 |
| Clang -O3 | 40 | 78.839 | 47.149 | 56.787 | 11.535 | 146.85 | 469.03 |
| Clang -Oz | 40 | 104.627 | 47.992 | 57.737 | 11.732 | 149.01 | 478.80 |
| MSVC /O2 | 40 | 107.475 | 48.386 | 58.103 | 11.832 | 152.16 | 481.58 |
| MSVC /O1 | 40 | 107.364 | 50.900 | 61.180 | 12.436 | 161.65 | 506.35 |

### Recorded collections

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 129.490 | 63.205 | 76.009 | 15.478 | 186.50 | 623.16 |
| Astra 421 (SSE2) | 40 | 115.115 | 58.591 | 70.445 | 14.380 | 181.13 | 578.71 |
| Astra 419 (SSE2) | 40 | 114.115 | 58.518 | 70.338 | 14.324 | 180.52 | 573.21 |
| Astra 422 (SSE) | 39 | 124.446 | 58.814 | 70.617 | 14.373 | 180.71 | 579.32 |
| Astra 421 (aligned) | 40 | 115.115 | 58.557 | 70.339 | 14.347 | 178.98 | 587.74 |
| GCC -O3 (ESI) | 40 | 143.828 | 61.661 | 74.221 | 15.095 | 181.17 | 585.19 |
| GCC -Oz (ESI) | 40 | 138.280 | 59.238 | 71.085 | 14.490 | 179.55 | 584.25 |
| GCC -O3 | 40 | 148.573 | 61.499 | 73.828 | 15.054 | 185.03 | 602.78 |
| GCC -Oz | 40 | 138.280 | 63.268 | 75.978 | 15.504 | 193.37 | 629.75 |
| Clang -O3 | 40 | 112.854 | 61.794 | 74.361 | 15.138 | 184.82 | 608.58 |
| Clang -Oz | 40 | 143.395 | 61.974 | 74.416 | 15.144 | 187.33 | 613.95 |
| MSVC /O2 | 40 | 147.605 | 62.944 | 75.558 | 15.378 | 190.44 | 623.18 |
| MSVC /O1 | 40 | 147.656 | 65.976 | 79.168 | 16.147 | 204.09 | 662.38 |
| Empty driver | 40 | 1.000 | 34.149 | 41.619 | 8.354 | 99.20 | 333.19 |

Direct fastcall controls

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 | 40 | 143.573 | 56.565 | 67.974 | 13.835 | 174.14 | 553.64 |
| GCC -Oz | 40 | 133.280 | 58.840 | 70.642 | 14.380 | 183.46 | 581.33 |
| Clang -O3 | 40 | 107.854 | 56.830 | 68.351 | 13.903 | 171.92 | 562.72 |
| Clang -Oz | 40 | 138.395 | 57.748 | 69.572 | 14.119 | 173.86 | 570.85 |
| MSVC /O2 | 40 | 142.605 | 57.353 | 68.897 | 14.020 | 176.17 | 566.82 |
| MSVC /O1 | 40 | 142.656 | 60.889 | 73.156 | 14.894 | 188.89 | 595.95 |

### All 25 types

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra original | 40 | 164.880 | 49.785 | 60.246 | 12.186 | 136.17 | 471.94 |
| Astra 421 (SSE2) | 40 | 133.048 | 37.124 | 44.518 | 9.081 | 104.97 | 366.80 |
| Astra 419 (SSE2) | 40 | 132.048 | 36.840 | 44.258 | 9.025 | 103.82 | 360.96 |
| Astra 422 (SSE) | 40 | 147.048 | 37.257 | 44.735 | 9.141 | 105.65 | 364.41 |
| Astra 421 (aligned) | 40 | 133.048 | 37.565 | 45.090 | 9.198 | 113.10 | 368.17 |
| GCC -O3 (ESI) | 40 | 173.024 | 40.287 | 48.404 | 9.856 | 119.66 | 397.25 |
| GCC -Oz (ESI) | 40 | 172.280 | 46.786 | 56.630 | 11.431 | 127.41 | 453.86 |
| GCC -O3 | 40 | 183.080 | 44.994 | 54.068 | 11.017 | 124.70 | 434.84 |
| GCC -Oz | 40 | 171.840 | 48.651 | 58.553 | 11.914 | 129.00 | 472.15 |
| Clang -O3 | 40 | 132.288 | 39.215 | 47.011 | 9.593 | 113.83 | 383.21 |
| Clang -Oz | 40 | 180.368 | 46.217 | 55.645 | 11.289 | 128.52 | 452.75 |
| MSVC /O2 | 40 | 183.240 | 47.084 | 56.685 | 11.523 | 133.16 | 452.51 |
| MSVC /O1 | 40 | 185.400 | 53.567 | 64.623 | 13.113 | 154.88 | 518.77 |
| Empty driver | 40 | 1.000 | 6.625 | 8.039 | 1.621 | 19.22 | 65.13 |

Direct fastcall controls

| Method | Samples | Insns | Thread cycles | Est. clocks | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 | 40 | 178.080 | 36.975 | 44.392 | 9.104 | 113.02 | 361.15 |
| GCC -Oz | 40 | 166.840 | 44.251 | 53.412 | 10.834 | 122.83 | 437.05 |
| Clang -O3 | 40 | 127.288 | 32.292 | 38.633 | 7.895 | 97.24 | 314.41 |
| Clang -Oz | 40 | 175.368 | 39.342 | 47.414 | 9.626 | 114.16 | 377.51 |
| MSVC /O2 | 40 | 178.240 | 40.790 | 49.123 | 9.977 | 119.03 | 388.07 |
| MSVC /O1 | 40 | 180.400 | 48.583 | 58.733 | 11.901 | 135.87 | 475.20 |

## Reproduction

The local baseline commit is **b7002d9**. The comparison copies live outside the release sources. See [the build and measurement guide](README.md) for the literal bytes, commands, sampling rules and counting method.
