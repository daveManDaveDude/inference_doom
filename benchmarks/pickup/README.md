# Windows x86 pickup experiment

[Results](RESULTS.md) · [C implementation](pickup.c) · [Memory layout](layout.h) · [Per-call measurements](summary.csv)

This is a separate benchmark of the Windows [v2.2.0](https://github.com/daveManDaveDude/inference_doom/tree/v2.2.0) pickup routine, dated 23 December 2026. It reads a local release EXE. All new files live under the benchmark directory. Neither the original EXE nor the game sources are rewritten.

## Reproduce the results

The CSV analysis needs only Python 3.11 or later. From the repository root, make a working copy under the ignored build directory. Use a fresh directory name for each experiment to preserve earlier measurements.

```powershell
Copy-Item -Recurse -LiteralPath benchmarks\pickup -Destination build\pickup-test
Set-Location -LiteralPath build\pickup-test
python -B analyse.py
python -B report.py
python -B check_results.py
```

For a fresh native test, put these files directly in a directory such as `build/pickup-test/` inside an Inference DOOM checkout with the v2.2.0 Windows build at `build/DOOM.exe`. Use a fresh directory for new measurements to keep the originals. From the benchmark directory run the following.

```powershell
python -B build.py prep capture validate trace bench
python -B routes.py
python -B routes.py --pixels
.\validate.exe
.\trace.exe
python -B audit.py
python -B identity.py
.\bench.exe dry
.\bench.exe measure
python -B analyse.py
python -B report.py
python -B check_results.py
```

* The measured PC ran Windows 11 build 26300.10251 on an AMD Ryzen 7 8700F with 8 physical cores and 16 logical processors. Python was 3.13.7. The 32-bit toolchain used MSYS2 MinGW32 GCC 16.1.0 Rev5, GNU binutils 2.46, Clang 22.1.3 and MSVC 19.51.36256 for x86. [build.py](build.py) locates the installed Visual Studio 18 Community and MSYS2 paths. Adjust these paths for a different installation. [variants.json](variants.json) gives every compiler flag.
* `dry` checks the timing loops without using energy counters. The hardware test checks that physical core 6 maps to logical processors 12 and 13. The CPU energy devices must expose the same RAPL channel names and units. For a different topology, adjust [sample.h](sample.h) and its two PDH paths. A failure to open a meter stops the measurement. No assumed wattage is substituted. No drivers are installed and no power settings are changed.
* `measure` writes [confirmed.csv](confirmed.csv). Each accepted observation covers approximately 0.24 seconds. The full run takes about 11 minutes on this machine. The optional `pilot` and `repeat` modes write separate files. The precise timings depend on clock speed, placement and other work.
* The 172 MB call recording, converted game data, programme images and frame buffers stay local. After verification the portable results consist of source, hashes, logs and aggregate or per-sample data only.
* The final figures use the expanded 32-round run alone. The preliminary run tested six C builds while other validation work took place. The expanded run included the two additional ESI builds and the isolated set of 157 real collections. Rendering had finished before it started. No data from the preliminary run was pooled into the results.

## What the C code implements

[The original byte source](../../native/text/08-pickups.hex) contains three functions. Player damage finishes before the tested entry point. The experiment covers `@pickup` (372 bytes, 124 instructions) and its private helper `@refill` (50 bytes, 17 instructions). A shared [sound queue](../../native/text/14-audio.hex) adds 44 bytes and 15 static instructions to either side. We charge its executed instructions and its measured time and energy on every path that uses it.

Both implementations perform a single-precision squared XY distance test, a vertical reach check, then the same ordered scan of 25 records. The C code follows the same health, armour, key, power, ammo, weapon and backpack branches. It preserves dropped-item halving before the skill multiplier, the new-weapon exception at the ammo cap, one-time capacity doubling, message offsets, sound selection, item counting, removal and flash. Branches and the scan may be unrolled by a compiler. No alternate lookup structure or precalculated answers are provided.

| Data | Preferred address | Contents |
| --- | --- | --- |
| Pickup records | `0x400290` | 25 × 4 bytes, type as a 16-bit word, amount and target as bytes |
| Backpack | `0x4002F4` | 4 one-byte quantities |
| Mute | `0x500018` | 32-bit flag |
| Player | `0x500100` | 256 bytes with original offsets |
| Objects | `0x560000` | 768 slots, 84-byte stride |
| Audio | `0x570500` | 160-byte window including voice index and 8 channels |
| Shared constants | `0xA00044`, `0xA00070`, `0xA00088` | +56, 36² and −8, all binary32 |
| Sound pointers and message base | `0xA00208`, `0xA02000` | Three 32-bit sample pointers and 64-byte message stride |

The 104-byte pickup table is identical in all tests. The eight bytes directly after it are firing sounds for a different routine. Windows relocates the whole test image together. Addresses in the table above share the same slide, as they do in the game. [game.S](game.S) includes the original machine bytes from the release. The build checks those bytes against both the source hex and the EXE. The only change in the replay harness's copy of the caller is the destination of one call to an observer. The timing harness has no observer and contains only the original pickup, refill and sound code from the game.

## Two ways to call the C routine

The game supplies the object pointer in ESI. The routine preserves all integer registers. Three compilers build the same C translation at size and speed settings. In the ordinary fastcall builds, a 10-byte, five-instruction entry adapter preserves the integer registers and passes the object in ECX. MSVC also needs a 7-byte, two-instruction bridge from ECX to EAX at the sound call. These costs are included in game-compatible results. Direct fastcall measurements remove the entry adapter and keep the sound bridge where necessary. They represent a caller that knows the compiler ABI.

Two further GCC builds use a GNU C register declaration for ESI and mark EAX, ECX and EDX callee-saved. The other integer registers already have that property under the standard calling convention. These builds also use frame-pointer omission and Zen 4 tuning. GCC generates all instructions in both routines. The compiler can defer saving registers until after the first branch. All game-compatible paths are checked with sentinels in seven registers and a balanced stack. The normal fastcall controls are labelled separately because they make a weaker guarantee.

## Verification and counts

1. [routes.py](routes.py) replays the 1,604-frame Hangar, 24,650-frame episode and 5,760-frame secret recordings from the original test suite. The no-render pass records the object slot, the exact object bytes and the player, audio and mute bytes at each call. Unchanged bytes are delta encoded. The optional pixel pass hashes 320 × 200 BGRA frames incrementally with Windows CNG. Both passes compare state and PCM against [the existing reference](../../checks/verify.py). [pixels.json](pixels.json) contains all three hashes by route and build.
2. [cases.h](cases.h) reconstructs input blocks. A slot appears only once per block. All state changes are staged before entering its common call loop. A successful call is always last in its block. Pointer fields inside snapshots follow the new process's relocation. [validate.c](validate.c) independently reconstructs the serial recording and checks every staged input and every 504-byte output against the original. It also checks the all-item sequences, the repeatable miss batch and 143,360 deterministic cases with seed `0x49965d27`. These include unknown and high-word item IDs, unordered coordinates, adjacent floating-point boundary values, caps, ownership, skill, sound and drop cases.
3. [audit.py](audit.py) follows the reachable branches of the final x86 disassembly. Code sizes include internal alignment and exclude final padding. The object size and padding are separate columns. Static instruction counts cover reachable instructions. The PE fixup count is the number of address fields inside each body. Shared data and the common sound routine are accounted for separately.
4. [trace.c](trace.c) uses native x86 single-stepping in a separate process. It counts from the first instruction through the return, including helper calls, the applicable adapters and sound. It excludes the test caller. Every one of the 316 in-range cases and all 250 generated collections are traced. For the remaining 3,494,693 calls, validation checks the exact distance condition on every input. The audit proves the taken first branch leads to one fixed epilogue per build. Single-stepping 160 spread-out misses per build checks that count. Multiplying that count by the exact number of misses and adding the 316 individually traced counts gives the route totals. These are architectural instruction counts reconstructed from paths. No timing or energy sample runs with tracing enabled.

5. [identity.py](identity.py) cross-checks all four executables at their preferred addresses. The full bodies of the GCC, Clang and Astra routines are byte-identical. The MSVC calls reach the same seven-byte sound bridge at different relative distances. The check resolves those destinations before normalising only their four-byte distances for [the digests](identity.json).

## How to read the measurements

The timed code is a 32-bit Windows process pinned to logical processor 12 on physical core 6. A short warm-up precedes each window. A balanced crossover order with shuffled method and round labels rotates all 16 methods through all 16 positions twice. Each round also shuffles the five workloads. The only extra method is a bare return through the same driver.

All primary cycle, time and energy values include the identical driver and input preparation for that workload. The instruction totals cover the routine alone. Columns ending in `_vs_empty` are paired differences relative to the empty driver. A processor can overlap work with the loop and return, so this subtraction measures an incremental effect and may be near zero. It cannot produce an intrinsic cost for one isolated invocation.

* **Cycles.** [QueryThreadCycleTime](https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-querythreadcycletime) supplies the measured thread count. On this machine it tracked the roughly 4.10 GHz reference clock while the core boosted higher. Windows [thread profiling](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-enablethreadprofiling) returned no usable hardware performance counters. The separate estimate of active core clocks uses independently measured QPC seconds × observed PDH Actual Frequency × thread cycles / timestamp counter delta. The last factor approximates the scheduled fraction. Elapsed time comes directly from QueryPerformanceCounter.
* **Energy.** The [Windows Energy Meter Interface](https://learn.microsoft.com/en-us/windows-hardware/drivers/powermeter/energy-meter-interface) exposes the package and physical-core RAPL accumulators. [meter.h](meter.h) checks the V2 units, then subtracts start from end. One [picowatt-hour](https://learn.microsoft.com/en-us/windows/win32/api/emi/ne-emi-emi_measurement_unit) equals 3.6 nJ. Both readings include background work in the corresponding domain. The package includes the measured core and must never be added to it. These readings do not give a wall-socket measurement or a separate energy counter for this thread.
* **Sampling.** Windows must schedule the thread for at least 97% of the window, estimated sibling activity must be below 12%, and energy-meter time must agree with QPC within 0.5%. [bench.c](bench.c) gives the complete sanity limits. Invalid windows are retained with `ok=0` and retried up to four times. The sibling utilisation estimate can fall slightly below zero due to the coarse idle-time counter. The summary clips it at zero.
* **Variation.** [summary.csv](summary.csv) gives per-method medians, quartiles and empty-control differences. [paired.csv](paired.csv) gives the median within-round percentage change from Astra and a two-sided order-statistic interval with at least 95% binomial coverage under independent rounds. This is a per-comparison measure of repeatability on this machine. Adjacent rounds may share thermal or scheduling effects. There is no correction for comparing many settings. Percentage changes use paired ratios and can differ from ratios of the displayed medians.

## Source and data

The C translation and benchmark tools were created on 23 December 2026 from the supplied Inference DOOM routines and layout. They follow the project's GPL-2.0-or-later terms. See [the licence](../../COPYING.md) and [credits](../../NOTICE.md) for the programme and game data. Supply your own locally built v2.2.0 EXE to reproduce the native tests.
