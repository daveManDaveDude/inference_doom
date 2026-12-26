# Open race results

The original Astra sieve finished ahead of CokieMiner’s Rust entry in **72 of 72** paired five-second rounds. It also beat msubra’s C entry in all 36 three-way Linux rounds. These are local results from an AMD Ryzen 7 8700F on 26 December 2026. Astra has no official PrimeView ranking.

[How the leaders were selected](README.md#choosing-the-opposition) · [Reproduce the runs](REPRODUCE.md) · [Recalculate the table](report.py)

## Complete sieves per second

Each pass covers 1,000,000 integers and produces 78,498 primes. The rates below are medians over twelve trials at each worker count. The lead is the median percentage advantage within each round. We kept every scored run. Round zero was a one-second warm-up for each binary.

| System | Workers | Astra/s | Rust/s | C/s | Lead over Rust | Wins | Lead over C | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Windows | 1 | 49,675 | 35,293 | - | +40.56% | 12/12 | - | - |
| Windows | 8 | 362,390 | 253,999 | - | +43.02% | 12/12 | - | - |
| Windows | 16 | 316,097 | 220,820 | - | +43.29% | 12/12 | - | - |
| WSL2 | 1 | 49,346 | 34,585 | 32,357 | +42.34% | 12/12 | +52.05% | 12/12 |
| WSL2 | 8 | 276,367 | 201,938 | 183,188 | +36.22% | 12/12 | +48.84% | 12/12 |
| WSL2 | 16 | 321,506 | 254,735 | 219,872 | +26.24% | 12/12 | +45.91% | 12/12 |

[Raw Windows log](results/windows.jsonl) · [Raw WSL2 log](results/linux.jsonl) · [PrimeView selection](results/leaders.json)

On Windows, one worker per physical core gave Astra **14.6% more throughput than 16 workers**. For Rust the advantage was 15.0%. On WSL2 all 16 guest CPUs did better than the eight-CPU mask. The allowed guest CPU IDs do not guarantee identical host scheduling. Compare implementations within the same operating system.

The smallest lead in any individual round was 24.2% over Rust, at 16 workers under WSL2. The largest was 57.9% at one worker under WSL2. Individual trials can include background work on this PC. Medians and reversing the order reduce its influence.

## Verification

- Rust 1.99.0, LLVM 23.1.1 and Cargo 1.99.0 built both main executables from the checked sources. The Rust workspace used its release profile and native CPU target on both systems.
- Astra uses the same kernel as the earlier C race. Its SHA-256 is `a2462ba9dd54daccf81a15c5f31e1b587104a5ace9e31095211f9ea6d0393add`. The build checks for exactly one copy in the linked program.
- The two programs share the upstream worker loop, monotonic timer and final worker validation. Each pass allocates a new result and rebuilds its seed patterns. The independent [flag check](verify.rs) passed for 523 different limits on both systems.
- The C program uses its original timer and runs a separate validation sieve at the end. Only the Ubuntu race includes this POSIX version.
- The first line of each raw log records the processor topology, exact compiler versions, program hashes and verification output. Each subsequent line records one invocation, including the affinity mask, actual elapsed time and reported pass count.

## Where Windows throughput peaks

Both builds peaked at **eight workers**, one per physical core. Raising the count to nine reduced throughput by 1.8% for Astra and 4.7% for Rust. A second worker on a core shares hardware resources with the first. The sweep shows the effect of changing the worker count on this PC. It does not identify a specific hardware bottleneck.

These [shorter measurements](results/sweep.jsonl) used four two-second trials for each binary at each count, with worker counts tested in a mixed order. They are separate from the five-second scores above. Astra won all 64 pairs.

| Workers | Astra/s | Rust/s | Paired lead |
|---:|---:|---:|---:|
| 1 | 49,616 | 35,064 | +41.11% |
| 2 | 94,822 | 67,174 | +41.34% |
| 3 | 139,737 | 99,857 | +39.73% |
| 4 | 185,834 | 131,768 | +40.91% |
| 5 | 230,206 | 159,551 | +44.44% |
| 6 | 275,232 | 192,523 | +42.97% |
| 7 | 318,447 | 223,860 | +41.95% |
| 8 | 362,350 | 254,508 | +42.37% |
| 9 | 355,688 | 242,437 | +46.77% |
| 10 | 348,183 | 243,236 | +42.95% |
| 11 | 341,908 | 239,173 | +42.83% |
| 12 | 333,060 | 235,841 | +40.72% |
| 13 | 332,526 | 237,697 | +40.00% |
| 14 | 326,451 | 228,098 | +42.93% |
| 15 | 320,171 | 225,857 | +41.26% |
| 16 | 315,132 | 219,880 | +43.49% |

## Compiler tuning

We kept Astra's executable identical, including its timer. For each Rust build we used the unedited upstream sieve, checked the count, allowed a warm-up and measured three one-second trials in shuffled order. The fastest median qualified. A separate verifier compared its flags with Eratosthenes at all 523 limits before the full rematch.

**Astra won all 36 tuned pairs.** These rates use fresh runs of the same Astra executable in each operating system. Normal variation between sessions accounts for small differences from the first table.

### Linux

In the [twelve fresh five-second rounds](results/linux-tuned.jsonl) one worker running Astra completed **49,476 sieves/s**. The fastest Rust build reached **39,427/s**, and the C entry using the previous experiment’s GCC settings reached **37,315/s**. Astra won every round with paired median leads of **24.47% over Rust** and **32.91% over C**. Rust’s stock setting had left a 42.34% gap.

The winning Rust setting was `-C target-cpu=znver3`. The GCC build added `-mprefer-vector-width=256 -fno-tree-slp-vectorize` to msubra's flags. The following rates are from [qualifying](results/rust-screen.json), excluded from the rematch.

| Rust configuration | Single-worker sieves/s |
|---|---:|
| Zen 3 target | 39,441 |
| Optimisation level 2 | 38,038 |
| Loop unroll threshold 50 | 37,350 |
| Loop unroll threshold 600 | 37,347 |
| Disable SLP vectorisation | 37,255 |
| Prefer 256 bits and disable SLP | 36,994 |
| Profile-guided optimisation | 35,736 |
| Prefer 256 bits | 35,112 |
| Upstream release | 33,995 |
| Force vector width 32 elements | 28,819 |
| Force vector width 64 elements | 26,584 |

Rust warned that the 256-bit preference was an unstable backend feature. Both of those builds passed the one-million count check and neither qualified. The profile-guided build trained on a separate two-second run at the benchmark limit. [Compiler commands](tune.py)

### Windows

The [Windows rematch](results/windows-tuned.jsonl) used twelve paired five-second rounds at each setting. On one worker Astra completed **49,776 sieves/s** against **40,098/s** for tuned Rust, a paired median lead of **24.08%**. On eight workers Astra reached **363,799/s** against **285,276/s** for Rust, a lead of **27.52%**. At that rate the two programs completed about 1.82 million and 1.43 million fresh sieves respectively in five seconds.

The Linux result suggested testing the same CPU target on native Windows. We combined it with several additional settings and [qualified eight builds](results/windows-rust-screen.json) locally. The fastest two differed by less than 0.1% in these short trials. The higher scorer advanced with `-C target-cpu=znver3 -C llvm-args=-unroll-threshold=50`.

| Rust configuration | Single-worker sieves/s |
|---|---:|
| Zen 3 target, loop unroll threshold 50 | 39,958 |
| Zen 3 target, disable SLP vectorisation | 39,931 |
| Zen 3 target, loop unroll threshold 600 | 39,832 |
| Zen 3 target, optimisation level 2 | 39,773 |
| Zen 3 target | 39,434 |
| Native target, optimisation level 2 | 38,379 |
| Native target, disable SLP vectorisation | 38,114 |
| Upstream release | 34,884 |

## Precomputed entries

Removing the faithful filter changes the winners. These three programs supplied the highest reported loop rates in at least one category of the five public sessions. We ran their original source on this PC under WSL2. **None of these loops calculates a fresh sieve per iteration.**

| Program | Workers | Median reported iterations/s | What the timer sees |
|---|---:|---:|---|
| [Bradley Chatha, D](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeD/solution_2/source/app.d#L338-L378) | 16 | 440,970,720 | The compiler prepares the sieve. The timed sieve method has an empty body. |
| [flo80, C++](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeCPP/solution_3/PrimeCPP_CONSTEXPR.cpp#L92-L140) | 16 | 178,569,600 | The `consteval` function computes the result while compiling. |
| [mayerrobert, Common Lisp](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeLisp/solution_2/PrimeSieve.lisp#L150-L172) | 1 | 175,679,292 | The Lisp reader evaluates the `#.` expression before the timed loop runs. |

All nine checks reported 78,498 primes. We used the three five-second measurements of each named variant in the [separate log](results/precomputed.json), rotating program order. D used LDC 1.36.0, C++ used Clang 17.0.6 and Lisp used SBCL 2.2.9. The full program output also includes some other variants run by those programs. These rates are meaningful only as counts of the respective timed loops.
