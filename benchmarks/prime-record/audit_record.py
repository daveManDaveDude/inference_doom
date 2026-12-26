"""Offline verification of Astra 3 instructions, bounds and arithmetic."""
from bisect import bisect_left, bisect_right
from hashlib import sha256
from math import isqrt
import os
import re
import subprocess as sp
import sys

from kernel3 import HERE, PREV, RESIDUES, literal, require
from standalone3 import EXE, build, image

sys.path.insert(0, str(PREV))
from audit import geometry, reference
sys.path.pop(0)


def code(data, labels):
    seen = {}
    raw = bytearray()
    for line in (HERE/"astra.disasm.txt").read_text().splitlines():
        addr, tail = line.split(":  ", 1)
        start = int(addr, 16)
        require(start == len(raw), line)
        raw.extend(bytes.fromhex(tail[:30]))
        op = tail[32:].strip()
        require(op and "unknown" not in op and "(bad)" not in op, line)
        seen[start] = op.split(), len(raw)
    require(raw == data[:labels["@wheel"]], "Listing differs from kernel")
    code_labels = {pos for key, pos in labels.items() if key not in ("@wheel", "@indices", "@rem")}
    require(code_labels <= seen.keys(), "Misaligned label")
    pending, reachable = [0], set()
    while pending:
        i = pending.pop()
        if i in reachable:
            continue
        require(i in seen, f"No instruction at destination {i}")
        reachable.add(i)
        words, end = seen[i]
        if words[0].startswith("j") or words[0] == "call":
            pending.append(int(words[1], 16))
        if words[0] not in {"jmp", "ret"}:
            pending.append(end)
    require(reachable == seen.keys(), "Unreachable code")
    print(f"{len(raw)} instruction bytes in {len(seen)} instructions, {len(data)-len(raw)} table bytes")
    print("Kernel SHA-256", sha256(data).hexdigest())


def bounds():
    # Every rank starts at four. A 64-byte store starts no later than
    # rank[192]. In each row every seventh column is divisible by 7, with
    # at most one exception for 7 itself. No store can reach the next row.
    last = 4 + 192 - (192 // 7 - 1)
    require(last + 64 <= 256 and 4 + 240 < 256, "List or packed rank overflow")
    require(240 * 8 <= 2048 and 2048 + 8 * 256 == 4096, "Scratch layout")
    factors = [p for p in reference(isqrt(10_000_000)) if p > 149]
    end = 4096 + 32 * len(factors)
    require(end <= 20_096, "Work queue overflow")
    for base in range(0, 10_000_000 // (150 * 30) + 1, 240):
        first_n = max(150 ** 2, base * 30 * 150)
        require(base + 256 <= first_n // 30 + 2, "Fourth block overreads bitmap")
    print(f"List store ends by byte {last + 64}/256. "
          f"At most {len(factors)} queue records, ending at {end}/20096.")


def products(primes):
    limit = 1_000_000
    rows = [[p for p in primes if p <= 7199 and p % 30 == t] for t in RESIDUES]
    expected = {p*q for i, p in enumerate(primes) if 149 < p <= isqrt(limit)
                for q in primes[i:bisect_right(primes, limit // p)]}
    marks = unneeded = records = 0
    actual = set()
    for p in primes:
        if p <= 149:
            continue
        if p*p > limit:
            break
        records += 1
        for t, row in zip(RESIDUES, rows):
            first, stop = bisect_left(row, p), bisect_right(row, limit // p)
            for h in range(stop, first, -3):
                for j in range(h-1, h-4, -1):
                    q = row[j] if j >= 0 else 30+t
                    require(q > 1 and p*q <= limit, (p, q))
                    marks += 1
                    if q < p:
                        unneeded += 1
                    else:
                        actual.add(p*q)
    require(expected == actual and marks == len(expected) + unneeded, "Product mismatch")
    print(f"At one million, {records} records, {len(expected):,} distinct required marks "
          f"and {unneeded:,} extra ORs, {marks:,} total.")


def main():
    data, labels = literal()
    code(data, labels)
    primes = reference(1_000_000)
    # The paired periods and both multiplication tables match Astra 2.
    geometry(data[:labels["@indices"]], labels, primes)
    bounds()
    products(primes)
    build()
    pe = EXE.read_bytes()
    require(pe == image() and pe[512:512+len(data)] == data, "Embedded bytes")
    print("Standalone SHA-256", sha256(pe).hexdigest())
    if os.name == "nt":
        text = sp.check_output([EXE], text=True, timeout=5)
        require([int(v) for v in re.findall(r"\d+", text)] ==
                [1_000_000, len(primes), primes[-1], sum(primes)], text)
        print(text.strip())


if __name__ == "__main__":
    main()
