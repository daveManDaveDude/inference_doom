"""Cross list construction and factor scheduling on the same Astra 3 layout."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp

from kernel3 import DIGEST, V1, literal, previous, require
from prepare_record import OUT, WIN, binary, clang, digest

LAB = OUT / "controls"
NAMES = ("scalar_inline", "vector_inline", "scalar_queue", "astra3")
# Each choice occupies each position once and follows each other choice once.
ORDERS = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def variants():
    new, pos = literal()
    old, labels = previous.literal()
    scalar = old[labels["@compact"]:labels["@scan"]-5]
    require(len(scalar) == 70 and pos["@compact"] == 0x2f1 and pos["@scan"] == 0x38d,
            "List loop moved")
    require((pos["@next"], pos["@adv7"], pos["@dropslab"]) == (0x467, 0x769, 0x778),
            "Queue moved")
    for i in range(4):
        control = bytearray(new)
        if not i & 1:
            # The exact Astra 2 list loop. Skip the remaining vector code.
            control[0x2f1:0x339] = scalar + bytes.fromhex("eb48")  # -> 0x381
        if not i & 2:
            # Mark each factor immediately while its bounds are in registers.
            control[0x43a:0x43c] = bytes.fromhex("eb56")        # -> 0x492
            control[0x769:0x76e] = bytes.fromhex("e9e3fcffff")  # -> 0x451
            control[0x467:0x46c] = bytes.fromhex("e90c030000")  # -> 0x778
        require(len(control) == len(new) and (i != 3 or control == new), "Control size")
        yield bytes(control)


def build():
    require(WIN, "These controls use the native Windows C runner")
    sp.run([binary(OUT, "verify3")], check=True)
    LAB.mkdir(parents=True, exist_ok=True)
    compiler = clang()
    manifest = {}
    for name, data in zip(NAMES, variants(), strict=True):
        (LAB / f"{name}.bin").write_bytes(data)
        (LAB / f"{name}.S").write_text(
            f'.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "{name}.bin"\n')
        exe = binary(LAB, name)
        sp.run([compiler, "-c", f"{name}.S", "-o", f"{name}.obj"], cwd=LAB, check=True)
        sp.run([compiler, "-fuse-ld=lld", "-std=c11", "-mxsave", "-O3", V1 / "race.c",
                f"{name}.obj", "-o", exe], cwd=LAB, check=True)
        require(exe.read_bytes().count(data) == 1, name)
        verified = sp.check_output([exe, "--test"], text=True).strip()
        require("Verified 9368 passes" in verified, verified)
        manifest[name] = dict(kernel=sha256(data).hexdigest(), sha256=digest(exe), verified=verified)
        print(name, verified, flush=True)
    require(manifest["astra3"]["kernel"] == DIGEST, "Kernel mismatch")
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cpu", type=int, default=6)
    p.add_argument("--file", type=Path, default=LAB / "controls.jsonl")
    args = p.parse_args()
    require(not args.file.exists(), "Choose a fresh log name")
    manifest = build()
    args.file.parent.mkdir(exist_ok=True, parents=True)
    with args.file.open("x", encoding="utf-8", newline="\n") as f:
        def save(row):
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()

        save(dict(start=datetime.now(timezone.utc).isoformat(), cpu=args.cpu, manifest=manifest,
                  rounds=8, seconds=1, compiler=sp.check_output([clang(), "--version"],
                                                             text=True).splitlines()[0]))
        for i, order in enumerate(ORDERS*2, start=1):
            rates = []
            for j in order:
                name = NAMES[j]
                line = sp.check_output([binary(LAB, name), "1000000", "1000", str(args.cpu)],
                                       text=True).strip()
                n, passes, elapsed, count, fingerprint, cycles = line.split(",")
                require(n == "1000000" and count == "78498" and int(passes) > 0 and
                        float(elapsed) >= 1, line)
                save(dict(round=i, name=name, passes=int(passes), seconds=float(elapsed),
                          primes=int(count), fingerprint=fingerprint, thread_cycles=int(cycles)))
                rates.append(f"{name} {int(passes)/float(elapsed):,.0f}")
            print(f"{i:2} | " + "   ".join(rates), flush=True)


if __name__ == "__main__":
    main()
