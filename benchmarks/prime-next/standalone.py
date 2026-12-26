"""Place the second kernel in the original 3 KiB PE layout using only Python."""
from kernel import ROOT, V1, literal, read_hex, require

EXE = ROOT/"windows/astra2-sieve.exe"


def replace_once(data, old, new):
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    require(data.count(old) == 1 and len(old) == len(new), "Unexpected standalone layout")
    return data.replace(old, new)


def image():
    kernel, labels = literal()
    folder = V1/"standalone"
    header, entry, data = (read_hex(folder/(part+".hex")) for part in ("header", "entry", "data"))
    require((len(header), len(kernel), len(entry), len(data), labels["@wheel"]) ==
            (408, 1596, 355, 334, 0x534), "Unexpected image offsets")
    # Move the entry from RVA 0x1520 to 0x1640. Four literal fields change.
    header = replace_once(header, "20150000 00100000", "40160000 00100000")
    entry = replace_once(entry, "4c8d25d50a0000", "4c8d25b5090000")  # data at RVA 0x2000
    entry = replace_once(entry, "e87bfaffff", "e85bf9ffff")          # call sieve at 0x1000
    entry = replace_once(entry, "4d8dac248ef4ffff", "4d8dac2434f5ffff")  # wheel at 0x1534
    code = kernel.ljust(0x640, b"\0") + entry
    return header.ljust(512, b"\0") + code.ljust(2048, b"\0") + data.ljust(512, b"\0")


def build():
    data = image()
    require(len(data) == 3072, "Standalone length")
    EXE.parent.mkdir(exist_ok=True, parents=True)
    EXE.write_bytes(data)
    print(f"Wrote {len(data)} bytes to {EXE}")


if __name__ == "__main__":
    build()
