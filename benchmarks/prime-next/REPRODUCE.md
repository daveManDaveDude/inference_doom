# Reproducing the record attempt

Run commands from the repository root. The three sieve experiments are separate from the game. Python 3.10 or later is needed for scripts. The two Astra kernels require x86-64 with AVX2, AVX-512F/BW and BMI1/2. The measured Rust builds target the Ryzen 7 8700F. Rebuild on other machines and check the CPU masks before comparing scores.

## Standalone program

```powershell
python benchmarks/prime-next/standalone.py
.\build\prime-next\windows\astra2-sieve.exe
python benchmarks/prime-next/audit.py --standalone
```

The first command needs only Python and the checked-in hex files in this experiment and [the first standalone build](../primes/standalone/). It writes 3,072 bytes. The audit checks instruction boundaries, branch and call targets, reachability, wheel coefficients, bounds, operation counts and the output of the PE on Windows. It uses the saved listing. To regenerate that listing after preparing the native builds, use `python benchmarks/prime-next/disassemble.py` with LLVM installed.

## Running the Windows rematch

On the original PC use [race.cmd](race.cmd) or extract `build/prime-next/prime-next-windows.zip` and double-click its copy. It starts with the two independent verifiers, runs two five-second rounds in opposite orders and saves a new timestamped JSONL file. The quick three-configuration race takes about 67 seconds. In a terminal, for only the eight-worker run, use

```powershell
python benchmarks/prime-next/rematch.py --quick --workers 8
```

Each benchmark executable can also be called directly with `--threads 8 --seconds 5`. The Python runner applies the processor mask before process startup and checks that the child inherited it. Both Astra versions deliberately keep the same adapter and printed name. The paths, their SHA-256 digests and the JSONL `name` field distinguish them.

## Building the timed programs

Use Git, native Rust and Cargo, and either the Visual Studio x64 C++ tools with Clang, LLD and Windows SDK, or GCC and GNU binutils on Linux. The measured builds used Rust 1.99.0. The [prior experiment](../prime-open/REPRODUCE.md) supplies the verified original executable and the prepared Rust workspace. If missing, preparation runs its fetch and build first. A clean checkout needs network access to the pinned [Primes repository](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d), after which Cargo uses offline mode. Locally installed toolchains under `build/prime-open/tools` are detected automatically. Both Astra builds must use the same compiler version for the surrounding harness.

```powershell
python benchmarks/prime-next/prepare_next.py
python benchmarks/prime-next/rematch.py --rust --workers 8 1 16
python benchmarks/prime-next/stages.py
python benchmarks/prime-next/sweep.py
python benchmarks/prime-next/sizes.py
python benchmarks/prime-next/check_all.py
python benchmarks/prime-next/pack.py
python benchmarks/prime-next/test_package.py
```

For Ubuntu under WSL2 run the following from the same directory in the Linux shell.

```sh
python3 benchmarks/prime-next/prepare_next.py
python3 benchmarks/prime-next/rematch.py --rust --workers 8 1 16
```

Preparation uses a separate Cargo target directory. The only change to the Astra runner is the link input. Clang on Windows and objcopy on Linux package the hand-written bytes, and the build checks for an exact copy in the linked executables. The two upstream timer files and the adapter are compared to their sources. On this PC the original Astra and tuned Rust binaries from the previous experiment are copied after checking hashes. A new checkout builds the same Rust source with the previously chosen flags.

| Program | Compilation settings for the Rust code |
|---|---|
| Both Astra runners | Release profile, `-C target-cpu=native` |
| Tuned Rust on Windows | Release profile, `-C target-cpu=znver3 -C llvm-args=-unroll-threshold=50` |
| Tuned Rust on Ubuntu | Release profile, `-C target-cpu=znver3` |

The full three-way race rotates through every ordering twice. One worker uses CPU 6. Eight workers use logical CPUs 0, 2, 4, 6, 8, 10, 12 and 14 on the test machine. Sixteen workers use all of them. Guest CPU numbers in WSL2 do not guarantee placement on the same host cores. The worker sweep uses four two-second runs per count after warm-up and is scored separately.

The optional exhaustive check takes several minutes. It uses one process per physical core and runs separately from the timed races. Each process checks a different arithmetic progression of limits. The checker computes an independent reference for each million-number interval, compares every in-range wheel bit, and checks 64 bytes of guards at both ends of both buffers. To stop at the benchmark size, use `python benchmarks/prime-next/check_all.py --through 1000000 --file build/prime-next/first-million.jsonl`.

## Checking results

```powershell
python benchmarks/prime-next/report.py
python benchmarks/prime-next/test_report.py
```

The report checks the archived logs, including the original opponents' hashes, and prints the statistics. To inspect a new main race, pass its path to `report.py`. All race scripts refuse to overwrite logs. Use `--file` for a different path. On Windows the controls default to `build/prime-next/windows/controls/stages.jsonl`. The worker sweep and size checks default to `sweep.jsonl` and `sizes.jsonl` under `build/prime-next/windows`. The latter uses the main Rust timer at 100,000 and 10,000,000 with CPU 6. Run only one timing command at a time.

The [controls](stages.py) use private copies of each kernel. They call the selected dense routine with the real output length and an early factor limit of 149². Each isolated second stage resumes after the normal register saves, at the first factor search or slab calculation. The old sparse loop has both cutoff comparisons set to 149. [The wrapper](stages.c) calls the two functions in the same way for all four combinations. Each executable must pass the 9,368-case reference test before it can be measured. The tests use fresh allocations and the [original C experiment's timer](../primes/race.c). These one-second scores are for comparing stages within that test only.
