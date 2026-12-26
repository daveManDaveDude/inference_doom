# From the C sieve to x86-64

The starting point is [msubra’s 8-of-30 extension in C solution 2](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2/sieve_8of30_msubra_extend.c). The [original build instructions](https://github.com/PlummersSoftwareLLC/Primes/blob/0bb2acaa5006a083af045c3f6462774bbd73387d/PrimeC/solution_2/compile.sh) select optimisation for the host CPU. Our [adapter](upstream.c) puts the original functions in the shared benchmark. The [literal x86-64](astra.hex) and [C control](tuned.c) are two implementations of a revised marking strategy.

## How one byte represents thirty integers

The primes 2, 3 and 5 are handled separately. Of every 30 consecutive integers starting at a multiple of 30, eight remain after excluding multiples of 2, 3 and 5. Each byte describes those eight numbers, in this order.

| Bit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Add to 30 × byte index | 1 | 7 | 11 | 13 | 17 | 19 | 23 | 29 |

Setting a bit rules that number out. For instance, 49 is 30 + 19, so the sieve marks bit 5 of byte 1. The buffer takes `floor(limit / 30) + 2` bytes. At one million that is 33,335 bytes.

Like the C entry, Astra builds a fresh repeating pattern for 7, 11, 13 and 17. Its length is their product, 17,017 bytes. Project it across the output and set byte 0 to 1 so the small primes survive and 1 is excluded. The remaining factors come from scanning the live array. With these four primes covered, the first possible remaining composite is 19², or 361.

## Computing eight starting positions

For a prime `p = 30b + r`, consider one desired output residue `t`. The first matching product at or beyond the square is `p × (p + k)`, where `0 ≤ k < 30` and `r × (r + k) mod 30 = t`. The byte offset relative to the byte containing the square is

```text
A     = floor(p² / 30)
carry = floor(((r² mod 30) + r × k) / 30)
delta = b × k + carry
```

For 7 and residue 19, the first matching product is 49. Here `k = 0`, so the relative offset is zero. The same bit repeats every seven bytes.

Each of the eight possible factor residues has eight pairs of coefficients `(k, carry)`. The 136 bytes after the code store those 128 bytes and the eight residues. They describe the wheel. No prime list or completed sieve is stored. The program broadcasts the byte pair `(b, 1)` and uses VPMADDUBSW to evaluate all eight products and sums. At the maximum supported limit, ten million, `b ≤ 105` and every offset is smaller than its factor. The [audit](audit.py) verifies the arithmetic directly.

## Where the two schedules differ

| Stage | Upstream C | Astra and the C control |
| --- | --- | --- |
| Initial pattern | Build and combine periods for 7, 11, 13, 17 | Build the four periods together in one group |
| Dense marks | Apply one expanded tile per factor through 127 | Combine four tiles in each pass over the array through 167 |
| Sparse marks | Visit one bit at a time and unroll eight strides | Visit all eight bits in one period before advancing by the factor |
| Last partial period | Individual remaining writes | Compare each of the eight offsets with the remaining length |

A tile is one factor’s repeating set of marks. Its first byte corresponds to the byte containing the square. To start at byte zero, Astra uses an initial offset of `(b+1) × p − A`. After advancing A bytes the offset is an exact multiple of p, putting the square in the right place. Repeated doubling produces a period of 256 to 511 bytes and another 256 bytes of lookahead. Each of the four scratch slots is 768 bytes. The wide loop consumes 256 bytes per step and adjusts the four offsets independently. VPTERNLOGD with immediate FE combines three masks by OR. Masked byte operations handle the last partial cache line.

Projecting the tile backwards also marks the factor itself. All other products below its square are already composite or will be marked by a smaller factor in the same group. Astra saves and restores the first eight bytes, containing all the tiled factors and no composite left to discover. This works because 239, the last number in those eight bytes, is below 361. It also lets Astra select four factors before applying their marks. At small limits, a final short group gets zero tiles for missing lanes. The initial four-prime pattern keeps its marks until the copy restores byte zero.

## What is hand-written

[astra.hex](astra.hex) contains every kernel instruction, displacement and table byte. The [disassembly](astra.disasm.txt) shows what GNU objdump decoded. The builder verifies labelled destinations and wheel data. It never resolves jumps or chooses an instruction. On Linux, objcopy wraps the bytes in an ELF object. On Windows, an assembler directive includes the binary unchanged in COFF. Both use the System V x86-64 calling convention at the kernel boundary. The output and scratch addresses must be aligned to 64 bytes.

[standalone/](standalone/) is a separate fixed-input Windows program. Its file writer copies the same kernel, PE headers, command-line entry code and imports from literal hex. The loader supplies writable space for the sieve and scratch arrays. It makes one pass, then computes the count, largest prime and sum by iterating the result. Only the benchmark executables use a compiled driver, allocate per pass and report speed.

| Windows file contents | Bytes |
| --- | ---: |
| [PE headers](standalone/header.hex) | 408 |
| [Sieve instructions](astra.hex) | 1,166 |
| Wheel residues and coefficients | 136 |
| [CPU checks, sieve call, counting and printing](standalone/entry.hex) | 355 |
| [Imports, relocation block and output fields](standalone/data.hex) | 334 |
| File alignment | 673 |
| **Complete EXE** | **3,072** |

The result fills three decimal fields at run time. A second, independent Python calculation verifies 78,498 primes, the largest value of 999,983 and a sum of 37,550,402,023. Run `python benchmarks/primes/audit.py --standalone` on Windows to repeat the check.
