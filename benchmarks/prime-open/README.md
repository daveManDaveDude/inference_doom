# Astra against Dave Plummer’s all-language leaders

**Astra won all 72 paired rounds against the stock Rust leader and all 36 rematches against tuned Rust** across Windows and WSL2. On this Ryzen 7 8700F, eight workers gave the highest Windows throughput. In five seconds that works out to about **1.81 million complete sieves** for Astra and **1.27 million** for stock Rust. In the rematch, tuning raised Rust to **1.43 million** and narrowed Astra’s lead from **43.0% to 27.5%**. Each sieve starts from scratch and covers all integers through one million.

[Race results and raw data](RESULTS.md) · [Run the comparison](REPRODUCE.md) · [Windows rematch](race.cmd) · [Astra’s original bytes](../primes/astra.hex)

## Choosing the opposition

The [Primes project](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d) points to [PrimeView](https://plummerssoftwarellc.github.io/PrimeView/) for published measurements. We ranked 2,462 result rows from five sessions across three hosts, including 99 language categories on the Threadripper. Results include multiple entries per language and repeated measurements. We ran the leaders locally. The public machines supplied the shortlist, and every speed comparison with Astra comes from this PC.

| PrimeView session | Entries | Fastest faithful, one worker | Fastest faithful, all workers combined |
|---|---:|---|---|
| [Threadripper, 25 Dec](https://primes.marghidanu.com/v1/sessions/10101/results) | 501 | CokieMiner, Rust | CokieMiner, Rust |
| [Threadripper, 24 Dec](https://primes.marghidanu.com/v1/sessions/10098/results) | 501 | CokieMiner, Rust | CokieMiner, Rust |
| [Threadripper, 23 Dec](https://primes.marghidanu.com/v1/sessions/10095/results) | 500 | CokieMiner, Rust | CokieMiner, Rust |
| [EPYC, 26 Dec](https://primes.marghidanu.com/v1/sessions/10103/results) | 500 | CokieMiner, Rust | msubra, C |
| [Raspberry Pi, 26 Dec](https://primes.marghidanu.com/v1/sessions/10102/results) | 460 | CokieMiner, Rust | msubra, C |

[Selection code](leaders.py) · [Results by host, with input digests](results/leaders.json)

We used the project's [faithfulness tag](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/CONTRIBUTING.md#faithfulness) to find entries that dynamically allocate their sieve state. We also inspected how the fastest entries do their work. Taking off the filter puts precomputed entries first. The [separate results](RESULTS.md#precomputed-entries) show what those loops count.

## What ran on this Ryzen

- **Rust** uses the [original `CokieMiner_rust_w30` crate](https://github.com/PlummersSoftwareLLC/Primes/tree/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve), compiled in release mode with its published CPU settings. We built the unmodified workspace first.
- **Astra** uses the same 1,166 instruction bytes and 136 bytes of wheel data as the [C and C++ experiment](../primes/). The [adapter](astra.rs) gives it a fresh aligned output buffer on each pass and private scratch space. The build checks that the original 1,302 bytes appear intact in each executable.
- **C** uses the [unmodified msubra program](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2/sieve_8of30_msubra_extend.c) with its original pthread timing on Linux. It led the [previous C and C++ qualifiers](../primes/RESULTS.md).

Rust and Astra run in separate executables using the exact same [Rust worker and timer source](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/race.rs). Worker startup, allocation, marking, the per-pass clock check and thread joins all count. Validation happens after timing. Each program works alone, with the same allowed CPUs as its opponent. We reverse the starting order and rotate the three-way race through all six possible orders. The timer keeps the last complete output of each worker for validation.

The [independent verifier](verify.rs) checks every prime flag against a simple sieve of Eratosthenes at 523 limits from 5 to 10,000,000. At one million both found **78,498 primes** with sum **37,550,402,023** and largest prime **999,983**. The whole output matters because a correct count can hide one missing prime and one false positive.

## Where the implementations differ

Both pack eight possible primes into each byte representing thirty integers. [Rust](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/lib.rs#L200-L273) starts with a repeating pattern for 7, 11 and 13. It merges nine pairs of short patterns through 89, then skips positions it knows were already ruled out by 7. [Astra](../primes/METHOD.md) starts with 7, 11, 13 and 17, combines the marks for four factors at a time through 167 using AVX-512, then handles the eight possible residues together for each larger factor.

The race measures complete implementations. It cannot separate the cost of the algorithm from the cost of the language or compiler. The [earlier same-algorithm control](../primes/RESULTS.md) came much closer to Astra than these upstream entries.
