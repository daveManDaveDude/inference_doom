"""Decode the literal bytes and the actual winning compiler objects with LLVM."""
import argparse
import json
from pathlib import Path
import re
import subprocess as sp

from build4 import OBJ, OUT, HERE, SCREEN, clang, digest, literal, require

NAMES = ("astra", "clang3", "clang4", "index4")


def listing(obj, size=None):
    tool = Path(clang()).with_name("llvm-objdump.exe")
    flags = [f"--stop-address={size}"] if size else []
    result = sp.check_output([tool, "-d", "--x86-asm-syntax=intel", *flags, obj], text=True)
    code, rows = bytearray(), []
    for line in result.splitlines():
        match = re.match(r"\s*([a-fA-F0-9]+):\s+((?:[0-9a-fA-F]{2} )+)\s*(.*)", line.expandtabs())
        if match:
            addr, raw, op = match.groups()
            asm = " ".join(op.split("#")[0].split("<")[0].split())
            require(asm and "unknown" not in op, line)
            if size:
                require(int(addr, 16) == len(code), line)
            code.extend(bytes.fromhex(raw))
            rows.append(f"{addr:>5}:  {raw.strip():<45}  {asm}")
    if size:
        require(code == literal()[0][:size], "Disassembly bytes differ")
    print(obj.name, len(code), "bytes,", len(rows), "instructions")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="refresh the versioned listings")
    dest = HERE if parser.parse_args().archive else OUT
    info = json.loads((OUT / "manifest.json").read_text())
    hand = json.loads((OUT / "hand.json").read_text())
    screen = json.loads(SCREEN.read_text())
    extra = json.loads((OUT / "controls.json").read_text())
    files = [(OBJ, hand["object"], literal()[1]["@wheel"]),
             (OUT / "clang3.obj", info["clang3"]["object"], None),
             (OUT / (screen["selected"] + ".obj"), info["clang4"]["object"], None),
             (OUT / "index4.obj", extra["index4"]["object"], None)]
    for name, (obj, expected, size) in zip(NAMES, files):
        require(digest(obj) == expected, obj.name)
        text = listing(obj, size)
        filename = name + ".disasm.txt"
        if "recorded" in screen:
            require(text == (HERE / filename).read_text(encoding="ascii"), "Changed listing " + name)
        (dest / filename).write_text(text, encoding="ascii", newline="\n")


if __name__ == "__main__":
    main()
