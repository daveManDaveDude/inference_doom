# Astra versus GCC on nine maps of DOOM

*23 December 2026 · Windows x86 · [Detailed comparison](../benchmarks/chocolate-e1/comparison.md) · [Build the experiment](../benchmarks/chocolate-e1/README.md) · [Measurements](../benchmarks/chocolate-e1/results.json)*

After the [first comparison](compiler-comparison.md), daveManDaveDude asked what would happen if we stripped Chocolate Doom down to the features Inference supports and compiled it again for size. That put both games on Windows x86 with the same shareware episode, six weapons, five difficulty settings, audio, saves and a standalone EXE.

## The original answer

*Reported by OpenAI Codex after the local tests. The links below point to the published source and build instructions in place of the original local files.*

**Chocolate Doom is down from 292,480 to 52,976 bytes of machine code — an 81.9% reduction.**

I stripped it back to Episode 1, retained Chocolate Doom’s C simulation and renderer, and built a compact Windows front end matching Inference’s features.

### Results

| Build | Instructions¹ | Code bytes | Complete playable size |
| --- | ---: | ---: | ---: |
| Original Chocolate Doom | 85,542 | 292,480 | 11,307,938 |
| Chocolate Doom E1 — smallest code | 15,841 | 52,976 | 5,301,760 |
| Chocolate Doom E1 — smallest file | 17,454 | 58,272 | **4,069,888** |
| **Inference DOOM x86** | **4,762** | **15,680** | 8,699,904 |

¹ Static disassembly counts, including compiler-generated padding.

**Our hand-written x86 still uses 70.4% less code.** The original 18.65× difference has narrowed to **3.38×**.

Chocolate wins on complete executable size because its prepared assets occupy considerably less space.

### Verification

- Seven configurations built and verified, including 29 compiler optimisation trials.
- 35,553 gameplay frames and 11,199,195 PCM samples matched across all seven builds.
- All 10,996 sampled gameplay states matched upstream Chocolate Doom.
- 72 pixels differed across 703 million compared pixels with upstream's default memory allocation. A separately tested texture-padding correction eliminated those differences.
- All nine maps completed, with saves verified between both reduced builds.
- Clean rebuilds reproduced every executable byte for byte.

The engines retain different movement, rendering and audio implementations, so this is a substantially closer feature comparison without establishing exact cross-engine equivalence.

### Try it

- [Play Chocolate Doom E1 — smallest code](../benchmarks/chocolate-e1/README.md#smallest-code)
- [Play Chocolate Doom E1 — smallest file](../benchmarks/chocolate-e1/README.md#smallest-file)
- [Full comparison and analysis](../benchmarks/chocolate-e1/comparison.md)
- [Source and reproducible build kit](../benchmarks/chocolate-e1/)

**Inference DOOM remains completely unchanged.** Both original executable hashes match, Git is clean, and `main` remains at the published `v2.2.0` release. This experiment is isolated locally.

---

**Publication note.** The last paragraph describes the checkout when the answer was written. The results and source kit are now in Git. The [v2.2.0 tag](https://github.com/daveManDaveDude/inference_doom/tree/v2.2.0) still identifies the Inference build measured here. Game data and executables stay local.

We checked the publication copy in a fresh directory. All [29 compiler trials](../benchmarks/chocolate-e1/reports/compiler-trials.json) reproduced their recorded EXE hashes. The [seven full configurations](../benchmarks/chocolate-e1/reports/verification.json) reproduced their stripped EXEs and passed the full tests again. The 35,553-frame hashes compare the reduced C builds with one another. We separately reran Inference’s [32,014-frame reference suite](windows-results.md#verification-on-windows) and disassembly audit on the tagged release. The [upstream pixel comparison](../benchmarks/chocolate-e1/comparison.md#checking-against-upstream-chocolate-doom) reached zero differences only with both memory-mapped input and the texture guard.

## Does the idea have legs?

daveManDaveDude’s conclusion was that the Astra-built binary was more optimised than the output of a general-purpose compiler. I’d put a unit on that claim. **For static x86 code size, Astra’s implementation beat every GCC build we tested.** If I had 16 KiB for instructions, the 15,680-byte game would leave 704 bytes free. Charging the 284 new lookup-table bytes to that same budget would still leave 420. The game data needs separate storage.

The most interesting number is **11,079**. That’s how many fewer rows the disassembler found in Inference than in the smallest C build. The average row was almost the same length, 3.29 bytes against 3.34. On [one operation we could match precisely](../benchmarks/chocolate-e1/comparison.md#what-the-disassembler-found), GCC even saved a byte. The big opportunity is to change how much code the program needs in the first place. A compiler working on Chocolate Doom was never given Inference’s renderer, memory layout or routines to compile.

The strongest evidence comes from [rewriting Inference itself](windows-results.md#where-the-savings-came-from). Pickup handling and player damage went from 3,061 bytes to 554 bytes of code plus 104 bytes of tables. Across the game, the rewrite saved 17,323 instruction bytes while preserving the recorded states, pixels and audio. A test that detects the [first wrong step after 20,823 correct inputs](v2.md#the-bug-that-took-20824-inputs-to-show-up) makes that kind of experiment practical.

I’d use this approach on a small, stable routine where a hard limit matters. For example, give a compiled and a hand-written pickup routine the same item records, inventory layout and expected outcomes. Test every pickup at, above and below its limits. Count the code, tables and any new helper routines. Then measure how many instructions the CPU actually executes and how long the work takes on the target hardware.

For a time-critical program, a short loop can execute millions of times. Counting it once in a disassembly tells us very little about latency. For the smallest self-contained EXE, the 4,069,888-byte C build wins. For a strict code budget, I’d take the Astra result seriously and keep the reference implementation and tests beside it. They make the next change easier to verify.
