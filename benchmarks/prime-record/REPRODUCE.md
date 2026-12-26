# Run the Astra 3 challenge

The scored binaries target native Windows x64 on a Ryzen 7 8700F. Astra 3 requires AVX2, AVX-512F, AVX-512BW, AVX-512 VBMI2, BMI1 and BMI2. It checks support before starting the race. The previous Astra 2 build remains in its original directory.

## On this PC

Open [race.cmd](race.cmd) for two five-second rounds with both programs, one in each order. It verifies both executables and their results first. The launchers require Python 3.10 or newer. A new timestamped JSONL file goes into `build/prime-record/windows`. In the Windows zip, extract everything together and use its copy of `race.cmd`. It writes logs beside the launcher.

Run these commands from the repository root.

```powershell
# A single five-second run of Astra 3 after a one-second warm-up
python benchmarks/prime-record/challenge.py --workers 8 --solo --rounds 1

# The full scored comparison, about two minutes
python benchmarks/prime-record/challenge.py --workers 8 --rounds 12

# Extra measurements on one and sixteen workers
python benchmarks/prime-record/challenge.py --workers 1 16 --rounds 4

# A single sieve with count, largest prime and sum, without a timer
.\build\prime-record\windows\astra3-sieve.exe
```

In the portable kit use `python challenge.py` with the same arguments. The launcher selects one logical CPU from each physical core by default. The [shared launcher code](../prime-open/race.py) sets the allowed processors before creating the child process and checks the inherited mask. Windows schedules workers within that mask. The single-worker default is logical CPU 6. Timing the EXE directly with `--threads 8 --seconds 5` leaves CPU selection to Windows.

## Check the archived results offline

```powershell
python benchmarks/prime-record/report.py
python benchmarks/prime-record/audit_record.py
```

These commands need Python and the four benchmark folders in the source archive. The report verifies the log structure, run order, CPU masks, final counts, baseline digest and the coverage of the exhaustive test. The audit verifies the bytes against the listing, branch destinations, arithmetic tables, scratch bounds and number of marks. It also builds the standalone program and runs it on Windows. To create just the 4,096-byte Windows program, use `python benchmarks/prime-record/standalone3.py`.

## Rebuild the measured programs

The comparison uses the [pinned Primes checkout](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8), the earlier [Astra 2 build](../prime-next/REPRODUCE.md) and the [Rust adapter](../prime-open/astra.rs). On a fresh checkout the preparation script invokes the earlier build first. The initial Git fetch needs network access. Cargo then runs offline. Use Git, Rust with the Windows MSVC toolchain, the Windows SDK and Clang with LLD. The recorded versions were rustc 1.99.0 and Clang 22.1.3. Use the same rustc for both builds.

```powershell
python benchmarks/prime-record/prepare_record.py
python benchmarks/prime-record/disassemble3.py
python benchmarks/prime-record/check_limits.py
python benchmarks/prime-record/controls.py
python benchmarks/prime-record/workers.py
python benchmarks/prime-record/audit_record.py
python benchmarks/prime-record/bundle.py
```

The hand-written [kernel](astra.hex) is wrapped as literal binary data in a linkable object. The build checks for one exact copy in each linked program. It copies the previously measured Astra 2 executable and verifies its hash. The Astra 3 build uses its own Rust workspace and target directory. Only the CPU feature check in the adapter changes. The timer, command-line parser, allocation, `black_box`, worker creation, joins and final validation are the same. Both programs print `Astra_w30`. The log distinguishes them by filename and digest.

The Rust verifier compares every integer at 523 limits against both CokieMiner and a reference sieve. The independent C tests check 9,368 passes with two initial buffer fills, another 40,192 around boundaries and 10,416 with inaccessible guard pages. The exhaustive test then compares every valid wheel bit with Eratosthenes and tests buffer canaries for each limit from 5 to 10,000,000. Only the race commands produce five-second scores.

The additional measurements and exhaustive test refuse to overwrite their existing logs. Use `--file` with a fresh path for subsequent runs. Run timed jobs separately. The optional listing refresh needs LLVM’s `llvm-objdump`.

The bundles go to `build/prime-record/prime-record-windows.zip` and `build/prime-record/prime-record-source.zip`. The [recorded manifest](results/windows.jsonl) is the first line of the main JSONL file. Local rebuilds may produce different executable hashes. The literal kernel is pinned to SHA-256 `3d9095b3dcc4c45de7da1f88ab072eb615073a4bf7ed16cf120570a466438a43`.
