# How small can GCC make stock Chocolate Doom on Windows?

**[Follow-up with only Episode 1](chocolate-e1.md)** · Matching the nine-map feature set brought the compiled game down to 52,976 code bytes. The seven builds below establish the unmodified baseline.

On 23 December 2026 we built [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224) seven ways for 32-bit Windows. The smallest build had **292,480 bytes of executable code and alignment**. [Inference DOOM v2.2.0](windows-results.md) has **15,680 bytes of instructions**. Yet GCC beat the hand-written code by one byte on a routine both engines use.

There is no C edition of Inference DOOM to recompile. Chocolate Doom is the C implementation this project already uses as a reference. Both games ran with the same [shareware v1.9 data](../NOTICE.md#doom-shareware-data). Chocolate Doom also supports other IWADs, multiplayer, original demos, DeHackEd patches and multiple audio backends. Inference specialises in nine single-player maps and prepares their assets before the game runs. The **18.65×** difference in executable section size reflects all of those choices. It cannot tell us how much GCC alone costs or which game runs faster.

## Three answers to “how big is the game?”

| Bytes | Inference DOOM | Chocolate Doom, smallest GCC build |
| --- | ---: | ---: |
| `.text` before file alignment | **15,680** | **292,480** |
| Complete EXE | **8,699,904** | **742,926** |
| External `DOOM1.WAD` | 0 | 4,196,020 |
| Four directly imported third-party DLLs | 0 | 3,095,963 |
| Twelve further DLLs they import | 0 | 3,273,029 |
| **Local playable copy** | **8,699,904** | **11,307,938** |

The EXE alone favours Chocolate Doom. Even with the original WAD it takes only 4,938,946 bytes if the libraries are already installed. Copying the required non-Windows DLLs beside it made our local folder 2,608,034 bytes larger than Inference. We counted each file once, using its length on disk before filesystem allocation rounding. These are the installed MSYS2 DLLs with no further stripping. Different library packages can change the result.

Inference carries **8,541,184 bytes** of converted assets and alignment in `.rdata`, 98.2% of the EXE. Its 284 bytes of new lookup tables fit inside the PE headers. Counting those tables alongside the instructions gives 15,964 bytes, or 5.46% of the compiled `.text` size. Both complete file sizes already include their headers, data, resources and relocations.

## What the compiler changed

Each row uses the same unmodified C revision, game target, libraries and `-DNDEBUG`. LTO means link-time optimisation (`-flto`). GC means the linker discards unused input sections with `--gc-sections`.

| GCC settings | `.text` bytes | EXE before strip | EXE after strip |
| --- | ---: | ---: | ---: |
| `-O3`, CMake Release | 588,432 | 1,703,485 | 1,108,494 |
| `-Os`, CMake MinSizeRel | 335,552 | 1,434,012 | 834,062 |
| `-Oz` | 332,096 | 1,430,428 | 830,478 |
| `-Oz` + LTO | 292,992 | 1,317,301 | 747,022 |
| **`-Oz` + LTO + GC** | **292,480** | **1,303,762** | **742,926** |
| Same with `-ffunction-sections` | 293,904 | 1,361,580 | 744,462 |
| Same with both `-ffunction-sections` and `-fdata-sections` | 293,904 | 2,199,740 | 1,507,854 |

Optimising for size did most of the work. Switching from `-O3` to `-Os` saved 252,880 bytes of `.text`. The smallest profile cut the release section by 50.3% overall. Stripping removed 560,836 bytes from that EXE while leaving every byte of `.text` intact.

The last two builds illustrate a trap. Giving each function a section added 1,424 bytes of `.text`, including more alignment instructions. Giving data its own sections then added **763,392 bytes to the file** without changing the code length. The symbol map puts renderer buffers such as `drawsegs` and `openings` in file-backed `.data` instead of zero-filled `.bss`. The raw `.data` section grew from 64,512 to 827,904 bytes. This result applies to this MinGW build and linker layout.

## Where the bytes went

| PE32 measurement | Inference | GCC `-O3` | GCC `-Oz` + LTO + GC |
| --- | ---: | ---: | ---: |
| Disassembly rows | 4,762 | 146,636 | 85,542 |
| `.text` bytes on disk, including file alignment | 15,872 | 588,800 | 292,864 |
| Address fixups in `.text` | 564 | 17,769 | 10,021 |
| Address fixups elsewhere | 50,675 | 3,854 | 3,746 |
| `.reloc` bytes on disk | 107,008 | 45,056 | 28,672 |
| Directly imported DLLs | 4 | 12 | 12 |
| Imported functions | 57 | 302 | 303 |

The first table uses the PE section's `VirtualSize`. This one uses `SizeOfRawData` for the aligned byte counts. GNU objdump decoded every byte of `.text`, including zeros. For Inference the [audit](../checks/audit.py) independently checks the instruction boundaries and direct branch targets against the source. For GCC the linear disassembly includes padding, import stubs and any embedded data decoded as instructions.

The average row is **3.29 bytes** in Inference and **3.42 bytes** in the smallest GCC build. The large size difference comes mostly from having nearly 18 times as many rows. These static counts say nothing about how often the processor executes each instruction during play.

Inference needs fewer fixes to addresses in instructions, but many more in data. Windows adjusts 50,675 pointers into its prepared assets when it loads at a different base. The compiled game reads its WAD at runtime. The counts include PE `HIGHLOW` entries and exclude alignment entries.

The smallest GCC link map assigns 221,096 bytes to the seven LTO objects, 71,304 to startup code, libraries and import stubs, and 80 to the remaining linker layout. The MinGW extension library `libmingwex.a` alone contributes 57,940 bytes. DLL bodies are outside these numbers.

Without LTO, the `-Oz` map keeps the source boundaries visible. The DOOM-specific archive contributes 128,160 bytes. Common engine and platform objects add 105,008. Text screens, OPL synthesis and PC speaker support add 27,480. For example, [`p_inter.c`](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/p_inter.c) takes 3,520 bytes and covers pickups, deaths and damage to different kinds of actors. Inference's [pickup and player damage file](../native/text/08-pickups.hex) takes 554 bytes plus 104 table bytes. It reuses one search over 25 records and handles monster damage [elsewhere](../native/text/10-combat.hex). The file boundaries and responsibilities differ.

## Two routines under the disassembler

### GCC saves one byte on the same operation

[`P_Random`](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/m_random.c#L50-L54) and [`@random`](../native/text/10-combat.hex#L7-L9) advance an index modulo 256, store it and return the indexed byte. We compared all 256 table bytes in the two EXEs. They match exactly.

| Build | Increment | Instructions through `ret` | Bytes before padding |
| --- | --- | ---: | ---: |
| GCC `-O3` | `83 C0 01` · `add eax,1` | 6 | 24 |
| Inference | `FE C0` · `inc al` | 6 | 23 |
| GCC `-Oz` + LTO + GC | `40` · `inc eax` | 6 | 22 |

All three follow the increment with `0F B6 C0` (`movzx eax,al`). That instruction keeps just the low eight bits. Incrementing all of EAX works even at index 255 because the next instruction discards the carry into bit eight. In 32-bit x86 the full-register increment has a one-byte encoding. The other five instructions have identical encodings apart from addresses.

### A smaller clock does a smaller job

The [Inference clock](../native/text/21-intermission.hex#L68) takes 55 bytes at preferred address `0x4043B8`. It divides once by 60, keeps the seconds in ESI and shares the digit drawing routine. Both elapsed time and par time use it. GCC's `WI_drawTime.constprop.0` takes 131 bytes at `0x430614`. [Chocolate Doom's clock](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/wi_stuff.c#L705-L738) handles negative input, loops over time fields and draws a special graphic for times over 3,599 seconds. These sizes exclude the drawing routines each calls. The different display rules explain why this comparison is less direct than the random-number example.

## Running the two games

The [Inference suite](windows-results.md#verification-on-windows) checks 32,014 states, 32,014 BGRA frames and 10,084,410 PCM samples against the project's original hashes. Its input and save formats differ from vanilla DOOM's. We used the three single-player recordings in the WAD for Chocolate Doom.

| WAD demo | Map | Expected game ticks | Measured with each of seven builds |
| --- | --- | ---: | ---: |
| `DEMO1` | E1M5 | 5,026 | 5,026 |
| `DEMO2` | E1M3 | 3,836 | 3,836 |
| `DEMO3` | E1M7 | 2,134 | 2,134 |

We checked the 13-byte v1.9 header, four bytes per player command and final `0x80` marker in each recording. All 21 timed runs reached the expected length with SDL's dummy video driver and sound disabled. The smallest stripped EXE also played all three recordings at normal speed with SDL dummy video and audio, software rendering, sound effects and OPL music. Each `-playdemo` run exited with code 0. We removed the toolchain from the child process's search path and let the game find the WAD beside the EXE.

These tests establish that the compiled copies load and play the recordings. Only Inference was tested against the project's frame and audio hashes. The two engines have different renderers and movement rules, so these runs don't establish pixel or gameplay equivalence.

## Reproduce the comparison

The local toolchain was MSYS2 MinGW32 GCC 16.1.0 (Rev5, `i686-w64-mingw32`), GNU Binutils 2.46, CMake 4.3.3 and Ninja 1.13.2. Libraries were SDL 2.32.10, SDL_mixer 2.8.2, SDL_net 2.4.0 and libpng 1.6.58. CMake enabled PNG, SDL_mixer and SDL_net. The optional libsamplerate and FluidSynth integrations were absent. GCC reported format warnings in upstream diagnostics using `%t` and `%z` length modifiers. We kept the source unchanged.

Use the [normal build instructions](../README.md#rebuild) for Inference. The following PowerShell commands apply only to the separate C experiment. Start in the repository root with the WAD in `third_party/doom_shareware/doom1.wad`. Use a fresh working directory without spaces. If the reference repository is absent, obtain it with `git clone --depth 1 --branch chocolate-doom-3.1.1 https://github.com/chocolate-doom/chocolate-doom.git reference/chocolate-doom`.

<details>
<summary>Build, strip and inspect the smallest GCC profile</summary>

We used `git archive` to exclude local edits, built only the `chocolate-doom` target and retained the link map in `out/chocolate-doom.map`. GCC embeds source filenames in diagnostics. Changing the source directory changed the binary hash in a test rebuild. The prefix mapping below reproduces the original path strings in a new directory.

```powershell
$ErrorActionPreference = "Stop"
$env:PATH = "C:\msys64\mingw32\bin;$env:PATH"
$env:SOURCE_DATE_EPOCH = "1735689600"
$env:LC_ALL = "C"
$rev = "410d96855b5df5410ff591a90efeafa889119224"
$work = (New-Item -ItemType Directory -Path .\build\gcc-reproduce).FullName
git -C .\reference\chocolate-doom archive --format=tar "--output=$work\src.tar" $rev
Set-Location $work
New-Item -ItemType Directory -Path src | Out-Null
tar.exe -xf src.tar -C src
$src = (Resolve-Path .\src).Path.Replace('\', '/')
$map = "-fmacro-prefix-map=$src=C:/vibe/inference_doom/build/compiled-doom/src"
cmake.exe -G Ninja -S src -B out -DCMAKE_BUILD_TYPE=MinSizeRel `
  -DCMAKE_C_COMPILER=C:/msys64/mingw32/bin/gcc.exe `
  "-DCMAKE_C_FLAGS_MINSIZEREL=-Oz -flto -DNDEBUG $map" `
  "-DCMAKE_EXE_LINKER_FLAGS=-Wl,--no-insert-timestamp,-Map,chocolate-doom.map,--gc-sections"
cmake.exe --build out --target chocolate-doom --parallel 6
strip.exe --strip-all -o chocolate-doom.exe out/src/chocolate-doom.exe
(Get-FileHash .\chocolate-doom.exe).Hash
objdump.exe -h chocolate-doom.exe
objdump.exe -p chocolate-doom.exe | Select-String "DLL Name:" | ForEach-Object Line
objdump.exe -d -z -j .text --insn-width=16 -M intel chocolate-doom.exe |
  Select-String '^\s*[0-9a-f]+:\s' | Measure-Object
nm.exe -n out/src/chocolate-doom.exe | Select-String "_P_Random|_WI_drawTime" | ForEach-Object Line
```

For the other profiles use a new output directory per build. Set the C flags to the combination in the table, keeping `-DNDEBUG` and the path mapping. Omit `,--gc-sections` where GC is off. For CMake Release use `-DCMAKE_BUILD_TYPE=Release` and `CMAKE_C_FLAGS_RELEASE`. The unstripped executable retains the symbols for the disassembly. Compare these addresses in the measured builds.

```powershell
objdump.exe -d -M intel --start-address=0x4246bd --stop-address=0x4246d3 chocolate-doom.exe
objdump.exe -d -M intel --start-address=0x4025d5 --stop-address=0x4025ec ..\DOOM.exe
```

For the local folder total we followed the `DLL Name` entries recursively, excluding Windows libraries. The four direct files were `SDL2.dll`, `SDL2_mixer.dll`, `SDL2_net.dll` and `libpng16-16.dll`. The rest were `libFLAC.dll`, `libgcc_s_dw2-1.dll`, `libmpg123-0.dll`, `libogg-0.dll`, `libopus-0.dll`, `libopusfile-0.dll`, `libvorbis-0.dll`, `libvorbisfile-3.dll`, `libwavpack-1.dll`, `libwinpthread-1.dll`, `libxmp.dll` and `zlib1.dll`.

</details>

<details>
<summary>Run the shareware timed demos from the same PowerShell session</summary>

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
$env:SDL_RENDER_DRIVER = "software"
Set-Content -Encoding ascii -Path test.cfg -Value @(
  'force_software_renderer 1', 'show_endoom 0', 'music_pack_path "."'
)
$wad = "..\..\third_party\doom_shareware\doom1.wad"
foreach ($demo in "demo1", "demo2", "demo3") {
  $options = "-iwad $wad -noautoload -nogui -window -nomouse -nojoy -nosound"
  Start-Process .\chocolate-doom.exe -WindowStyle Hidden -Wait `
    -ArgumentList "$options -extraconfig test.cfg -timedemo $demo" `
    -RedirectStandardError "$demo.log" -RedirectStandardOutput "$demo.txt"
  Get-Content "$demo.log"
}
```

Chocolate Doom [prints a completed timed demo](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/doom/g_game.c#L2352-L2368) via [`I_Error`](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/src/i_system.c#L278-L345), which calls `exit(-1)`. Check each log for `timed N gametics` with the expected count. The exit status alone cannot distinguish success from failure. Close this PowerShell session after the headless tests to discard its SDL driver settings.

</details>

### SHA-256 of the measured executables

| Build | SHA-256 |
| --- | --- |
| Inference DOOM v2.2.0 | `b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807` |
| Chocolate Doom `-O3`, stripped | `d2c997be4bcb7e0c24f45239175e59f3080abe38f1aaf5a864f43d036a56078d` |
| Chocolate Doom `-Oz` + LTO + GC, stripped | `88331c045163dc6819e062efcbd96d1a9fe5f375ead893f1848ecfbdc44fb6c7` |

The smallest GCC executable was byte-identical in a second clean build and in the path-mapped rebuild above. Library or toolchain changes can affect the result. The compiler experiment supplied no bytes to either Inference build. The [source release](../NOTICE.md#doom-shareware-data) excludes the compiled games, DLLs, WAD and converted assets.
