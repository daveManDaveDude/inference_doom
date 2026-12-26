# Where Astra 3 found the extra passes

[The timed kernel](astra.hex) contains 511 instructions in 2,142 bytes, followed by 358 bytes of arithmetic tables. The [decoded listing](astra.disasm.txt) gives the addresses below. Every call constructs the sieve from scratch.

The System V x86-64 interface stays the same. RDI points to the output, ESI holds the inclusive limit, EDX is `floor(limit/30)+2` and RCX points to 20,096 bytes of private scratch. The caller aligns each buffer to 64 bytes. The kernel handles limits from 5 through 10,000,000. The Rust adapter wraps the call on Windows.

## First find the small primes

One byte covers 30 consecutive integers. Its eight bits represent the residues 1, 7, 11, 13, 17, 19, 23 and 29. A set bit denotes a composite or 1. The caller handles 2, 3 and 5 separately. The output through one million takes 33,335 bytes including padding.

Astra 3 keeps [Astra 2’s paired periods](../prime-next/METHOD.md#pair-the-short-periods). It first marks multiples of 7, 11 and 13, corrects their own bits and marks 1. This gives the exact first eight bytes because 17² exceeds 239. The seed step now stops once it has enough marks for those eight bytes. Later calls to the same routine still fill a whole period and its look-ahead.

The code discovers the first 32 primes from 7 through 149 using the prefix, pairs opposite ends and applies four pairs per sweep. The first sweep masks off reads of the new output. After four sweeps the prefix is restored. There are no saved primes, crossed-off patterns or cached results from an earlier pass.

## Pack the survivors

To finish the sieve, consider a surviving factor `p` and a surviving multiplier `q` with `p ≤ q ≤ floor(limit/p)`. At one million, the smallest remaining factor is 151 and the largest possible multiplier is 6,622. All such multipliers fit in one block of 240 wheel bytes, covering 7,200 integers. Larger limits use the same [descending block order as Astra 2](../prime-next/METHOD.md#beyond-one-million), preserving the multipliers needed for triple products.

The eight lists each describe one residue. For each column, `PDEP` spreads the eight live bits into eight byte-sized increments. The running counts before each column give its rank in every list. Counts begin at four for padding and never exceed 244. The rank table occupies the first 1,920 bytes of scratch.

At address `0x327`, Astra 3 loads 64 columns at once, inverts the flags and extracts the high bit of each byte into a mask. `VPCOMPRESSB` packs the selected column numbers in order. A wide store appends them to the relevant list at its starting rank. Doubling the input bytes brings the next bit to the top. Eight steps handle all eight residues.

Four groups of 64 cover the block. The last group includes 16 columns beyond the block. Ranks restrict reads to the first 240, and the load is inside the initialised output for every limit that reaches this code. The later stores can overwrite unused bytes of earlier stores. Even the last 64-byte store fits each 256-byte row. At least 26 of its first 192 candidates are multiples of seven other than seven itself, so the exclusive end is at most `4 + 192 − 26 + 64 = 234`.

## Separate division from marking

For each eligible prime the code at `0x39c` divides the limit by the prime once and finds both ends of all eight lists. A 30-byte table maps the upper remainder to the mask of valid residues. The lower rank now excludes smaller multipliers in the prime’s own wheel byte. For instance, 157 and 151 share a byte. When the factor is 157, the list can start above 151 because 151 × 157 was already handled.

At `0x43a` the code saves one 32-byte record per factor. Each record contains a wheel row pointer, the prime, its column and the eight lower and eight upper ranks. The queue starts at scratch offset 4,096, immediately after the eight lists. At one million the queue has 133 entries. Even at ten million at most 411 entries end at offset 17,248. The dense stage has finished with these bytes before the list and queue stages reuse them.

The code at `0x47c` reads those records in order. The eight marking loops have fixed list addresses. For `p = 30b + r` and `q = 30c + t` the product goes in

```text
byte = p*c + b*t + floor(r*t/30)
bit  = position of (r*t) mod 30 in the wheel
```

Only `c` varies within a loop. The loop walks backwards three entries at a time, occasionally repeating smaller products to avoid a separate tail. Lower padding represents column 1 in the first block and column 0 in higher blocks. These always represent multipliers greater than one. At one million the [arithmetic check](audit_record.py) finds 32,090 distinct required products and 1,063 redundant marks, totalling 33,153 byte ORs. Astra 2 made 33,441.

## Measuring the two changes

[Four controls](controls.py) use the same 2,500-byte layout. The scalar control substitutes Astra 2’s original list loop. The immediate control branches straight to marking after calculating each factor’s bounds, then returns to factor discovery. All controls keep the revised prefix, exact lower bound, remainder table and eight dedicated marking loops. All passed the 9,368-case reference test and produced the same final bitmap fingerprint.

| List construction | Mark immediately | Queue the bounds |
|---|---:|---:|
| Scalar | 67,438/s | 70,645/s |
| Vector | 68,628/s | **71,688/s** |

With vector packing enabled, scheduling the divisions together improved median paired throughput by **4.46%**. With the queue enabled, packing the lists improved it by **2.12%**. Together they improved throughput by **6.49%** over the scalar, immediate control. These measurements include the control branches. They do not assign every cycle of the change against Astra 2 to a particular instruction.

The [control log](results/controls.jsonl) contains eight one-second runs per variant using the common [C reference timer](../primes/race.c) on logical CPU 6. Each run includes a separate 200 ms warm-up. Every variant occupied every order position twice. The five-second record uses the Rust runner and excludes these controls.
