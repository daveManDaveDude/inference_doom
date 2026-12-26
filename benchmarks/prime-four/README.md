# Astra 4 and the three million challenge

[Illustrated report](../../output/pdf/astra-prime-sieve.pdf) · [Article](../../docs/astra-prime-sieve.md) · [All results](RESULTS.md) · [How the instructions work](METHOD.md)

Astra 4 scored **3,007,353** sieves through one million on a Ryzen 7 8700F. Subtracting the eight workers’ final passes leaves at least **3,007,345 inside five seconds**. Four of twelve scored runs cleared the line. The median was 2,994,932.5. A 3,043,489 development run stays separate.

The [hand-written kernel](astra.hex) tracks eight repeating patterns together, mirrors half-periods and shares address calculations between nearby factors. Compare the [earlier Clang output](clang3.disasm.txt) with [Astra 4](astra.disasm.txt). Clang also gained 12.83% when we [widened one index](controls4.py) in the [C implementation](matched4.c). Compare [the first translation](clang4.disasm.txt) with [the wider version](index4.disasm.txt). Astra 4 won all twelve eight-core rounds against that faster build with a median paired lead of **4.65%**. The new kernel uses 12,065 bytes of instructions and 33,984 bytes of scratch space per worker.

## Verify the saved results offline

Use Python 3.10 or newer from the repository root. These four commands use the standard library. They work without running the x86 code.

```powershell
python benchmarks/prime-four/audit4.py
python benchmarks/prime-four/report4.py
python benchmarks/prime-four/results4.py
python benchmarks/prime-four/test_four.py
```

The [audit](audit4.py) checks instruction bytes, branch destinations, scratch bounds, pattern symmetry and the product schedule. The [score checker](report4.py) checks the build records, source hashes, timing, CPU masks, launch order and coverage of all 9,999,996 supported limits for each new kernel. The [table generator](results4.py) checks the published results by default. Use `--write` to regenerate them from the archived observations.

## Run on this PC

Open [race.cmd](race.cmd) for a five-second Astra 4 attempt after a one-second warm-up. This uses the local builds under `build/prime-four/windows`. In the portable Windows kit, extract everything together and use its copy of `race.cmd`. The timed launcher checks all six binaries and runs all six verifiers. It needs Python 3.10+ and writes a fresh timestamped JSONL log. To run the sieve once without a timer or Python, use `astra4-sieve.exe` in the kit.

```powershell
# A single timed run after the warm-up
python benchmarks/prime-four/race4.py --workers 8 --rounds 1 --solo

# Twelve rounds with all six programs
python benchmarks/prime-four/race4.py --workers 8

# The complete schedule, including one worker and sixteen workers
python benchmarks/prime-four/race4.py
```

In the extracted kit use `python race4.py` with the same options. The measured Windows builds target this CPU. Astra 4 requires AVX2, BMI1/2, AVX-512F/BW/VL/VBMI/VBMI2 and GFNI. The C code uses `-march=native`. The race assumes eight physical cores. The full schedule needs sixteen logical processors. On this PC eight workers shared logical processors 0, 2, 4, 6, 8, 10, 12 and 14. One worker used CPU 6. Windows scheduled the threads within each mask.

Each build ran alone. At eight workers each occupied each position twice, with every ordered pair of neighbours appearing twice within rounds. The [raw log](results/windows.jsonl) contains a header, excluded warm-ups as round zero and all scored launches. Use the JSON field `name` to identify the kernel. The Rust adapter prints `Astra_w30` for every build. The [independent C timing](results/diagnostics.jsonl) used CPU 8 and one-second rounds. Only the C driver reports thread cycles. We did not measure sieve energy.

## Rebuild on Windows x64

Use a fresh build directory, Git, Python 3.10+, the Visual Studio x64 C++ tools and Windows SDK, Clang with LLD and llvm-objdump, and Rust with Cargo for the MSVC target. The measured versions were Clang 22.1.3 and rustc 1.99.0. The first step prepares [Astra 3](../prime-record/REPRODUCE.md) if necessary. It may fetch the [pinned Primes source](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d). Cargo builds offline. Each pass uses the upstream Rust worker and clock, a fresh result and the same validation procedure.

Run each line to completion before starting the next. Keep other heavy work off the machine during measurements. Preserve earlier logs before repeating. The build and scoring scripts create their own files under `build/prime-four/windows` and refuse to replace existing measurement logs.

```powershell
python benchmarks/prime-four/build4.py
python benchmarks/prime-four/check4.py astra4
python benchmarks/prime-four/qualify4.py --recorded
python benchmarks/prime-four/freeze4.py
python benchmarks/prime-four/check4.py clang4
python benchmarks/prime-four/controls4.py
python benchmarks/prime-four/disassemble4.py
python benchmarks/prime-four/race4.py --file build/prime-four/windows/windows.jsonl
python benchmarks/prime-four/diagnostics4.py
python benchmarks/prime-four/check4.py index4
python benchmarks/prime-four/check4.py size4
python benchmarks/prime-four/report4.py --folder build/prime-four/windows
python benchmarks/prime-four/standalone4.py
python benchmarks/prime-four/windows_kit.py
```

The recorded mode recompiles all sixteen C test executables. It requires byte-for-byte equality with the original tests, reads the original selection and creates no new qualification scores. The disassembler checks all four listings against the archive. Timestamp fields in Windows objects and Rust-linked files can differ even when the instructions match.

To hold a new qualifier instead, omit `--recorded`. The qualifier then times sixteen settings in five shuffled rounds on CPU 6. A new screen can select another winner. The wider index uses the winning flags. The size control uses the smallest code section from the screen. The two older entries reuse the earlier Astra 3 and matching Clang binaries where available. A clean build can have different hashes. The standalone program needs only Python and the local source templates to build. It prints 78,498 primes, largest 999,983, sum 37,550,402,023. The Windows kit generator checks the extracted copy of `output/astra-prime-sieve-windows.zip`.

## Regenerate the illustrated report and evidence kit

Run `python benchmarks/prime-comparison/illustrate.py` with ReportLab and the [fonts listed here](../prime-comparison/README.md#read-the-results-offline). The renderer uses this edition’s original creation time for reproducible output unless you set `SOURCE_DATE_EPOCH`. Run `python benchmarks/prime-four/evidence.py` with pypdf and pdfplumber to verify the PDF, package the six directories and retest the extracted source and results. This writes `output/astra-prime-sieve-evidence.zip`. The repository contains the source, logs, listings and PDF. The ZIP files and executables are generated locally.

Thanks to Dave Plummer and the Primes contributors, particularly CokieMiner and msubra. See [our licence](../../COPYING.md) and [CokieMiner’s licence](CokieMiner-LICENSE.txt). These results are local to this PC.
