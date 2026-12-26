# What Astra learned from CokieMiner

The question was whether reading the fastest faithful Rust entry in our [open race](../prime-open/) would improve Astra's own record. The answer came from two decisions in [CokieMiner's source](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/lib.rs). One concerns how to cross off small factors. The other concerns which products to skip.

[Astra 2 bytes](astra.hex) · [Decoded instructions](astra.disasm.txt) · [Independent checks](audit.py) · [Controlled comparisons](RESULTS.md#where-the-speed-came-from)

## Keep the result format

Both Astra kernels write one byte for each block of 30 integers. Bit positions 0 through 7 represent residues 1, 7, 11, 13, 17, 19, 23 and 29. A set bit denotes a composite or the number 1. The caller handles 2, 3 and 5 separately. A limit of one million needs 33,335 bytes including the extra padding byte. The last partial byte is compared only at valid positions.

The function takes the same System V x86-64 arguments on Windows and Linux. RDI points to output, ESI holds the inclusive limit, EDX holds `floor(limit/30)+2` and RCX points to 20,096 bytes of private scratch. Both buffers need 64-byte alignment. Limits from 5 to 10,000,000 are supported. No flags or primes survive a pass. The 264 bytes after the instructions describe only arithmetic on the eight wheel residues.

## Pair the short periods

CokieMiner's [initialization and merge_pair](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/lib.rs#L200-L309) exploit a simple fact. The marks for prime `p` repeat after `p` wheel bytes. The marks for two distinct primes repeat after their product. Rust starts with 7, 11 and 13 and combines neighbouring pairs through 89 in its extended path. Each pair can then be applied using contiguous byte operations.

Astra 2 builds the first eight wheel bytes with 7, 11 and 13, clears those primes and marks 1. These flags cover all candidates below 240 because the next possible undiscovered composite is 17². It selects the first 32 live positions with TZCNT and BLSR. That gives the primes from 7 through 149 without embedding a prime list. Very small outputs can be copied straight from these first eight bytes.

Astra pairs opposite ends of that list. Pairing 7 with 149 and 11 with 139 costs 1,043 + 1,529 bytes of period. Pairing 7 with 11 and 139 with 149 costs 77 + 20,711. In general, reversing the upper half minimizes the sum of products. For `a ≤ b ≤ c ≤ d` the excess of `ac + bd` over `ad + bc` is `(b-a)(d-c)`.

Each sweep visits every fourth pair. This separates the longest periods into different sweeps.

| Sweep | Buffer 1 | Buffer 2 | Buffer 3 | Buffer 4 |
|---:|---:|---:|---:|---:|
| 1 | 7 × 149 | 19 × 127 | 37 × 103 | 53 × 83 |
| 2 | 11 × 139 | 23 × 113 | 41 × 101 | 59 × 79 |
| 3 | 13 × 137 | 29 × 109 | 43 × 97 | 61 × 73 |
| 4 | 17 × 131 | 31 × 107 | 47 × 89 | 67 × 71 |

For a prime `p = 30b + r` and target residue `t`, pick the residue `k` satisfying `rk mod 30 = t`. The starting byte for bit `t` is `b × k + floor(rk/30)`. VPMADDUBSW evaluates all eight starting positions together. The code repeats the marks until it has a period of at least 64 bytes and one more full cache line. Building these marks directly was quicker here than repeatedly loading and doubling a pattern immediately after the byte stores.

The merge loop ORs the two short patterns 64 bytes at a time to make each longer one. The output loop combines four of these patterns at once, advancing by 128 bytes. Four sweeps cover the 32 factors. The first sweep masks off the load from the fresh output. Later sweeps include the existing marks. BZHI and a byte mask protect the tail. Finally the kernel restores the first eight bytes, since repeating a pattern backwards also crosses off the prime itself.

The four buffers start at 0, 4,608, 9,216 and 13,824. Their largest writes including look-ahead occupy 2,368, 3,456, 4,352 and 4,928 bytes respectively. The two temporary patterns start at 18,944 and 19,456. The selected factor positions occupy 32 bytes at 19,968. The [audit](audit.py) recomputes these bounds directly.

## Skip more than every seventh multiplier

Rust's [mark_prime](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeRust/solution_8/cokieminer-sieve/src/lib.rs#L310-L365) knows that a multiplier divisible by 7 will give an already marked product. It skips that position in each seven-step cycle. Astra 2 asks which multipliers survived *all* small factors. For example, when processing 173 it skips both 217 and 209. The first is divisible by 7 and the second by 11.

At one million the smallest remaining prime is 151, so no multiplier larger than 6,622 is needed. Since 151² is larger than that, each eligible surviving multiplier is prime. This lets us mark the remaining composites as products of two primes. The algorithm never depends on a saved list of those primes.

The kernel reuses scratch for eight lists, one per multiplier residue, and a table of prefix counts. For each wheel byte it tentatively appends the byte index to all eight lists. PDEP spreads the eight live bits into eight byte-sized increments. Only the lists that gained a live element advance. The next write replaces a rejected element. Each column holds at most 240 candidates plus four padding entries, so the packed counters cannot carry into adjacent bytes.

For `p = 30b + r` and `q = 30c + t`, the product has

```text
byte = p × c + b × t + floor(r × t / 30)
bit  = slot of (r × t) mod 30
```

For example, 173 × 179 = 30,967 goes in byte 1,032, bit 1. Within a list only `c` varies. The other terms and the bit mask are fixed. The kernel uses the prefix counts to enter at the upper bound `floor(limit/p)`, then walks backwards three multipliers at a time. It can safely repeat a few smaller products rather than branching for every possible tail length. The padding uses multiplier column 1 in the first block, so even the residue 1 means 31 and never 1. In higher blocks column 0 is already greater than 1.

At one million, 32,090 distinct composites need a mark after 149. The grouped loop makes 33,441 byte ORs including 1,351 redundant marks. The original loop makes 56,937 after 167, or 63,466 with the same split at 149. These are counts from the [loop bounds](audit.py), independent of elapsed time.

## Beyond one million

The lists cover 240 wheel bytes, or 7,200 consecutive integers, at a time. The kernel processes these blocks from high to low. A composite with three large factors, such as 151³, still needs to be marked. When processing the multiplier 151² it must still be available. Descending order ensures that it has not been crossed off by a product from a smaller block. Within the first block all possible multipliers are below 151². In a higher block even the smallest product with a factor of 151 lies above the end of that block.

For any remaining composite take its smallest prime factor `p` and the complementary multiplier `q`. All prime factors of `q` are at least `p`. A product that could have marked `q` earlier would require a strictly smaller multiplier. The iteration order and the block snapshot protect it until its turn. The [extra boundary tests](edges.c) check prime squares, triple products, the switch to each new block and the limits immediately around the first eligible products there.
