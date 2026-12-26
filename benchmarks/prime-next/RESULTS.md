# Astra 2 record attempt

**On this Ryzen 7 8700F, the strongest five-second Windows run completed 2,396,402 full sieves through one million.** Across the earlier races against [stock Rust](../prime-open/results/windows.jsonl) and [tuned Rust](../prime-open/results/windows-tuned.jsonl), Astra's highest count was 1,830,885. The new run added 565,517 complete passes, or 30.9%. Both ran eight workers. Comparing the best *series medians* instead gives a gain of 30.5%, from 363,799 to 474,897 passes per second.

[Run it again](REPRODUCE.md) · [Check the calculations](report.py) · [What changed in the sieve](METHOD.md) · [Hand-written kernel](astra.hex)

## Same-machine rematch

We also ran the exact previous binaries again. The original Astra kernel and CokieMiner's tuned Rust entry retain the same executable digests as the archived comparison. All three use the same [CokieMiner worker and timer source](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/race.rs). Each program runs on its own. Its workers rebuild the sieve, allocate new output every pass and validate their final results after timing. Worker startup, clock checks and joins count toward the time.

Throughput is the median of 12 five-second runs at each setting. The percentage columns are the median within-round gains in passes per second. These can differ from dividing column medians. Each of the six orders ran twice. One-second warm-ups are in the logs as round zero and excluded from scores.

| System | Workers | Original /s | Astra 2 /s | Tuned Rust /s | Gain over original | Gain over Rust |
|---|---:|---:|---:|---:|---:|---:|
| Windows | 1 | 49,520 | **66,680** | 40,076 | +34.11% | +66.34% |
| Windows | 8 | 363,439 | **474,897** | 284,342 | +30.79% | +66.66% |
| Windows | 16 | 317,532 | **439,913** | 228,084 | +38.63% | +92.30% |
| WSL2 | 1 | 47,608 | **62,534** | 37,638 | +32.27% | +69.62% |
| WSL2 | 8 | 262,325 | **362,165** | 218,401 | +34.00% | +65.38% |
| WSL2 | 16 | 307,547 | **405,333** | 238,013 | +32.10% | +70.15% |

Astra 2 finished first in all 72 scored rounds, 36 per system. The allowed CPU IDs in WSL2 describe guest processors. The hypervisor controls placement on the host. Compare versions on the same system. Windows peaked at eight workers and WSL2 at sixteen among the tested counts.

On Windows the smallest gain over the original in any individual round was 27.5%. With eight workers the slowest Astra 2 pass rate was 464,710/s, clear of the earlier single-run high of 366,168/s. The one-worker median also rose above the previous series record of 49,776/s. Measuring the same opponents again helps separate the change in kernel from day-to-day differences in processor load.

[Raw Windows log](results/windows.jsonl) · [Raw Ubuntu log](results/linux.jsonl) · [Recompute the tables](report.py)

## Worker count on Windows

One worker per physical core delivered the highest throughput. In the main race eight workers were 8.0% faster than sixteen. A separate [worker sweep](results/sweep.jsonl) tested every count from one through sixteen in mixed and reversed orders, using one warm-up and four scored two-second runs per count. The ninth worker reduced median throughput by 1.4%. These short trials do not enter the five-second record.

| Workers | Astra 2 /s | Workers | Astra 2 /s |
|---:|---:|---:|---:|
| 1 | 66,094 | 9 | 464,470 |
| 2 | 124,636 | 10 | 459,895 |
| 3 | 186,683 | 11 | 456,564 |
| 4 | 243,153 | 12 | 449,924 |
| 5 | 302,763 | 13 | 448,588 |
| 6 | 361,277 | 14 | 445,772 |
| 7 | 417,950 | 15 | 439,857 |
| **8** | **471,267** | 16 | 438,621 |

## Sensitivity to the limit

The [two additional Windows comparisons](results/sizes.jsonl) followed the other limits from the [first experiment](../primes/RESULTS.md). Each used one worker on CPU 6, four alternating one-second rounds and the same two Rust-hosted Astra binaries. These smaller samples are separate from the main results.

| Inclusive limit | Original /s | Astra 2 /s | Paired gain | Astra 2 wins |
|---:|---:|---:|---:|---:|
| 100,000 | **330,617** | 315,229 | −4.19% | 0/4 |
| 10,000,000 | 2,466 | **4,350** | +76.04% | 4/4 |

At 100,000 the original was quicker in all four rounds. The new sieve builds the same 16 paired periods even for a short output. This fixed cost is one possible explanation. The experiment did not isolate how much of the difference came from setup.

## Where the speed came from

The [four-way control](stages.py) uses the same split at 149 and the same two-call wrapper throughout. We changed the small-prime schedule, the later marking loop, or both. Each combination passed 9,368 independent checks. This is a separate Windows test on CPU 6 with a 200 ms warm-up per launch, the original C timer, and twelve one-second measurements per combination. Every combination appears in every running position three times.

| Small factors through 149 | Remaining products | Median /s | Paired gain over the control |
|---|---|---:|---:|
| Original patterns | Original eight streams | 49,125 | Baseline |
| Paired patterns | Original eight streams | 58,107 | +18.20% |
| Original patterns | Live multiplier lists | 53,770 | +9.36% |
| Paired patterns | Live multiplier lists | **65,393** | **+33.94%** |

The small-prime rewrite accounted for the larger isolated improvement. It includes the choice of pairs, shorter vector blocks, and avoiding a separate output clear. The effects interact, so adding the two isolated percentages would give a misleading prediction. In the actual original kernel the split is 167. See the [stage measurements](results/stages.jsonl) and [how the swaps work](REPRODUCE.md#checking-results).

The old loop can set spare bits above the requested limit. The new loop bounds the largest multiplier using the actual limit. Consequently the two sparse paths have different fingerprints when every padding bit is included. Both dense schedules produced the same full-buffer fingerprint for a given sparse path. The verifier always compares every in-range prime flag to classical Eratosthenes.

## Verification and trade-offs

| Property | Original Astra | Astra 2 |
|---|---:|---:|
| Instruction bytes | 1,166 | 1,332 |
| Wheel arithmetic tables | 136 B | 264 B |
| Total kernel | 1,302 B | 1,596 B |
| Private scratch | 20,096 B | 20,096 B |
| Output at one million | 33,335 B | 33,335 B |
| Standalone Windows file | 3,072 B | 3,072 B |

The new kernel uses 294 more bytes. Both single-pass executables fit the same PE section sizes. The standalone file and the Rust-hosted race contain identical kernel bytes. Only the race version contains the timer and worker code.

**The exhaustive Windows test passed at every supported limit, from 5 through 10,000,000.** For each of those 9,999,996 inputs the [checker](limits.c) compared every in-range flag with an independent sieve of Eratosthenes. It also checked the guards at both ends of the result and scratch buffers. The [coverage log](results/limits.jsonl) records each worker's first and last limit, step and count. The [report](report.py) verifies that these progressions cover the range without gaps or overlaps.

On each platform the [original C verifier](../primes/race.c) checked the new kernel on 9,368 passes with two fills and buffer canaries. [Additional tests](edges.c) covered 40,192 passes around transition points and 10,416 with inaccessible pages guarding output and scratch. The [Rust verifier](../prime-open/verify.rs) compared each Astra version and Rust to Eratosthenes at every integer for 523 limits from 5 to 10,000,000. At one million the count was 78,498, the largest prime was 999,983, and the sum was 37,550,402,023.

The [offline audit](audit.py) checks the listing against the bytes, direct branches and calls, phase bounds, wheel arithmetic and the standalone program. The linked and standalone Astra 2 kernels have SHA-256 `3a4fe6c51e2d0f5c7b6f0870ce68acbb5803fbb2fd0272fe0af451c3b3541573`.

These results describe one Ryzen 7 8700F and a primary limit of one million. The controls measure changes in marking strategy. The Rust comparison also includes differences in implementation and generated code. No run was submitted to PrimeView.
