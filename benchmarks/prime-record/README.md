# Astra 3 clears 2.4 million

**Astra 3 completed a median of 2,606,955 full prime sieves in five seconds on this Ryzen 7 8700F.** All 12 scored runs beat 2.5 million. Eight also beat 2.6 million. The slowest run cleared the requested target by at least 167,501 passes inside the deadline.

[Run the challenge](race.cmd) · [How it works](METHOD.md) · [Reproduce the results](REPRODUCE.md) · [Literal x86-64 bytes](astra.hex) · [Disassembly](astra.disasm.txt)

## The five-second race

Each pass starts with fresh output and finds all primes through 1,000,000, inclusive. Each executable ran alone under native Windows 11, with eight workers allowed on logical CPUs 0, 2, 4, 6, 8, 10, 12 and 14. Each physical core contributed one logical CPU. We alternated which program went first over 12 rounds. Each program had a one-second warm-up excluded from scoring.

| Windows, eight workers | Astra 2 | Astra 3 |
|---|---:|---:|
| Slowest five-second run | 2,331,420 | 2,567,509 |
| Median passes | 2,381,990.5 | **2,606,955** |
| Best five-second run | 2,395,728 | **2,629,391** |
| Median passes per second | 476,382 | **521,373** |
| Runs above 2,400,000 | 0/12 | **12/12** |

Astra 3 won every round. The median of the twelve paired throughput improvements was **9.93%**, ranging from 7.71% to 11.05%. Its best scored run added 232,989 passes to the [previous record of 2,396,402](../prime-next/RESULTS.md). The original Astra 2 executable has the same SHA-256 digest in both experiments.

[Raw scores](results/windows.jsonl) · [Recalculate the results](report.py) · [Astra 2 archive](../prime-next/results/windows.jsonl)

### How many actually finished before five seconds?

CokieMiner’s [original Rust timer](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/race.rs) checks the clock **after** every pass. The last pass from each worker can finish slightly late. All earlier passes must have finished before the five-second mark. Subtracting eight therefore gives a conservative lower bound.

The best scored run reported 2,629,391 passes in 5.0001556 seconds. At least **2,629,383** had finished inside five seconds. The slowest still had at least **2,567,501**. Throughput calculations use the actual elapsed time.

The highest [development run](results/pilot.jsonl) reached **2,646,603** in 5.0001845 seconds, with at least 2,646,595 inside the deadline. It used the same 2,500 kernel bytes, before the release build added a CPU feature check at startup. We kept both development runs separate from the balanced series.

## How much do the extra threads help?

| Workers | Scored rounds | Astra 2 median /s | Astra 3 median /s | Paired gain |
|---:|---:|---:|---:|---:|
| 1 | 4 | 66,434 | 73,888 | +11.05% |
| **8** | **12** | **476,382** | **521,373** | **+9.93%** |
| 16 | 4 | 441,652 | 463,021 | +4.73% |

One thread per core was 12.6% faster than using both hardware threads per core. The [one- and sixteen-worker runs](results/workers.jsonl) were separate five-second comparisons. A [sweep of all 16 worker counts](results/sweep.jsonl) also peaked at eight. Each count had a warm-up and four two-second trials in mixed and reversed order. These shorter tests are excluded from the record.

| Workers | Median /s | Workers | Median /s |
|---:|---:|---:|---:|
| 1 | 73,876 | 9 | 508,542 |
| 2 | 140,204 | 10 | 495,394 |
| 3 | 207,563 | 11 | 489,395 |
| 4 | 269,330 | 12 | 484,634 |
| 5 | 336,976 | 13 | 480,017 |
| 6 | 403,014 | 14 | 473,455 |
| 7 | 465,464 | 15 | 465,413 |
| **8** | **521,311** | 16 | 459,340 |

## What changed?

Astra 3 packs live multipliers 64 columns at a time. It calculates the bounds for all 133 remaining prime factors before starting the individual marking loops. This moves integer division out of those loops. [Controlled tests](METHOD.md#measuring-the-two-changes) isolate the two changes.

The kernel grew from 1,596 to **2,500 bytes**. The standalone Windows program grew from 3 KiB to **4 KiB**. The storage per worker is unchanged. The new packing step requires AVX-512 VBMI2 on top of the previous CPU features.

The kernel produced **78,498 primes**, largest **999,983**, sum **37,550,402,023**. The [exhaustive check](results/limits.jsonl) compared every in-range flag and checked both buffers at all 9,999,996 supported limits from 5 through 10,000,000. Each scored run also validated the final prime count from every worker.
