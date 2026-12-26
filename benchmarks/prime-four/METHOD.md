# What changed in Astra 4

[Results and logs](RESULTS.md) · [Rebuild](README.md) · [Literal bytes](astra.hex) · [Decoded Astra 4](astra.disasm.txt)

## Reading the compiler’s answer

We looked at the exact `unroll50` object from the [Astra 3 qualification](../prime-comparison/results/screen.json). Its SHA-256 is `22fc99022d9969f7d6fbb504a0c1eaf287eefe606e3289cdac5bb6ff4c6aa460`. The [Clang listing](clang3.disasm.txt) is in Intel syntax. The offsets below refer to the start of the unlinked code section. Addresses of external constants can still have relocation placeholders.

| Clang on Astra 3 | Instructions | What we tested |
|---|---|---|
| `0x77b–0x791` | `vmovd`, `vpextrd`, `vpaddd` | Extract the current positions and advance the next four in one instruction. |
| `0x79c`, `0x7b0` | `vpternlogq … 0xfe` | Combine three inputs with bitwise OR, including a memory operand. |
| `0x7f3–0x7f7` | `vpsubd`, `vpminud` | Wrap each position independently without branches. |
| `0xbf0` onward | `vptestnmb`, `vpcompressb` | Extract eight streams of surviving columns. Astra kept the more compact rotating-mask loop. |
| `0xf70` onward | Compare the ranks before forming the address | Moving the test alone offered little benefit. The paired path deals with the upper tail separately. |

We wrote the new kernel as x86-64 bytes. [The reader](kernel4.py) parses the literal and checks all branch displacements. It emits no opcodes. Clang wraps the binary in a linkable object through `.incbin`. The [build](build4.py) requires a byte-for-byte match in the object, the executable and the verifier. The Rust runtime, allocation, threads and clock remain compiled code.

## From four counters to eight

Each pass starts with the eight wheel residues 1, 7, 11, 13, 17, 19, 23, 29 modulo 30. Bits set in the output mark composites. Two, three and five are handled separately. The initial sieve of 240 integers needs multiples of 7, 11 and 13. Their squares and multiples cover all remaining composites there. One is marked and the small primes themselves are restored.

The first 32 surviving wheel positions supply the factors from 7 through 149 at runtime. Each of two sweeps pairs position `i` with `31-i`, taking the even and odd values of `i` in turn. No list of these primes and no finished composite bitmap is stored. The constants after `@wheel` describe residue arithmetic, byte positions, partial-column masks, buffer offsets and bit reversal. The original [wheel rules](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/CONTRIBUTING.md#wheel-algorithm) provide the benchmark context. These are local measurements.

1. **Make the tiles.** Each sweep writes its 16 short tiles first. The eight multiples in a period of any factor at least 17 fall in different bytes, since consecutive wheel residues differ by at least two and `17 × 2 > 30`. They can use stores. Smaller factors can collide and use OR.
2. **Build half a period.** A pair of primes `p` and `q` has a period of `P = p × q` wheel bytes. If `n` is a multiple of either factor then `30P − n` is also a multiple. Replacing residue `t` by `30 − t` reverses the bit order. `VPERMB` reverses 64 bytes and `VGF2P8AFFINEQB` reverses each byte’s bits. The middle overlap agrees. We append the first 128 bytes for reads across the boundary.
3. **Project eight patterns.** The code advances by 128 bytes. Each lane computes `x = phase + 128`, then `min_unsigned(x, x − P)` in 16 bits. If the subtraction underflows, the large result loses. Otherwise the reduced position wins. All periods exceed 128 and each pattern’s scratch offset plus its last readable byte fits in 16 bits. The vector operation has eight lanes in a 128-bit register. Look for `vpminuw` at `0x26a`.
4. **Write twice.** The first sweep starts each 32-byte accumulator at zero. The next reads the existing flags. `VPTERNLOGD … 0xfe` merges groups of three inputs. The tail masks out invalid bytes. The first eight bytes are restored from the seed.

The fixed work buffer is private to a pass. It grows from 20,096 bytes in Astra 3 to 33,984 bytes here. Output remains dynamically sized at `floor(limit/30) + 2` bytes. Both buffers are 64-byte aligned.

| Use | Half-open byte range in scratch |
|---|---|
| Paired periods with wraparound | 0–28,608 |
| Prefix and then the factor positions | 28,608–28,640 for the plan, following one temporary 320-byte tile at the same start |
| Short tiles | 28,672–33,792 |
| Period metadata | 33,792–33,984 |
| Later reuse for per-column ranks | 0–1,920 |
| Eight cofactor lists | 2,048–4,096 |
| Queue of 32-byte records | 4,096–17,248 at most |
| Saved wheel pointer | 24,576–24,584 |

## Reuse the product of nearby factors

The compacted lists keep every surviving multiplier `q = 30c + t` by its residue `t`. The 32-byte jobs include the factor, wheel row and eight lower and upper ranks. For one factor `p`, the output byte and mask follow from

```text
byte = floor(p × t / 30) + p × c
bit  = position of (p × t) mod 30 in the wheel
```

The first term and bit stay constant within a stream. For a second factor `p + d`, a shared column uses `p × c + d × c`. The paired loops handle gaps 2, 4, 6, 8, 10 and 12. Gaps 2, 4 and 8 map to one scaled address calculation. Gaps 6, 10 and 12 use two. See the `imul` at `0xc1f`, `lea` at `0xc23` and two byte ORs at `0xc27` and `0xc2b` in the [Astra listing](astra.disasm.txt).

We only pair jobs in the lowest slab, where a column starts at zero and both factors have their squares in range. For larger limits the outer loop processes higher slabs first with the existing single-factor code. The smaller factor is allowed extra multipliers at the top. We mark those first. Below that, each triplet shares three column loads between the two factors.

The last triplet can repeat a product below the usual lower bound. These marks are still composites. The ranks reserve four lower entries. For the lowest slab, padding chooses column one, so the multiplier is between 31 and 59 and below either factor. The larger factor’s own square already fits. The other slabs use the original strictly guarded single-factor loop. The code restores the output pointer and wheel table pointer between slabs.

At one million the [audit](audit4.py) finds the following.

| Quantity | Value |
|---|---:|
| Larger factors | 133 |
| Pairs by gap 2 / 4 / 6 / 8 / 10 / 12 | 12 / 21 / 17 / 7 / 4 / 4 |
| Paired jobs / single jobs | 65 / 3 |
| Shared column products | 16,140 |
| Extra upper marks / single marks | 325 / 681 |
| Column multiplications | 17,146 |
| Byte OR operations | 33,286 |
| Distinct required products | 32,090 |
| Extra OR operations | 1,196 |

The multiplication count refers to address calculations in the final marking loops. This count excludes preparation of the wheel, job setup and all other arithmetic. Astra 3 used 33,153 column multiplications and the same number of ORs. The [separate measurements](RESULTS.md#one-change-at-a-time) keep the layout fixed when reverting to single jobs or replacing the address calculation with a second multiply.

## Letting Clang try again

[The C implementation](matched4.c) follows the same factor selection, tile construction, two sweeps, pair gaps, upper tails and triplets. It uses intrinsics and no inline assembly. To keep the original source and its hash intact, the build extracts two spans of [the previous C source](../prime-comparison/matched.c) verbatim into `shared.h`. These contain arithmetic tables, type declarations, compaction, queue construction and marking on upper slabs. The C compiler can put short-lived quantities on the stack or in registers. Both versions reserve the same work and output buffers.

The [first compiled version](clang4.disasm.txt) has paired loops with two multiplies, for example at `0x38cb` and `0x38cf`. The source uses `first = a.p*c` and `y[first + gap*c]`. In this build Clang multiplied the same column by each factor independently. We made one change in [controls4.py](controls4.py) with the same compiler and flags.

```diff
- y[first + gap*c] |= n;
+ y[first + (size_t)gap*c] |= n;
```

The larger index type gives the addition a different width. In the [resulting code](index4.disasm.txt) the gap-two path uses an `imul` at `0x273c`, a scaled `lea` at `0x2740` and two ORs. Across the whole listing the static `imul` count falls from 775 to 631. Those are instructions present in the file, distinct from the number of operations executed in one sieve. This change improves the compiled result on this PC. The evidence does not establish a general compiler limitation.

## What the timings include

The timer starts before the worker threads launch. Each pass allocates a new result, rebuilds all patterns and lists, then exposes the full sieve through Rust’s `black_box`. The loop checks the shared deadline after completing each pass. A worker’s last pass can run late, so subtracting one per worker is a conservative bound. The elapsed time also includes thread joins. Each timed run checks every worker’s final count. The full validation suite is separate.

The common Rust adapter prints `Astra_w30` for all six executables. Use each log row’s `name`, the first line’s hashes and the [build metadata](results/manifest.json) to identify the implementation. The [C timer](../primes/race.c) uses separate processes, a different logical CPU and counts Windows thread cycles. The two clocks answer related questions under different conditions.
