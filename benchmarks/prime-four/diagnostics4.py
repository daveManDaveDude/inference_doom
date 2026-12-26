"""Measure three changes to Astra 4 independently, plus the two Clang ports on CPU 8."""
from hashlib import sha256
import json

from kernel4 import literal, require
from race4 import schedule

NAMES = ("astra4", "singles", "multiply", "masked", "clang4", "index4")


def controls():
    blob, pos = literal()
    variants = {"astra4": blob}

    def redirect(data, address, target):
        # Turn JNE into a NOP and JMP with the same end address.
        require(data[address:address+2] == b"\x0f\x85"
                and int.from_bytes(data[address+2:address+6], "little", signed=True) + address + 6
                == pos[target], target)
        data[address:address+2] = b"\x90\xe9"

    singles = bytearray(blob)
    redirect(singles, pos["@take"] + 38, "@stream")
    variants["singles"] = bytes(singles)

    double = bytearray(blob)
    address = {2: "418d1452", 4: "418d1492", 6: "8d1452418d1452",
               8: "418d14d2", 10: "8d1492418d1452", 12: "8d1452418d1492"}
    for gap, hexcode in address.items():
        old = bytes.fromhex(hexcode)
        # IMUL EDX,[RCX+40] reads the second queued prime. For a pair of
        # LEAs keep the instruction addresses stable with a 3-byte NOP.
        new = bytes.fromhex("0faf5128" + ("0f1f00" if len(old) == 7 else ""))
        for i in range(8):
            for j in range(3):
                a = pos[f"@g{gap}r{i}"] + 16 + j*(24+len(old))
                require(double[a:a+len(old)] == old, f"LEA {gap}/{i}/{j}")
                double[a:a+len(old)] = new
    variants["multiply"] = bytes(double)

    masked = bytearray(blob)
    redirect(masked, pos["@initial"] - 6, "@wide")
    a, z = pos["@wide"], pos["@short"]
    dense = masked[a:z]
    old = bytes.fromhex("62f1fd286f")
    require(dense.count(old) == 4, "Expected four loads")
    # VMOVDQU8 YMM0{k2}{z} reads nothing in the first sweep, all lanes in the second.
    masked[a:z] = dense.replace(old, bytes.fromhex("62f17faa6f"))
    variants["masked"] = bytes(masked)
    require(all(len(x) == len(blob) for x in variants.values()), "Changed layout")
    return variants


def main():
    from build4 import OUT, MANIFEST, checker, lines, binary, cc, test, now, digest, sample
    log = OUT / "diagnostics.jsonl"
    require(not log.exists(), "Choose a fresh build directory")
    manifest = json.loads((OUT / "manifest.json").read_text())
    extra = json.loads((OUT / "controls.json").read_text())
    hand = json.loads(MANIFEST.read_text())
    require(lines(binary(OUT, "verify-astra4")) == hand["verified"], "Unsupported machine")
    kernels = controls()
    exes, builds = {}, {}
    for name in NAMES:
        alias = name + "-clock"
        if name in ("astra4", "clang4", "index4"):
            exe = binary(OUT, alias)
            record = extra[name] if name == "index4" else manifest
            require(digest(exe) == record["sha256"][alias], alias)
        else:
            (OUT / f"{name}.bin").write_bytes(kernels[name])
            (OUT / f"{name}.S").write_text(
                f'.text\n.p2align 6\n.globl sieve\nsieve:\n.incbin "{name}.bin"\n', encoding="ascii")
            obj = OUT / f"{name}.obj"
            cc("-c", f"{name}.S", "-o", obj)
            exe = checker("race.c", alias, obj)
        if name in kernels:
            require(exe.read_bytes().count(kernels[name]) == 1, "Byte mismatch")
        builds[name] = dict(sha256=digest(exe), verification=test(exe))
        if name in kernels:
            builds[name]["kernel"] = sha256(kernels[name]).hexdigest()
        exes[name] = exe
    orders = schedule(NAMES, 12)
    with log.open("x", encoding="utf-8", newline="\n") as f:
        def save(row):
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()

        save(dict(start=now(), programs=builds, orders=orders, cpu=8, warmup_ms=200,
                  milliseconds=1000, limit=1000000))
        for i, order in enumerate(orders, 1):
            for key in order:
                r = sample(exes[key], 1000, 8)
                require(r["fingerprint"] == "4cfcb92275dc82b5", "Output mismatch")
                save(dict(round=i, name=key, **r))
            print("Completed control round", i, flush=True)


if __name__ == "__main__":
    main()
