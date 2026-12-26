"""Offline checks of instruction boundaries, wheel arithmetic, sizes and work counts."""
import argparse
from bisect import bisect_left, bisect_right
from hashlib import sha256
from math import gcd, isqrt
import os
import re
import subprocess as sp

from kernel import HERE, RESIDUES, literal, require
from standalone import EXE, build, image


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
    require(set(labels.values()) - {len(raw)} <= seen.keys(), "Misaligned label")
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
    print(f"{len(raw)} instruction bytes in {len(seen)} instructions, {len(data)-len(raw)} wheel bytes")
    print("Kernel SHA-256", sha256(data).hexdigest())


def reference(n):
    prime = bytearray([1]) * (n+1)
    prime[:2] = b"\0\0"
    for p in range(2, isqrt(n)+1):
        if prime[p]:
            prime[p*p::p] = bytes((n-p*p)//p + 1)
    return [i for i in range(2, n+1) if prime[i]]


def geometry(data, labels, primes):
    r = RESIDUES
    start = labels["@wheel"] + 8
    dense = data[start:start+128]
    sparse = data[start+128:]
    factors = primes[3:35]
    require(factors[-1] == 149 and primes[35] == 151, "Factor split")
    # The short tile writer always finishes all eight marks of the last period.
    tiles, top = {}, 0
    for p in factors:
        b, residue = divmod(p, 30)
        i = r.index(residue)
        period = ((63+p)//p)*p
        tile = bytearray(320)
        for base in range(0, period+64, p):
            for j, target in enumerate(r):
                pos = 16*i + 2*j
                k, carry = dense[pos:pos+2]
                offset = b*k + carry
                require(offset < p and 30*offset+target == p*k, (p, target))
                tile[base+offset] |= 1 << j
                top = max(top, base+offset+1)
        tiles[p] = tile
        for col in range(period+64):
            mask = sum(1 << j for j, t in enumerate(r) if (30*col+t) % p == 0)
            require(tile[col] == mask, (p, col))
    wheel_prefix = [30*b+t for b in range(8) for j, t in enumerate(r)
                    if not ((tiles[7][b] | tiles[11][b] | tiles[13][b]) ^
                            (15 if b == 0 else 0)) & (1 << j)]
    require(wheel_prefix == [p for p in primes if 5 < p < 240], "Seed prefix")
    peaks = [0]*4
    for index in range(16):
        p, q = factors[index], factors[31-index]
        period = p*q
        length = ((period+128+63)//64)*64
        lane = index//4
        capacity = 4608 if lane != 3 else 18944-3*4608
        require(length <= capacity, (index, length, capacity))
        peaks[lane] = max(peaks[lane], length)
    require(18944+512+320 <= 19968 and 19968+32 <= 20096, "Scratch overlap")
    require(all((q*0x8889) >> 20 == q//30 for q in range(7200)), "Division by 30")
    for p in range(151, isqrt(10_000_000)+1):
        if gcd(p, 30) != 1:
            continue
        b, residue = divmod(p, 30)
        for u, t in enumerate(r):
            slot = 16*r.index(residue)+2*u
            carry, mask = sparse[slot:slot+2]
            require((b*t+carry, mask) == (p*t//30, 1 << r.index(p*t % 30)), (p, t))
    print(f"Short tile uses at most {top}/320 bytes, paired buffer peaks {peaks}")
    print("All 7200 local quotients and both mappings of the wheel agree with direct division")


def operations(primes):
    """Count marks with the actual loop bounds. This is separate from timing."""
    limit = 1_000_000
    rows = [[p for p in primes if p <= 7199 and p % 30 == t] for t in RESIDUES]
    necessary = set()
    stores = 0
    for p in primes:
        if p <= 149:
            continue
        if p*p > limit:
            break
        for row in rows:
            first = bisect_left(row, (p//30)*30)
            last = bisect_right(row, limit//p)
            for i in range(last, first, -3):
                for j in range(i-3, i):
                    q = row[j] if j >= 0 else 30 + row[0] % 30
                    require(q > 1 and p*q <= limit, (p, q))
                    stores += 1
                    if q >= p:
                        necessary.add(p*q)
    unique = sum(bisect_right(primes, limit//p)-i for i, p in enumerate(primes)
                 if p > 149 and p*p <= limit)
    require(unique == len(necessary), "Missing prime pairs")
    # The old loop visits all wheel cofactors through the end of both padding bytes.
    end = (limit//30+2)*30-1
    for cutoff in (167, 149):
        marks = sum(gcd(q, 30) == 1 for p in primes if cutoff < p <= isqrt(limit)
                    for q in range(p, end//p+1))
        print(f"Old sparse loop after {cutoff} makes {marks:,} byte ORs including padding")
    print(f"New loop makes {stores:,} byte ORs including {stores-unique:,} duplicates or earlier marks")
    print(f"{unique:,} different composites require a mark after the new dense stage")


def standalone(primes, raw):
    build()
    exe = EXE.read_bytes()
    require(exe == image() and exe[512:512+len(raw)] == raw, "PE layout")
    print("Standalone SHA-256", sha256(exe).hexdigest())
    if os.name == "nt":
        text = sp.check_output([EXE], text=True, timeout=5)
        require([int(v) for v in re.findall(r"\d+", text)] ==
                [1_000_000, len(primes), primes[-1], sum(primes)], text)
        print(text.strip())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--standalone", action="store_true")
    args = ap.parse_args()
    data, labels = literal()
    code(data, labels)
    primes = reference(1_000_000)
    geometry(data, labels, primes)
    operations(primes)
    if args.standalone:
        standalone(primes, data)
