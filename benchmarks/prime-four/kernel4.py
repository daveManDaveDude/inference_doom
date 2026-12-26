"""Read the Astra 4 bytes, check all displacements and recompute every data table."""
from hashlib import sha256
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
RECORD = HERE.parent / "prime-record"
COMPARISON = HERE.parent / "prime-comparison"
OUT = HERE.parents[1] / "build/prime-four/windows"
WORK = 33_984
DIGEST = "64bf5095e54b718df82a661a1a02c34461cd83e4b9dd5ce8676c195399061363"
OFFSETS = (0, 1664, 4032, 6784, 10240, 14528, 18880, 23680)
sys.path.insert(0, str(RECORD))
import kernel3
from kernel3 import require, RESIDUES, PREV, V1
sys.path.pop(0)


def literal():
    blob, pos, pending = bytearray(), {}, []
    for line in (HERE / "astra.hex").read_text(encoding="ascii").splitlines():
        source, _, comment = line.partition("#")
        field = bytes.fromhex(source)
        if comment.strip().startswith("@"):
            key = comment.split()[0]
            require(not field and key not in pos, line)
            pos[key] = len(blob)
        blob.extend(field)
        if ">@" in comment:
            target = comment.partition(">")[2].split()[0]
            width = 1 if len(field) == 2 else 4
            offset = int.from_bytes(field[-width:], "little", signed=True)
            pending.append((target, len(blob) + offset))
    for key, target in pending:
        require(pos[key] == target, f"Branch or address differs at {target:#x}")
    base, labels = kernel3.literal()
    require(blob[pos["@wheel"]:pos["@work"]] == base[labels["@wheel"]:], "Wheel geometry")
    require(blob[pos["@work"]:pos["@offsets"]] == pack("<8I", *OFFSETS[1:], 0), "Tile starts")
    require(blob[pos["@offsets"]:pos["@reverse"]] == pack("<8H", *OFFSETS), "Phase origins")
    reverse = bytes(range(63, -1, -1)) + bytes(1 << i for i in range(8))
    require(blob[pos["@reverse"]:] == reverse, "Reversal tables")
    require(pos["@wheel"] == 12065 and len(blob) == 12543 and sha256(blob).hexdigest() == DIGEST,
            "Kernel changed")
    return bytes(blob), pos


if __name__ == "__main__":
    data, labels = literal()
    print(f"{len(data)} total bytes, {labels['@wheel']} instruction bytes, SHA-256 {DIGEST}")
