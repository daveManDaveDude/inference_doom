"""Check saved disassembly, wheel arithmetic and the optional standalone image."""
import argparse
from hashlib import sha256
import math
import os
import re
import subprocess as sp
import sys

from build import HERE, OUT, literal
from report import require


def code_check():
    raw, labels = literal()
    code_size = labels["@wheel"]
    decoded, jumps = {}, []
    source = bytearray()
    for line in (HERE/"astra.disasm.txt").read_text().splitlines():
        address = int(line[:5].strip().rstrip(":"), 16)
        require(address == len(source), line)
        source.extend(bytes.fromhex(line[7:35]))
        instruction = line[37:]
        require(instruction and "(bad)" not in instruction, line)
        decoded[address] = (instruction, len(source))
        if instruction.startswith("j"):
            jumps.append(int(instruction.split()[1], 16))
    require(source == raw[:code_size], "Disassembly bytes")
    require(set(jumps) <= decoded.keys(), "Branch into data or middle of instruction")
    require(set(labels.values()) - {code_size} <= decoded.keys(), "Label alignment")
    reached = set()
    pending = [0]
    while pending:
        offset = pending.pop()
        if offset in reached:
            continue
        reached.add(offset)
        op, end = decoded[offset]
        if op.startswith("j"):
            pending.append(int(op.split()[1], 16))
        if not op.startswith(("jmp", "ret")):
            pending.append(end)
    require(reached == decoded.keys(), "Unreachable instructions")
    print(f"{code_size} code bytes, {len(decoded)} instructions, {len(jumps)} direct branches")
    print(f"Kernel with wheel table, SHA-256 {sha256(raw).hexdigest()}")
    return raw, code_size


def wheel_check(raw, size):
    # Compare the packed coefficient products with direct division for every
    # possible factor slot in the supported input range, including composites.
    wheel = raw[size:size+8]
    coeff = raw[size+8:]
    checked = 0
    for p in range(7, math.isqrt(10_000_000)+1):
        b, r = divmod(p, 30)
        if r not in wheel:
            continue
        start = p*p//30
        require((p*p*0x88888889) >> 36 == start, p)
        for j, t in enumerate(wheel):
            i = 16*wheel.index(r) + 2*j
            k, carry = coeff[i:i+2]
            delta = k*b + carry
            require(delta < p and (p*(p+k)) == 30*(start+delta) + t, (p, t))
            checked += 1
    print(f"{checked} wheel offsets agree with direct multiplication")


def standalone(raw):
    sp.run([sys.executable, HERE/"standalone/build.py"], check=True)
    exe = OUT/"windows/astra-sieve.exe"
    data = exe.read_bytes()
    require(len(data) == 3072 and data[512:512+len(raw)] == raw, "Standalone layout")
    print(f"Standalone Windows file, SHA-256 {sha256(data).hexdigest()}")
    if os.name == "nt":
        flags = bytearray(b"\1") * 1_000_001
        for p in range(2, 1001):
            if flags[p]:
                flags[p*p::p] = bytes((1_000_000 - p*p)//p + 1)
        primes = [i for i in range(2, len(flags)) if flags[i]]
        output = sp.check_output([exe], timeout=5, text=True)
        require(list(map(int, re.findall(r"\d+", output))) ==
                [1_000_000, len(primes), primes[-1], sum(primes)], output)
        print(output.rstrip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    data, size = code_check()
    wheel_check(data, size)
    if args.standalone:
        standalone(data)
