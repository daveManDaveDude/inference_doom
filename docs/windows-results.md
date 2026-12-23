# Windows x86 optimisation results for v2.2.0

The Windows executable now runs the nine maps in **15,680 bytes of x86 instructions**. That saves 17,323 bytes (52.5%) against [v2.1.0](https://github.com/daveManDaveDude/inference_doom/tree/v2.1.0), commit `85e31ef`. Counting the 284 new table bytes brings the total to **15,964 bytes**. The Apple Silicon executable still contains 5,708 instructions in 22,832 bytes.

The [compiler comparison](compiler-comparison.md) measures seven builds of stock Chocolate Doom. The [Episode 1 follow-up](chocolate-e1.md) narrows the feature gap, compares two standalone EXEs and asks where writing machine code by hand pays off.

## Measurements

GNU objdump decoded the complete executable section in each Windows build. All sizes below are bytes unless the row counts instructions, routines, branches or addresses.

| Measure | Windows v2.1.0 | Optimised Windows |
| --- | ---: | ---: |
| Decoded instructions | 6,346 | 4,762 |
| Instruction bytes | 33,003 | 15,680 |
| New Windows lookup tables | 0 | 284 |
| Instructions and new tables | 33,003 | 15,964 |
| Named routines | 77 | 107 |
| Direct branches and calls | 1,404 | 1,073 |
| Short jumps and loops | 227 | 721 |
| Near jumps | 805 | 105 |
| Code addresses requiring relocation | 2,244 | 564 |
| Data addresses requiring relocation | 50,675 | 50,675 |
| Code relocation blocks, including alignment entries | 4,608 | 1,164 |
| Data relocation blocks | 105,752 | 105,752 |
| Whole relocation section on disk | 110,592 | 107,008 |
| Padding after instructions | 277 | 192 |
| Import sections on disk | 3,072 | 2,048 |
| Shared assets including alignment | 8,541,184 | 8,541,184 |
| Complete PE32 | **8,721,920** | **8,699,904** |

The complete file shrank by **22,016 bytes**. The aligned code section accounts for 17,408 bytes, imports for 1,024 and relocations for 3,584. The new tables fit between the seven section headers and the code, leaving 84 of the original 368 spare bytes. Their addresses remain read-only and outside the executable section. The asset payload and resources are byte-identical to the original. The [file guide](../native/README.md) lists the physical offsets.

## Where the savings came from

| Source area | Old instructions | New instructions | Old bytes | New bytes | New tables |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01–07 · Level setup, saves, simulation, movement and sectors | 1,529 | 1,466 | 7,225 | 4,687 | 30 |
| 08 · Pickups and player damage | 488 | 191 | 3,061 | 554 | 104 |
| 09–14 · Weapons, combat, actors and audio | 1,457 | 1,146 | 7,436 | 4,070 | 8 |
| 15–19 · World, sprites, automap and HUD | 1,137 | 915 | 6,045 | 3,167 | 20 |
| 20 · Menu and controls | 228 | 88 | 1,184 | 298 | 0 |
| 21 · Intermission and finale | 542 | 177 | 2,790 | 519 | 48 |
| 22–25 · Window, input, replay and self-test | 965 | 779 | 5,262 | 2,385 | 74 |

- [Pickup processing](../native/text/08-pickups.hex) keeps the distance and height tests first. It searches 25 four-byte records in [items.hex](../native/items.hex). Their order selects the existing message strings. A shared routine handles dropped items, skill multipliers and ammunition caps. Weapon ownership is tested before rejecting full ammunition.
- [Intermission drawing](../native/text/21-intermission.hex) walks ten animation records and nine marker pairs. Each animation selects a frame with `((tic + phase) // 11) % 3`. Level titles use patch widths. The two clocks share one routine that keeps the seconds in ESI while drawing a leading zero.
- [Rendering](../native/text/16-surfaces.hex) uses packed single-precision SSE for independent coordinates. The HUD shares one digit loop across three fonts. The menu and controls pages walk fixed-width strings. The [automap](../native/text/18-automap.hex) reads five signed arrow segments.
- [Save validation](../native/text/02-history.hex) compares 15 inventory values with word-sized limits. [Live input](../native/text/23-input.hex) polls 32 virtual keys in the original order and reuses the existing key map. [Replay](../native/text/24-replay.hex) gathers state, world and window-test fields from byte indices into game memory. Sector and actor packets still expose only the selected scalar fields.
- Frequently accessed memory now uses base registers with short signed offsets. For example, EBP at `0x500180` reaches health at offset `-120` and the item count at `+4`. A final scan found no direct near jump that could individually become a short jump, and no remaining `81`, `68` or `69` immediate that fits its sign-extended byte form.

The code, branches, callback, PE headers, import records and code relocation blocks are hand-written hexadecimal. [build.py](../build.py) copies literal parts and existing prepared data, omitting the obsolete padding at the end of the data relocation file. The build uses no compiler, assembler, linker or automatic branch patching. The disassembler and offset calculations were used for diagnostics. These measurements concern size. They do not establish a speedup.

## Verification on Windows

Both the original and optimised executables passed the full suite on 23 December 2026. The existing [reference hashes](../checks/verify.py) and [compatibility fixtures](../checks/compat.py) are unchanged.

| Recording | Ticks and frames | Outcome |
| --- | ---: | --- |
| Hangar | 1,604 | E1M2 with 37 HP, one bullet and four shells |
| Main episode | 24,650 | All eight regular maps, 116 kills, both Barons dead, 6 HP |
| Secret exit | 5,760 | E1M3 to E1M9 to E1M4 with 93 HP |

All 32,014 states, 32,014 BGRA frames and 10,084,410 mixed PCM samples matched. The self-test, stream checks, both results clocks, all six weapons, Nightmare respawn, menu, automap, death and three exact IDS1 files passed. The hidden window presented 200 GDI scanlines and matched the replay after 70 ticks. The initial run took 2,000 ms. `waveOutOpen`, `midiOutOpen` and `waveOutWrite` each returned zero. A separate live playthrough in Hangar exercised movement, firing, quicksave, automap, quickload, fullscreen and menu exit.

The [isolated rebuild](../checks/rebuild_windows.py) used a blank tool search path, the writer, uncommented literals and prepared data. It reproduced every byte. E1M1, E1M9 and E1M7 saves loaded in both directions between the two Windows versions, including 120 further ticks of state, audio and pictures per save.

Supplementary local comparisons used private copies of both builds. They matched on 189 pickup scenarios, 56 save-validation cases, 12,870 extra state and audio ticks with 4,230 captured frames, and 5,813 additional frames covering all map and skill combinations, story text, credits and restart. The pickup tests supplied identical synthetic item and inventory data to each writer.

The unchanged Mac writer rebuilt the standalone Mach-O (8,718,576 bytes) and the Finder app. The ARM instruction hash, executable hash, 1,133 PC-relative targets, page signatures, app resources and comment-free rebuild passed. Runtime testing on Apple Silicon was unavailable on this Windows host.

## Reproduce

Use the [local shareware WAD](../README.md#rebuild). To repeat the cross-load test, build the v2.1.0 checkout separately and keep its Windows EXE as `build/baseline-v2.exe`. The original is only needed for that optional comparison.

```powershell
python prepare.py
python build.py
python -m checks.image
python -m checks.audit --routines --objdump C:\msys64\mingw32\bin\objdump.exe
python -m checks.verify --render-all --window
python -m checks.rebuild_windows --baseline .\build\baseline-v2.exe
python build_mac.py
python -m checks.mac --bundle
python -m checks.rebuild_mac
```

| SHA-256 | Digest |
| --- | --- |
| Original Windows EXE | `f684f4fa2395ab91c9c21b44fd5c83ed432989384a99ba21ad3dbf0108a8d56c` |
| Optimised Windows EXE | `b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807` |
| Optimised x86 instructions | `15c05c7b0914f37f8b8f2f8f48b19965702a610cdad83c606ea3daa91b3bcb6b` |
| Shared assets | `256b2d6ba5323f4520410a0f014236bd52533efd044c75af8ace625115119e4a` |
| Apple Silicon standalone | `83fe223447d8317f27ea13fec7ecd2c1163e0065fc65bf74926c47cdb243cbd2` |
