# Chocolate Doom E1 for Windows x86

**Comparison build, 23 December 2026** · [The original answer and assessment](../../docs/chocolate-e1.md) · [Results and methods](comparison.md) · [Detailed measurements](results.json)

This experiment adapts Chocolate Doom 3.1.1 to the single-player feature set of Inference DOOM v2.2.0. The compiler and linker are used only in this benchmark. The [Inference build](../../README.md#rebuild) is independent. Both variants below use the same C game and differ in how much data they prepare ahead of time.

| Local executable | Best for | Code bytes | File bytes |
| --- | --- | ---: | ---: |
| `output/smallcode/chocolate-e1.exe` | [Smallest code](#smallest-code) | 52,976 | 5,301,760 |
| `output/smallfile/chocolate-e1.exe` | [Smallest file](#smallest-file) | 58,272 | 4,069,888 |

Each runs on its own with Windows system libraries. [Build locally](#rebuild-either-edition) and double-click either EXE. Play begins in Hangar on Hurt Me Plenty. Press Esc to select a map and skill, then select Start. The repository contains the adaptation, test inputs and reports. It excludes binaries, the original upstream tree, game assets and captures.

## Check the headline figures

Run this in PowerShell from the repository root to calculate the difference from the published [PE measurements](results.json). This part needs no compiler or WAD.

```powershell
$data = Get-Content -LiteralPath benchmarks/chocolate-e1/results.json -Raw | ConvertFrom-Json
$a = $data.controls.inference
$b = $data.profiles.smallcode
"{0:N1}% less code, {1:N0} fewer decoded rows" -f (100 * (1 - $a.text_bytes / $b.text_bytes)), ($b.disassembly.rows - $a.disassembly.rows)
```

The result is **70.4% less code, 11,079 fewer decoded rows**. To measure your own builds, follow the steps below.

## Controls

| Action | Key or button |
| --- | --- |
| Walk, strafe, turn, run | W/S or up/down, A/D, left/right, hold Shift |
| Turn with mouse, toggle fullscreen | F1, F11 |
| Shoot, use a door or switch | Ctrl or left click, E or Space or right click |
| Select a weapon | 1 toggles fist/chainsaw, 2 pistol, 3 shotgun, 4 chaingun, 5 rockets |
| Automap and zoom | Tab, minus and equals |
| Save, load | F6, F9 |
| Toggle effects, music | F7, F8 |
| Pause, restart with a pistol | P, R |
| Menu | Esc, arrows and Enter |

Use advances results and restarts after death. Rockets need a fresh press. The two cheat sequences are `iddqd` and `idkfa` on the first four skills.

F6 saves beside the EXE as `chocolate-e1.sav`. F9 restores it. Both E1 builds read this format. The files are incompatible with Inference and upstream Chocolate Doom saves. With no write access or more than 131,072 ticks on a level the current save stays in memory only. Keep the two build directories separate for independent saves.

## Rebuild either edition

Start in the root of the Inference DOOM checkout containing this benchmark. The tested Windows environment was MSYS2 MinGW32 GCC 16.1.0 Rev5 targeting `i686-w64-mingw32`, Binutils 2.46, Ninja 1.13.2, Python 3.14.5, Git and Windows tar. Keep Python assertions enabled. The playable builds need no SDL.

Supply [DOOM shareware v1.9](../../NOTICE.md#doom-shareware-data) at `third_party/doom_shareware/doom1.wad`. Its SHA-256 must be `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771`. The other input is a local Git repository containing [Chocolate Doom 3.1.1](https://github.com/chocolate-doom/chocolate-doom/tree/410d96855b5df5410ff591a90efeafa889119224). The first build uses `git archive` on revision `410d96855b5df5410ff591a90efeafa889119224`, leaving local upstream edits untouched. Subsequent builds reuse the extracted tree.

Run this setup once in PowerShell. The final command enters the benchmark folder. All later commands run there.

```powershell
$ErrorActionPreference = "Stop"
$env:PATH = "C:\msys64\mingw32\bin;$env:PATH"
$env:SOURCE_DATE_EPOCH = "1735689600"
$env:LC_ALL = "C"
if (-not (Test-Path -LiteralPath .\reference\chocolate-doom)) {
    git clone --depth 1 --branch chocolate-doom-3.1.1 https://github.com/chocolate-doom/chocolate-doom.git reference/chocolate-doom
    if ($LASTEXITCODE -ne 0) { throw "Upstream checkout failed" }
}
$src = (Resolve-Path .\reference\chocolate-doom).Path
$wad = (Resolve-Path .\third_party\doom_shareware\doom1.wad).Path
Set-Location -LiteralPath .\benchmarks\chocolate-e1
```

### Smallest code

After [setup](#rebuild-either-edition), build the version with precomputed graphics and geometry.

```powershell
python bench.py smallcode --source $src --wad $wad --check quick
if ($LASTEXITCODE -ne 0) { throw "Build or checks failed" }
Get-FileHash .\output\smallcode\chocolate-e1.exe
.\output\smallcode\chocolate-e1.exe
```

### Smallest file

Use the [same setup](#rebuild-either-edition) to build the version that prepares more of the data at runtime.

```powershell
python bench.py smallfile --source $src --wad $wad --check quick
if ($LASTEXITCODE -ne 0) { throw "Build or checks failed" }
Get-FileHash .\output\smallfile\chocolate-e1.exe
.\output\smallfile\chocolate-e1.exe
```

### Check the build

| Stripped EXE | SHA-256 |
| --- | --- |
| `smallcode` | `49d12db560729957f00011a620817c49347d3dd0a42f5e0dd0821a64a178fcdd` |
| `smallfile` | `30cc5abf8ad7a64c93a7a25a9b885dbc39cba1b169bf0f05cf6ed9114b47d5da` |

The driver writes to `output/<profile>/`. A quick check compares state and PCM for 35,553 ticks. Use `--check routes` for all colour frames as well. Use `all` as the profile to build all seven variants. `metrics.json`, `build.log`, the link map and the unstripped `symbols.exe` remain alongside each output. The names `playable` and `compact` in the [native report](reports/native.json) refer to isolated test copies of `smallcode` and `smallfile` respectively.

## Reproduce the full comparison tests

First build one profile so that `upstream/` exists. For the separate observer, this machine also had CMake 4.3.3, SDL 2.32.10, SDL_mixer 2.8.2, SDL_net 2.4.0 and libpng 1.6.58 in the MinGW32 prefix. The observer uses the GCC path in [tests/reference.py](tests/reference.py). The four sets of uncompressed observations take about 2.82 GB of temporary space. Run the commands in order.

```powershell
foreach ($mode in 'stock','repeat','mapped','guarded') {
    python tests/reference.py --wad $wad --mode $mode
    if ($LASTEXITCODE -ne 0) { throw "Observer failed in $mode" }
}
python bench.py all --source $src --wad $wad --check full
if ($LASTEXITCODE -ne 0) { throw "Verification failed" }
python tests/exchange.py
if ($LASTEXITCODE -ne 0) { throw "Save exchange failed" }
python measure.py .\output\smallcode\chocolate-e1.exe .\output\smallfile\chocolate-e1.exe --out output\audit.json
```

The four observer runs record upstream with its usual allocation twice, its built-in memory-mapped input and a separately labelled memory-mapped build with a zero-filled composite-texture tail. The [comparison](comparison.md) reports the differences from each. The `full` checks also use a hidden real Win32 window and muted test buffers. On another PC the audio device availability can differ. [tests/exchange.py](tests/exchange.py) checks quicksaves both ways on all nine maps using temporary copies.

With the same toolchain, check all seven stripped EXEs against the original SHA-256 values from the benchmark directory. Compiler or library changes can change the binary hashes even when the gameplay tests pass.

```powershell
$data = Get-Content -LiteralPath results.json -Raw | ConvertFrom-Json
foreach ($profile in $data.profiles.PSObject.Properties) {
    $file = "output\$($profile.Name)\chocolate-e1.exe"
    if ((Get-FileHash -LiteralPath $file).Hash -ne $profile.Value.sha256) { throw "Check $file" }
    Write-Output "Matched $file"
}
```

To repeat the optional [compiler search](reports/compiler-trials.json), run `python tune.py` from this folder with the default input paths. It writes a fresh `output/tuning.json`. Each candidate runs the self-test and the state and audio checks. The search adds combinations based on which individual flags reduced code size, so a different compiler can take a different path.

## Files and methods

- [edition.py](edition.py) selects and adapts upstream sources. [tight.py](tight.py) reduces the actor and state tables and fixes the viewport. [port](port/) supplies the local C front end, input, audio, saves and test output.
- [pack.py](pack.py), [prepared.py](prepared.py) and [geometry.py](geometry.py) prepare data from the local WAD. The compiler, resource compiler, linker and strip tool are used only for this separate C experiment.
- [bench.py](bench.py) lists the profiles. [make_e1.py](make_e1.py) writes Ninja rules. [tune.py](tune.py) records the flag search and expects the default relative input paths under the project. The winning options are stored in [results.json](results.json).
- [tests/routes](tests/routes/) stores run lengths and input commands. [tests/control.py](tests/control.py) defines the capture format. [tests/routes.json](tests/routes.json) contains the initial reduced C game's reference hashes. These are independent of the Inference fixtures.
- `-selftest` checks movement, a pistol shot, PCM and a frame. `-windowtest` sends inputs for 70 ticks and writes `window.bin` in the working directory. `-stream` reads binary inputs and writes binary observations over standard I/O. `-replay` uses `controls.bin` and `capture.bin` in the working directory.

## Source and game data

This unofficial experiment is based on DOOM by id Software and [Chocolate Doom by Simon Howard and contributors](https://github.com/chocolate-doom/chocolate-doom/blob/410d96855b5df5410ff591a90efeafa889119224/AUTHORS). The [original notices](../../NOTICE.md#doom-and-chocolate-doom) remain in the archived upstream sources. The changes dated 23 December 2026 select Episode 1, specialise the C code and tables, add the Win32 front end and provide the comparison harness. The program sources and adaptation are licensed under [GPL version 2 or later](../../COPYING.md), without warranty.

The WAD and its contents are separate from the program licence. Supply your own authorised shareware v1.9 file. The playable EXEs contain derived game data. Keep them local. The source kit contains no WAD, game images, music or sounds. See the [project's game data notes](../../NOTICE.md#doom-shareware-data).
