# The three million challenge

[Illustrated report](../../output/pdf/astra-prime-sieve.pdf) · [Article](../../docs/astra-prime-sieve.md) · [Build and run](README.md) · [Raw race log](results/windows.jsonl)

**Astra 4 completed 3,007,353 fresh sieves in 5.0001746 seconds in round 4.** Each worker checks the shared deadline after each pass. Subtracting all eight workers’ last passes leaves at least **3,007,345 inside five seconds**. 4 of the twelve scored runs cleared the strict threshold. The median actual count was 2,994,932.5.

All runs used the Ryzen 7 8700F under Windows 11. A pass found all 78,498 primes through 1,000,000. Round zero is a separate one-second warm-up. Counts come from the timer. Rates divide each count by its reported time. Each lead is the median of paired percentage differences in rates. The log retains every launch, including warm-ups.

## Eight workers

| Build | Median passes | Peak passes | Median passes/s | Astra 4 lead | Astra wins |
|---|---:|---:|---:|---:|---:|
| Astra 4 | 2,994,932.5 | 3,007,353 | 598,965 | — | — |
| Clang, wider index | 2,851,860 | 2,907,773 | 570,352 | +4.65% | 12/12 |
| Clang, initial C port | 2,533,677.5 | 2,556,370 | 506,716 | +18.34% | 12/12 |
| Astra 3 | 2,605,838.5 | 2,626,373 | 521,148 | +15.01% | 12/12 |
| Clang, Astra 3 design | 2,565,323.5 | 2,588,195 | 513,047 | +16.61% | 12/12 |
| Clang, smallest | 2,416,079.5 | 2,440,430 | 483,199 | +24.18% | 12/12 |

The initial port won its screen with `noSLP`. Widening the second index with the same flags gave Clang a **+12.83%** median gain over that build and won 12/12 comparisons. The two older entries reuse the previous Astra 3 executable and its Clang counterpart. The size entry is the smallest object in the new screen.

The mask was 0, 2, 4, 6, 8, 10, 12, 14. Each build ran twice in each position. Every ordered pair of neighbours appeared twice within rounds. Bold counts clear the deadline after subtracting eight.

| Round | Astra 4 | Clang, wider index | Clang, initial C port | Astra 3 | Clang, Astra 3 design | Clang, smallest |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,998,758 | 2,846,985 | 2,544,481 | 2,611,124 | 2,564,414 | 2,397,224 |
| 2 | **3,006,393** | 2,871,541 | 2,540,162 | 2,608,564 | 2,548,928 | 2,367,648 |
| 3 | 2,981,666 | 2,836,930 | 2,513,787 | 2,598,838 | 2,559,434 | 2,419,351 |
| 4 | **3,007,353** | 2,907,773 | 2,541,664 | 2,614,359 | 2,583,924 | 2,440,430 |
| 5 | 2,993,436 | 2,813,504 | 2,527,899 | 2,603,113 | 2,560,273 | 2,439,882 |
| 6 | 2,962,774 | 2,878,974 | 2,487,553 | 2,574,682 | 2,588,195 | 2,368,955 |
| 7 | **3,005,771** | 2,874,790 | 2,538,519 | 2,561,884 | 2,546,483 | 2,432,562 |
| 8 | **3,004,208** | 2,872,006 | 2,489,358 | 2,598,731 | 2,581,703 | 2,418,751 |
| 9 | 2,976,971 | 2,789,198 | 2,523,715 | 2,626,373 | 2,550,626 | 2,363,902 |
| 10 | 2,976,131 | 2,852,515 | 2,528,836 | 2,543,935 | 2,572,771 | 2,386,593 |
| 11 | 2,918,923 | 2,849,844 | 2,556,370 | 2,614,269 | 2,577,599 | 2,428,746 |
| 12 | 2,996,429 | 2,851,205 | 2,548,154 | 2,613,829 | 2,566,233 | 2,413,408 |

## One worker on CPU 6

| Build | Median passes | Peak passes | Median passes/s | Astra 4 lead | Astra wins |
|---|---:|---:|---:|---:|---:|
| Astra 4 | 422,391.5 | 428,191 | 84,478 | — | — |
| Clang, wider index | 405,317 | 409,481 | 81,063 | +3.93% | 11/12 |
| Clang, initial C port | 352,287 | 354,815 | 70,457 | +19.78% | 12/12 |

| Round | Astra 4 | Clang, wider index | Clang, initial C port |
|---:|---:|---:|---:|
| 1 | 418,758 | 401,192 | 349,945 |
| 2 | 421,062 | 405,315 | 351,263 |
| 3 | 421,848 | 404,531 | 353,720 |
| 4 | 424,381 | 404,728 | 345,463 |
| 5 | 424,034 | 403,824 | 353,325 |
| 6 | 423,457 | 409,481 | 350,969 |
| 7 | 422,935 | 408,715 | 353,496 |
| 8 | 382,363 | 405,319 | 346,473 |
| 9 | 428,191 | 407,715 | 354,361 |
| 10 | 421,841 | 408,879 | 353,311 |
| 11 | 424,664 | 408,410 | 354,815 |
| 12 | 420,822 | 405,078 | 317,304 |

## All sixteen logical CPUs

| Build | Median passes | Peak passes | Median passes/s | Astra 4 lead | Astra wins |
|---|---:|---:|---:|---:|---:|
| Astra 4 | 2,585,581 | 2,601,425 | 517,081 | — | — |
| Clang, wider index | 2,494,427.5 | 2,529,667 | 498,853 | +3.80% | 4/4 |

| Round | Astra 4 | Clang, wider index |
|---:|---:|---:|
| 1 | 2,578,752 | 2,529,667 |
| 2 | 2,601,425 | 2,526,992 |
| 3 | 2,592,410 | 2,450,835 |
| 4 | 2,576,352 | 2,461,863 |

## One change at a time

These are twelve **one-second** rounds on logical CPU 8 using the independent C timer. Every invocation had 200 ms of warm-up. Each altered kernel has the same length as Astra 4. Each passed 9,368 checks and returned the same bitmap fingerprint. The operating system’s thread cycles include the driver. [Control code](diagnostics4.py) · [Measurements](results/diagnostics.jsonl)

| Version | Median passes/s | Cycles/pass | Astra 4 rate lead | Astra wins |
|---|---:|---:|---:|---:|
| Astra 4 | 83,888 | 48,519 | — | — |
| One factor at a time | 76,870 | 52,956 | +9.13% | 12/12 |
| Two multiplies per pair | 70,161 | 58,018 | +19.22% | 12/12 |
| One masked output loop | 82,373 | 49,413 | +0.90% | 9/12 |
| Clang, initial C port | 69,847 | 58,279 | +20.49% | 12/12 |
| Clang, wider index | 80,606 | 50,494 | +4.19% | 12/12 |

The singles control takes the original one-factor path for every job. The multiply control keeps paired jobs and replaces the address calculation with a second multiply from the queue. A three-byte no-op fills the space when one multiply replaces two address calculations. The masked control reads the output through the same masked loop on both sweeps. Its initial mask disables all reads. Each control is a whole code change, so these differences do not isolate the latency of a single instruction.

## Clang qualification

Each of the sixteen settings ran five times in shuffled order on CPU 6 with 200 ms of warm-up and 500 ms of timing. The wider index was a subsequent experiment with the winning flags. [Screen](results/screen.json) · [Additional builds](results/controls.json)

| Name | Options after the common flags | Median passes/s | Code bytes | Constant bytes |
|---|---|---:|---:|---:|
| noSLP | `-O3 -fno-slp-vectorize` | 70,880 | 30,203 | 1,220 |
| O2 | `-O2` | 70,708 | 26,771 | 1,152 |
| cmov | `-O3 -fno-slp-vectorize -mllvm -x86-cmov-converter=false` | 70,516 | 30,235 | 1,220 |
| prefer256 | `-O3 -mprefer-vector-width=256` | 70,154 | 30,491 | 1,220 |
| simple | `-O3 -fno-slp-vectorize -fno-unroll-loops` | 70,078 | 17,384 | 688 |
| noauto | `-O3 -fno-unroll-loops` | 70,068 | 17,384 | 688 |
| O3 | `-O3` | 70,047 | 30,299 | 1,220 |
| cmov_simple | `-O3 -fno-slp-vectorize -fno-unroll-loops -mllvm -x86-cmov-converter=false` | 69,845 | 17,448 | 688 |
| Oz | `-Oz` | 69,626 | 14,762 | 568 |
| unroll600 | `-O3 -mllvm -unroll-threshold=600` | 69,544 | 30,299 | 1,220 |
| unroll50 | `-O3 -mllvm -unroll-threshold=50` | 69,413 | 28,229 | 1,168 |
| Os | `-Os` | 69,216 | 16,780 | 568 |
| auto_rows | `-O3 -DAUTO_ROWS` | 68,582 | 12,425 | 1,220 |
| both_auto | `-O3 -DAUTO_ROWS -DAUTO_GAPS` | 68,555 | 12,428 | 1,220 |
| auto_gaps | `-O3 -DAUTO_GAPS` | 67,017 | 13,484 | 1,220 |
| compact | `-Os -DAUTO_ROWS -DAUTO_GAPS` | 65,426 | 7,028 | 568 |

The common flags were `-std=c11 -march=native -Wall -Wextra -Werror`. Code sizes count object text including internal padding. Constant sizes count read-only data. The wider-index build used 30,313 code bytes and 1,220 constant bytes. Astra 4 used 12,065 and 478 respectively.

## Verification

Each new build passed the 523-limit Rust check, 9,368 reference checks, 40,192 boundary checks and 10,416 guard-page checks. We also checked every valid flag and both buffers’ canaries at every limit from 5 to 10,000,000 inclusive. [Astra 4](results/limits-astra4.jsonl) · [Clang, initial C port](results/limits-clang4.jsonl) · [Clang, wider index](results/limits-index4.jsonl) · [Clang, smallest](results/limits-size4.jsonl)

## Development runs

The [pilot log](results/pilots.json) retains the 25 five-second trials on the way to three million. The first crossing, 3,005,761, came from the 47,296-byte scratch version. The 33,984-byte version then reached 3,043,489 in a pilot. We fixed that kernel before the balanced series. None of the pilot counts enter the tables above.
