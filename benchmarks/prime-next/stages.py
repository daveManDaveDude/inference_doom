"""Cross both dense schedules with both sparse loops at a shared cutoff of 149."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp

from kernel import DIGEST, HERE, ROOT, V1, literal, read_hex, require
from prepare_next import KERNEL, WIN, binary, clang, digest

OUT = ROOT/("windows" if WIN else "linux")/"controls"
NAMES = ("original", "pairs", "lists", "both")
# Each combination occupies every position once. Each follows every other
# combination once within the four rows.
ORDERS = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def inputs():
    old, new = read_hex(V1/"astra.hex"), literal()[0]
    require(sha256(old).hexdigest() == KERNEL, "Original kernel changed")
    # Local copies ONLY. At offset 0x32 the original prologue has saved its
    # input and located the wheel. Point R12 and R13 at the caller's result,
    # clear the pending tile count and jump to @scan (0x177) from b=4.
    first = bytearray(old)
    stub = bytes.fromhex("4989fc 4189d5 31c0 89442438 bb04000000 e92f010000")
    require(len(stub) == 0x48 - 0x32 and first[0x177:0x179] == b"\xff\xc3", "Original scan")
    first[0x32:0x48] = stub
    for addr in (0x62, 0xe1):
        require(first[addr:addr+6] == bytes.fromhex("81fea7000000"), "Original cutoff")
        first[addr+2] = 149
    # The second prologue already has all four arguments. Jump directly
    # from 0x1f to the slab calculation at 0x283, leaving both loops intact.
    second = bytearray(new)
    require(second[0x283:0x289] == bytes.fromhex("8b44242031d2"), "Astra 2 sparse start")
    second[0x1f:0x24] = bytes.fromhex("e95f020000")
    return old, new, bytes(first), bytes(second)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    cc = [clang(), "-mxsave", "-fuse-ld=lld"] if WIN else ["gcc", "-D_GNU_SOURCE", "-Wl,-z,noexecstack"]
    data = inputs()
    for i, block in enumerate(data):
        (OUT/f"k{i}.bin").write_bytes(block)
        label = "dense" if i < 2 else "sparse"
        # COFF/ELF packaging only. All code comes from the literal bytes.
        if WIN:
            (OUT/f"k{i}.S").write_text(f'.text\n.p2align 6\n.globl {label}\n{label}:\n.incbin "k{i}.bin"\n')
            sp.run([cc[0], "-c", f"k{i}.S", "-o", f"k{i}.o"], cwd=OUT, check=True)
        else:
            sp.run(["objcopy", "-I", "binary", "-O", "elf64-x86-64", "-B", "i386:x86-64",
                    "--set-section-alignment", ".data=64", "--rename-section",
                    ".data=.text,alloc,load,readonly,code,contents", "--redefine-sym",
                    f"_binary_k{i}_bin_start={label}", f"k{i}.bin", f"k{i}.o"], cwd=OUT, check=True)
    manifest = dict(kernels=[KERNEL, DIGEST], blocks=[sha256(b).hexdigest() for b in data],
                    compiler=sp.check_output([cc[0], "--version"], text=True).splitlines()[0],
                    split=149, binaries={})
    for i, name in enumerate(NAMES):
        exe = binary(OUT, name)
        low, high = i & 1, 2 + (i >> 1)
        sp.run([*cc, "-O3", "-std=c11", "-I", V1, V1/"race.c", HERE/"stages.c",
                f"k{low}.o", f"k{high}.o", "-o", exe], cwd=OUT, check=True)
        require(all(exe.read_bytes().count(data[n]) == 1 for n in (low, high)), name)
        verified = sp.check_output([exe, "--test"], text=True).strip()
        print(name, verified, flush=True)
        manifest["binaries"][name] = dict(verified=verified, sha256=digest(exe),
                                          dense=low, sparse=high)
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cpu", type=int, default=6)
    p.add_argument("--file", type=Path, default=OUT/"stages.jsonl")
    args = p.parse_args()
    require(not args.file.exists(), "Choose a fresh log name")
    manifest = build()
    args.file.parent.mkdir(exist_ok=True, parents=True)
    with args.file.open("x", encoding="utf-8", newline="\n") as f:
        def save(obj):
            f.write(json.dumps(obj, separators=(",", ":"))+"\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), cpu=args.cpu, manifest=manifest,
                  rounds=12, seconds=1))
        for i, order in enumerate(ORDERS*3, start=1):
            results = []
            for j in order:
                name = NAMES[j]
                line = sp.check_output([binary(OUT, name), "1000000", "1000", str(args.cpu)],
                                       text=True).strip()
                n, passes, seconds, count, fingerprint, cycles = line.split(",")
                require(n == "1000000" and count == "78498" and int(passes) > 0 and
                        float(seconds) >= 1, line)
                save(dict(round=i, name=name, passes=int(passes), seconds=float(seconds),
                          primes=int(count), fingerprint=fingerprint, thread_cycles=int(cycles)))
                results.append(f"{name} {int(passes)/float(seconds):,.0f}")
            print(f"{i:2} | " + "   ".join(results), flush=True)


if __name__ == "__main__":
    main()
