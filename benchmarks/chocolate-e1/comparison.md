# How small is Chocolate Doom with only Episode 1?

**Windows x86 · 23 December 2026**

[Answer and assessment](../../docs/chocolate-e1.md) · [Build and play](README.md) · [PE measurements](results.json) · [Test results](reports/verification.json)

Limiting Chocolate Doom to the same single-player episode and Windows features cut its executable section from **292,480 to 52,976 bytes**. That removes **81.9%** of the code and closes **86.5%** of the original gap to Inference DOOM. The comparison went from **18.65× to 3.38×**.

**Inference still wins on code by 37,296 bytes. The reduced C game wins on complete file size by 3,398,144 bytes.** It fits in one EXE with all nine maps, sound effects and music. A second build keeps a little more loading code and saves another 1,231,872 bytes on disk.

| Windows x86 build | Decoded rows | Code bytes | EXE bytes | Playable bytes |
| --- | ---: | ---: | ---: | ---: |
| [Inference DOOM v2.2.0](https://github.com/daveManDaveDude/inference_doom/tree/v2.2.0) | **4,762** | **15,680** | 8,699,904 | 8,699,904 |
| [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224), stock size build | 85,542 | 292,480 | 742,926 | 11,307,938 |
| Chocolate E1, smallest code | 15,841 | 52,976 | 5,301,760 | 5,301,760 |
| Chocolate E1, smallest file | 17,454 | 58,272 | 4,069,888 | **4,069,888** |

Playable bytes count the local files needed to run each game on the test PC, excluding Windows components, saves and tools. The stock installation included the 4,196,020-byte WAD and 16 non-system DLLs totalling 6,368,992 bytes. The other rows have no companion files. All variants use the same local shareware v1.9 data. See the [original comparison](../../docs/compiler-comparison.md) for the stock build and its dependencies.

## What the comparison holds constant

The reduced game uses Chocolate Doom's C simulation, fixed-point movement, monster logic, collision detection, random number generator, BSP renderer, status bar and automap. The smallest-code build compiles 35 original or adapted C files from the pinned source tree and eight local C files. It uses a new Win32 front end and episode-specific data preparation. This is a source adaptation. Upstream Chocolate Doom has no single switch that produces this configuration.

| Area | Common scope |
| --- | --- |
| Game | E1M1–E1M9, five skills, secret exit and return, six weapons, pickups, doors, lifts, combat, Nightmare respawn, E1M8 boss trigger, intermissions, ending and credits |
| Display | 35 game ticks per second, 320×200 frame, status bar, automap with zoom, menu, window and fullscreen |
| Controls | Keyboard, mouse, map and skill selection, pause, pistol restart, fist/chainsaw toggle, fresh press per rocket, two cheats below Nightmare |
| Sound | Eight mono voices, 11,025 Hz PCM, separate effects and music toggles, Windows MIDI |
| Persistence and tests | One quicksave, replay from level entry, explored lines, session fallback, input stream, world observations, self-test and native window test |

We removed support for other episodes and game modes, network play, the server and lobby, WAD discovery and add-ons, DeHackEd, vanilla demo playback and recording, original save slots, the configuration system, SDL, alternative display modes and audio backends. The comparison harness reads demo commands outside the game. Its observer is a separate EXE.

The engines still differ in movement, combat, drawing, UI, audio mixing and save records. Inference uses its own hand-written engine and prepared assets. The C build keeps Chocolate's simulation and renderer along with a smaller platform layer. It also changes some vanilla behaviours, including weapon selection, rocket refire, menu flow, save reconstruction and texture padding. Matching the feature set leaves these other factors in play. The results cannot isolate a compiler penalty, predict performance or establish cross-engine replay compatibility.

## Where the savings came from

Stock and the first few controls use GCC 16.1.0 with `-Oz -flto -DNDEBUG` and linker garbage collection. All E1 variants have the same player features. “Standard” uses MinGW startup and its C library. “Small” uses a C entry point, a small set of C primitives and the Windows APIs. Sizes below are measured in bytes.

| Rebuild profile | Runtime | Data preparation | Flags | Code | Embedded episode | EXE |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `ordinary` | Standard | Selected lumps | Base | 67,424 | 3,907,443 | 4,120,078 |
| `native` | Small | Selected lumps | Base | 61,072 | 3,907,443 | 4,106,752 |
| `smallfile` | Small | Selected lumps | Tuned | 58,272 | 3,907,443 | **4,069,888** |
| `indexed` | Small | Prebuilt graphics and lookups | Tuned | 54,592 | 4,107,907 | 4,263,936 |
| `matchedcrt` | Standard | Graphics and level geometry | Base | 60,960 | 5,148,227 | 5,324,302 |
| `matched` | Small | Graphics and level geometry | Base | 54,608 | 5,148,227 | 5,311,488 |
| `smallcode` | Small | Graphics and level geometry | Tuned | **52,976** | 5,148,227 | 5,301,760 |

- **Episode scope and platform** account for most of the reduction. Even with normal MinGW startup, the first E1 build is 225,056 code bytes smaller than stock. That number combines removed features, rewritten platform code and resource changes.
- **Runtime** saves 6,352 bytes of code in each of two controlled pairs. Compare `ordinary` with `native`, then `matchedcrt` with `matched`.
- **Fixed tables and viewport** apply to the last five rows. The actor table shrank from 137 to 49 entries at 92 bytes each. The state table shrank from 967 to 341 entries at 28 bytes each. Together those two arrays fell from 39,680 to 14,056 bytes. Unused state callbacks also stopped keeping unrelated code alive.
- **Preprocessing** saves 3,680 code bytes for graphics and 1,616 more for geometry, comparing `smallfile` → `indexed` → `smallcode`. The resulting 5,296-byte saving costs 1,231,872 extra bytes in the complete file. The file-size result matters if the aim is to minimise the download.
- **Compiler settings** save 1,632 bytes between `matched` and `smallcode` with identical resources. The [29 tuning trials](reports/compiler-trials.json) include a starting configuration already down to 53,280 bytes. The best trial saved the final 304. Some settings traded instructions for larger tables. Each trial ran the self-test and checked the input routes against state and sound-effect hashes. The seven profiles in the table also went through the full tests below.

The final link map assigns **52,560 bytes** to the link-time optimisation object and **416** to GCC's signed 64-bit division helper. Those contributions account for the entire 52,976 bytes. The stripped and unstripped code sections have identical hashes. No executable compressor was used.

## What the disassembler found

| PE32 measurement | Inference | Stock | E1 smallest code | E1 smallest file |
| --- | ---: | ---: | ---: | ---: |
| Bytes per decoded row | 3.29 | 3.42 | 3.34 | 3.34 |
| Code bytes on disk, aligned | 15,872 | 292,864 | 53,248 | 58,368 |
| Direct calls and branches | 1,073 | 17,466 | 2,964 | 3,269 |
| Short jumps and loops | 721 | 7,728 | 1,833 | 1,975 |
| Near jumps | 105 | 3,849 | 523 | 557 |
| Base relocations in code | 564 | 10,021 | 2,330 | 2,496 |
| Base relocations elsewhere | 50,675 | 3,746 | 403 | 541 |
| Relocation section on disk | 107,008 | 28,672 | 5,632 | 6,656 |
| Imported DLLs / functions | 4 / 57 | 12 / 303 | 4 / 70 | 4 / 70 |

The main difference is the **11,079 additional rows** in the smallest C build. Their average length differs from Inference by only 0.05 bytes. Both programs directly import KERNEL32, GDI32, USER32 and WINMM. Both have ASLR and NX enabled.

[Two routines](reports/routines.json) show why the whole-game ratio does not apply to every function. All three random-number routines read the same 256 bytes, verified in the final EXEs. The clocks below include the caller's formatting logic and exclude the separate drawing routines they invoke.

| Routine | Inference | Stock | E1 smallest code |
| --- | ---: | ---: | ---: |
| Game RNG, rows / bytes | 6 / 23 | 6 / 22 | 6 / 22 |
| Intermission clock, rows / bytes | 18 / 55 | 60 / 131 | 28 / 77 |

GCC uses a one-byte `inc eax` before the low-byte extraction. Inference's `inc al` takes two bytes. Specialising the clock to minutes and two-digit seconds brought the C version much closer to Inference. Both divide once by 60. Stock also handles negative and very large times.

### Why Inference has the larger file

Inference carries 8,541,184 bytes of prepared data and alignment in `.rdata`. Its 284 new lookup-table bytes fit inside the PE headers. Adding these to its instructions gives 15,964 bytes. They are already included in the file length.

Chocolate E1 embeds its episode in `.rsrc`. In the smallest-code build, 5,148,227 bytes of game data include 638,656 bytes of wall composites, 40,800 bytes of column offsets, 7,308 bytes of sprite frame lookups and 1,547,560 bytes of prepared level images. The loader copies one level at a time and resolves its offsets. The nine level images include 107,792 one-byte pointer adjustment steps. These are game data, separate from Windows PE base relocations.

| On-disk bytes | Inference | E1 smallest code | E1 smallest file |
| --- | ---: | ---: | ---: |
| Headers | 1,024 | 1,024 | 1,024 |
| Aligned code | 15,872 | 53,248 | 58,368 |
| Writable initialised data | 0 | 14,848 | 16,896 |
| Read-only data | 8,541,184 | 71,168 | 71,680 |
| Unwind data | 0 | 512 | 512 |
| Import sections | 2,048 | 2,560 | 2,560 |
| Resources including icon | 32,768 | 5,152,768 | 3,912,192 |
| Relocations | 107,008 | 5,632 | 6,656 |
| **Total** | **8,699,904** | **5,301,760** | **4,069,888** |

[measure.py](measure.py) checks all file bytes, imports, PE32 HIGHLOW relocations and the only executable section. Code size uses `.text` VirtualSize. The on-disk rows use SizeOfRawData. GNU objdump decoded every code byte with `-d -z -j .text --insn-width=16 -M intel`. No undecoded bytes or direct transfers off an instruction boundary were found. For compiled code a linear sweep also counts padding, thunks and any embedded data decoded as instructions. These are static counts.

## How close is the behaviour?

### Playing the reduced game

The original builds and a second set from a clean source extraction all passed. The seven stripped executables matched their respective rebuilds byte for byte. The unstripped symbol files can differ in size. All seven profiles produced identical hashes for the 48-field state records, final colour frames and PCM on [three input-only routes](reports/routes.json). The reference for these hashes is the first reduced C build, `ordinary`.

| Route | Ticks | Result |
| --- | ---: | --- |
| Hangar, Hurt Me Plenty | 1,585 | Exited with 16 HP and entered E1M2 |
| Secret route, easiest skill | 5,903 | E1M3 → E1M9 → E1M4, 39 HP on return |
| Episode, easiest skill | 28,065 | E1M1 through E1M8, both Barons dead, 1 HP, story, credits and back to E1M1 |
| **Total per build** | **35,553** | **35,553 colour frames and 11,199,195 mono sound-effect samples** |

Only movement, turning, fire and use were supplied on these routes. The tests checked health, exits, inventory transfer and visited maps. The two Barons died at E1M8 ticks 3,407 and 3,481. The tag-666 floor began lowering at tick 3,526. A separate Nightmare test found the shotgunner alive at tick 673 with its spawn free and dead when the player blocked it.

- [Controls and audio](reports/controls.json) cover all 45 map/skill starts, six weapons, cheats and their Nightmare restriction, menus, automap zoom, restart, mute switches, PCM and MIDI events. [Isolated native runs](reports/native.json) used only Windows directories on the search path. Both EXEs presented 70 frames, submitted 70 muted WaveOut buffers and opened the MIDI device. The PCM hashes cover effects. MIDI playback depends on the Windows synthesiser.
- [World and save checks](reports/world.json) include restoration after five completed maps, a save above the disk limit, rejection of corrupt records and malformed inputs. The two E1 executables also wrote [identical saves on all nine maps](reports/exchange.json). Loading each in the other build reproduced 120 further ticks of gameplay fields, indexed frames and PCM in both directions.

### Checking against upstream Chocolate Doom

The [unchanged stock EXE](reports/upstream-timedemos.json) reached 5,026, 3,836 and 2,134 game ticks in the three bundled demos. An upstream build with observation hooks recorded 24 fields after each tick and the indexed world and status bar before message overlays. The first tick of each demo had no such frame. The reduced EXE received the same movements, turns, fire and use commands.

**All 10,996 sampled states and all 10,993 status bars matched.** The ordinary upstream allocation differed at **72 of 703,552,000 pixels** across 26 frames. The first observation run is shown below. The [raw counts](reports/demos.json) and [clean repeat](reports/clean-demos.json) distinguish the controls.

| Compared with the E1 build | Exact indexed frames | Different pixels |
| --- | ---: | ---: |
| Upstream with default allocation | 10,967 / 10,993 | 72 |
| Upstream with its built-in `-mmap` | 10,992 / 10,993 | 1 |
| Separate control with `-mmap` and a zero-filled texture tail | 10,993 / 10,993 | 0 |

Two runs of upstream's default allocation differed from one another by seven pixels in three frames. With `-mmap`, the remaining difference occurred on DEMO1 tick 2,046 at (288, 110). The renderer sampled row 96 just past the last 96-high composite column of `BIGDOOR1`. The original returned palette index 182 and E1 returned zero. E1 provides a zero-filled tail to accommodate the 128-row sampling window. Applying that same guard to the separate observer removed the last difference. **Only the guarded comparison was pixel-exact.**

The [32,014-frame Inference verification](../../docs/windows-results.md#verification-on-windows) belongs to that engine and its own recordings. The benchmark leaves the Inference executables, reference hashes, code and game data unchanged.
