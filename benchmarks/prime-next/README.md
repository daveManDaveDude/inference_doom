# Can Astra learn from the Rust winner?

**Yes. Astra 2 completed 2,396,402 full sieves in its best five-second run on the Ryzen 7 8700F.** That beats the previous Windows high of 1,830,885 by 565,517 passes. The new version finished first in all 72 rounds against the original Astra and tuned CokieMiner Rust across Windows and WSL2.

[Measurements](RESULTS.md) · [Algorithm](METHOD.md) · [Run it again](REPRODUCE.md) · [Hand-written bytes](astra.hex) · [Disassembly](astra.disasm.txt)

Each pass starts from scratch and finds the primes through one million. These are median passes per second over twelve five-second runs, with the lead calculated within each round.

| Windows workers | Original Astra | Astra 2 | Tuned Rust | Astra 2 gain over original |
|---:|---:|---:|---:|---:|
| 1 | 49,520 | **66,680** | 40,076 | +34.11% |
| 8 | 363,439 | **474,897** | 284,342 | +30.79% |
| 16 | 317,532 | **439,913** | 228,084 | +38.63% |

Eight workers gave the best native Windows result. In [shorter tests at other limits](RESULTS.md#sensitivity-to-the-limit) Astra 2 gained 76% at ten million and lost 4.2% at 100,000.

## Two ideas worth borrowing

The [open race](../prime-open/) identified CokieMiner's Rust sieve as the fastest faithful single-worker entry across five published PrimeView sessions. Its [source](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/lib.rs) suggested two improvements.

1. **Pair the small primes.** Rust combines repeating patterns for two primes. Astra 2 pairs the smallest with the largest and processes four pairs together. The new small-prime stage alone raised throughput by 18.2% in the [controlled test](RESULTS.md#where-the-speed-came-from).
2. **Skip products already ruled out.** Rust skips every seventh multiplier. Astra 2 builds eight short lists of the multipliers still alive after processing every prime through 149. Changing this stage alone raised throughput by 9.4%.

The [first kernel](../primes/astra.hex) remains unchanged. The new one uses 1,332 instruction bytes and 264 bytes of wheel arithmetic. That's 294 more bytes than the original kernel. It still uses 20,096 bytes of scratch per worker and fits the same 3,072-byte standalone Windows file.

## Try it

On this PC, open [race.cmd](race.cmd) for a quick rematch. The timed versions use the [same Rust harness](../prime-open/astra.rs) and fresh output allocations. To run one untimed sieve from a terminal without the Rust toolchain, start at the repository root.

```powershell
python benchmarks/prime-next/standalone.py
.\build\prime-next\windows\astra2-sieve.exe
```

The result is **78,498 primes**, with sum **37,550,402,023** and largest prime **999,983**. The Windows kernel passed an exhaustive comparison at every supported limit from 5 through 10,000,000. See the [verification details](RESULTS.md#verification-and-trade-offs) and [build instructions](REPRODUCE.md) for the Windows and Ubuntu checks.
