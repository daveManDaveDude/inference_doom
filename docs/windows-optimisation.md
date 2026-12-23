# Windows optimisation handover for Inference DOOM

The [completed Windows optimisation](windows-results.md) reduced the code to 15,680 bytes. The handover below describes the original v2.1.0 baseline.

**Start from v2.1.0.** This tag adds the Apple Silicon port and keeps the v2.0.0 Windows executable byte-identical. The next task is to reduce the 33,003 bytes of x86 instructions while preserving the playable 32-bit Windows game. The Mac port provides working examples and cross-platform tests.

## Prompt for Windows Codex

> Read `docs/windows-optimisation.md` at v2.1.0. Build a smaller native Windows PE32 Inference DOOM using hand-written x86 bytes. No compiler, assembler, linker or automatic patching. Adapt the ARM pickup tables and intermission loops, then shorten x86 encodings where they fit. Preserve gameplay, the Mac port, IDS1 saves and all reference hashes for replays. Run the disassembly audit, all 32,014 frames and the Windows window test. Deliver the local EXE, source changes, before/after sizes and test results. Keep game data and binaries out of Git.

## Establish a known baseline

Use a clean branch from `v2.1.0`. If the Windows checkout predates the [history cleanup](../NOTICE.md#repository-history-and-freedoom), use a fresh clone and keep local edits separate. These PowerShell commands create a new checkout in an unused folder.

```powershell
git clone --branch v2.1.0 https://github.com/daveManDaveDude/inference_doom.git inference-doom-win-opt
Set-Location inference-doom-win-opt
git switch -c optimise-windows-x86
```

Supply DOOM shareware v1.9 in `third_party\doom_shareware\doom1.wad`. The [WAD hash and data terms](../NOTICE.md#doom-shareware-data) identify the required file. The Mac build used [Debian's shareware package](https://packages.debian.org/en/stable/games/doom-wad-shareware). The repo includes the source tables. Python 3.10+ with its standard library is sufficient to build.

```powershell
python prepare.py
python build.py
python -m checks.image
python -m checks.verify --render-all --window
Copy-Item -LiteralPath .\build\DOOM.exe -Destination .\build\baseline-v2.exe
Get-FileHash -Algorithm SHA256 .\build\baseline-v2.exe
```

Run the native Windows checks from a desktop session. Keep the baseline copy for comparisons in a disposable directory with its own saves. The expected EXE SHA-256 is `f684f4fa2395ab91c9c21b44fd5c83ed432989384a99ba21ad3dbf0108a8d56c`.

## Keep the challenge intact

- Choose the x86 bytes, displacements, addresses, PE headers and code relocation entries by hand. Keep [build.py](../build.py) a literal file writer. [prepare.py](../prepare.py) only prepares data. No compiler, assembler, linker, opcode generator, automatic branch patcher or code taken from an existing executable.
- Read-only disassembly, offset arithmetic, diagnostics and tests are useful. Removing every label and comment must produce identical output. See the [v2 challenge](v2.md) and the [Windows layout](../native/README.md).
- Preserve the single-file PE32 target, SSE/CMOV compatibility, ASLR, NX, native window, input, MIDI, PCM, saves, replay, stream and self-test. Keep the Mac source and shared data format working. Keep the WAD, EXEs, captures, saves and derived assets local.
- Measure instruction bytes first. Report any new tables, padding, relocation sizes and total EXE bytes separately. Count code plus new tables as well so moving literals into data gets a fair comparison. Static instruction counts alone say little about speed.

## Where to start

These are whole source-file measurements from the two disassemblies. Each cell gives instructions / code bytes. The ARM tables live separately in [mac/constants.hex](../mac/constants.hex).

| Area | Windows x86 | Mac ARM64 |
| --- | ---: | ---: |
| [Pickups and damage](../native/text/08-pickups.hex) | 488 / 3,061 | [237 / 948](../mac/text/11-pickups.hex) |
| [Intermission and finale](../native/text/21-intermission.hex) | 542 / 2,790 | [189 / 756](../mac/text/23-results.hex) |
| [Menus and help](../native/text/20-menu.hex) | 228 / 1,184 | [100 / 400](../mac/text/24-menu.hex) |
| Whole game | 6,346 / 33,003 | 5,708 / 22,832 |
| Complete executable, bytes | 8,721,920 | 8,718,576 |

The first two files account for 604 of the 638 fewer instructions on Mac. Both games embed the same 8,541,184-byte asset payload. Use the ARM numbers to locate repeated work and measure the savings separately on x86.

### 1. Share the pickup logic

Compare [Windows @pickup](../native/text/08-pickups.hex#L33) with [ARM @pickup](../mac/text/11-pickups.hex#L24). The ARM [25-entry table](../mac/constants.hex#L7) holds a little-endian 16-bit thing type, an amount and a class or slot byte per entry. The index selects the message at `0x00A02000 + 64 * index` in the existing Windows layout. Check the order against `gameplay()` in [prepare.py](../prepare.py).

Keep the reach tests first. Share the ammo cap, message, sound and removal paths. Check a full ammo slot with both a new and an owned weapon, dropped clips and shotguns, double ammo on skill values 0 and 8, the second backpack, duplicate chainsaws, key cards and health limits. The first backpack doubles capacity once. Only items carrying the item flag increment the item counter.

### 2. Draw the intermission with loops

[Windows](../native/text/21-intermission.hex) repeats the frame calculation ten times. [ARM](../mac/text/23-results.hex#L6) walks [ten animation records and nine map markers](../mac/constants.hex#L20). Each animation uses `((tic + phase) // 11) % 3`. The existing Windows picture table starts at `0x00A00850` and each group of three pointers occupies 12 bytes. Use the title patch width for centring and share the percentage and clock drawing routines.

Check the special placement of the E1M8 and E1M9 titles, visited-map markers, zero totals, story text and credits. Preserve the seconds value while drawing a leading zero. [checks/verify.py](../checks/verify.py) checks the 1:02 elapsed and 2:00 par displays. The menu labels, help rows and [HUD digit routines](../native/text/19-hud.hex) are further candidates for shared loops.

### 3. Take advantage of x86 encodings

A read-only scan of the original 6,346 instructions found these candidates. For jumps, the count uses the signed displacement after shortening that instruction alone. For immediates, the signed 32-bit value must fit in −128 through 127.

| Original form | Candidate | Sites | Potential code bytes saved |
| --- | --- | ---: | ---: |
| Six-byte conditional jump | Two-byte short conditional jump | 400 | 1,600 |
| Five-byte direct jump | Two-byte short jump | 64 | 192 |
| `81` arithmetic or compare | `83` with sign-extended byte | 305 | 915 |
| `68` push immediate | `6A` | 117 | 351 |
| `69` multiply immediate | `6B` | 21 | 63 |

The 3,121 bytes are a sizing estimate on the original code. Some sites disappear in the rewrites above, so adding both estimates would double-count savings. Recount after each change and check flags, operand width and destinations. The original code contains 2,244 absolute address fields. A local base register can help where many nearby fields are used together. Include setup, register preservation and relocation costs in the comparison.

## Keep the PE and the checks consistent

1. Work one routine at a time. For x86 branches, the signed distance is `target - address_after_instruction`. Keep the `# @routine`, `# :label` and `# >target` comments accurate for the independent [audit](../checks/audit.py). Recheck calls crossing edited ranges, the window callback pointer and the entry RVA.
2. In v2 the code starts at file offset `0x400`, RVA `0x1000`. Track the actual code length, 512-byte raw alignment and 4 KiB section alignment. Review [headers](../native/headers.hex), [alignment](../native/alignment.hex), [code relocations](../native/rebase.hex) and all later raw file offsets. Keep existing data RVAs where practical. Account for any new tables in a documented data area and update the audit for any new address ranges. The Mac writer checks the exact shared asset hash.
3. [checks/image.py](../checks/image.py) deliberately pins the release layout, sample instructions, relocation counts and hashes. Both the audit and the full suite call it. Separate structural checks from version-specific expectations while iterating, keep the original baseline available, then pin the verified candidate. Keep all reference gameplay, image, audio and save hashes unchanged. A changed whole-EXE hash is expected.

## Prove the result on Windows

```powershell
python build.py
python -m checks.image
python -m checks.audit --routines
python -m checks.verify --render-all --window
Get-FileHash -Algorithm SHA256 .\build\DOOM.exe
```

The audit uses GNU objdump with PE32 support. Supply `--objdump 'C:\path\to\objdump.exe'` if needed. It only reads the EXE. The baseline has 1,404 direct branches and calls. If a replay diverges, use [checks/play.py](../checks/play.py) and identical commands in separate directories to find the first different tick, field, PCM block or frame.

- Match all 32,014 states, 10,084,410 PCM samples and 32,014 frames across the three recordings and all nine maps. The episode ends with both Barons dead and 6 HP. Check the actual Windows input, GDI and audio results too.
- The suite runs [checks/compat.py](../checks/compat.py) for extra menu, automap, weapon and death pictures and three exact IDS1 saves. Test loading saves both ways with the baseline and compare 120 further ticks. Use the same capture schedule because rendering updates explored lines.
- Repeat the build from comment-free hex in a clean directory with only the writer, literal parts and prepared data. Compare the result byte for byte. Document the final sizes, SHA-256, test results and any untested behaviour. If claiming a speedup, measure repeated identical runs on the same PC.
