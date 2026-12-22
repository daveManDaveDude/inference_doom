# Inference DOOM

**[Build the game](#rebuild) with your own DOOM shareware v1.9 WAD, then double-click `build/DOOM.exe` on Windows.** You start in Hangar on Hurt Me Plenty. Press Esc to change the starting map or difficulty. The single executable contains all nine maps of *Knee-Deep in the Dead*, including Military Base.

This is a new 32-bit x86 implementation of the shareware episode. I wrote a small assembler in Python to build it without a C compiler. [How the game became machine code](#how-the-game-became-machine-code) walks through two instructions from the finished EXE.

The running game needs only Windows and an x86 processor with SSE and CMOV support, or a compatible Windows environment such as x64 Windows with WoW64.

This is an unofficial, source-only release. The [source licence](COPYING.md) is GPL version 2 or later. The game data has separate terms. See [credits and permissions](NOTICE.md) before sharing a build.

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

F6 stores one quicksave beside the executable in `inference-doom.sav`. It also keeps an instant copy in memory. The file stores the inventory at level entry, explored lines and the inputs needed to reconstruct the level. F9 can reload in a fresh process using the same build. If the directory is read-only or a single level exceeds 131,072 game ticks (about 62 minutes), the new save lasts for the session only.

## Rebuild

Place a lawfully obtained copy of DOOM shareware v1.9 at `third_party/doom_shareware/doom1.wad`. Create the directories if needed. The build also accepts the old location `build/third_party/doom_shareware/doom1.wad`. It checks the file against the [expected SHA-256](NOTICE.md#doom-shareware-data).

From the project root with Python 3.10 or newer, run

```powershell
python build.py
.\build\DOOM.exe
```

Python's standard library is enough to build the game. The build uses no C compiler, external assembler, external linker or prebuilt Doom program. Once built, `DOOM.exe` runs on its own. Python, the separate WAD and the symbol map can all stay behind.

The [saved tables](engine/tables.json) are enough for a clean build. If you have [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224) checked out at `reference/chocolate-doom/`, [the asset reader](engine/assets.py) reads its C data tables directly. Other IWADs and mods are outside this build's scope.

## How the game became machine code

**I chose the processor instructions and wrote a small assembler to turn them into bytes.** The x86 processor already has a fixed vocabulary of instructions. I wrote down the encoding rules for the ones Doom needed as Python functions. For example, the whole job of `ret()` is to append one byte, `C3`, which tells the processor to return from a routine.

A C compiler would read a function like Doom's player movement code and decide which processor instructions could carry it out. I did that design work myself. I read the supplied Chocolate Doom source to understand the rules, then wrote new routines for [movement](engine/move.py), [combat](engine/combat.py), [monsters](engine/actors.py) and [doors and lifts](engine/specials.py). The build reads some C data tables automatically, including monster health, animation sequences and random numbers. It never translates the C function bodies.

### Ten bytes that give you 100 health

In [engine/game.py](engine/game.py), the new-game routine includes this instruction.

```python
mov(hp, 100)
```

When Python runs that line during the build, [the assembler](engine/bytes86.py) adds ten bytes to the program. When the player starts a new game, the CPU executes those bytes and sets the player's health. Here are the bytes I read back from the EXE, grouped by what they mean.

| Bytes | Meaning |
| --- | --- |
| `C7 05` | Store a 32-bit number at the memory address that follows. |
| `48 2A 4D 00` | The address reserved for player health in this build, `0x004D2A48`. Windows can adjust it when loading the game. |
| `64 00 00 00` | The number 100. In hexadecimal, 100 is written `64`. |

Each pair of digits is one byte. x86 stores the least significant byte of a number first, which explains the order of the address bytes. I also tried encoding `mov(hp, 75)` in memory. The only change was from `64` to `4B`. The playable game still starts at 100.

Those same ten bytes appear four times in this EXE. Starting a game and turning on god mode both set health to 100. The stimpack and medikit routines use the same instruction to cap health at 100 if the pickup would take it higher.

To find that instruction in your own build, run this read-only check from the project root. It prints the bytes and their position in the file.

```powershell
python -B -c "from checks.verify import check_image; check_image()"
```

### How the gun finds the firing code

In [engine/player.py](engine/player.py), the weapon routine uses `call('fire')` when it's time to shoot. The assembler writes `E8`, the instruction for calling another routine, followed by four temporary zero bytes. Once it knows where [the firing routine](engine/combat.py) ended up, it fills in the distance from the end of the call.

In the build I checked, the five bytes were `E8 C8 03 00 00`. They tell the processor to go forward 968 bytes, run the firing routine and come back. If I add code between those routines, Python recalculates the distance on the next build. Doing that bookkeeping automatically is what made a project this large manageable.

### How it became a playable Windows game

[The asset reader](engine/assets.py) and [map reader](engine/maps.py) unpack the WAD's maps, artwork, sounds and music. That accounts for most of the file. The build I checked contained **33,003 bytes of processor instructions** in an **8,647,680-byte EXE**.

The Python code also does some of a linker's work. It lays out the code and data, records which Windows functions the game needs and writes the Windows executable headers that tell the operating system where to start. The optional `build/DOOM.map.json` lists each routine's position in the file under `file_offsets` and its preferred address in memory under `functions`.

The old project's stage 48 still called `stage43_draw_sample2` on every redraw and added debug rectangles. The breakthrough was getting one executable to own the whole game loop. At 35 updates per second, [the Windows code](engine/windows.py) reads input, [the simulation](engine/game.py) updates the world, and [the renderer](engine/world.py) draws what you can see from your new position. Turn around halfway through a doorway and the game has to work out that view on the spot. The recordings below supply controls for testing. The build never reads them.

## Verify on Windows

```powershell
python -m checks.verify
python -m checks.verify --render-all --window
```

The first command plays the actual executable and writes sample PNGs under `build/`. The second also renders every frame, streams the pixels through a pipe, hashes them and compares game state tick by tick. `--window` opens a hidden, muted window and checks the real Win32 input and display paths. Both commands use the game’s normal inputs and level initialisation.

| Input recording | Difficulty | Verified result |
| --- | --- | --- |
| [Hangar](checks/routes/e1m1.txt) | Hurt Me Plenty | 1,604 ticks to E1M2 with 37 health, one bullet and four shells |
| [Main episode](checks/routes/episode.txt) | I'm Too Young to Die | 24,650 ticks through E1M1–E1M8, both Barons dead and the ending reached |
| [Secret route](checks/routes/secret.txt) | I'm Too Young to Die | 5,760 ticks from E1M3 through E1M9 to E1M4 |
| [Respawn](checks/routes/respawn.txt) | Nightmare | Same opening twice, a shotgunner respawns only if the spawn point is clear |

Each line in a recording gives a repeat count, a hexadecimal button mask and a signed turn in 1/8192 revolutions. These are tool-assisted routes. The checks reject cheats, menu shortcuts, saves, loads and restarts in the recordings and require the player to survive. Separate checks cover the menu, pause, automap, sound effects and saving across processes. One isolated weapon check uses the in-game arsenal cheat to exercise all six weapons.

The optional `-replay` and `-stream` switches use [the same simulation](engine/replay.py) with controls from a file or pipe. `-windowtest` runs a hidden, muted two-second Windows presentation check, writes `window.bin` in its working directory and exits.

## Scope

The implementation follows the supplied game data and rules, with differences from vanilla Doom. It uses floating-point movement and a column renderer that sorts ray intersections, with the WAD's BSP for sector lookup. Collision, AI, combat, special effects and timing can differ. Music uses Windows MIDI and effects use a native PCM mixer. There is no multiplayer, original demo or save compatibility or support for the registered episodes.

## Licence and credits

The program source and adapted tables are available under the GNU General Public License, version 2 or any later version (`GPL-2.0-or-later`), without warranty. See [COPYING.md](COPYING.md) and [NOTICE.md](NOTICE.md) for the licence, upstream notices, original DOOM credits and changes made for this project.

**Share the source archive.** The locally built EXE embeds maps, graphics, sounds and music from the WAD. This project grants no rights to distribute those assets. The `v1.0.0` source tree excludes WADs and executables. Earlier Git commits still contain game files, so a full clone includes more than the release archive.
