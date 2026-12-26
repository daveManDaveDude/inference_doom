# Prime sieve measurements

Generated from the raw runs by [report.py](report.py). The [benchmark guide](README.md) explains the builds and what each measurement includes.

## GCC on Ubuntu under WSL2

[Samples](linux/samples.csv) · [Flags, hashes and verification](linux/run.json)

AMD Ryzen 7 8700F 8-Core Processor · Linux 6.6.87.2-microsoft-standard-WSL2 x86_64 GNU/Linux · GCC 13.3.0

Logical CPU 6, 16 rounds of 5 s at one million. Each build passed 9,368 checks.

| Build | Code B | Constants B | Whole file B | Median passes | Passes/s | µs/pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra bytes | 1,166 | 136 | 22,592 | 245,312.5 | 49,062.4 | 20.382 |
| Upstream GCC | 5,445 | 104 | 26,760 | 166,114.5 | 33,222.8 | 30.100 |
| Upstream GCC, tuned flags | 6,344 | 104 | 26,760 | 188,226.0 | 37,645.2 | 26.564 |
| Astra schedule in C | 4,287 | 160 | 26,760 | 232,114.5 | 46,422.7 | 21.541 |

All timed runs at one million returned 78,498 primes and buffer fingerprint `4d69f9227639c155`.

### Astra relative to each control by round

| Control | Median throughput change | Full range | Faster rounds | Median time change |
| --- | ---: | ---: | ---: | ---: |
| Upstream GCC | +48.00% | +42.02% to +60.44% | 16/16 | -32.43% |
| Upstream GCC, tuned flags | +30.47% | +23.28% to +41.41% | 16/16 | -23.35% |
| Astra schedule in C | +4.98% | +1.11% to +8.91% | 16/16 | -4.75% |

### Other limits

Median passes per second across four one-second rounds per limit.

| Build | 100,000 | 10,000,000 |
| --- | ---: | ---: |
| Astra bytes | 370,128.2 | 2,517.6 |
| Upstream GCC | 221,497.3 | 1,658.5 |
| Upstream GCC, tuned flags | 252,695.4 | 1,772.6 |
| Astra schedule in C | 283,457.4 | 2,507.7 |

## Clang on Windows

[Samples](windows/samples.csv) · [Flags, hashes and verification](windows/run.json)

AMD Ryzen 7 8700F 8-Core Processor · Windows build 26300 · clang version 22.1.3

Logical CPU 6, 16 rounds of 5 s at one million. Each build passed 9,368 checks.

| Build | Code B | Constants B | Whole file B | Median passes | Passes/s | µs/pass | Thread cycles/pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra bytes | 1,166 | 136 | 163,328 | 245,788.5 | 49,157.6 | 20.343 | 82,844 |
| Upstream Clang | 6,671 | 110 | 168,448 | 184,008.0 | 36,801.4 | 27.173 | 110,686 |
| Upstream Clang, 256-bit preference | 7,055 | 110 | 168,960 | 189,246.5 | 37,849.2 | 26.421 | 107,614 |
| Astra schedule in C | 3,805 | 148 | 165,888 | 243,044.0 | 48,608.7 | 20.572 | 83,793 |

All timed runs at one million returned 78,498 primes and buffer fingerprint `4d69f9227639c155`.

### Astra relative to each control by round

| Control | Median throughput change | Full range | Faster rounds | Median time change | Median thread cycle change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upstream Clang | +33.79% | +23.20% to +39.31% | 16/16 | -25.26% | -25.22% |
| Upstream Clang, 256-bit preference | +29.90% | +20.06% to +32.29% | 16/16 | -23.02% | -22.84% |
| Astra schedule in C | +0.70% | -4.77% to +4.25% | 11/16 | -0.69% | -0.64% |

### Other limits

Median passes per second across four one-second rounds per limit.

| Build | 100,000 | 10,000,000 |
| --- | ---: | ---: |
| Astra bytes | 377,378.7 | 2,558.2 |
| Upstream Clang | 258,492.9 | 1,738.2 |
| Upstream Clang, 256-bit preference | 254,150.4 | 1,777.3 |
| Astra schedule in C | 357,686.1 | 2,555.1 |

## Separate Windows repeat

A clean build from the pinned source produced identical executable hashes. This repeat used a different order and processor. The two runs are reported separately.

[Samples](repeat/samples.csv) · [Build and order](repeat/run.json)

AMD Ryzen 7 8700F 8-Core Processor · Windows build 26300 · clang version 22.1.3

Logical CPU 8, 8 rounds of 5 s at one million. Each build passed 9,368 checks.

| Build | Code B | Constants B | Whole file B | Median passes | Passes/s | µs/pass | Thread cycles/pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra bytes | 1,166 | 136 | 163,328 | 244,008.5 | 48,801.6 | 20.491 | 83,435 |
| Upstream Clang | 6,671 | 110 | 168,448 | 182,000.0 | 36,399.9 | 27.473 | 111,818 |
| Upstream Clang, 256-bit preference | 7,055 | 110 | 168,960 | 187,388.0 | 37,477.5 | 26.683 | 108,571 |
| Astra schedule in C | 3,805 | 148 | 165,888 | 242,479.5 | 48,495.8 | 20.620 | 83,930 |

All timed runs at one million returned 78,498 primes and buffer fingerprint `4d69f9227639c155`.

### Astra relative to each control by round

| Control | Median throughput change | Full range | Faster rounds | Median time change | Median thread cycle change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upstream Clang | +34.51% | +32.42% to +35.72% | 8/8 | -25.66% | -25.64% |
| Upstream Clang, 256-bit preference | +29.85% | +29.15% to +31.80% | 8/8 | -22.99% | -23.00% |
| Astra schedule in C | +0.55% | -1.24% to +1.81% | 7/8 | -0.55% | -0.55% |

## Qualifier

One run per entry with its own timer, sorted by measured passes per second. See [screen.json](screen.json) for flags, source paths and program output.

| Build | Upstream label | Passes | Seconds | Passes/s |
| --- | --- | ---: | ---: | ---: |
| c2-wheel | `msubra_8of30_extend` | 164,173 | 5.00326 | 32,813.2 |
| c5-extend | `rogiervandam_extend` | 126,702 | 5.000024 | 25,340.3 |
| cpp5 | `davepl_array_optimized` | 88,566 | 5.00288 | 17,703.0 |
| c2-5760of30030_only_write_read_bits | `danielspaangberg_5760of30030_owrb` | 65,125 | 5.000061 | 13,024.8 |
| c2-480of2310_only_write_read_bits | `danielspaangberg_480of2310_owrb` | 54,846 | 5.000086 | 10,969.0 |
| c3-primes_words | `fvbakel_Cwords` | 51,447 | 5.000012 | 10,289.4 |
| c2-48of210_only_write_read_bits | `danielspaangberg_48of210_owrb` | 44,083 | 5.000079 | 8,816.5 |
| c1 | `mckoss-c830` | 41,698 | 5.0 | 8,339.6 |
| cpp4-WHEEL | `BlackMark-5760of30030-os-hs-inv_bits<u32>-gcc` | 39,989 | 5 | 7,997.8 |
| cpp4-WHEEL | `BlackMark-5760of30030-os-hs-maskedbits<u32>-gcc` | 39,700 | 5.00001 | 7,940.0 |
| cpp4-WHEEL | `BlackMark-5760of30030-os-hs-inv_vec<u8>-gcc` | 35,098 | 5.00014 | 7,019.4 |
| c2-8of30_only_write_read_bits | `danielspaangberg_8of30_owrb` | 32,473 | 5.000083 | 6,494.5 |
| c2-48of210 | `danielspaangberg_48of210` | 32,180 | 5.000092 | 6,435.9 |
| c4 | `merriam` | 31,208 | 5.0 | 6,241.6 |
| c3-primes_striped-block | `fvbakel_Cstriped-block` | 29,033 | 5.000152 | 5,806.4 |
| c5-base | `rogiervandam_other` | 28,928 | 5.000018 | 5,785.6 |
| c2-8of30 | `danielspaangberg_8of30` | 26,685 | 5.000090 | 5,336.9 |
| cpp4-BASE | `BlackMark-1of2-bs-hs-vec<u8>-gcc` | 21,587 | 5.00008 | 4,317.3 |
| cpp4-BASE | `BlackMark-1of2-cs-hs-inv_arr<bool>-gcc` | 21,510 | 5.00006 | 4,301.9 |
| cpp1 | `davepl_pol` | 19,304 | 5.000039 | 3,860.8 |
| c2-1of2 | `danielspaangberg_1of2` | 16,939 | 5.000234 | 3,387.6 |
| cpp4-BASE | `BlackMark-1of2-cs-hs-inv_stridedbits<u8>-gcc` | 14,995 | 5.00028 | 2,998.8 |
| c5-classic8 | `rogiervandam_classic8bit` | 14,914 | 5.000250 | 2,982.7 |
| cpp2-array | `davepl_array` | 14,792 | 5.00025 | 2,958.3 |
| cpp2-mask | `davepl_mask` | 13,414 | 5.00033 | 2,682.6 |
| c5-classic64 | `rogiervandam_classic64bit` | 11,994 | 5.000062 | 2,398.8 |
