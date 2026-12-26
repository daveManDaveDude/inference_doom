# Astra and the prime sieve drag race

**Which matters more, the marking algorithm or choosing each instruction by hand?** We took the fastest entry in a local single-worker C and C++ heat, built it with general-purpose compilers, wrote a specialised implementation in literal x86-64 bytes and expressed the revised algorithm in C as a control.

[Full results and raw runs](RESULTS.md) · [How the sieve works](METHOD.md) · [Hand-written bytes](astra.hex) · [Disassembly](astra.disasm.txt) · [C control](tuned.c)

At one million, Astra led the fastest compiler settings we measured on the upstream code by **30.47% under WSL2** and **29.90% on Windows** in median paired throughput. Against the revised algorithm compiled from C, the margins were **4.98% for GCC** and **0.70% for Clang**. Clang won five of its sixteen rounds with the rewrite. The measurements suggest most of the speed gain came from reorganising the sieve.

The more consistent advantage was size. Even with the same marking strategy, the hand-written kernel used **72.8% less code than GCC** and **69.4% less than Clang**. Counting its wheel table as well, Astra occupied 1,302 bytes against 4,447 for GCC and 3,953 for Clang.

The test follows [Dave Plummer’s Software Drag Racing](https://www.youtube.com/watch?v=D3h62rgewZM) and the [Primes project](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d). It runs separately from Inference DOOM and needs no game files.

## Run it on Windows

Use a terminal in the repository root. The Python scripts require Python 3.10 or later. The selected CPU features are x86-64, AVX2, AVX-512F/BW and BMI1/2. Compiler builds target the machine doing the build. The measurements here used an AMD Ryzen 7 8700F.

To build the 3,072-byte, single-pass Windows program from hex alone, run

```powershell
python benchmarks/primes/standalone/build.py
.\build\primes\windows\astra-sieve.exe
```

The program computes the count, largest prime and sum through one million. To check those independently, run `python benchmarks/primes/audit.py --standalone`. It also checks the saved disassembly, branches and wheel arithmetic. The file writer has no dependency on Git, the upstream project, a compiler, assembler or linker.

For timed runs, install Git and Visual Studio with the x64 C++ tools, Windows SDK and LLVM tools including Clang and LLD. The first command fetches the pinned C and C++ directories on a clean checkout.

```powershell
python benchmarks/primes/fetch.py
python benchmarks/primes/windows.py
.\benchmarks\primes\compare.ps1
```

The short comparison runs upstream Clang, Astra, Astra and upstream Clang for five seconds each. It prints the ratio of average rates. Use the following commands for the full four-way experiment and paired medians.

```powershell
python benchmarks/primes/bench.py --additional
python benchmarks/primes/report.py --local
```

## Run it on Linux or Ubuntu in WSL2

From the repository root in a Linux shell with Python 3.10+, Git, GCC, G++ and GNU binutils installed, run

```sh
python3 benchmarks/primes/fetch.py
python3 benchmarks/primes/screen.py
python3 benchmarks/primes/build.py
python3 benchmarks/primes/bench.py --additional
python3 benchmarks/primes/report.py --local
```

The qualifier in `screen.py` is optional and takes about three minutes. It pins runs to CPU 0, which the C5 entry also selects internally. Run as a regular user. The main race defaults to logical CPU 6. Use `--cpu N` on either platform to select another available CPU. The full race takes about six minutes per platform. For a quick functional check use `--rounds 4 --ms 250` instead of `--additional`.

Generated results go in `build/primes/` on Linux and `build/primes/windows/` on Windows. Run the two platforms sequentially. The stored [Linux](linux/) and [Windows](windows/) results stay untouched. To verify the published report from those files with Python alone, run `python benchmarks/primes/report.py`.

Rebuilding from a separate checkout reproduced all eight timed executable hashes. A [separate Windows repeat](repeat/) used `python benchmarks/primes/bench.py --rounds 8 --cpu 8 --seed 233` on the clean build. The median lead over Clang with the 256-bit preference was 29.85%. The lead over Clang with the same marking algorithm was 0.55%.

Both Linux C implementations also passed the full test suite under AddressSanitizer and UndefinedBehaviorSanitizer. To repeat those checks after the Linux build, use

```sh
for variant in upstream tuned; do
    gcc -std=c11 -D_GNU_SOURCE -march=native -O2 -fno-omit-frame-pointer \
        -fsanitize=address,undefined -fno-sanitize-recover=all -Ibuild/primes \
        benchmarks/primes/race.c benchmarks/primes/$variant.c -lm -o build/primes/$variant-check
    build/primes/$variant-check --test
done
```

Individual benchmark executables accept `[limit [milliseconds [cpu]]]` or `--test`. Limits range from 5 to 10,000,000 inclusive. The default is one million for five seconds with no CPU pin unless specified. The output fields are limit, passes, elapsed seconds, prime count, FNV-1a fingerprint of the entire output buffer and Windows thread cycles. The last field is zero on Linux.

## Choosing the source

We checked out commit [0bb2aca](https://github.com/PlummersSoftwareLLC/Primes/commit/0bb2acaa5006a083af045c3f6462774bbd73387d) and timed 26 results published by 22 GCC/G++ builds across nine solution directories. The [qualifier](screen.json) used the entries’ own timers at one million on Ubuntu 24.04. The selection includes base, wheel and other algorithms labelled faithful by their authors. It excludes parallel runs, the compile-time C++ solution and pre-generated answers. It covers the normal race configurations, leaving out the exhaustive C++ template search. “Fastest” here means the fastest measured in that heat on this PC.

The winner, [msubra_8of30_extend](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2/sieve_8of30_msubra_extend.c), completed 164,173 passes in 5.00326 seconds. Rogier van Dam’s C extend entry came second with 126,702. The fastest C++ result was Dave’s optimised array entry at 88,566. The qualifier used one sample per result to select a candidate. The repeated head-to-head results use a different timing harness.

[screen.py](screen.py) records source paths, flags, arguments and output. G++ needs two inline attributes moved ahead of their definitions in C++ solution 5. C++ solution 4 skips its preliminary parallel jobs. C++ solution 2 gets an explicit limit. These changes apply only to local build inputs. The winning C file runs unchanged in the qualifier.

## Reading the comparison

- **Upstream** uses the C entry’s original template construction, projection and sieve functions. [build.py](build.py) checks the source SHA-256 after normalising line endings, then drops the platform-specific worker and reporting code. [upstream.c](upstream.c) passes in the common allocation and workspace. GCC uses the upstream speed flags including `-O3 -march=native -mtune=native`. Clang uses `-O3 -march=native -ffast-math` on Windows.
- **Tuned flags** keep the upstream sieve functions. The second GCC build prefers 256-bit vectors and disables tree SLP vectorisation. The second Clang build prefers 256-bit vectors. The GCC settings were selected after short trials of vector widths, unrolling and optimisation levels.
- **Astra bytes** retain the wheel and starting pattern. We changed the order of the writes, combined four dense marking passes, and chose the transition to sparse marking at 167 after short trials on this CPU. This is a source-guided rewrite, so the upstream speed difference includes algorithm changes.
- **Astra schedule in C** gives the compilers the revised approach using the same wheel coefficients, batching, cutoff and AVX-512 intrinsics. This is the closer test of the value of choosing the instruction bytes. The results describe the particular implementations, compiler versions and processor tested.

Within each platform all four executables link the same separately compiled [driver](race.c) with no cross-file link-time optimisation. One thread allocates a fresh 64-byte-aligned output for each pass, runs the whole sieve and checks the clock. Work buffers are reused and rebuilt without cached answers. The last result is retained and its contents verified outside the timer. All earlier frees are timed. The reference is an independent byte-per-integer sieve of Eratosthenes. Each build also runs 9,368 checks before timing, covering square boundaries, small inputs, copy boundaries, seeded limits and two initial memory patterns with canaries.

Each process warms up for 0.2 seconds. The main result uses sixteen rounds with at least five seconds per method. Each method occupies each position four times, with the previous method also balanced within blocks. All samples are included. Throughput is passes divided by actual elapsed time. The paired percentages are medians of ratios within rounds, so dividing the separately displayed medians can give a slightly different number. The ranges show all observed paired changes. Windows thread cycle counts include the driver and use QueryThreadCycleTime. There is no correction for background activity or WSL scheduling. The other limits use four one-second rounds each and are secondary checks.

Code sizes count the sieve object’s text sections including their internal padding. Constants count its read-only data sections. For Astra the final 136 bytes are wheel data. Whole-file sizes include the driver, runtime, headers and file alignment. Compare within a platform. The tiny standalone Windows build has a different purpose and is excluded from the timing tables.

## Source and credit

Thanks to Dave Plummer, the Primes maintainers and contributors, especially Daniel Spångberg and msubra for [C solution 2](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2). This is a local experiment using the [race rules and categories](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/CONTRIBUTING.md), with no official leaderboard submission. The project’s [licence](../../COPYING.md) covers our source. The upstream files remain in the ignored build directory with their own notices.
