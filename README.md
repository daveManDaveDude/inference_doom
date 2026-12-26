# Inference DOOM

## TL;DR

**Astra can beat optimised compiler output by writing machine code byte by byte for a specific processor and workload.**

- **[DOOM](docs/chocolate-e1.md)** — For the same nine maps, Inference DOOM used **70.4% less x86 code** than our most compact GCC build of Chocolate Doom (15,680 versus 52,976 instruction bytes). The complete C executable was smaller once we included game data and packaging.
- **[Prime sieve](docs/astra-prime-sieve.md)** — On our Ryzen 7 8700F, Astra beat the leading C and Rust entries we tested from Dave Plummer’s Primes project. Astra 4’s best five-second run scored **3,007,353 complete sieves** through one million.
- **[Same algorithm, hand-coded versus Clang](benchmarks/prime-four/RESULTS.md)** — We gave Clang Astra 4’s algorithm in C. Astra 4 beat the fastest C build we tested in **all 12 eight-core rounds**, with a **4.65% median lead** in passes per second.

## Results and experiments

**[How Astra broke three million prime sieves in five seconds](docs/astra-prime-sieve.md)** On the Ryzen 7 8700F, Astra 4 completed **3,007,353** full sieves through one million in its best scored run. Four of twelve runs cleared three million. The median was 2,994,932.5. We borrowed an idea from Clang, then found a one-line C change that sped Clang up by 12.83%. Astra 4 won all twelve eight-core rounds against the faster C build, with a 4.65% median paired lead. [Read the illustrated report](output/pdf/astra-prime-sieve.pdf), [inspect the results](benchmarks/prime-four/RESULTS.md) or [run the race](benchmarks/prime-four/README.md).

**The v2.2.0 Windows release uses 15,680 bytes of machine code.** Starting from v2.1.0, the x86 rewrite saved 17,323 instruction bytes and added 284 bytes of tables. The Apple Silicon executable remains byte-identical. See the [measurements and verification results](docs/windows-results.md).

**[How does Astra compare with GCC on the same nine maps?](docs/chocolate-e1.md)** We cut [stock Chocolate Doom](docs/compiler-comparison.md) from 292,480 to 52,976 bytes of x86 code by specialising it for Episode 1. Inference uses **70.4% less code** than that build. The C version has the smaller complete EXE. The [comparison kit](benchmarks/chocolate-e1/) includes the source changes, test inputs and measurements.

**[What happens when the algorithm and memory layout match?](benchmarks/pickup/RESULTS.md)** We compared the original 422-byte pickup routine with eight C builds over 3,495,009 recorded checks. Astra used 33.2% less code than the smallest game-compatible C build. GCC with the game's register convention used fewer cycles and less core energy on the replay. The [benchmark kit](benchmarks/pickup/) includes the C source, measurements and reproduction steps.

**[Can Astra learn from GCC and still fit in 422 bytes?](benchmarks/pickup-fast/FOLLOWUP.md)** A separate hand-written SSE2 copy delayed register saves until an object was within reach. On a Ryzen 7 8700F, it used 3.7% fewer Windows thread cycles and 9.8% less core energy than GCC `-O3` with the same calling convention over the recorded checks. The [experiment](benchmarks/pickup-fast/) includes the literal bytes, verification logs and raw measurements. The released game is unchanged.

**[Can Astra beat the fastest C sieve in our local drag race?](benchmarks/primes/)** We tested 26 single-worker C and C++ results from Dave Plummer’s Primes project. At one million on a Ryzen 7 8700F, Astra’s 1,166-byte kernel completed 30.5% more passes per second than the winning C entry with tuned GCC flags. Giving GCC the revised marking algorithm narrowed the lead to 5.0%. The [measurements](benchmarks/primes/RESULTS.md) include both Linux and Windows. The [3,072-byte standalone Windows sieve](benchmarks/primes/standalone/) builds from literal hex and Python alone.

**[What if we open the race to every language?](benchmarks/prime-open/)** CokieMiner’s Rust sieve led the single-worker faithful entries in five PrimeView sessions. Using the Rust entry’s own timing and worker code, the original Astra kernel won all 36 Windows rounds on the Ryzen 7 8700F. With one worker per core it completed about 1.81 million full sieves in five seconds. [See the measurements](benchmarks/prime-open/RESULTS.md) or [run the rematch](benchmarks/prime-open/REPRODUCE.md).

**[Can Astra learn from Rust and beat its own record?](benchmarks/prime-next/)** Astra 2 pairs small-prime patterns and skips products already crossed off. On the same Ryzen, it completed **2,396,402 sieves in five seconds** in its best Windows run. With eight workers its median paired gain over the original was 30.8%. The [stage comparisons](benchmarks/prime-next/RESULTS.md#where-the-speed-came-from) measure both ideas separately. The standalone Windows program still fits in 3,072 bytes.

**[Could Astra break 2.4 million in five seconds?](benchmarks/prime-record/)** Astra 3 cleared 2.5 million in all 12 scored Windows runs on the Ryzen 7 8700F. Its median was **2,606,955** complete sieves through one million, with a 9.93% median paired gain over Astra 2. [See what changed](benchmarks/prime-record/METHOD.md) or [run the challenge](benchmarks/prime-record/REPRODUCE.md).

**[Could Astra 3 beat Clang with the same algorithm?](benchmarks/prime-comparison/README.md)** In a six-way race on a Ryzen 7 8700F, Astra 3 completed up to **2,633,168** fresh sieves through one million in five seconds. We gave Clang the same algorithm. Astra won all twelve eight-worker rounds with a median 1.73% lead and used 55.5% fewer instruction bytes than the fastest qualifying Clang build. [Inspect the measurements](benchmarks/prime-comparison/RESULTS.md).

**Can you write a playable game by choosing the machine code bytes yourself?** Inference DOOM runs natively on Apple Silicon and Windows. Both builds use literal instruction bytes, a local DOOM shareware v1.9 WAD and Python's standard library. Neither build needs a compiler, assembler, linker or previous executable.

| Platform | Instruction source | Instructions | Code bytes | Launch after [building](#rebuild) |
| --- | --- | ---: | ---: | --- |
| [Apple Silicon](mac/README.md) | [35 AArch64 hex files](mac/text/) | 5,708 | 22,832 | `build/Inference DOOM.app` or `./build/DOOM` |
| [Windows x86](native/README.md) | [25 x86 hex files](native/text/) | 4,762 | 15,680 | `build/DOOM.exe` |

You start in Hangar on Hurt Me Plenty. Press Esc to change the map or difficulty. The game includes all nine maps of *Knee-Deep in the Dead*, including Military Base. The Mac build matched the Windows reference for every game state, sound effect sample and pixel across **32,014 recorded frames**.

This is an unofficial, independent implementation of the shareware episode. The [source](COPYING.md) is GPL version 2 or later. Game data has separate terms. See [credits and permissions](NOTICE.md) before sharing.

## Apple Silicon

With the [WAD in place](#rebuild), run these commands from the project root.

```sh
python3 prepare.py
python3 build_mac.py
open "build/Inference DOOM.app"
```

The Finder app and the standalone Mach-O each contain the whole game. You can move either one and play offline. The Mac app declares macOS 12 as its minimum and was tested on an M4 running macOS 27.0.1. It uses AppKit, Core Graphics, Core Animation and Core Audio. It has a local ad hoc signature.

On a Mac, **M** toggles mouse turning, **⌘F** toggles fullscreen, **⌘S** saves, **⌘L** loads and **⌘Q** quits. The function keys below work too. Hold Fn or Globe if your keyboard uses the top row for system controls.

Read [how the Apple Silicon version works](mac/README.md) for the ARM firing instruction, the Mach-O layout, a two-byte health experiment and the [Mac verification commands](mac/README.md#verification).

## What changed in v2

In v1, my Python assembler turned `call('fire')` into a machine instruction. In v2.0.0, I worked out the distance to the firing routine and wrote [`E8 E7 03 00 00`](https://github.com/daveManDaveDude/inference_doom/blob/v2.0.0/native/text/09-weapon.hex#L58) directly. I did that for all **6,346 instructions** in that release. Python prepares the local game data separately, then a short file writer copies the finished parts into the EXE.

During testing, the first **20,823** inputs of the episode matched v1. On the next one, the player stepped the wrong way. After a two-byte fix, all **32,014 frames** across three recorded runs matched.

**[Read the Astra 6.3 challenge](docs/v2.md)** to see how I tracked that down, what the tools did and how to change your starting health by editing one byte. You can also [compare the two releases](https://github.com/daveManDaveDude/inference_doom/compare/v1.0.0...v2.0.0).

## Controls

| Action | Input |
| --- | --- |
| Forward / back | W / S or up / down |
| Strafe | A / D |
| Turn | Left / right arrows, or toggle mouse turning with F1 |
| Run | Hold Shift |
| Fire | Ctrl or left mouse button |
| Open doors, operate switches, advance results, restart after death | E, Space or right mouse button |
| Select weapon | 1 toggles fists and chainsaw, 2 pistol, 3 shotgun, 4 chaingun, 5 rocket launcher |
| Automap and zoom | Tab, then minus or equals |
| Quick save / load | F6 / F9 |
| Toggle effects / music | F7 / F8 |
| Pause / fullscreen | P / F11 |
| Restart this level with a pistol | R |
| Menu | Esc, up / down to move, left / right to adjust, Enter to select |

In the menu, choose **Controls** for a quick reference. Set **Skill** and choose **Start** to begin a new game. All five skills are available. Nightmare accelerates demons and projectiles, doubles ammunition and lets monsters respawn. Pick up guns to equip them. Rockets require a fresh press for each shot. The `iddqd` and `idkfa` cheats work on the first four difficulties.

F6 stores one quicksave and keeps an instant copy in memory. Windows writes `inference-doom.sav` beside the executable. Both Mac launchers use `~/Library/Application Support/Inference DOOM/inference-doom.sav`. You can copy the file between Windows v2 and the Mac port while the game is closed. It stores inventory at level entry, explored lines and the inputs needed to reconstruct the level. If the directory is read-only or a single level exceeds 131,072 game ticks (about 62 minutes), the new save lasts for the session only.

## Rebuild

Place a lawfully obtained DOOM shareware v1.9 WAD at `third_party/doom_shareware/doom1.wad`. Create the directories if needed. The converter also accepts the old location `build/third_party/doom_shareware/doom1.wad` and checks the [WAD's SHA-256](NOTICE.md#doom-shareware-data).

Use the [Apple Silicon commands](#apple-silicon) above for macOS. On Windows, use Python 3.10 or newer and run these commands from the project root.

```powershell
python prepare.py
python build.py
.\build\DOOM.exe
```

1. [prepare.py](prepare.py) converts the WAD and [saved tables](engine/tables.json) into three local data files. They contain maps, graphics, sounds, music, game tables, icon images and a list of pointers within that data. This step never reads or writes instructions. Run it once per clean checkout.
2. [build.py](build.py) reads literal hex, ignores comments and writes the file parts in order. It needs only [native/](native/) and the three files in `build/data/`. You can rerun it alone after editing instruction bytes.

The result is one self-contained Windows program. You can move the EXE to another folder and run it without Python, the WAD or any other project files. The game needs 32-bit x86, SSE and CMOV support, including compatible x64 systems with WoW64.

The saved tables are sufficient for a clean build. If [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224) is present at `reference/chocolate-doom/`, [the converter](engine/assets.py) reads its data initialisers and strings directly. It never translates C function bodies. Other IWADs and mods are outside this build's scope.

## How the game became machine code

In v1 I wrote a small Python assembler. I would tell it to put 100 in the player's health slot or call the firing routine. The assembler chose the bytes and filled in the distances between routines.

For v2 I used the old routines as a description of the game, chose the x86 encodings and wrote the hex digits directly. I worked through each routine, measured where its instructions landed, calculated the distances and edited the numbers in the hex files. I also wrote the Windows [headers](native/headers.hex), [import tables](native/imports.hex) and [list of code addresses Windows can adjust](native/rebase.hex) as literal bytes. I ran the old executable for comparison. It never supplied bytes to the build.

I used a **disassembler** to check my work. It reads bytes and tells me what a processor would do with them. A separate check compared the decoded destinations with my notes. When a jump landed in the wrong place, I had to correct its bytes myself. The writer cannot do that. Removing every label and comment produces the same executable.

### Ten bytes that give you 100 health

The [new-game routine](native/text/01-init.hex) contains these ten bytes starting at file offset `0x401`.

```text
bf08015000 31c0 b064 ab
```

| Bytes | What the processor reads |
| --- | --- |
| `BF 08 01 50 00` | Point EDI at the player's health slot, preferred address `0x00500108`. |
| `31 C0` | Clear EAX. |
| `B0 64` | Set the low byte of EAX to 100. |
| `AB` | Store all four bytes of EAX and advance EDI to the armour slot. |

Two hex digits make one byte. x86 stores the low byte of a number first. That's why the address looks backwards. Changing `64` at file offset `0x409` to `4B` would give a new player 75 health. The rest of the routine continues down the inventory with the same one-byte store.

### How the gun finds the firing code

At file offset `0x196C`, the [weapon routine](native/text/09-weapon.hex#L43) contains `E8 44 02 00 00`. The first byte says “call a routine”. The next four say how far to travel from the end of the instruction.

- The five-byte call ends at `0x1971`.
- The [firing routine](native/text/10-combat.hex#L93) begins at `0x1BB5`.
- Subtracting gives `0x244`, or 580 bytes. Written low byte first, that's `44 02 00 00`.

The comment `# >@fire` lets a reader check where I meant to go. Inserting a byte between the call and its target would leave the old distance in place until someone corrected it. This is the main maintenance cost of this experiment.

### Where the other eight megabytes went

The Windows file is **8,699,904 bytes**. The 4,762 instructions take **15,680 bytes**, including the standalone test. The converted game data alone accounts for 8,541,184 bytes. The four new tables use 284 bytes of spare space in the PE headers. A further 192 bytes align the end of the code to the next file boundary.

At 35 updates per second, [Windows input](native/text/23-input.hex) feeds the [simulation](native/text/03-game.hex). The [renderer](native/text/15-world.hex) draws the world from the player's current position. The test recordings supply controls only. The writer never reads them.

See [the native file guide](native/README.md) for the byte layout, memory addresses, labels and a worked example of a backwards jump.

## Verify on Windows

For a quick check with just the EXE, run this in PowerShell.

```powershell
$game = Start-Process -FilePath .\build\DOOM.exe -ArgumentList '-selftest' -WindowStyle Hidden -Wait -PassThru
$game.ExitCode
```

A result of **0** means the game loaded Hangar, walked forward for one second, fired the pistol and matched the expected player state, all 11,025 sound samples and the final picture. The test creates no files and needs no sound device or display. Codes 4, 5, 6 and 7 indicate a problem with initial state, audio, movement or the picture respectively.

For the full checks, run either command from the project root.

```powershell
python -m checks.verify
python -m checks.verify --render-all --window
```

Both commands compare the EXE with the literal bytes, check the two instructions above, run the standalone test and play the recordings. The checks compare every recorded game state and PCM audio block with hashes measured on v1.0.0. Sample PNGs go in `build/`. The second command also compares all **32,014 frames** with the v1.0.0 reference hashes and exercises the Windows input, graphics and audio paths in a hidden, muted window.

| Input recording | Difficulty | Verified result |
| --- | --- | --- |
| [Hangar](checks/routes/e1m1.txt) | Hurt Me Plenty | 1,604 ticks to E1M2 with 37 health, one bullet and four shells |
| [Main episode](checks/routes/episode.txt) | I'm Too Young to Die | 24,650 ticks through E1M1–E1M8, both Barons dead and the ending reached |
| [Secret route](checks/routes/secret.txt) | I'm Too Young to Die | 5,760 ticks from E1M3 through E1M9 to E1M4 |
| [Respawn](checks/routes/respawn.txt) | Nightmare | Same opening twice, a shotgunner respawns only if the spawn point is clear |

Each line in a recording gives a repeat count, a hexadecimal button mask and a signed turn in 1/8192 revolutions. These are tool-assisted routes. The checks reject cheats, menu shortcuts, saves, loads and restarts in the recordings and require the player to survive. Separate checks cover the menu, pause, automap, sound effects and saving across processes. One isolated weapon check uses the in-game arsenal cheat to exercise all six weapons.

The [replay code](native/text/24-replay.hex) accepts `-replay` for files or `-stream` for pipes. Both feed the same simulation as interactive play. The `-windowtest` switch runs the two-second hidden Windows check and writes `window.bin` in the working directory.

For a read-only inspection without launching the EXE, run `python -m checks.image`. The [optional disassembly audit](checks/audit.py) additionally checks the destinations of all 1,073 direct jumps and calls, instruction boundaries and 564 address fields. It requires GNU objdump with PE32 support. Use `python -m checks.audit --routines` with objdump on your PATH, or supply its location with `--objdump`. The game and normal checks work without it.

Run `python -m checks.rebuild_windows` to repeat the build without comments or labels. Add `--baseline path\to\baseline-v2.exe` to check the three IDS1 saves in both directions with the original Windows executable.

## Scope

The implementation follows the supplied game data and rules, with differences from vanilla Doom. It uses floating-point movement and a column renderer that sorts ray intersections, with the WAD's BSP for sector lookup. Collision, AI, combat, special effects and timing can differ. Music uses Windows MIDI or Apple's DLS synth. Effects use a native PCM mixer. There is no multiplayer, original demo or vanilla save compatibility or support for the registered episodes.

## Licence and credits

The program source and adapted tables are available under the GNU General Public License, version 2 or any later version (`GPL-2.0-or-later`), without warranty. See [COPYING.md](COPYING.md) and [NOTICE.md](NOTICE.md) for the licence, upstream notices, original DOOM credits and changes made for this project.

**Share source only.** The [v2.2.0 source archive](https://github.com/daveManDaveDude/inference_doom/archive/refs/tags/v2.2.0.zip) includes the optimised Windows release and the Apple Silicon port. The [v2.1.0 archive](https://github.com/daveManDaveDude/inference_doom/archive/refs/tags/v2.1.0.zip) contains the previous Windows source and the first Mac release. Both games embed maps, graphics, sounds and music from the WAD. This project grants no rights to distribute those assets. Keep WADs, converted data and built games local.

On 22 December 2026 we [cleaned the Git history](NOTICE.md#repository-history-and-freedoom). The source files in v1.0.0 and [v2.0.0](https://github.com/daveManDaveDude/inference_doom/archive/refs/tags/v2.0.0.zip) are unchanged. If you cloned the repository before the cleanup, start with a fresh clone and transfer any local source edits as patches. Merging an old branch can bring the removed files back.
