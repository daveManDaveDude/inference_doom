# Inference DOOM v2.0.0

**Can you make a playable Windows game by writing the machine code bytes yourself?** This version of Inference DOOM does it in **33,003 bytes of x86 instructions**. The [25 hex files](native/text/) contain the actual bytes for movement, combat, sound, drawing, Windows input and everything else the CPU runs in the game. The [file writer](build.py) uses only Python's standard library.

[Build the game](#rebuild) with your own DOOM shareware v1.9 WAD, then double-click `build/DOOM.exe`. You start in Hangar on Hurt Me Plenty. Press Esc to change the map or difficulty. The game includes all nine maps of *Knee-Deep in the Dead*, including Military Base.

This is an unofficial, independent implementation of the shareware episode. The running game needs Windows with 32-bit x86, SSE and CMOV support, including compatible x64 systems with WoW64. The [source](COPYING.md) is GPL version 2 or later. Game data has separate terms. See [credits and permissions](NOTICE.md) before sharing.

## What changed in v2

In v1, my Python assembler turned `call('fire')` into a machine instruction. In v2, I worked out the distance to the firing routine and wrote [`E8 E7 03 00 00`](native/text/09-weapon.hex#L58) directly. I did that for all **6,346 instructions**. Python prepares the local game data separately, then a short file writer copies the finished parts into the EXE.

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

F6 stores one quicksave beside the executable in `inference-doom.sav`. It also keeps an instant copy in memory. The file stores the inventory at level entry, explored lines and the inputs needed to reconstruct the level. F9 can reload in a fresh process using the same build. If the directory is read-only or a single level exceeds 131,072 game ticks (about 62 minutes), the new save lasts for the session only.

## Rebuild

Place a lawfully obtained DOOM shareware v1.9 WAD at `third_party/doom_shareware/doom1.wad`. Create the directories if needed. The converter also accepts the old location `build/third_party/doom_shareware/doom1.wad` and checks the [WAD's SHA-256](NOTICE.md#doom-shareware-data).

With Python 3.10 or newer, run these commands from the project root.

```powershell
python prepare.py
python build.py
.\build\DOOM.exe
```

1. [prepare.py](prepare.py) converts the WAD and [saved tables](engine/tables.json) into three local data files. They contain maps, graphics, sounds, music, game tables, icon images and a list of pointers within that data. This step never reads or writes instructions. Run it once per clean checkout.
2. [build.py](build.py) reads literal hex, ignores comments and writes the file parts in order. It needs only [native/](native/) and the three files in `build/data/`. You can rerun it alone after editing instruction bytes.

The result is one self-contained Windows program. You can move the EXE to another folder and run it without Python, the WAD or any other project files. The build uses no compiler, assembler, linker or previous executable.

The saved tables are sufficient for a clean build. If [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224) is present at `reference/chocolate-doom/`, [the converter](engine/assets.py) reads its data initialisers and strings directly. It never translates C function bodies. Other IWADs and mods are outside this build's scope.

## How the game became machine code

In v1 I wrote a small Python assembler. I would tell it to put 100 in the player's health slot or call the firing routine. The assembler chose the bytes and filled in the distances between routines.

For v2 I used the old routines as a description of the game, chose the x86 encodings and wrote the hex digits directly. I worked through each routine, measured where its instructions landed, calculated the distances and edited the numbers in the hex files. I also wrote the Windows [headers](native/headers.hex), [import tables](native/imports.hex) and [list of code addresses Windows can adjust](native/rebase.hex) as literal bytes. I ran the old executable for comparison. It never supplied bytes to the build.

I used a **disassembler** to check my work. It reads bytes and tells me what a processor would do with them. A separate check compared the decoded destinations with my notes. When a jump landed in the wrong place, I had to correct its bytes myself. The writer cannot do that. Removing every label and comment produces the same executable.

### Ten bytes that give you 100 health

The [new-game routine](native/text/01-init.hex) contains this line. You can find the same ten bytes at file offset `0x40F` in the finished EXE.

```text
c70508015000 64000000
```

| Bytes | What the processor reads |
| --- | --- |
| `C7 05` | Store a 32-bit number at the address that follows. |
| `08 01 50 00` | The player's health slot, at preferred address `0x00500108`. |
| `64 00 00 00` | The number 100, written as `64` in hexadecimal. |

Two hex digits make one byte. x86 stores the low byte of a number first. That's why the address looks backwards. Changing the first `64` on this line to `4B` would give a new player 75 health. The release starts at 100. The same ten bytes also appear in the god-mode and two health-pickup routines.

### How the gun finds the firing code

At file offset `0x2EA3`, the [weapon routine](native/text/09-weapon.hex) contains `E8 E7 03 00 00`. The first byte says “call a routine”. The next four say how far to travel from the end of the instruction.

- The five-byte call ends at `0x2EA8`.
- The [firing routine](native/text/10-combat.hex) begins at `0x328F`.
- Subtracting gives `0x3E7`, or 999 bytes. Written low byte first, that's `E7 03 00 00`.

The comment `# >@fire` lets a reader check where I meant to go. Inserting a byte between the call and its target would leave the old distance in place until someone corrected it. This is the main maintenance cost of this experiment.

### Where the other eight megabytes went

The file is **8,721,920 bytes**. The instructions take **33,003 bytes**, or 6,346 decoded instructions. The Windows file format adds headers, tables and alignment space. Most of the remaining space holds the converted WAD. The original experiment quoted 33,003 bytes. A clock fix took the published v1.0.0 build to 33,007. This version retains that fix and counts the new 479-byte standalone test within the original target. The 277 alignment bytes after the code are counted separately.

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

For a read-only inspection without launching the EXE, run `python -m checks.image`. The [optional disassembly audit](checks/audit.py) additionally checks the destinations of all 1,404 direct jumps and calls, instruction boundaries and 2,244 address fields. It requires GNU objdump with PE32 support. Use `python -m checks.audit --routines` with objdump on your PATH, or supply its location with `--objdump`. The game and normal checks work without it.

## Scope

The implementation follows the supplied game data and rules, with differences from vanilla Doom. It uses floating-point movement and a column renderer that sorts ray intersections, with the WAD's BSP for sector lookup. Collision, AI, combat, special effects and timing can differ. Music uses Windows MIDI and effects use a native PCM mixer. There is no multiplayer, original demo or save compatibility or support for the registered episodes.

## Licence and credits

The program source and adapted tables are available under the GNU General Public License, version 2 or any later version (`GPL-2.0-or-later`), without warranty. See [COPYING.md](COPYING.md) and [NOTICE.md](NOTICE.md) for the licence, upstream notices, original DOOM credits and changes made for this project.

**Share the [source archive](https://github.com/daveManDaveDude/inference_doom/archive/refs/tags/v2.0.0.zip).** The locally built EXE embeds maps, graphics, sounds and music from the WAD. This project grants no rights to distribute those assets. Keep WADs, converted data and built games local.

On 22 December 2026 we [cleaned the Git history](NOTICE.md#repository-history-and-freedoom). The source files in both releases are unchanged. If you cloned the repository before the cleanup, start with a fresh clone and transfer any local source edits as patches. Merging an old branch can bring the removed files back.
