# Inference DOOM on Apple Silicon

**5,708 hand-encoded AArch64 instructions run the game.** The [35 text files](text/) contain 22,832 instruction bytes, including the simulator, renderer, native Mac interface and tests. The [Windows version](../native/README.md) now uses 15,680 bytes, down from 33,003 in v2.1.0. Both versions play the same nine maps and understand the same recordings and quicksaves.

## Build and play

Run these commands from the repository root on an Apple Silicon Mac. The input is the [shareware v1.9 WAD](../NOTICE.md#doom-shareware-data) at `third_party/doom_shareware/doom1.wad`. This port was tested using the copy from [Debian's shareware package](https://packages.debian.org/en/stable/games/doom-wad-shareware). The converter checks the exact SHA-256 before reading the maps.

```sh
python3 prepare.py
python3 build_mac.py
open "build/Inference DOOM.app"
```

You can also run `./build/DOOM` directly. Either output works on its own without Python, Rosetta, a WAD file or a game installation. The build targets macOS 12 or later and was tested on an M4 running macOS 27.0.1. The app is signed ad hoc for local use. It has no Developer ID or notarization.

See the [controls](../README.md#controls) for play. On Mac, M toggles mouse turning, ⌘F enters or leaves fullscreen, ⌘S saves, ⌘L loads and ⌘Q quits. Esc opens the menu. The game releases the pointer when paused, in menus or away from the window. Use Fn or Globe with F1, F6–F9 and F11 if those keys control macOS features.

Both Mac launchers save to `~/Library/Application Support/Inference DOOM/inference-doom.sav`. On Windows v2 this file lives beside `DOOM.exe`. To transfer a save, close the game and copy that file into the other platform's save directory. Back up any slot you want to keep. The file uses the project's IDS1 format. Vanilla DOOM saves use a different format.

## What did the tools do?

I used the earlier Inference DOOM routines and the [Windows v2 hex](../native/text/) to work out the behaviour. I chose the ARM instruction words, wrote the bytes in little-endian order, measured distances and corrected the branch fields in the text files. A disassembler let me check the processor's interpretation. A separate calculator checked the distances against the destination notes. I used Python to pack binary data structures while laying out the Mach-O headers and tables. The finished file parts are literal hex.

There are two build steps.

1. [prepare.py](../prepare.py) converts the local WAD and saved tables using the existing Windows data layout. No C source checkout is needed.
2. [build_mac.py](../build_mac.py) copies the [header](header.hex), [code](text/), [tables](constants.hex), [imports](imports.hex), prepared assets and [dyld metadata](fixups.hex) into fixed slots. It zero-pads the gaps and writes the page digests required for the local signature. The optional [Finder packaging code](bundle.py) converts the existing icon records to ICNS and seals the resources.

The writer uses only the Python standard library. It has no instruction encoder, symbol resolution, branch patching or dependency on a previous binary. It invokes no compiler, assembler, linker or code signing tool. For just the single file use `python3 build_mac.py --standalone`. That path only needs the writer, the standalone hex parts and `build/data/assets.bin`.

## Read two instructions

At file offset `0x14F0`, [new_game](text/03-init.hex#L5) sets the player's health.

| On disk | Instruction word | Decoded action |
| --- | --- | --- |
| `80 0C 80 52` | `52800C80` | `mov w0, #100` |
| `60 0A 01 B9` | `B9010A60` | `str w0, [x19, #0x108]` |

The first word is MOVZ with 100 in bits 5 through 20. The second stores the low 32 bits at the health slot. In a scratch copy, replacing `80 0C` with `60 09` changes the immediate to 75. Rebuilding also refreshes the page hashes. Run `python3 -m checks.rebuild_mac` to try this in a temporary folder without touching the real game.

The [weapon routine](text/12-weapon.hex#L43) calls [fire](text/14-fire.hex) with `DA 00 00 94`. You can verify all four bytes by hand.

1. The call begins at `0x2FD0` and the destination is `0x3338`.
2. AArch64 BL counts from the address of the instruction itself. The gap is `0x368` bytes, or `0xDA` four-byte instructions.
3. The opcode `0x94000000` plus the 26-bit displacement gives `0x940000DA`. Store its low byte first.

The [corresponding Windows call](../native/text/09-weapon.hex#L43) counts bytes from the end of a five-byte instruction. That difference matters every time a routine moves. The notes `# @fire`, `# :loop` and `# >@fire` identify routines, local labels and intended destinations for the reader and [audit](../checks/mac.py). Changing a note leaves the program unchanged.

## Finding your way around

| Files | Responsibilities |
| --- | --- |
| [00](text/00-entry.hex)–[02](text/02-selftest.hex) | Entry, file and pipe replay, telemetry and self-test |
| [03](text/03-init.hex)–[06](text/06-game.hex) | Map setup, input history, PCM mixer, controls, game ticks and menu logic |
| [07](text/07-trace.hex)–[11](text/11-pickups.hex) | Ray intersections, movement, switches, sector effects, damage and pickups |
| [12](text/12-weapon.hex)–[17](text/17-chase.hex) | Weapons, combat, projectiles, monster behaviour and Nightmare respawns |
| [18](text/18-world.hex)–[25](text/25-automap.hex) | World, surfaces, palette conversion, sprites, HUD, results, menus and automap |
| [26](text/26-history.hex) | Instant RAM saves, IDS1 files and reconstruction of a level from inputs |
| [27](text/27-queue.hex)–[28](text/28-music.hex) | Audio Queue callback, effects buffers and MIDI playback |
| [29](text/29-runtime.hex)–[34](text/34-loop.hex) | AppKit objects, Core Graphics display, input, menus, window test and 35 Hz clock |

The [entry code](text/00-entry.hex) establishes the following register convention. The first instruction, `93 00 00 F0`, uses ADRP to find the zero-filled game RAM relative to the executing page. The other base addresses follow from that one.

| Register | Purpose |
| --- | --- |
| x19 | Game RAM, equivalent to logical address `0x00500000` |
| x20 | Read-only WAD data at logical `0x00A00000` |
| x21 | Bias to add to a 32-bit logical address to form a 64-bit pointer |
| x22 | Private Mac state at logical `0x00570000`, outside the level reset area |
| x23 | System function pointers supplied by dyld |
| x24 | Tables, AppKit names, key codes and audio format records |
| x25, x26, x27 | Indexed pixels, depth buffer and sine table |
| x28 | Objective-C selectors and class objects during interactive play |

Using a bias lets the Mac read the Windows data layout directly. The Windows relocation file `pointers.bin` is unnecessary here. The CPU operates on 32-bit game fields and uses separate single-precision operations for the simulation. Fixed-width ARM instructions still have to reproduce the rounding of the original SSE calculations.

The [loop](text/34-loop.hex) pumps AppKit events and uses uptime to schedule 35 game ticks per second. A Core Animation layer displays each 320 × 200 image in a centred 4:3 rectangle. The [eight-voice mixer](text/05-sound.hex) makes 315 mono samples per tick at 11,025 Hz. The game and audio callback share a four-slot ring using acquire and release accesses. Apple's DLS synthesizer plays the converted MUS events. The synthesized music can sound different from Windows MIDI.

## The Mach-O on disk

| File start | Slot length in bytes | Contents |
| --- | ---: | --- |
| `0x000000` | 4,096 | Mach-O header, load commands and padding |
| `0x001000` | 22,832 | `__TEXT,__text` instruction bytes |
| `0x006930` | 22,224 | Unused space before constants |
| `0x00C000` | 16,384 | Mac constants and padding |
| `0x010000` | 16,384 | 47 chained system imports and writable space |
| `0x014000` | 8,552,448 | `__GAME` containing 8,541,184 bytes of assets plus alignment |
| `0x83C000` | 16,384 | `__LINKEDIT` imports and symbol metadata |
| `0x840000` | 67,824 | Embedded ad hoc signature and padding |
| **End at `0x8508F0`** | **8,718,576** | **Complete standalone executable** |

The in-memory layout inserts five MiB of zero-filled RAM between the imports and the assets. After loading, dyld supplies the system functions listed in [imports.hex](imports.hex). No game instruction requires a load-time patch.

[signature.hex](signature.hex) contains the standalone SuperBlob and CodeDirectory prefix. It is followed by 2,112 SHA-256 hashes, one per 4 KiB page. This signature page size is distinct from the 16 KiB segment alignment. The [app prefix](app-signature.hex) has three extra slots for the resource seal, an empty requirements entry and [Info.plist](Info.plist). The first `0x840000` bytes of both programs are identical.

## Verification

```sh
./build/DOOM -selftest && echo PASS
python3 -m checks.mac --bundle --routines
python3 -m checks.rebuild_mac
python3 -m checks.verify --render-all --window
codesign --verify --strict build/DOOM
codesign --verify --strict --deep "build/Inference DOOM.app"
```

- The standalone test walks, shoots, mixes 11,025 samples and checks the final Hangar frame. It exits with status 0 on success. It needs no display or audio device.
- [checks.mac](../checks/mac.py) reads the Mach-O, checks the instruction bytes and decodes 1,133 direct branch and callback destinations. It also verifies segment permissions, signature hashes and the app seal. The reference checks deliberately reject changes to the game.
- [checks.rebuild_mac](../checks/rebuild_mac.py) rebuilds with comments removed, an empty tool search path, an isolated interpreter and no existing executable. It then runs the 75 HP experiment.
- [checks.verify](../checks/verify.py) uses the Mac executable on macOS and the PE on Windows. The three [recordings](../checks/routes/) cover 32,014 frames, 10,084,410 mixed samples and all nine maps. The recorded episode finishes with both Barons dead and 6 HP remaining. The optional window check requires a desktop session. It sends a private W key event, click, drag and release through a hidden AppKit window and compares the result with replay. It exercises Audio Queue and the DLS synth muted. Device results are printed separately.
- [checks.compat](../checks/compat.py) also compares menu, automap, weapon and death frames and three complete save files against Windows v2. During development I ran the original x86 routines under Unicorn for these reference measurements and for debugging. Neither the Mac build nor the shipped checks need an emulator.

| SHA-256 | Value |
| --- | --- |
| ARM instructions | `cedf3ce8b10c43165f7eff75e3a251e9f29ad14b7270ede9d1ce621db6ce804d` |
| Standalone Mach-O | `83fe223447d8317f27ea13fec7ecd2c1163e0065fc65bf74926c47cdb243cbd2` |

The [program licence](../COPYING.md) and [game data terms](../NOTICE.md) apply. Keep built games, WADs and converted data local.
