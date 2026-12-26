"""Copy hand-written bytes into a Windows x64 image with a single fixed input."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "build" / "primes" / "windows" / "astra-sieve.exe"


def part(name, length, space):
    text = (HERE/name).read_text(encoding="ascii")
    data = bytes.fromhex(" ".join(line.split("#")[0] for line in text.splitlines()))
    if len(data) != length or length > space:
        raise ValueError(f"Unexpected size of {name}")
    return data.ljust(space, b"\0")


def build():
    image = (part("header.hex", 408, 512)
             + part("../astra.hex", 1302, 0x520)
             + part("entry.hex", 355, 0x2e0)
             + part("data.hex", 334, 512))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(image)
    print(f"Wrote {len(image)} bytes to {OUT}")


if __name__ == "__main__":
    build()
