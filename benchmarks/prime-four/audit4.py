"""Verify the instruction map, dense symmetry, work bounds and every paired product offline."""
from bisect import bisect_left, bisect_right
from collections import Counter
from math import isqrt
import sys

from kernel4 import HERE, PREV, OFFSETS, WORK, RESIDUES, require, literal
sys.path.insert(0, str(PREV))
from audit import reference
sys.path.pop(0)

GAPS = (2, 4, 6, 8, 10, 12)


def instructions(blob, labels):
    code = bytearray()
    seen = {}
    for row in (HERE / "astra.disasm.txt").read_text(encoding="ascii").splitlines():
        loc, tail = row.split(":  ")
        addr = int(loc, 16)
        require(addr == len(code), row)
        code.extend(bytes.fromhex(tail[:45]))
        op = tail[47:].split()
        require(op and "unknown" not in row and "(bad)" not in row, row)
        seen[addr] = (op, len(code))
    require(blob[:labels["@wheel"]] == code, "Incorrect listing")
    require({v for v in labels.values() if v < len(code)} <= seen.keys(), "Unaligned label")
    pending, visited = [0], set()
    while pending:
        pc = pending.pop()
        if pc in visited:
            continue
        require(pc in seen, f"Invalid destination {pc:#x}")
        visited.add(pc)
        words, end = seen[pc]
        if words[0].startswith("j") or words[0] == "call":
            pending.append(int(words[1], 16))
        if words[0] not in ("jmp", "ret"):
            pending.append(end)
    require(visited == seen.keys(), "Unreachable instructions")
    return len(seen)


def dense(primes):
    factors = primes[3:35]
    require(factors[-1] == 149 and primes[35] == 151, "Unexpected split")
    # The first 240 numbers need only the three small seed factors beyond 2,3,5.
    source = [30*c + t for c in range(8) for t in RESIDUES
              if 30*c + t > 1 and all(30*c + t == p or (30*c + t) % p for p in (7, 11, 13))]
    require(source[:32] == factors, "Factor discovery")
    tiles = {}
    for p in factors:
        period = (63+p)//p*p
        last = (period+63)//p*p
        require(last+p <= 320 and period+64 <= 320, p)
        cols = [p*t//30 for t in RESIDUES]
        require(p < 17 or len(set(cols)) == 8, "Conflicting byte stores")
        tiles[p] = bytes(sum(1 << j for j, t in enumerate(RESIDUES) if (30*i+t) % p == 0)
                         for i in range(p))
    for i, p in enumerate(factors[:16]):
        q = factors[31-i]
        start, limit = OFFSETS[i//2], (OFFSETS[1:] + (28608,))[i//2]
        span = p*q
        require(128 <= span and start + span + 128 <= limit, (p, q, start, limit))
        loop = bytes(tiles[p][j%p] | tiles[q][j%q] for j in range(span))
        expect = bytearray(span)
        a, b = 0, span
        while a < b:
            b -= 64
            forward = loop[a:a+64]
            expect[a:a+64] = forward
            expect[b:b+64] = bytes(int(f"{byte:08b}"[::-1], 2) for byte in reversed(forward))
            a += 64
        require(expect == loop, f"Reflection for {p} and {q}")
        # The word lanes wrap by taking the unsigned minimum of x and x-period.
        for prev in range(span):
            x = prev + 128
            require(min(x, (x-span) & 65535) == x % span, "Phase arithmetic")
    require(28608+32 <= 28672 and 28672+320*16 == 33792 and 33792+192 == WORK, "Tile scratch")


def bounds(primes):
    last = 4 + 192 - (192 // 7 - 1)  # every seventh column, except possibly 7 itself
    require(last+64 <= 256 and 240+4 < 256, "List spill or counter overflow")
    require(240*8 <= 2048 and 2048+8*256 == 4096, "Rank or list overlap")
    count = sum(149 < p <= isqrt(10_000_000) for p in primes)
    require(4096+32*count <= 24576 <= WORK-8, "Queue or saved register overlap")
    for base in range(0, 10_000_000//(150*30)+1, 240):
        first = max(150**2, base*30*150)
        require(base+256 <= first//30+2, "Final pack load")


def marks(primes, limit=1_000_000):
    factors = [p for p in primes if 149 < p <= isqrt(limit)]
    rows = [[q for q in primes if q <= 7199 and q % 30 == t] for t in RESIDUES]
    required = {p*q for p in factors for q in primes[bisect_left(primes, p):bisect_right(primes, limit//p)]}
    made, counts, gaps = set(), Counter(), Counter()

    def put(p, t, candidates, j):
        require(j >= -4, "Past lower padding")
        q = candidates[j] if j >= 0 else 30+t
        require(q > 1 and p*q <= limit, (p, q))
        counts["writes"] += 1
        made.add(p*q)
        return q // 30

    i = 0
    while i < len(factors):
        p = factors[i]
        d = factors[i+1]-p if i+1 < len(factors) else 0
        shared = d in GAPS
        if shared:
            gaps[d] += 1
        for t, row in zip(RESIDUES, rows):
            lo, top = bisect_left(row, p), bisect_right(row, limit//p)
            hi = bisect_right(row, limit//(p+d)) if shared else top
            require(lo <= hi <= top, (p, t, hi))
            for j in range(top-1, hi-1, -1):
                put(p, t, row, j)
                counts["upper"] += 1
            # The paired path always executes the first triplet in slab zero.
            first = shared
            while first or hi > lo:
                first = False
                for j in range(hi-1, hi-4, -1):
                    c = put(p, t, row, j)
                    if shared:
                        require(put(p+d, t, row, j) == c, "Different column")
                        require(p*c + d*c + (p+d)*t//30 == (p+d)*(30*c+t)//30, "LEA")
                    counts["shared" if shared else "single"] += 1
                hi -= 3
        i += 1 + int(shared)
    require(required <= made, "Missing product")
    require(all(x > 1 and x <= limit for x in made), "Invalid composite")
    counts.update(factors=len(factors), pairs=sum(gaps.values()), distinct=len(required),
                  extra=counts["writes"]-len(required),
                  column_multiplies=counts["upper"]+counts["shared"]+counts["single"])
    return dict(counts), dict(sorted(gaps.items()))


def audit():
    data, labels = literal()
    n = instructions(data, labels)
    primes = reference(1_000_000)
    dense(primes)
    bounds(primes)
    result, gaps = marks(primes)
    print(f"{n:,} reachable instructions, {labels['@wheel']:,} code bytes, "
          f"{len(data)-labels['@wheel']:,} table bytes. All 16 mirrored periods agree.")
    print("Gaps", gaps)
    print("At one million", result)
    return result


if __name__ == "__main__":
    audit()
