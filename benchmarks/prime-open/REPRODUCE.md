# Running the open race

The default test rebuilds a sieve through 1,000,000 on each pass, for five seconds. Each worker has its own output and scratch space. The programs run one after the other. A single worker uses logical CPU 6. The eight-worker mask takes one logical CPU from each sibling pair. The sixteen-worker mask uses all processors.

The reference machine is a Ryzen 7 8700F with Windows 11 and Ubuntu 24.04 in WSL2. The Linux affinity masks describe guest CPUs. WSL2 controls their placement on the host. Use the native Windows run for the clearest physical-core comparison.

## Quick rematch on David's PC

Open `benchmarks\prime-open\race.cmd` from Explorer. It uses the local Python 3.10+ installation and the verified executables in `build\prime-open\windows`. The packaged copy in `build\prime-open\rematch` works from its own folder. A new timestamped log keeps previous runs intact. For just the eight-worker race, run this from the project root.

```powershell
python benchmarks/prime-open/race.py --quick --workers 8
```

The quick version checks the binaries against the build manifest, verifies prime flags, warms up and measures two rounds in opposite starting orders. A full rematch across all three worker counts takes about 67 seconds. For the twelve-round data, see [the recorded results](results/).

## Build from the project root

Use Python 3.10 or later, Git, native x86-64 Rust and Cargo, and an x86-64 processor with AVX2, AVX-512F/BW and BMI1/2. This run used Rust 1.99.0 to match the major and minor version of [the upstream image](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/Dockerfile). Both platforms use the release profile with full LTO, one code generation unit, optimisation level 3 and `target-cpu=native`.

The first build fetches the pinned [Primes revision](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d) under `build/primes-upstream`. If the C and C++ experiment already fetched a sparse checkout, the script adds the Rust, D and Lisp folders. Each input is checked against recorded source digests before copying it. Cargo builds offline. Keep the adjacent [primes](../primes/) folder for the shared source pin, fetch code and kernel.

### Windows

Use the MSVC target with the Visual Studio C++ build tools, Windows SDK and LLVM tools including Clang. This builds the stock Rust executable, the Astra executable and the independent verifier.

```powershell
python benchmarks/prime-open/prepare.py
python benchmarks/prime-open/race.py
python benchmarks/prime-open/pack.py
```

The last command packages the two binaries, verifier, launcher and upstream MIT licence in `build\prime-open\prime-open-windows.zip`. It targets this Ryzen's CPU features. A separate `prime-open-source.zip` contains both experiments and their measurement logs. Extract that archive and run the commands from its top-level directory to recreate the build.

### Linux or Ubuntu in WSL2

Install GCC, GNU binutils and the native Linux Rust toolchain. Here the race also includes the C entry using its [published flags](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2/compile.sh).

```sh
python3 benchmarks/prime-open/prepare.py
python3 benchmarks/prime-open/race.py
```

Both platforms check the final output of each Rust and Astra worker after stopping the clock. The stock C executable uses its own pthread timer and recomputes a separate validation sieve after timing. The runner checks each program's validation output, duration, worker count, CPU mask and exit code. It retains the original machine-readable output, the validation line and a wall-clock check for each invocation.

The default data files are `build/prime-open/windows/runs.jsonl` and `build/prime-open/linux/runs.jsonl`. For a second run, choose a new file with `--file`. To use a different processor, supply `--single-cpu` and `--workers`. The runner expects a uniform sibling topology, with a single Windows processor group. One-second warm-ups are logged as round zero and excluded from every score.

## Check the data without running a race

```sh
python benchmarks/prime-open/report.py
python benchmarks/prime-open/report.py --json
python benchmarks/prime-open/report.py --local
python benchmarks/prime-open/test_report.py
```

The first two commands read the saved data. The third checks both newly built logs. The last tests the selection and reporting code. For a specific run, pass its path to `report.py` as a positional argument. The report checks for missing or repeated entries, changed masks, bad counts, unexpected tags, implausible times and unbalanced starting positions.

Each rate is total completed passes divided by the program's actual elapsed time. Each lead is the median of the same-round Astra-to-opponent rate ratios minus one. The percentage can differ slightly from dividing the two displayed median rates. The all-core score counts complete sieves across workers. It does not divide a single sieve among threads.

## Additional checks

To recheck the five public PrimeView sessions, run `python benchmarks/prime-open/leaders.py --refresh`. It fetches the original session IDs, ranks all rows by passes divided by elapsed seconds, then repeats with the faithful filter. The resulting `build/prime-open/leaders.json` includes a digest of each set of ranking inputs. Compare it with [the frozen selection](results/leaders.json).

The separate Windows worker sweep uses two-second trials and four rounds in a fixed mixed order of worker counts. It fills one hardware thread on each core before adding siblings.

```powershell
python benchmarks/prime-open/race.py --rounds 4 --seconds 2 --workers 4 12 1 15 6 10 8 9 2 14 7 11 16 5 13 3 --file build/prime-open/windows/sweep.jsonl
```

For the extra compiler test on Linux, use Rust's matching `llvm-tools-preview` component. The script screens unmodified Rust source with multiple settings and the stock binary. It records one warm-up and three one-second qualifying runs per build. The profile-guided build has a separate two-second training run. The winner advances to an independent set of five-second trials against the original Astra executable and C with the GCC options from the [first race](../primes/). The selected code is rechecked against an independent sieve.

```sh
python3 benchmarks/prime-open/tune.py
python3 benchmarks/prime-open/race.py --directory build/prime-open/linux/challengers/final --workers 1
```

On Windows we tested the best Linux target with additional optimisation settings, again starting from the original Rust source. The winner raced against the identical Astra executable with one worker and eight workers. Rerun the packager after this test to add `tuned.cmd` to the rematch folder and ZIP.

```powershell
python benchmarks/prime-open/tune.py
python benchmarks/prime-open/race.py --directory build/prime-open/windows/challengers/final --workers 1 8
python benchmarks/prime-open/pack.py
```

To run the separate precomputed exhibition, use Linux with SBCL, LDC, and Clang++. The D program runs its full leaderboard, the Lisp file runs both versions, and the C++ program runs its parallel and single-worker versions. Only the relevant precomputed lines enter the exhibition summary.

```sh
python3 benchmarks/prime-open/precomputed.py
```

The measured PC used project-local toolchains under `build/prime-open/tools`. The scripts also accept tools on the usual search path. No benchmark requires a game install, an asset file or a change to the game.
