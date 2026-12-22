# Reading the v2.0.0 bytes

Start in [01-init.hex](text/01-init.hex). Two hex digits represent one byte. Spaces and line breaks help a reader group them. Everything from `#` to the end of a line is a comment. [The writer](../build.py) copies the files under [text/](text/) in filename order, with no bytes inserted between them.

## A loop you can follow on paper

At the start of a level the game copies the map's initial state into writable memory. Each record has a destination, a source and a count of four-byte words. A zero destination ends the list. Here is the complete loop from [01-init.hex](text/01-init.hex).

| File offset | Literal bytes | Action |
| --- | --- | --- |
| `0x046B` | `8B 3B` | Read the destination into EDI. |
| `0x046D` | `85 FF` | Test whether EDI is zero. |
| `0x046F` | `74 0D` | If so, jump forward 13 bytes to `0x047E`. |
| `0x0471` | `8B 73 04` | Read the source into ESI. |
| `0x0474` | `8B 4B 08` | Read the number of words into ECX. |
| `0x0477` | `F3 A5` | Copy ECX words from ESI to EDI. |
| `0x0479` | `83 C3 0C` | Advance the record pointer in EBX by 12 bytes. |
| `0x047C` | `EB ED` | Jump back to the first row. |

The processor measures a jump from the end of the instruction. For that final row, `0x046B − 0x047E = −19`. A one-byte signed number wraps around at 256. Subtract 19 from 256 and you get 237, or `ED` in hex. That is where the second byte in `EB ED` came from.

The comments give the optional [disassembly check](../checks/audit.py) something to compare with the actual destination. A line beginning with `# @load_level` names a routine. Within it, `# :copy` marks the beginning of that loop. A branch ending with `# >copy` should go there. A note such as `# >@fire` refers to another routine. Editing a label alone cannot change a single byte in the executable.

## Finding the code

| Files in load order | Job |
| --- | --- |
| [01](text/01-init.hex), [02](text/02-history.hex), [03](text/03-game.hex) | New games, level setup, input history, saves, menu decisions and the 35 Hz simulation |
| [04](text/04-trace.hex), [05](text/05-move.hex), [06](text/06-switches.hex), [07](text/07-sectors.hex) | Map lookup, ray intersections, movement, doors, lifts and sector changes |
| [08](text/08-pickups.hex), [09](text/09-weapon.hex), [10](text/10-combat.hex), [11](text/11-projectiles.hex) | Pickups, weapon timing, aiming, damage, projectiles and explosions |
| [12](text/12-actors.hex), [13](text/13-chase.hex), [14](text/14-audio.hex) | Monsters, respawns, attacks, sound mixing and MIDI |
| [15](text/15-world.hex), [16](text/16-surfaces.hex), [17](text/17-sprites.hex), [18](text/18-automap.hex) | World drawing, textures, sprites, transparent pictures and automap |
| [19](text/19-hud.hex), [20](text/20-menu.hex), [21](text/21-intermission.hex) | Weapons on screen, status bar, palette conversion, menus, results, ending and credits |
| [22](text/22-windows.hex), [23](text/23-input.hex) | Windows entry point, message loop, display, fullscreen and controls |
| [24](text/24-replay.hex), [25](text/25-selftest.hex) | File and pipe replay, state output and the standalone self-test |

Windows begins at the `@entry` comment in file 22, at file offset `0x7189`. For interactive play, follow `@input`, `@tick`, `@audio_tick`, `@render` and `@present`. The CPU uses ordinary x86 integer operations and single-precision SSE for movement and drawing. The simulation uses a fixed 35 updates per second. Each update mixes 315 mono samples at 11,025 Hz.

## The file on disk

These are physical offsets. All sizes are in decimal bytes. Only the second row contains executable instructions.

| Start | Length | Contents |
| --- | ---: | --- |
| `0x000000` | 1,024 | [DOS and PE32 headers](headers.hex), including all seven section descriptions |
| `0x000400` | 33,003 | [Instruction bytes](text/) in the only executable section, `.text` |
| `0x0084EB` | 277 | [Zeros](alignment.hex) up to the next 512-byte boundary |
| `0x008600` | 3,072 | [Import descriptors, function names and addresses](imports.hex) for four Windows DLLs |
| `0x009200` | 8,541,184 | Local `assets.bin`, holding the read-only game data |
| `0x82E600` | 800 | [Resource directory, icon group and file version](resources.hex) |
| `0x82E920` | 31,968 | Local `icons.bin`, holding four sizes of the game icon |
| `0x836600` | 4,608 | [Base relocation records for the instructions](rebase.hex) |
| `0x837800` | 105,984 | Local `pointers.bin`, holding base relocation records for the read-only data |
| **End at `0x851600`** | **8,721,920** | **Complete Windows executable** |

[prepare.py](../prepare.py) creates the three local files in `build/data/`. It packs maps and graphics, builds lookup tables and records the locations of pointers in those tables. It never reads the hex files or the executable. The [storage routines](../engine/storage.py) operate only on non-executable data.

## The game in memory

Windows maps the file into memory and gives the game a zero-filled work area called `.bss`. This costs no space in the file. The preferred image base is `0x00400000`. The first instruction sits at preferred address `0x00401000`, so add `0x400C00` to a file offset **inside the instructions** to get its preferred address.

| Preferred address | Use |
| --- | --- |
| `0x00410000` | Windows function addresses, in the order in [imports.hex](imports.hex) |
| `0x00500000` | Current controls, pressed buttons, settings and menu state |
| `0x00500100` | Map, skill, health at `0x00500108`, inventory and player state |
| `0x00510000`, `0x00530000`, `0x00550000`, `0x00560000` | Sides, lines, sectors and objects, with [record layouts](../engine/layout.py) |
| `0x00570500` | Audio, Windows, replay and save I/O. Level reset stops before `0x0056FC00`. |
| `0x00580100` | In-memory quicksave |
| `0x00600000`, `0x00610000`, `0x00650000` | Palette indices, depth buffer and 320 × 200 Windows pixels |
| `0x00690000`, `0x006A0000`, `0x006B0000` | Ray hits, executable directory and telemetry |
| `0x006C0000`, `0x00850000` | Live and saved input histories |
| `0x00A00000` | Read-only constants, lookup tables and game data |

Windows may choose another base address on each launch. A relative jump still travels the same distance. An absolute address such as the health slot needs adjusting. The first block in [rebase.hex](rebase.hex) covers the page starting at relative address `0x1000`. Its second entry, `11 30`, is the little-endian word `0x3011`. The high digit 3 means adjust a 32-bit field. The remaining `011` locates the address inside the health instruction, two bytes after `C7 05`. Windows adjusts that field in memory. The file stays unchanged.

## Reproducing the checks

- Run `python -m checks.image` to compare the file byte for byte with the 25 source parts and check the release hashes, section permissions, address table and sample instructions.
- Run `python -m checks.audit --routines` with GNU objdump available to print file offsets and preferred addresses for all 77 routines. The audit reads the built file, disassembles it and checks all named destinations and the code's rebasing records. It writes no files.
- Run `python -m checks.verify --render-all --window` on Windows to compare the game with the v1.0.0 recordings and exercise a hidden window. See the [main README](../README.md#verify-on-windows).

A different instruction length may change other jump distances, the locations of absolute address fields and the entry point. Recalculate affected values before testing. The release checks deliberately reject edited binaries.

| v2.0.0 SHA-256 | Value |
| --- | --- |
| Instructions only | `994ec46d88082e87917ba281835685e6aae5cd5dfb1aa9b4c5896bd2693997cd` |
| Complete EXE | `f684f4fa2395ab91c9c21b44fd5c83ed432989384a99ba21ad3dbf0108a8d56c` |

The [program licence](../COPYING.md) and [source credits and game data terms](../NOTICE.md) apply. Keep the converted data and local EXE out of the source archive.
