# Astra 3 and the compiler

Generated from the [qualifier](results/screen.json), [Windows races](results/windows.jsonl), [cycle checks](results/cycles.jsonl) and [exhaustive check](results/limits.jsonl). See the [full account](../../docs/astra-prime-sieve.md) and [procedure](README.md).

## 8 workers on the Rust clock

All twelve five-second rounds. Changes use paired rates relative to each opponent. The range gives all individual changes. Counts are the timer's reported passes.

| Build | Low | Median | High | Median/s | Astra 3 lead | Range | Astra 3 wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| Astra 3 | 2,467,947 | 2,608,821.5 | 2,633,168 | 521,745.2 | - | - | - |
| Astra 3 in C, Clang | 2,419,031 | 2,567,914.0 | 2,597,618 | 513,563.9 | +1.73% | +0.33% to +3.74% | 12/12 |
| Astra 2 | 2,329,122 | 2,369,938.5 | 2,386,706 | 473,970.8 | +10.14% | +3.60% to +12.99% | 12/12 |
| Astra 1 | 1,809,618 | 1,819,428.0 | 1,832,506 | 363,875.4 | +43.47% | +35.18% to +45.23% | 12/12 |
| CokieMiner, tuned Rust | 1,360,575 | 1,414,482.5 | 1,447,092 | 282,887.8 | +82.47% | +79.54% to +93.48% | 12/12 |
| msubra, tuned Clang | 1,046,671 | 1,121,322.0 | 1,142,079 | 224,257.5 | +131.76% | +127.49% to +136.15% | 12/12 |

| Round | Astra 3 | Astra 3 in C, Clang | Astra 2 | Astra 1 | CokieMiner, tuned Rust | msubra, tuned Clang | Paired lead vs matched C |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,632,414 | 2,537,547 | 2,371,511 | 1,832,506 | 1,360,575 | 1,140,092 | +3.74% |
| 2 | 2,633,168 | 2,597,618 | 2,330,454 | 1,822,076 | 1,441,656 | 1,115,036 | +1.37% |
| 3 | 2,619,234 | 2,576,025 | 2,377,314 | 1,814,987 | 1,436,777 | 1,123,751 | +1.68% |
| 4 | 2,583,660 | 2,575,056 | 2,386,706 | 1,825,200 | 1,406,623 | 1,116,526 | +0.33% |
| 5 | 2,628,063 | 2,572,209 | 2,368,366 | 1,809,618 | 1,443,885 | 1,132,198 | +2.17% |
| 6 | 2,609,606 | 2,556,187 | 2,372,238 | 1,815,244 | 1,443,166 | 1,130,463 | +2.09% |
| 7 | 2,598,173 | 2,563,619 | 2,329,122 | 1,819,043 | 1,447,092 | 1,142,079 | +1.35% |
| 8 | 2,604,351 | 2,558,608 | 2,365,238 | 1,819,618 | 1,376,310 | 1,118,662 | +1.79% |
| 9 | 2,467,947 | 2,419,031 | 2,382,173 | 1,825,661 | 1,369,688 | 1,046,671 | +2.02% |
| 10 | 2,608,037 | 2,585,551 | 2,373,435 | 1,820,059 | 1,419,137 | 1,134,688 | +0.87% |
| 11 | 2,632,264 | 2,576,204 | 2,353,991 | 1,819,238 | 1,399,587 | 1,118,893 | +2.18% |
| 12 | 2,536,041 | 2,495,801 | 2,330,275 | 1,814,483 | 1,409,828 | 1,101,918 | +1.61% |

## 1 worker on the Rust clock

All twelve five-second rounds. Changes use paired rates relative to each opponent. The range gives all individual changes. Counts are the timer's reported passes.

| Build | Low | Median | High | Median/s | Astra 3 lead | Range | Astra 3 wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| Astra 3 | 360,203 | 369,468.0 | 372,252 | 73,893.5 | - | - | - |
| Astra 3 in C, Clang | 312,974 | 361,800.0 | 365,868 | 72,359.9 | +1.92% | -0.80% to +18.54% | 10/12 |

| Round | Astra 3 | Astra 3 in C, Clang | Paired lead vs matched C |
|---:|---:|---:|---:|
| 1 | 368,201 | 361,984 | +1.72% |
| 2 | 371,012 | 312,974 | +18.54% |
| 3 | 367,292 | 363,588 | +1.02% |
| 4 | 363,781 | 354,894 | +2.50% |
| 5 | 360,203 | 363,125 | -0.80% |
| 6 | 368,722 | 361,580 | +1.98% |
| 7 | 370,636 | 363,834 | +1.87% |
| 8 | 371,646 | 360,996 | +2.95% |
| 9 | 372,252 | 357,043 | +4.26% |
| 10 | 370,214 | 365,868 | +1.19% |
| 11 | 364,509 | 364,960 | -0.12% |
| 12 | 372,050 | 361,616 | +2.89% |

## Independent C clock on CPU 8

Twelve five-second rounds at one million. Six one-second rounds at each other limit. Each launch includes a separate 200 ms warm-up. Cycle change is relative to the named C build. Negative values mean Astra used fewer Windows thread cycles per pass.

| Limit | Build | Median/s | Cycles/pass | Astra 3 lead | Cycle change | Astra 3 wins |
|---:|---|---:|---:|---:|---:|---:|
| 1,000,000 | Astra 3 | 71,667.5 | 56,809 | - | - | - |
| 1,000,000 | Astra 3 in C, Clang | 70,833.7 | 57,452 | +1.12% | -1.06% | 10/12 |
| 1,000,000 | Astra 3 in C, size | 68,477.8 | 59,416 | +4.58% | -4.40% | 11/12 |
| 100,000 | Astra 3 | 444,060.6 | 9,165 | - | - | - |
| 100,000 | Astra 3 in C, Clang | 446,297.3 | 9,119 | -1.00% | +0.99% | 2/6 |
| 100,000 | Astra 3 in C, size | 388,463.6 | 10,476 | +14.02% | -12.29% | 6/6 |
| 10,000,000 | Astra 3 | 4,793.7 | 849,092 | - | - | - |
| 10,000,000 | Astra 3 in C, Clang | 4,783.4 | 850,584 | +0.24% | -0.24% | 4/6 |
| 10,000,000 | Astra 3 in C, size | 4,726.2 | 860,875 | +1.29% | -1.22% | 5/6 |

## Clang qualification

Five half-second runs per setting on CPU 6, excluded from the races. All use `-std=c11 -march=native` with warnings enabled. The first row qualified for speed. The smallest code qualified for the size check.

| Additional options | Code B | Constants B | Median/s |
|---|---:|---:|---:|
| `-O3 -mllvm -unroll-threshold=50` | 4,814 | 996 | 72,410.5 |
| `-O3` | 5,803 | 1,112 | 72,214.6 |
| `-O3 -mllvm -unroll-threshold=600` | 5,803 | 1,112 | 72,209.1 |
| `-O3 -mprefer-vector-width=256` | 5,867 | 1,112 | 71,952.1 |
| `-O2` | 4,545 | 996 | 71,911.0 |
| `-O3 -fno-unroll-loops` | 3,649 | 516 | 71,568.8 |
| `-O3 -fno-slp-vectorize` | 6,113 | 1,108 | 71,246.3 |
| `-O3 -fno-slp-vectorize -fno-unroll-loops` | 3,841 | 512 | 71,124.3 |
| `-O3 -fno-slp-vectorize -fno-unroll-loops -mllvm -x86-cmov-converter=false` | 3,873 | 512 | 69,987.5 |
| `-Os` | 2,684 | 420 | 69,407.0 |
| `-Oz` | 2,607 | 420 | 68,954.7 |
| `-O3 -fno-slp-vectorize -mllvm -x86-cmov-converter=false` | 6,161 | 1,108 | 68,069.8 |

The selected C object passed the reference comparison and guard-byte checks at every integer limit from 5 through 10,000,000 inclusive. The exhaustive run was untimed for scoring purposes.
