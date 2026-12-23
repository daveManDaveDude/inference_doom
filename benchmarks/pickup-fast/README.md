# A faster hand-written pickup check for Windows x86

[Final 422-byte result](FOLLOWUP.md) · [Initial comparison](RESULTS.md) · [Controlled tests](EXPERIMENTS.md) · [Final disassembly](balanced.disasm.txt) · [40 rounds](final40.csv) · [20 rounds](holdout.csv)

This experiment uses the [v2.2.0 Windows build](https://github.com/daveManDaveDude/inference_doom/tree/v2.2.0) and the [original C benchmark](../../benchmarks/pickup) at local commit `b7002d9`. The Windows and Apple Silicon sources stay unchanged. The release EXE remains the input to every test.

## Which copy to inspect

| Test name | Files for the hand-written bytes | What it tests |
| --- | --- | --- |
| `balanced` | [XY](xy-nine.hex), [dispatch](collect-front.hex), [writes](both.hex), [tail](collect-end.hex), [calls and remaining bytes](holdout.hex) | Final 422-byte SSE2 copy. Keeps the nine-instruction distance miss and uses the three spare bytes to improve successful collections. |
| `fast` | [XY](xy.hex), [body](body.hex), [finish](finish.hex) | Main candidate. SSE2 loads both coordinates and SSE arithmetic operates on two binary32 values together. |
| `nine` | [XY](xy-nine.hex), [body](body.hex), [finish](finish.hex) | Same routine with PSHUFD in place of MOVAPS and SHUFPS. Saves one instruction on every call and two bytes in the file slot. |
| `sse` | [Body](sse-body.hex), [finish](finish.hex) | Keeps the original SSE and CMOV requirement. Clears unused lanes explicitly and compares zero-extended IDs. |
| `aligned` | Same source as `fast` | Moves the entry to a 64 KiB boundary like GCC -O3 (ESI). Only the displacement to the common sound routine differs. |

The original 40-round test and its 20-round repeat measured `fast`, `nine`, `sse` and the alignment control. A separate 24-round study tested four extra ways to handle successful collections. The final copy is the version named `both` in that study. We froze it before starting a new 20-round comparison, then ran an independent 40 rounds on the same executable. The final comparison replaces the duplicate alignment control with `balanced`. The other 19 methods are unchanged. Each report uses its own measurements.

The 419-byte copy sets the timer with a push and a pop to memory. The final version spends two bytes to store 88 directly. The last byte buys a conditional item count update in place of BT and ADC, so an unflagged item avoids the counter write. These changes keep the same object removal, message, flash and audio behaviour.

The [old routine](astra.disasm.txt) spends 13 instructions on a distance miss. The [GCC -O3 disassembly](esi_sp.disasm.txt) shows how to defer the register saves. The main copy tests distance before saving a single integer register and lets the common case return without a taken branch. The two memory loads each copy exactly eight bytes. MOVSD here is a bitwise load. SUBPS, MULPS and ADDSS still perform the two binary32 subtractions, two products and sum, in the same order within each coordinate. UCOMISS and JBE preserve the original handling of unordered values. The second height comparison rejects unordered height differences.

Only a nearby object needs the six register saves. The SSE2 copies start loading Z and the kind while saving registers. The search checks the original 25 rows in order with two comparisons per loop. The counter runs from −25 through −1, relative to the address immediately after those 25 rows. A low-word match only succeeds if the high word is zero. The message pointer includes a matching bias of 25 × 64 bytes. No extra table is involved.

The private refill code is inline and shared. A zero ECX identifies a single refill. A nonzero ECX still points at the four backpack quantities. In the fixed table, bit 3 identifies the two quantities subject to halving on a drop. The backpack starts with amount and slot zero. The power multipliers are only 0, 1 and 2. [The build checks these assumptions](build.py) before any test. A change to that table requires a new review.

## How the bytes reach the executable

[final.hex](final.hex) and [holdout.hex](holdout.hex) supply the benchmark addresses, fixup offsets and literal CALL bytes. [standalone.hex](standalone.hex) supplies the CALL bytes for the preferred game address `0x4022D3`. A line starting with `+` copies a complete hex file in these three manifests. The distances, machine instructions, operands and control transfers are written out literally. There is no branch resolver, code generator or instruction encoder for the new routines.

The benchmark compiles the C competitors and test infrastructure. Its linker reserves empty slots. [manual.py](manual.py) copies the literal routines into those slots and records their address fields in the test image's relocation data. The game copies use no toolchain. [standalone.py](standalone.py) copies the existing image, replaces the 422-byte slot at file offset `0x16D3` and copies eight literal HIGHLOW words at `0x831F40`. One or three unused bytes in the shorter alternatives are explicitly zero-filled. All surrounding bytes, code addresses, assets, imports and PE sizes stay fixed.

The common input image is exactly **8,699,904 bytes** with SHA-256 `b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807`. [standalone.json](standalone.json) gives output image digests. [game_audit.json](game_audit.json) gives complete code counts. The source and results archive excludes executables, game assets and raw playthrough captures.

## What stays fixed

All implementations read the same 104 bytes of pickup data, consisting of 25 four-byte records at `0x400290` and four backpack quantities at `0x4002F4`. The 256-byte player starts at `0x500100`. The 768 objects at `0x560000` use an 84-byte stride. The message base is `0xA02000`. The three sound pointers at `0xA00208` feed the original 44-byte sound queue at `0x4031F5`. Windows applies one common ASLR slide. [layout.h](layout.h) gives the offsets and [pickup.c](pickup.c) gives the matching C algorithm.

The game passes the object in ESI and requires all seven general registers and the stack to survive. The two GCC ESI builds accept that exact interface. The six ordinary fastcall builds use a ten-byte entry adapter, plus a seven-byte sound bridge for MSVC. The six direct controls omit the entry adapter and assume a caller that follows the compiler ABI. Direct controls are reported separately. The empty control is just a return through the same batch driver.

[identity.py](identity.py) checks that replay, validation, single-stepping and timing execute the same bytes. It resolves the two MSVC calls to the same sound bridge before normalising their distances. Where the previous benchmark is present, the script verifies its compiler routines, original routine, table, sound code, EXE and input command digests as well. [variants.json](variants.json) includes compiler flags.

## Verification and instruction counts

* [routes.py](routes.py) records 3,495,009 calls across the Hangar, episode and secret routes. It verifies state and PCM, then checks all BGRA frames against the unchanged [reference hashes](../../checks/verify.py). The hashes cover the [initial candidates and compiler builds](pixels.json), [eight additional controls](mechanism_pixels.json) and [final copy](holdout_pixels.json).
* [validate.c](validate.c) reconstructs each staged input and checks all 504 output bytes for each build. It also checks the 250 balanced collections, 143,360 deterministic boundary cases, all 65,536 low-word IDs and their 65,536 high-word aliases. Register sentinels and the return path verify the calling convention.
* [audit.py](audit.py) follows disassembled branches from each entry. The byte count covers through the last reachable instruction including internal padding. It excludes trailing padding and shows any bridge costs separately. Each new address field must match a relocation record. [audit_standalone.py](audit_standalone.py) checks all direct transfers, every code relocation, the one caller of pickup and the sole exit to the existing sound routine in each complete EXE. Disassembly skips explicit trailing fill in the fixed slot.
* [trace.c](trace.c) single-steps each of the 316 calls that pass the XY check, all 250 generated collections and 160 widely spaced misses per version. It counts from entry through return, including sound, any adapters and helpers. Validation checks the XY condition on all inputs. The disassembly proves the other 3,494,693 calls share a fixed path for each implementation. Multiplication by this exact count plus the 316 individual traces yields the replay instruction total. These are reconstructed architectural instruction counts. Tracing is disabled during timing.
* [standalone.py](standalone.py) checks the baseline with the release image verifier and compares every changed byte of each experimental image against the literal replacements. It points the repository's gameplay tests at a separate EXE and output directory. The original image hash requirement continues to apply to the original file. The original state, sound, graphics and portable save references apply to all copies.

## Measurement

The host ran Windows 11 build 26300.10251 on a Ryzen 7 8700F. [sample.h](sample.h) checks that physical core 6 maps to logical processors 12 and 13, then pins the measuring thread to 12. The 20 methods rotate through all positions twice, giving 40 scheduled rounds per workload. The earlier experiment had 16 methods and 32 rounds. The order of the five workloads changes every round. Calibration targets 240 ms per observation after warm-up. No frame rendering or tracing runs alongside the measurements.

The independently shuffled repeat starts a fresh process with seed `0x6ab21473` and one full rotation of 20 rounds, using the same timing engine and filters. It has separate raw windows and analysis files. Its purpose is to check repeatability without replacing any rejected windows in the main run. Two [additional experiments](EXPERIMENTS.md) examine how saving registers, branching, setting timers and updating counters affect the result.

1. **Recorded calls** use the full 3,495,009-call sequence including state setup. The longest all-miss block has 205 calls and is also tested separately.
2. **Nearby calls** use all 316 cases that passed the planar check. The collection test selects just the 157 successes. Each case restores the original snapshot before calling the routine.
3. **All items** uses ten ordered runs through 25 types. Each skill is tested with and without the selected dropped items. These are synthetic inputs.

[bench.c](bench.c) stores every attempt. It accepts a scheduled fraction of 97% to 100.5%, sibling activity below 12%, frequency between 3 and 5.6 GHz, plausible positive meter deltas and energy-meter intervals within 0.5% of QPC. Failed windows are retained and retried up to four times. The analysis uses accepted windows only. Core and package energy include other activity in their respective domains. Package energy already contains core energy.

The primary timing counter is [QueryThreadCycleTime](https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-querythreadcycletime). Its ticks here track the roughly 4.10 GHz reference clock. The machine did not expose usable per-thread PMU counts. The separate estimate of active core clocks multiplies elapsed QPC seconds by the observed PDH Actual Frequency and thread cycles divided by the timestamp-counter delta. Elapsed time uses QueryPerformanceCounter independently. [meter.h](meter.h) reads the processor's core and package RAPL counters through the [Windows Energy Meter Interface](https://learn.microsoft.com/en-us/windows-hardware/drivers/powermeter/energy-meter-interface). The conversion is 3.6 nJ per picowatt-hour. They measure the CPU domains. Wall-socket energy would require an external meter.

All timings and energies include identical input preparation and batch calls for that workload. The empty loop can overlap with the routine on an out-of-order CPU. The incremental columns in [summary.csv](summary.csv) therefore describe differences from a control. They cannot isolate the cost of one instruction. [paired.csv](paired.csv) gives within-round percentage differences relative to five named controls. The interval uses two-sided order statistics with at least 95% binomial coverage assuming independent rounds. This describes repeatability on one host. Adjacent windows can share noise, and there is no multiple-comparison adjustment. The principal comparison is `fast` versus `esi_sp` on the recorded calls.

## Reproduce the work

From the repository root, run `python -B benchmarks/pickup-fast/recheck.py` for an offline check. In the extracted kit, run `python -B recheck.py` from its `pickup-fast` directory. This verifies the file digests, recomputes all three reports and their result tables in a temporary copy, then compares them with the supplied results. Python 3.11 or later is enough. No game, compiler or hardware counter access is needed for this check.

To rerun the analysis or native tests, work in a fresh directory inside `build` so the tracked results stay intact. From a fresh checkout with the Windows release built, use the following commands. If you already extracted the kit into `build`, skip the copy step.

```powershell
Copy-Item -Recurse -LiteralPath benchmarks\pickup-fast -Destination build\pickup-fast
Set-Location -LiteralPath build\pickup-fast
```

The following commands recompute the tables individually using only the Python standard library.

```powershell
python -B analyse.py
python -B analyse.py repeat.csv repeat_
python -B items.py
python -B controls.py analyse
python -B experiment_report.py
python -B analyse.py holdout.csv holdout_
python -B analyse.py final40.csv final40_
python -B sensitivity.py
python -B items.py holdout
python -B holdout_report.py
python -B report.py
python -B check_results.py
python -B check_results.py repeat_
python -B check_results.py holdout_
python -B check_results.py final40_
```

A native run also requires the checkout's `build/DOOM.exe` and source, with these benchmark files in a direct child of `build`. The measured system used Python 3.13.7, MSYS2 MinGW32 GCC 16.1.0 Rev5, binutils 2.46, Clang 22.1.3 and MSVC 19.51.36256 targeting x86. [build.py](build.py) gives the local MSYS2 and Visual Studio paths. The measurement step needs access to the specified Windows energy counters and processor topology. The dry run needs no energy counters. The executable copies and the release checks can run without a compiler.

```powershell
python -B build.py prep capture validate trace bench
python -B routes.py | Tee-Object -FilePath replay.log
python -B routes.py --pixels | Tee-Object -FilePath pixels.log
.\validate.exe | Tee-Object -FilePath validation.log
.\trace.exe | Tee-Object -FilePath trace.log
python -B audit.py | Tee-Object -FilePath audit.log
python -B identity.py
python -B standalone.py fast --render-all --window | Tee-Object -FilePath standalone-fast.log
python -B standalone.py nine --render-all --window | Tee-Object -FilePath standalone-nine.log
python -B standalone.py sse --render-all --window | Tee-Object -FilePath standalone-sse.log
.\bench.exe dry
.\bench.exe measure
.\bench.exe repeat
python -B controls.py prepare
Push-Location ..\pickup-register-test
.\bench.exe compare
.\bench.exe collect
Pop-Location
python -B controls.py render
python -B controls.py collect
python -B experiment_report.py
python -B holdout.py prepare
python -B standalone.py balanced --render-all --window | Tee-Object -FilePath standalone-balanced.log
python -B audit_standalone.py
Push-Location ..\pickup-confirm
.\bench.exe repeat
.\bench.exe measure
Pop-Location
python -B holdout.py collect
python -B holdout.py full
python -B analyse.py
python -B analyse.py repeat.csv repeat_
python -B items.py
python -B analyse.py holdout.csv holdout_
python -B analyse.py final40.csv final40_
python -B sensitivity.py
python -B items.py holdout
python -B holdout_report.py
python -B report.py
python -B check_results.py
python -B check_results.py repeat_
python -B check_results.py holdout_
python -B check_results.py final40_
```

To make just the four local copies from the original, run `python -B standalone.py`. The final copy is `DOOM-balanced.exe`. See [its standalone test log](standalone-balanced.log). The diagnostic tests use a separate sibling directory called `pickup-register-test`. The final comparison uses `pickup-confirm`. Start fresh native runs in a checkout where these names are unused. This protects any measured samples. The optional source zip goes beside the main directory. All other outputs stay inside the experiment directory.

The benchmark and the new literal routines follow the project's GPL-2.0-or-later terms. See [licence](../../COPYING.md) and [credits](../../NOTICE.md) in the repository or the two files included with the zip.
