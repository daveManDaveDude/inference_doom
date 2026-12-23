# Inference DOOM credits and licences

Inference DOOM is an independent project by daveManDaveDude, developed with OpenAI Codex. It is unaffiliated with id Software, ZeniMax Media, the Chocolate Doom team and the Freedoom project. Game names and trademarks belong to their respective owners.

## Program source

You may redistribute and modify the program under the GNU General Public License as published by the Free Software Foundation, version 2 or, at your option, any later version (`GPL-2.0-or-later`). This covers the annotated hexadecimal source, Python tools, checks, input recordings and adapted source tables in this release. See [COPYING.md](COPYING.md) for the full licence.

The program is distributed in the hope that it will be useful, but **without any warranty**, including the implied warranties of merchantability or fitness for a particular purpose. Keep the copyright, licence and warranty notices with copies. If you distribute modified versions, identify your changes and their dates. See sections 1–3 of the licence for the distribution and corresponding source requirements.

### Chocolate Doom comparison on 23 December 2026

The [separate Episode 1 benchmark](benchmarks/chocolate-e1/) adapts [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224) for single-player Windows. Its changes include selecting the C routines and tables used in Episode 1, preparing graphics and level geometry, replacing the platform and menu code, and adding replay, save and measurement tools. The [original authors and notices](#doom-and-chocolate-doom) apply to the adapted code. The benchmark sources and input recordings use the same GPL version 2 or later terms as the project.

The benchmark reads the upstream source and shareware WAD locally. Compiled games, libraries, converted game data and captures stay outside Git. The [publication](docs/chocolate-e1.md) leaves the Inference game sources and the v2.2.0 tag unchanged.

### Windows x86 release v2.2.0 on 23 December 2026

The [Windows rewrite](docs/windows-results.md) changes the literal x86 routines, PE layout, import and relocation tables, file writer and Windows checks. It adds lookup tables for pickups, rendering, save validation and host I/O. The shared asset converter, adapted source tables, Apple Silicon instructions and behavioural reference hashes are unchanged.

### Apple Silicon port on 22 December 2026, released as v2.1.0 on 23 December 2026

The [Mac port](mac/README.md) adapts the Inference DOOM engine to AArch64 with new machine-code routines, Mach-O file parts, a native macOS window, input and audio, a Python file writer, Finder packaging and cross-platform checks. It uses the same converted shareware data and source tables. The Windows instruction and PE files are unchanged.

### Changes for v2.0.0 on 22 December 2026

Inference DOOM replaced its Python assembler and instruction emitters with [annotated x86 bytes and PE tables](native/README.md). Those text files are the source edited to change the native program. The project separated WAD conversion from file writing, added a standalone game test and checked the result against v1.0.0. The adapted Chocolate Doom tables and their notices are unchanged.

### DOOM and Chocolate Doom

The original game is by id Software. John Carmack's [DOOM source release](https://github.com/id-Software/DOOM) credits Bernd Kreimeier for preparing the public source. That repository carries a copyright notice for ZeniMax Media Inc.

This project used [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224), revision `410d96855b5df5410ff591a90efeafa889119224`. Its [AUTHORS](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/AUTHORS) lists Simon Howard, James Haley, Samuel Villarreal, Fabian Greffrath, Jonathan Dowland, Alexey Khokholov and Turo Lamminen.

The three files used to produce [engine/tables.json](engine/tables.json) carry these notices and allow GPL version 2 or later.

> Copyright(C) 1993-1996 Id Software, Inc.
>
> Copyright(C) 2005-2014 Simon Howard

**Changes made on 22 December 2026.** Inference DOOM's [asset reader](engine/assets.py) extracted selected C initialisers and strings, converted them to JSON and preserved the notices in the snapshot. The snapshot contains the following data.

| Source at the reference revision | Data retained |
| --- | --- |
| [info.c](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/info.c) | Animation states and map object properties |
| [m_random.c](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/m_random.c) | The 256-entry random number table |
| [d_englsh.h](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/d_englsh.h) | Pickup and key messages, map names and episode one ending text |

The rewrite used the original gameplay rules as a reference for new x86 routines, a column renderer, Windows input and sound, and replay-based saves. The movement and collision references include [p_map.c](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/p_map.c) (Copyright(C) 2005-2014 Simon Howard, Andrey Budko) and [p_maputl.c](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/p_maputl.c) (additional Copyright(C) 2005, 2006 Andrey Budko).

## DOOM shareware data

The player supplies `DOOM1.WAD` from DOOM shareware v1.9 separately. [Debian's copyright record](https://sources.debian.org/src/doom-wad-shareware/1.9.fixed-2/debian/copyright/) credits the shareware WAD to © 1994 Id Software. It reproduces the Limited Use Software License Agreement and John Carmack's October 1999 clarification allowing redistribution of the shareware WAD.

The GPL for the program does not cover the WAD. The local builds convert and embed maps, artwork, music and sounds in the Windows and Mac executables. The Windows EXE and Mac app also contain an icon from the WAD. Permission to pass on the WAD alone does not establish permission to distribute that repackaged content. **Use the source archive for sharing.** Check the applicable terms and obtain any necessary permissions before distributing a build or extracted assets.

The expected WAD is 4,196,020 bytes. Its SHA-256 is `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771`.

### Original DOOM credits

The game displays the original `CREDIT` graphic at the end of the episode. It credits the following people.

| Role | Credit |
| --- | --- |
| Programming | John Carmack, John Romero, Dave Taylor |
| Art | Adrian Carmack, Kevin Cloud |
| Design | Sandy Petersen |
| Business | Jay Wilbur |
| Software support | Shawn Green, American McGee |
| Additional sound code support | Paul Radek |
| Music and sound effects | Robert Prince |
| Special thanks | Gregor Punchatz |

## Repository history and Freedoom

On 22 December 2026 we removed the DOOM shareware WAD, both Freedoom 0.13.0 WADs, seven test executables and Python bytecode caches from the history of `main`, `v1.0.0` and `v2.0.0`. This changed Git identifiers while preserving the source, credits and licence files in both releases. The history warnings in those original release documents describe the repository before the cleanup. Copies made earlier may still contain game files.

To export the Mac and Windows source, run `git archive --format=zip --prefix=inference-doom-v2.2.0/ --output=inference-doom-v2.2.0-source.zip v2.2.0` in a fresh checkout. Supply game data separately as described [above](#doom-shareware-data).

Freedoom is unused in this version. Copyright © 2001-2024 Contributors to the Freedoom project. All rights reserved. The [full BSD three-clause notice and disclaimer](licenses/Freedoom-0.13.0-COPYING.adoc) are preserved from [Freedoom 0.13.0](https://github.com/freedoom/freedoom/blob/v0.13.0/COPYING.adoc). See its [contributor credits](https://github.com/freedoom/freedoom/blob/v0.13.0/CREDITS) and [music credits](https://github.com/freedoom/freedoom/blob/v0.13.0/CREDITS-MUSIC).
