# Astra 3 under the same clock as Clang

[Read the article](../../docs/astra-prime-sieve.md) · [All measured rounds](RESULTS.md) · [C source](matched.c) · [Hand-written x86-64](../prime-record/astra.hex)

We made one additional comparison for the write-up. How close could a compiler come if it had Astra 3’s algorithm? This folder adds a C11 implementation using intrinsics and new measurements. The four original experiments and their scores remain separate.

## Read the results offline

Run the following in the repository root with Python 3.10 or later. The check requires no CPU extensions, compiler, network or third-party Python modules.

```powershell
python benchmarks/prime-comparison/report.py --check
python benchmarks/prime-comparison/test_report.py
python benchmarks/prime-comparison/report.py
```

The first command verifies the saved data against the archived results. The second checks the article table and tests that missing scores or other changes fail validation. The last prints the measurements. The program checks the qualifier, source identity, prior executable digests, order balance, elapsed times, CPU masks, counts and coverage of the full limit range. The individual [C and C++](../primes/), [all-language](../prime-open/), [Astra 2](../prime-next/) and [Astra 3](../prime-record/) folders contain their own reports and raw runs.

The [illustrated article](../../output/pdf/astra-prime-sieve.pdf) can be rendered again with `python benchmarks/prime-comparison/illustrate.py`. Only rendering needs ReportLab (tested with 4.4.9) and the Windows Segoe UI, Georgia and Consolas fonts. Use `--fonts` for another font directory and `--out` for a new output path.

## What we matched

In [matched.c](matched.c) the kernel rebuilds its small prime patterns, pairs the ends of the list through 149, applies four sweeps, packs the surviving multipliers, prepares a 32-byte record for each remaining factor, then marks groups of three using eight loops. It uses the same arithmetic mappings, 64-byte alignment, System V x64 call boundary, 33,335 output bytes at one million and 20,096 bytes of scratch as [Astra 3](../prime-record/METHOD.md). There is no inline assembly or saved sieve. Intrinsics express CPU-specific operations, including AVX-512 byte compression. The C expression of the work and the compiler’s choices can both influence speed. This tests one carefully matched implementation.

The [qualification log](results/screen.json) contains every command option, section size and short run. All twelve Clang builds passed 9,368 checks. Each build ran five times on CPU 6 in shuffled order, with 200 ms of warm-up followed by 500 ms of timing each time. The highest median passes/s qualified for speed. The smallest sum of object `.text` sizes qualified for size. The object measurements include internal padding. Read-only data sums the `.rdata` sections. Driver code, executable headers, linked runtime routines and unwind information are outside those totals.

## Three measurements

1. **Eight workers.** The [Windows log](results/windows.jsonl) includes the start time, verification output, CPU topology, flags, hashes and full schedule. Each of six programs had one excluded one-second warm-up and twelve five-second runs. Each ran alone on logical CPUs 0, 2, 4, 6, 8, 10, 12 and 14 of the Ryzen 7 8700F. Windows could schedule workers within the mask. Each program appeared twice at each position and every ordered pair of neighbours occurred twice within rounds.
2. **One worker.** The same log ends with twelve five-second pairs on CPU 6, alternating which member ran first. We retained both one-second warm-ups as round zero. Both programs use the same Rust adapter, timer, allocation and validation.
3. **Independent timer.** The [C clock](../primes/race.c) on CPU 8 provides Windows thread cycles via `QueryThreadCycleTime`. The [log](results/cycles.jsonl) covers Astra 3, the fastest qualifying Clang build and the smallest Clang build. Every order appears twice at one million and once at each secondary limit. Each invocation allocates fresh output on each pass and warms up for 200 ms before measuring. The cycles include the common driver. Only the pickup experiment measured energy.

All six primary programs used [CokieMiner’s race.rs](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/race.rs). We reused the earlier Windows binaries for Astra 1, 2 and 3 and tuned CokieMiner. The Rust sieve has 33,334 output bytes. Astra and the two C implementations use one extra padding byte. We linked the two C objects separately to the same Rust adapter as Astra 3, with content-specific filenames to force relinking. The upstream C adapter keeps the verified [msubra sieve functions](../primes/upstream.c), replacing their driver. The earlier Linux C entry ran under its own timer.

**Use the JSON field `name` to identify each build.** The original adapter prints `Astra_w30` for the three Astra kernels and both C controls. The field `upstream` denotes msubra compiled with Clang’s 256-bit preference. The field `matched` denotes Clang compiling Astra 3’s algorithm. The `cokieminer-sieve` program is the tuned Rust entry. The first log line gives the executable hashes.

Rates use the elapsed seconds from each program. A lead is the median of the individual round-by-round percentage changes. Quoted ranges are observed minima and maxima. All measured rounds count. The clock is checked after every pass, so subtracting one pass per worker gives a conservative lower bound at the exact deadline.

## Validation

For the new port, we ran the [C reference check](../primes/race.c), [boundary and guard-page tests](../prime-next/edges.c) and [Rust comparison](../prime-open/verify.rs). An [exhaustive check](results/limits.jsonl) used the same speed-qualified object with [limits.c](../prime-next/limits.c) over every supported integer limit, from 5 to 10,000,000 inclusive. It compared all valid bits to Eratosthenes and checked the memory before and after each buffer. Differences in unused bits are possible across algorithms. The three versions in the C clock test also agreed on the full output fingerprint at every measured size.

## Rebuild on a compatible Windows x64 PC

Use a fresh build directory with the repository layout, Python 3.10+, Git, Visual Studio x64 C++ tools, Windows SDK, Clang with LLD and llvm-objdump, and Rust with Cargo for the MSVC target. The recorded versions were Clang 22.1.3 and Rust 1.99.0. The run assumes the recorded eight-core, sixteen-thread topology, AVX2, BMI1/2 and AVX-512F/BW/VBMI2. The first preparation can fetch the pinned Primes sources. See the [earlier build procedure](../prime-record/REPRODUCE.md).

```powershell
python benchmarks/prime-record/prepare_record.py
python benchmarks/prime-comparison/qualify.py
python benchmarks/prime-comparison/compare.py
python benchmarks/prime-comparison/crosscheck.py
python benchmarks/prime-comparison/report.py --folder build/prime-comparison/windows
```

Run each command to completion before starting the next. The measurements and exhaustive test take several minutes. New files go under `build/prime-comparison/windows`. Each measurement script refuses to overwrite an existing log. Preserve that directory before repeating. Fresh runs can select different settings or produce different binary hashes. The recorded results in this folder stay unchanged.

Thanks to Dave Plummer and the Primes contributors, particularly msubra and CokieMiner. [Our source licence](../../COPYING.md) applies to our code. The fetched upstream files retain their own notices. These are local measurements.
