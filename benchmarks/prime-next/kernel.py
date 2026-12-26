"""Read the hand-written sieve and check its addresses. No code generation."""
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]/"build/prime-next"
V1 = HERE.parent/"primes"
DIGEST = "3a4fe6c51e2d0f5c7b6f0870ce68acbb5803fbb2fd0272fe0af451c3b3541573"
RESIDUES = (1, 7, 11, 13, 17, 19, 23, 29)


def require(condition, error):
    if not condition:
        raise ValueError(error)


def read_hex(path):
    return b"".join(bytes.fromhex(s.partition("#")[0])
                    for s in path.read_text(encoding="ascii").splitlines())


def literal():
    data = bytearray()
    labels, refs = {}, []
    for line in (HERE/"astra.hex").read_text(encoding="ascii").splitlines():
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
    wheel = bytearray(RESIDUES)
    for r in RESIDUES:
        for t in RESIDUES:
            k = t * pow(r, -1, 30) % 30
            wheel.extend((k, k*r//30))
    for r in RESIDUES:
        for k in RESIDUES:
            wheel.extend((k*r//30, 1 << RESIDUES.index(k*r % 30)))
    require(data[labels["@wheel"]:] == wheel, "Wheel tables disagree with residue arithmetic")
    require(sha256(data).hexdigest() == DIGEST, "Bytes changed since the recorded rematch")
    return bytes(data), labels
