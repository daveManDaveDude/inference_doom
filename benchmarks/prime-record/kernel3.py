"""Read and check the literal bytes of Astra 3. This module emits no instructions."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "prime-next"
ROOT = HERE.parents[1] / "build/prime-record"
DIGEST = "3d9095b3dcc4c45de7da1f88ab072eb615073a4bf7ed16cf120570a466438a43"
sys.path.insert(0, str(PREV))
import kernel as previous
from kernel import RESIDUES, V1, read_hex, require
sys.path.pop(0)


def literal():
    data = bytearray()
    labels, refs = {}, []
    for line in (HERE / "astra.hex").read_text(encoding="ascii").splitlines():
        field, _, comment = line.partition("#")
        if comment.strip().startswith("@"):
            key = comment.split()[0]
            require(key not in labels, f"Repeated label {key}")
            labels[key] = len(data)
        block = bytes.fromhex(field)
        data.extend(block)
        if ">@" in comment:
            target = comment.partition(">")[2].split()[0]
            width = 1 if len(block) == 2 else 4
            offset = int.from_bytes(block[-width:], "little", signed=True)
            refs.append((target, len(data) + offset))
    for target, dest in refs:
        require(dest == labels[target], f"Wrong reference to {target} at {dest}")
    base, pos = previous.literal()  # recomputes all wheel coefficients
    require(data[labels["@wheel"]:labels["@indices"]] == base[pos["@wheel"]:], "Wheel")
    require(data[labels["@indices"]:labels["@rem"]] == bytes(range(64)), "Column indices")
    masks = bytes(sum(1 << i for i, r in enumerate(RESIDUES) if r <= rem)
                  for rem in range(30))
    require(data[labels["@rem"]:] == masks, "Partial column masks")
    require(len(data) == 2500 and sha256(data).hexdigest() == DIGEST, "Unexpected kernel")
    return bytes(data), labels


if __name__ == "__main__":
    body, labels = literal()
    print(f"{len(body)} bytes, {labels['@wheel']} bytes of instructions, SHA-256 {DIGEST}")
