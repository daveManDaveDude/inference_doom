# How Astra broke three million prime sieves in five seconds

*26 December 2026 · Dave Plummer’s Software Drag Race, run locally on an AMD Ryzen 7 8700F*

[Illustrated report (PDF)](../output/pdf/astra-prime-sieve.pdf) · [Every round](../benchmarks/prime-four/RESULTS.md) · [Reproduce the race](../benchmarks/prime-four/README.md) · [Instruction listings](../benchmarks/prime-four/METHOD.md)

**Astra 4 finished 3,007,353 complete sieves in 5.0001746 seconds.** The timer checks after each pass, so each of the eight workers could finish one pass late. Take away all eight and **at least 3,007,345** were inside five seconds. Each pass started afresh and found all 78,498 primes through one million.

We got there by reading the machine code Clang produced for Astra 3. Then we gave Clang the new design and found a way to speed up its own version by **12.83%** with one change to a C subscript.

**Four of twelve scored runs cleared three million.** The median was 2,994,932.5 passes. The quickest development run reached 3,043,489 with the same sieve instructions. We kept the [pilots](../benchmarks/prime-four/results/pilots.json) separate from the balanced competition.

## The new race

All six ran alone on the same eight physical cores under Windows 11. Each took twelve five-second turns after an excluded one-second warm-up. We rotated the order so each ran twice in each position. We reused both Astra 3 executables from our previous compiler comparison.

| Build | Median passes in 5 s | Best passes | Median passes/s | Astra 4 lead | Astra 4 wins |
|---|---:|---:|---:|---:|---:|
| **Astra 4, hand-coded** | **2,994,932.5** | **3,007,353** | **598,965** | — | — |
| Astra 4 in C, wider index | 2,851,860 | 2,907,773 | 570,352 | +4.65% | 12/12 |
| Astra 3, hand-coded | 2,605,838.5 | 2,626,373 | 521,148 | +15.01% | 12/12 |
| Astra 3 in C | 2,565,323.5 | 2,588,195 | 513,047 | +16.61% | 12/12 |
| Astra 4 in C, first version | 2,533,677.5 | 2,556,370 | 506,716 | +18.34% | 12/12 |
| Astra 4 in C, smallest build | 2,416,079.5 | 2,440,430 | 483,199 | +24.18% | 12/12 |

*Clang 22.1.3 compiled all four C entries. Each lead is the median of the twelve round-by-round percentage differences in passes per elapsed second. A ratio of the displayed medians answers a slightly different question.*

The comparison we care most about is the second row. Astra 4 led the fastest C build by **4.65%** in the median paired round, with individual leads from 2.43% to 6.73%. With one worker the lead was 3.93%, with eleven wins in twelve. Sixteen workers took Astra 4 down to 517,081 passes/s. Eight physical cores gave the best performance of the three settings.

## Reading Clang’s instructions

Our previous Clang winner used `-O3 -march=native -mllvm -unroll-threshold=50`. At [offsets 0x791 to 0x7f7](../benchmarks/prime-four/clang3.disasm.txt) we found three instructions worth borrowing. They move four positions around their repeating patterns together.

```asm
vpaddd   xmm2, xmm2, xmm1     ; advance the positions
vpsubd   xmm5, xmm2, xmm3     ; try subtracting each period
vpminud  xmm2, xmm2, xmm5     ; keep the smaller unsigned result
```

If the position is still inside the pattern, subtracting its length wraps to a large unsigned number. The minimum keeps the original position. If the position has gone past the end, the same instruction keeps the wrapped position. Clang also combined three inputs with a single `VPTERNLOGQ`.

Copying that idea into our existing four-pattern loop barely moved the result. Then we realised that all eight positions would fit in one register if we used 16 bits for each. [Astra 4](../benchmarks/prime-four/astra.hex) uses `VPADDW`, `VPSUBW` and `VPMINUW`. It reads 32 bytes at a time and combines eight paired patterns in one sweep. Four sweeps became two.

There was another saving in how we built each pattern. If a number is divisible by either of the two primes, reflecting it around a full period gives another multiple. Astra fills the front half and reverses the order of the bytes and the bits in each byte to fill the other half. Every pass builds its own patterns.

### Two large factors for one multiplication

The largest gain came later in the sieve. Suppose our next two prime factors are 151 and 157. Their gap is six. For the multiplier 181 we have

```text
151 × 181 = 27,331
157 × 181 = 27,331 + 6 × 181 = 28,417
```

The real loop applies that identity to the column of a 30-number wheel. It calculates the two starting positions separately. Once it knows the first column product, the x86 address calculation supplies the second. A short extra loop handles any multipliers that only fit under the limit for the smaller factor.

At one million, **130 of the 133 remaining factors formed 65 pairs**. The [independent audit](../benchmarks/prime-four/audit4.py) counted **17,146 column multiplications**, down from 33,153 in Astra 3. Both schedules cover the same 32,090 required products. The new one actually writes 133 more marks, including harmless repeats. It saves time calculating where to put them.

### The lesson went both ways

We wrote [the same schedule in C](../benchmarks/prime-four/matched4.c), including the vector operations. Sixteen Clang settings competed in a separate screen. The fastest used `-O3 -march=native -fno-slp-vectorize`. Its [paired loop](../benchmarks/prime-four/clang4.disasm.txt) still used two multiplications. We changed the width of a single term and kept the winning flags.

```diff
- y[first + gap*c] |= n;
+ y[first + (size_t)gap*c] |= n;
```

Both versions address the same byte for every supported limit. With the wider expression, [Clang used an address calculation](../benchmarks/prime-four/index4.disasm.txt) for the second mark. The wider version beat the original in all twelve rounds and cut Astra’s paired lead from **18.34% to 4.65%**. That is how much the choice of C expression mattered here.

We checked the gains on logical CPU 8 with a separate C timer. In twelve one-second rounds, Astra 4 was **9.13% faster** than a version that handled one factor at a time. Keeping the pairs and using a second multiply from memory gave Astra 4 a 19.22% lead over that version. Splitting the two sweeps into separate loops helped by just 0.90%. The [control builds](../benchmarks/prime-four/RESULTS.md#one-change-at-a-time) kept the hand-written loops at the same addresses.

On that clock Astra 4 led the wider-index C build by **4.19%**. The medians were 48,519 and 50,494 Windows thread cycles per pass respectively, including the driver.

The price of the new record was space. Astra 4 has **12,065 instruction bytes** and 478 bytes of tables. The fast wider-index C build has 30,313 code bytes. The smallest new C build needs only 7,028 code bytes, and Astra 3 used 2,142. Private scratch grew from 20,096 to 33,984 bytes per worker. The output stayed at 33,335 bytes. The [one-pass Windows program](../benchmarks/prime-four/standalone4.py) grew from 4,096 to 14,336 bytes.

[The full results](../benchmarks/prime-four/RESULTS.md) include the separate C timer, the changes tested one at a time, all sixteen compiler settings and the results on one and sixteen workers.

## How we got to Astra 3

We were 3,598 passes short. Astra 2 had just rebuilt the prime sieve **2,396,402 times in five seconds**. We wanted 2.4 million. The next version cleared 2.5 million on its *slowest* attempt in the original twelve-round challenge.

That answered the racing question. It left a harder one. How much of the speed came from choosing the x86 instructions by hand? We translated the record algorithm back into C, gave Clang twelve ways to compile it and raced the winner against the original bytes.

**Astra 3 won all twelve eight-core rounds against its C counterpart.** The median lead was **1.73%** in completed sieves per second. Its 2,142 instruction bytes took **55.5% less space** than the fastest qualifying Clang build. Against the tuned Rust entry, Astra’s speed advantage was **82.47%**. That larger figure includes the different algorithms, memory layouts and code generation.

### The earlier six-way race

A pass starts from scratch and finds every prime through **1,000,000**. There are **78,498**. The highest is **999,983**, and their sum is **37,550,402,023**. The score counts complete sieves, so a million passes means a million separate searches.

We ran each program alone under Windows 11. Eight workers shared a mask with one logical processor from each physical core. All six used [CokieMiner’s Rust timing and worker loop](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/race.rs). We gave each build a one-second warm-up and twelve five-second turns. Every build occupied every running position twice. The programs were the same verified Astra and Rust executables used earlier, plus two C kernels linked to that clock for this report.

**What did Astra write by hand?** The kernel is the part that actually builds the sieve. We wrote its x86-64 instructions directly as hexadecimal bytes. The build tools put those bytes into an executable alongside compiler-generated code for timing, worker threads and validation. We checked the linked bytes against the originals.

| Program | Median passes in 5 s | Best passes | Median passes/s | Astra 3 lead | Astra 3 wins |
|---|---:|---:|---:|---:|---:|
| **Astra 3, hand-coded** | **2,608,821.5** | **2,633,168** | **521,745** | — | — |
| Astra 3 algorithm in C, Clang | 2,567,914 | 2,597,618 | 513,564 | +1.73% | 12/12 |
| Astra 2 | 2,369,938.5 | 2,386,706 | 473,971 | +10.14% | 12/12 |
| Astra 1 | 1,819,428 | 1,832,506 | 363,875 | +43.47% | 12/12 |
| CokieMiner, tuned Rust | 1,414,482.5 | 1,447,092 | 282,888 | +82.47% | 12/12 |
| msubra, tuned Clang | 1,121,322 | 1,142,079 | 224,257 | +131.76% | 12/12 |

*The counts are actual timer reports. Rates use each run’s elapsed seconds. For a lead, we divide Astra 3’s rate by its opponent’s in each round, subtract one and take the median. That differs slightly from dividing the two displayed medians. All scored results stay in the table.*

The timer checks the clock after every pass. Each worker’s final pass can cross the line a little late. The best scored run reported **2,633,168** in **5.0001966 seconds**. Even subtracting all eight final passes leaves **at least 2,633,160 inside five seconds**. The slowest Astra 3 run in this series still had at least 2,467,939 inside the deadline. The C port also cleared 2.4 million in every round.

## How we picked the opposition

[Dave Plummer’s challenge](https://www.youtube.com/watch?v=D3h62rgewZM) gave us a repeatable job. We used [one revision of Primes](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d) throughout. Two searches gave us two opponents.

**C and C++.** On Ubuntu 24.04 under WSL2, 22 GCC and G++ builds from nine solution directories produced 26 single-worker results. Each entry ran once with its own timer. [msubra’s C wheel sieve](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2/sieve_8of30_msubra_extend.c) led with 164,173 passes in 5.00326 seconds. Rogier van Dam’s C entry recorded 126,702, and Dave’s optimised array led C++ with 88,566. That [qualifying heat](../benchmarks/primes/RESULTS.md#qualifier) chose the C code we would take apart.

**All languages.** We ranked [2,462 results in five PrimeView sessions](../benchmarks/prime-open/README.md#choosing-the-opposition) across a Threadripper, an EPYC and a Raspberry Pi. Among entries classified as faithful, CokieMiner’s Rust sieve led the one-worker field in all five. With all workers counted together, Rust led three sessions and msubra’s C led two. We ran both leaders on this PC. Astra has no official PrimeView ranking.

The fastest published loops overall raised an interesting question about what counts as a pass. On this machine [three precomputed entries](../benchmarks/prime-open/RESULTS.md#precomputed-entries) reported 440,970,720 iterations/s in D, 178,569,600 in C++ and 175,679,292 in Common Lisp. Their compilers or readers had already worked out the sieve before timing began. We recorded those numbers separately.

## Astra 1 and the first compiler test

Astra 1 kept msubra’s way of fitting 30 consecutive numbers into one byte. Handle 2, 3 and 5 separately and only eight positions remain possible primes. A set bit rules out one of them. For example, 49 is 30 + 19, so it occupies bit 5 in the second byte.

Astra changed how it crossed out composites. It computed eight starting positions together, used repeating patterns for small factors, then marked larger factors directly. We wrote the [instructions as literal bytes](../benchmarks/primes/astra.hex), then wrote [the revised schedule in C](../benchmarks/primes/tuned.c). That last step gave the compilers the same idea.

Each column below is a separate series on logical CPU 6. All four programs in a series used the same C driver, 16 five-second rounds per build and a separate 200 ms warm-up on every launch.

| Median passes/s at one million | GCC 13.3, WSL2 | Clang 22.1.3, Windows |
|---|---:|---:|
| msubra, original flags | 33,222.8 | 36,801.4 |
| msubra, tuned flags | 37,645.2 | 37,849.2 |
| Astra 1 algorithm in C | 46,422.7 | 48,608.7 |
| **Astra 1, hand-coded** | **49,062.4** | **49,157.6** |
| Lead over original flags | +48.00% | +33.79% |
| Lead over tuned flags | +30.47% | +29.90% |
| **Lead over matched C** | **+4.98%** | **+0.70%** |
| Rounds won against matched C | 16/16 | 11/16 |

Clang won five rounds with the revised algorithm. A [clean repeat on CPU 8](../benchmarks/primes/RESULTS.md#separate-windows-repeat) gave Astra a 0.55% lead in the median, with seven wins in eight. At ten million, the Windows rates were almost level at 2,558.2 and 2,555.1 passes/s. The big gap against the original C had shrunk when we shared the design.

## What the Rust source taught us

First we kept Astra 1’s bytes intact and put them inside the Rust entry’s own runner. It allocates fresh output on every pass. Astra won all 72 rounds against the stock Rust build. We then screened eight Rust configurations on Windows and eleven on Linux. All 36 fresh tuned comparisons also went to Astra.

| System | Workers | Astra 1/s | Stock Rust/s | Lead | Stock C/s | Lead over C |
|---|---:|---:|---:|---:|---:|---:|
| Windows | 1 | 49,675 | 35,293 | +40.56% | — | — |
| Windows | 8 | 362,390 | 253,999 | +43.02% | — | — |
| Windows | 16 | 316,097 | 220,820 | +43.29% | — | — |
| WSL2 | 1 | 49,346 | 34,585 | +42.34% | 32,357 | +52.05% |
| WSL2 | 8 | 276,367 | 201,938 | +36.22% | 183,188 | +48.84% |
| WSL2 | 16 | 321,506 | 254,735 | +26.24% | 219,872 | +45.91% |

| Tuned rematch | Workers | Astra 1/s | Tuned Rust/s | Lead | Tuned C/s | Lead over C |
|---|---:|---:|---:|---:|---:|---:|
| Windows | 1 | 49,776 | 40,098 | +24.08% | — | — |
| Windows | 8 | 363,799 | 285,276 | +27.52% | — | — |
| WSL2 | 1 | 49,476 | 39,427 | +24.47% | 37,315 | +32.91% |

Each row represents twelve five-second rounds. The original Linux C entry kept its own POSIX timer in these [open races](../benchmarks/prime-open/RESULTS.md). Windows and WSL2 schedule workers differently. Compare builds within a row.

CokieMiner’s [Rust source](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/lib.rs) was worth reading even after we’d won. Two ideas changed the next version.

**Pair the patterns.** The marks for prime 7 repeat every seven bytes. Combining two primes makes the pattern repeat after their product. Astra 2 paired small primes with large ones. Pairing 7 with 149 and 11 with 139 needs 2,572 bytes of repeating pattern. Pairing 7 with 11 and 139 with 149 needs 20,788. The same four factors now take about one eighth of the pattern space.

**Skip work that’s already done.** Rust skips multipliers divisible by seven. Astra 2 builds lists of multipliers that survived every small factor through 149. When it reaches 173 it can skip both 217 and 209. One is 7 × 31, the other is 11 × 19. Both products with 173 are already crossed out.

We tried the changes independently on CPU 6. With the cutoff held at 149, the [four-way test](../benchmarks/prime-next/RESULTS.md#where-the-speed-came-from) gave 49,125 passes/s for the control, 58,107 for pairing alone (+18.20%), 53,770 for the lists alone (+9.36%) and 65,393 for both (+33.94%). These were twelve one-second rounds. Astra 1 normally switched at 167.

| Five-second rematch | Workers | Astra 1/s | Astra 2/s | Tuned Rust/s | Gain over Astra 1 | Gain over Rust |
|---|---:|---:|---:|---:|---:|---:|
| Windows | 1 | 49,520 | **66,680** | 40,076 | +34.11% | +66.34% |
| Windows | 8 | 363,439 | **474,897** | 284,342 | +30.79% | +66.66% |
| Windows | 16 | 317,532 | **439,913** | 228,084 | +38.63% | +92.30% |
| WSL2 | 1 | 47,608 | **62,534** | 37,638 | +32.27% | +69.62% |
| WSL2 | 8 | 262,325 | **362,165** | 218,401 | +34.00% | +65.38% |
| WSL2 | 16 | 307,547 | **405,333** | 238,013 | +32.10% | +70.15% |

Astra 2 took all 72 rounds at one million. The [other limits](../benchmarks/prime-next/RESULTS.md#sensitivity-to-the-limit) show the price of setup. At 100,000 it lost all four one-second comparisons to Astra 1, trailing by 4.19%. At ten million it led by 76.04%. Its best five-second score at one million had risen from Astra 1’s 1,830,885 to 2,396,402.

## Finding the last 3,598 passes

Astra 2 cut the number of individual marks in the final stage from 56,937 to 33,441. Astra 3 made 33,153, only 288 fewer. This time the important change was *when* the processor did the work.

Astra 3 packs the surviving positions 64 columns at a time using `VPCOMPRESSB`. It then calculates the bounds for all 133 remaining prime factors before it starts crossing off their products. This takes division out of the marking loops. All these lists and bounds are rebuilt every pass.

| [One-worker control](../benchmarks/prime-record/METHOD.md#measuring-the-two-changes) | Mark immediately | Queue the bounds first |
|---|---:|---:|
| Pack one position at a time | 67,438/s | 70,645/s |
| Pack with vector instructions | 68,628/s | **71,688/s** |

With vector packing in place, queuing improved throughput by 4.46%. With the queue in place, vector packing added 2.12%. Together they delivered 6.49% over the scalar, immediate control across eight one-second rounds. The full release also changed other loops, so we measured it separately.

| Original five-second challenge | Astra 2 | Astra 3 |
|---|---:|---:|
| Lowest count, eight workers | 2,331,420 | 2,567,509 |
| Median count | 2,381,990.5 | **2,606,955** |
| Best count | 2,395,728 | **2,629,391** |
| Scored runs above 2.4 million | 0/12 | **12/12** |
| Median passes/s, one worker | 66,434 | 73,888 |
| Median passes/s, eight workers | 476,382 | 521,373 |
| Median passes/s, sixteen workers | 441,652 | 463,021 |

The eight-worker lead was **9.93%**, ranging from 7.71% to 11.05%. Astra 3 won all twelve rounds and cleared 2.6 million eight times. One and sixteen workers had four separate rounds each, giving gains of 11.05% and 4.73%. Running eight workers was 12.6% faster than running sixteen on Windows. The separate worker sweeps for [Astra 1](../benchmarks/prime-open/results/sweep.jsonl), [Astra 2](../benchmarks/prime-next/results/sweep.jsonl) and [Astra 3](../benchmarks/prime-record/results/sweep.jsonl) peaked at eight on this PC.

The [development run](../benchmarks/prime-record/results/pilot.jsonl) that reached 2,646,603 used the same kernel before the release added a CPU feature check. It stays outside the scored series. The [original challenge](../benchmarks/prime-record/) and [six-way comparison](../benchmarks/prime-comparison/RESULTS.md) each retain their own results.

## How much did hand coding buy us?

The [Astra 3 C port](../benchmarks/prime-comparison/matched.c) gives Clang the same wheel, pairing, vector packing, queue, groups of three marks, scratch size and eight marking loops as Astra 3. It uses intrinsics, C functions that specify CPU operations. Clang still chooses registers, instruction ordering, branches and code layout. We screened twelve settings on one worker and used fresh observations for the race.

The speed winner used `-O3 -march=native -mllvm -unroll-threshold=50`. The smallest used `-Oz -march=native`. We then tested the same speed-qualified object on two cores separately and on all eight physical cores together.

| At one million | Astra 3/s | Matched Clang/s | Paired lead | Astra wins |
|---|---:|---:|---:|---:|
| Rust timer, eight workers | 521,745 | 513,564 | +1.73% | 12/12 |
| Rust timer, one worker on CPU 6 | 73,894 | 72,360 | +1.92% | 10/12 |
| C timer, one worker on CPU 8 | 71,668 | 70,834 | +1.12% | 10/12 |

The eight-worker margins ran from **0.33% to 3.74%**. With a single worker Clang won two rounds on each clock. The single-worker results varied more. On CPU 6 one unusually slow Clang run gave Astra an 18.54% lead in that pair. On CPU 8 Astra’s margins ranged from -14.03% to +17.74%. We kept every observation and used the median throughout.

On the independent C timer, the median Windows thread cycles per pass were **56,809 for Astra**, **57,452 for speed-tuned Clang** and **59,416 for size-tuned Clang**. Comparing cycles within each of twelve rounds, Astra used 1.06% and 4.40% fewer respectively. Each count includes the driver.

We also tried two other limits with six one-second rounds each on CPU 8. **Clang won at 100,000**, where Astra trailed by 1.00% and won two of six. At ten million Astra led by 0.24% and won four of six. These small differences are a good reason to keep the conclusion specific to one million. The [full tables](../benchmarks/prime-comparison/RESULTS.md) include the size build and all twelve compiler settings.

### The cost in bytes

| Sieve kernel | Instruction bytes | Constants | Combined |
|---|---:|---:|---:|
| Astra 1 | 1,166 | 136 | 1,302 |
| Astra 1 design, GCC | 4,287 | 160 | 4,447 |
| Astra 1 design, Clang | 3,805 | 148 | 3,953 |
| Astra 2 | 1,332 | 264 | 1,596 |
| **Astra 3** | **2,142** | **358** | **2,500** |
| Astra 3 design, Clang speed winner | 4,814 | 996 | 5,810 |
| Astra 3 design, Clang smallest (`-Oz`) | 2,607 | 420 | 3,027 |

Astra 1 used **72.8% less instruction space** than the matched GCC build and **69.4% less** than matched Clang. Astra 3 used **55.5% less** than the fastest qualifying Clang build and **17.8% less** than the smallest. Including the tables, Astra 3 still saved 527 bytes against the smallest C build’s code and read-only data.

The [Astra 3 listing](../benchmarks/prime-record/astra.disasm.txt) contains 511 instructions. We count the kernel’s code and read-only constants separately, excluding the timing program. Astra’s standalone Windows programs were 3,072, 3,072 and 4,096 bytes respectively. All three use 33,335 bytes of output and 20,096 bytes of private scratch per worker at one million. Astra 3 also needs AVX-512 VBMI2. Faster code cost us 904 extra kernel bytes over Astra 2 and narrowed the choice of CPUs.

## Does this fit the DOOM results?

The [nine-map comparison](chocolate-e1.md) put Inference DOOM at 15,680 bytes of x86 code against 52,976 for the smallest-code GCC build of the reduced Chocolate Doom. That was a 70.4% saving. The smallest complete playable C executable was 4,069,888 bytes against 8,699,904 for Inference. Packaging and game data changed the winner.

The [pickup check](../benchmarks/pickup/RESULTS.md) was more revealing. Astra’s 422 bytes beat the smallest game-compatible C build at 632. GCC initially used 48.4% fewer thread cycles on the replay. Of 3,495,009 checks, 3,494,693 rejected distant objects. GCC checked the distance before saving registers. We borrowed that idea, kept the [revised SSE2 version](../benchmarks/pickup-fast/FOLLOWUP.md) at 422 bytes and measured 3.7% fewer thread cycles and 9.8% less core energy than GCC over 40 rounds with the same calling convention. Those energy readings belong only to the pickup replay.

## The verdict

For speed through one million on this Ryzen, we would choose **Astra 4**. Its 4.65% lead over the fastest matched C build survived all twelve eight-worker rounds. If space mattered more, we would keep **Astra 3**. Its code fits in less than a fifth of Astra 4’s instruction space. The big win against Rust includes the differences between two algorithms.

Our most useful habit was to let the compiler see our best algorithm, read its instructions, then try to improve both versions. We would have missed most of the speed available to C if we had stopped after the first translation. This is a win for one specialised binary on one machine. Other workloads need their own measurements.

## What we verified

- **Correctness.** The independent reference used the Sieve of Eratosthenes. Every supported limit from 5 through 10,000,000 was checked for [Astra 2](../benchmarks/prime-next/results/limits.jsonl), [Astra 3](../benchmarks/prime-record/results/limits.jsonl) and the [Astra 3 Clang port](../benchmarks/prime-comparison/results/limits.jsonl). We repeated the full check for [Astra 4 and each of its three C controls](../benchmarks/prime-four/RESULTS.md#verification). Each check compared every in-range flag and checked both ends of both buffers. Separate tests covered 9,368 passes with two initial fills, 40,192 boundary cases and 10,416 guard-page cases. The Rust verifier checked 523 limits. Timed runs validated each worker’s final prime count.
- **Reproducibility.** The [Astra 4 folder](../benchmarks/prime-four/) and [earlier compiler comparison](../benchmarks/prime-comparison/) contain the compiler settings, source and executable hashes, CPU masks, orders, raw outputs and offline checks. The tests used a Ryzen 7 8700F with eight cores and sixteen hardware threads, Windows 11 build 26300 and Ubuntu 24.04 under WSL2. Rust used rustc 1.99.0. Windows used Clang 22.1.3 and Linux used GCC 13.3.
- **Scope.** These are local observations on one PC. The matched C comparisons hold the algorithm and storage layout close. Source expression, alignment and optimisation choices can still change the result. We did not measure sieve power or energy. All code-size figures refer to the measured builds.

[First C and C++ race](../benchmarks/primes/RESULTS.md) · [Open race](../benchmarks/prime-open/RESULTS.md) · [Learning from Rust](../benchmarks/prime-next/RESULTS.md) · [Breaking 2.4 million](../benchmarks/prime-record/README.md) · [Astra 3 compiler test](../benchmarks/prime-comparison/RESULTS.md) · [Three million](../benchmarks/prime-four/RESULTS.md)
