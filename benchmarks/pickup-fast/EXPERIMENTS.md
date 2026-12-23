# Which changes made a difference?

These experiments are separate from the [main comparison](RESULTS.md). Both use the same hardware, input bytes, timing engine and rejection limits. The two additional runs were designed after the main candidates had been chosen. Interpret the results as evidence about this machine and code layout. They have no effect on the primary estimates.

The percentages are median changes within a round, followed by two-sided order-statistic intervals with at least 95% nominal coverage. Negative means lower. See [measurement details](README.md#measurement).

## 1. Save registers later or move the return?

The four controlled copies share the first 36 bytes of packed XY arithmetic and comparison from the main candidate. All four fit in 422 bytes. Each preserves the release’s last 376 bytes from the Z check onwards, except for the literal displacement to the same sound routine. Padding on the close path keeps Z at offset 46. These diagnostic routines need nine relocations because they use two absolute player addresses. The playable variants use eight.

**Early** means PUSHAD and the player base load precede the distance calculation. **Deferred** moves both after a miss has already returned. **Jump** sends a miss to the release epilogue or its RET. **Fall through** uses JBE on a close object and puts the miss return immediately after the comparison branch.

The independent run scheduled 24 rounds. It retained 384 windows and rejected 11 attempts. The number of missing windows was 0. [Raw readings](mechanism.csv) · [Medians](mechanism_summary.csv) · [Paired differences](mechanism_paired.csv)

### Recorded calls

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original scalar | 422 | 13 | 24 | 10.903 | 2.686 | 30.242 | 108.802 |
| Early, jump | 422 | 13 | 24 | 10.452 | 2.554 | 29.180 | 103.116 |
| Early, fall through | 422 | 13 | 24 | 10.451 | 2.556 | 29.147 | 103.947 |
| Deferred, jump | 422 | 10 | 24 | 5.616 | 1.375 | 15.148 | 57.467 |
| Deferred, fall through | 422 | 10 | 24 | 5.428 | 1.329 | 14.921 | 55.702 |
| Final 421-byte copy | 421 | 10 | 24 | 5.432 | 1.328 | 15.001 | 55.844 |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 5.656 | 1.385 | 16.975 | 58.119 |
| Empty driver | — | 1 | 24 | 5.214 | 1.275 | 10.969 | 50.593 |

| Change | Pairs | Thread cycles | Elapsed time | Core energy |
| --- | ---: | ---: | ---: | ---: |
| Packed XY, keep early save and jump | 24 | -4.06% [-4.69, -3.71] | -4.34% [-5.26, -4.02] | -3.40% [-4.02, -2.51] |
| Defer saves, keep jump | 24 | -46.24% [-46.56, -46.10] | -46.05% [-46.56, -45.09] | -48.20% [-48.77, -47.51] |
| Defer saves, keep fall-through exit | 24 | -48.07% [-48.32, -47.97] | -48.03% [-48.16, -47.84] | -49.15% [-49.39, -48.26] |
| Fall through, keep early saves | 24 | +0.13% [-0.69, +0.45] | +0.07% [-0.83, +1.24] | -0.07% [-1.10, +0.95] |
| Fall through, keep deferred saves | 24 | -3.40% [-3.53, -3.19] | -3.51% [-3.96, -3.26] | -1.93% [-2.84, -0.55] |
| Finish optimising the close path | 24 | +0.03% [-0.22, +0.30] | -0.20% [-1.38, +0.11] | +1.23% [-0.05, +1.61] |

### Repeat the 205 misses

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original scalar | 422 | 13 | 24 | 9.168 | 2.242 | 25.613 | 84.846 |
| Early, jump | 422 | 13 | 24 | 8.724 | 2.132 | 24.438 | 80.646 |
| Early, fall through | 422 | 13 | 24 | 8.742 | 2.137 | 24.497 | 81.444 |
| Deferred, jump | 422 | 10 | 24 | 4.150 | 1.014 | 10.560 | 38.285 |
| Deferred, fall through | 422 | 10 | 24 | 4.147 | 1.014 | 10.615 | 38.385 |
| Final 421-byte copy | 421 | 10 | 24 | 4.147 | 1.013 | 10.802 | 38.325 |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 4.172 | 1.019 | 12.272 | 38.782 |
| Empty driver | — | 1 | 24 | 4.135 | 1.012 | 7.476 | 35.730 |

| Change | Pairs | Thread cycles | Elapsed time | Core energy |
| --- | ---: | ---: | ---: | ---: |
| Packed XY, keep early save and jump | 24 | -4.82% [-5.20, -4.54] | -5.15% [-5.98, -4.74] | -4.65% [-5.48, -3.84] |
| Defer saves, keep jump | 24 | -52.41% [-52.51, -52.37] | -52.44% [-52.51, -52.30] | -56.87% [-57.25, -56.01] |
| Defer saves, keep fall-through exit | 24 | -52.56% [-52.91, -52.40] | -52.47% [-53.42, -52.31] | -56.70% [-56.92, -56.53] |
| Fall through, keep early saves | 24 | +0.30% [-0.10, +0.89] | +0.45% [-0.10, +1.43] | +0.51% [-0.09, +1.50] |
| Fall through, keep deferred saves | 24 | -0.16% [-0.37, +0.10] | -0.09% [-0.63, +0.41] | +0.37% [-0.62, +1.19] |
| Finish optimising the close path | 24 | +0.07% [-0.29, +0.27] | +0.07% [-0.36, +0.45] | +1.79% [+0.66, +3.18] |

With the fall-through exit held fixed, moving the saves changed the median paired thread-cycle count by -48.1% and core energy by -49.1%. This contrast includes the base load and the matching restore. The short-branch encoding and addresses also shift when instructions move. The full replay has very few close objects, so its timing is insensitive to much of the item logic.

## 2. Can three bytes improve successful pickups?

This study uses the 419-byte SSE2 candidate as a baseline. Its timer write uses PUSH 88 and POP to memory. The direct store writes 88 to the same field with one seven-byte instruction. The baseline counts the item using BT and ADC. The conditional version tests bit 4 and increments only when it is set. Both preserve the message, audio and object update order. The table also includes a version with the conditional increment and the 421-byte candidate’s shuffle.

The independent run scheduled 24 rounds. It retained 960 windows and rejected 45 attempts. The number of missing windows was 0. [Raw readings](collect.csv) · [Medians](collect_summary.csv) · [Paired differences](collect_paired.csv)

### 157 actual collections

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 61.533 | 15.053 | 182.062 | 572.319 |
| GCC -Oz (ESI) | 672 | 10 | 24 | 59.350 | 14.551 | 180.490 | 562.476 |
| Main 421 | 421 | 10 | 24 | 58.506 | 14.350 | 179.005 | 552.044 |
| Main 419 | 419 | 9 | 24 | 58.470 | 14.325 | 179.240 | 554.402 |
| Direct timer store | 421 | 9 | 24 | 57.813 | 14.134 | 177.470 | 546.068 |
| Conditional count | 420 | 9 | 24 | 57.816 | 14.130 | 177.685 | 549.861 |
| Both changes | 422 | 9 | 24 | 57.257 | 14.054 | 176.069 | 545.428 |
| Main 421 + conditional count | 422 | 10 | 24 | 57.946 | 14.161 | 177.825 | 547.848 |

| Change | Pairs | Thread cycles | Elapsed time | Core energy |
| --- | ---: | ---: | ---: | ---: |
| Direct timer vs main 419 | 24 | -1.13% [-1.35, -0.83] | -1.14% [-1.81, -0.87] | -1.14% [-2.08, -0.25] |
| Conditional count vs main 419 | 24 | -1.37% [-1.49, -1.00] | -1.44% [-1.80, -1.16] | -1.22% [-2.15, -0.21] |
| Both changes vs main 419 | 24 | -2.13% [-2.37, -1.97] | -2.12% [-3.15, -0.62] | -2.19% [-2.45, -1.47] |
| Both changes vs GCC -O3 | 24 | -6.85% [-7.23, -6.65] | -6.76% [-6.99, -5.52] | -3.45% [-4.60, -2.64] |
| Both changes vs GCC -Oz | 24 | -3.47% [-3.85, -3.22] | -3.31% [-3.60, -2.56] | -2.49% [-3.59, -1.72] |
| Conditional count vs main 421 | 24 | -0.99% [-1.34, -0.74] | -1.20% [-2.83, -0.86] | -0.68% [-2.25, -0.09] |

### Full recording

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 5.641 | 1.381 | 16.978 | 57.682 |
| GCC -Oz (ESI) | 672 | 10 | 24 | 7.040 | 1.722 | 18.498 | 69.454 |
| Main 421 | 421 | 10 | 24 | 5.440 | 1.333 | 15.023 | 55.604 |
| Main 419 | 419 | 9 | 24 | 5.426 | 1.329 | 15.225 | 55.593 |
| Direct timer store | 421 | 9 | 24 | 5.431 | 1.330 | 15.206 | 55.552 |
| Conditional count | 420 | 9 | 24 | 5.432 | 1.329 | 15.241 | 55.469 |
| Both changes | 422 | 9 | 24 | 5.438 | 1.330 | 15.232 | 55.688 |
| Main 421 + conditional count | 422 | 10 | 24 | 5.437 | 1.332 | 14.987 | 55.638 |

| Change | Pairs | Thread cycles | Elapsed time | Core energy |
| --- | ---: | ---: | ---: | ---: |
| Direct timer vs main 419 | 24 | +0.12% [-0.24, +0.40] | +0.16% [-0.63, +0.87] | -0.08% [-0.84, +0.30] |
| Conditional count vs main 419 | 24 | +0.02% [-0.27, +0.29] | -0.10% [-1.78, +0.30] | -0.10% [-1.04, +0.64] |
| Both changes vs main 419 | 24 | +0.34% [+0.09, +0.71] | +0.32% [-1.35, +0.70] | +0.22% [-0.49, +1.08] |
| Both changes vs GCC -O3 | 24 | -3.57% [-3.76, -3.36] | -3.68% [-3.92, -3.42] | -10.29% [-10.72, -9.08] |
| Both changes vs GCC -Oz | 24 | -22.77% [-22.93, -22.56] | -22.82% [-23.05, -22.38] | -17.60% [-18.45, -16.62] |
| Conditional count vs main 421 | 24 | -0.10% [-0.33, +0.25] | -0.13% [-0.39, +0.52] | -0.47% [-1.41, +0.58] |

### All 25 types

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 40.095 | 9.805 | 117.684 | 369.514 |
| GCC -Oz (ESI) | 672 | 10 | 24 | 46.391 | 11.353 | 123.688 | 429.098 |
| Main 421 | 421 | 10 | 24 | 37.037 | 9.059 | 111.955 | 349.318 |
| Main 419 | 419 | 9 | 24 | 36.529 | 8.951 | 103.638 | 345.923 |
| Direct timer store | 421 | 9 | 24 | 36.254 | 8.860 | 103.392 | 339.607 |
| Conditional count | 420 | 9 | 24 | 36.813 | 9.005 | 106.166 | 345.849 |
| Both changes | 422 | 9 | 24 | 36.430 | 8.942 | 106.521 | 342.856 |
| Main 421 + conditional count | 422 | 10 | 24 | 36.833 | 9.100 | 106.805 | 348.595 |

| Change | Pairs | Thread cycles | Elapsed time | Core energy |
| --- | ---: | ---: | ---: | ---: |
| Direct timer vs main 419 | 24 | -0.77% [-1.00, +0.00] | -0.87% [-2.23, +0.04] | -0.16% [-1.29, +1.89] |
| Conditional count vs main 419 | 24 | +0.52% [+0.14, +0.90] | +0.48% [-0.31, +0.99] | +2.30% [+1.32, +3.47] |
| Both changes vs main 419 | 24 | -0.22% [-0.94, +0.12] | -0.16% [-2.09, +1.03] | +2.98% [+0.63, +4.89] |
| Both changes vs GCC -O3 | 24 | -9.03% [-9.47, -8.81] | -9.38% [-10.35, -7.72] | -9.16% [-11.50, -7.40] |
| Both changes vs GCC -Oz | 24 | -21.66% [-22.41, -21.24] | -21.58% [-22.68, -20.82] | -13.25% [-17.15, -11.70] |
| Conditional count vs main 421 | 24 | -0.45% [-0.79, +0.09] | -0.19% [-0.74, +0.40] | -4.78% [-5.60, -3.56] |

### Within XY reach

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 53.220 | 13.013 | 161.023 | 502.658 |
| GCC -Oz (ESI) | 672 | 10 | 24 | 49.739 | 12.157 | 156.153 | 471.269 |
| Main 421 | 421 | 10 | 24 | 49.078 | 11.995 | 153.223 | 464.831 |
| Main 419 | 419 | 9 | 24 | 48.917 | 12.088 | 153.231 | 466.127 |
| Direct timer store | 421 | 9 | 24 | 48.715 | 11.903 | 151.982 | 462.201 |
| Conditional count | 420 | 9 | 24 | 48.627 | 11.883 | 151.992 | 460.357 |
| Both changes | 422 | 9 | 24 | 48.545 | 11.867 | 151.146 | 459.230 |
| Main 421 + conditional count | 422 | 10 | 24 | 48.779 | 11.934 | 151.569 | 459.528 |

### Repeated misses

| Method | Bytes | Miss insns | Windows | Thread cycles | ns | Core nJ | Package nJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GCC -O3 (ESI) | 1302 | 10 | 24 | 4.163 | 1.017 | 12.144 | 38.633 |
| GCC -Oz (ESI) | 672 | 10 | 24 | 4.970 | 1.216 | 14.118 | 45.415 |
| Main 421 | 421 | 10 | 24 | 4.150 | 1.016 | 10.898 | 38.572 |
| Main 419 | 419 | 9 | 24 | 4.149 | 1.017 | 11.155 | 38.285 |
| Direct timer store | 421 | 9 | 24 | 4.156 | 1.017 | 11.209 | 38.734 |
| Conditional count | 420 | 9 | 24 | 4.147 | 1.013 | 11.181 | 38.217 |
| Both changes | 422 | 9 | 24 | 4.149 | 1.017 | 11.175 | 38.358 |
| Main 421 + conditional count | 422 | 10 | 24 | 4.151 | 1.016 | 10.734 | 38.317 |

For actual collections, using both changes instead of the 419-byte baseline gave the following results. Thread cycles decreased and measured core energy decreased. Every row includes the same input restoration and driver overhead. The primary and exploratory samples remain separate.

The [literal copies](mechanism.hex), [test driver](mechanism.c) and [reproduction script](controls.py) accompany the [snapshot tests](mechanism_validation.log), [single-step counts](mechanism_trace.log) and [disassembly audit](mechanism_audit.log). All eight additional controls matched the original [32,014-frame state, audio and pixel hashes](mechanism_pixels.json) in the comparison harness. The fourth playable copy uses both changes and has a [fresh comparison against all eight compiler builds](FOLLOWUP.md).
