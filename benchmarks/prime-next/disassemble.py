"""Create a readable listing from the packaged literal bytes using LLVM."""
from pathlib import Path
import re
import shutil
import subprocess as sp

from kernel import DIGEST, HERE, literal, require
from prepare_next import OUT, WIN, clang


def main():
    exe = (Path(clang()).parent/"llvm-objdump.exe") if WIN else shutil.which("llvm-objdump")
    if not exe:
        raise SystemExit("Install llvm-objdump to refresh the optional listing")
    obj = OUT/("sieve-"+DIGEST[:16]+(".obj" if WIN else ".o"))
    data, labels = literal()
    stop = labels["@wheel"]
    listing = sp.check_output([exe, "-d", f"--stop-address={stop}", "--x86-asm-syntax=intel", obj],
                              text=True)
    decoded = bytearray()
    lines = []
    for row in listing.splitlines():
        match = re.match(r"\s*([a-fA-F0-9]+):\s+((?:[0-9a-fA-F]{2} )+)\s*(.*)", row.expandtabs())
        if not match:
            continue
        addr, raw, asm = match.groups()
        require(int(addr, 16) == len(decoded), row)
        decoded.extend(bytes.fromhex(raw))
        asm = " ".join(asm.split("#")[0].split("<")[0].split())
        require(asm, row)
        lines.append(f"{addr:>4}:  {raw.strip():<30}  {asm}")
    require(data[:stop] == decoded, "Disassembly bytes")
    (HERE/"astra.disasm.txt").write_text("\n".join(lines)+"\n", encoding="ascii")
    print(f"Decoded {len(lines)} instructions")


if __name__ == "__main__":
    main()
