"""Build the 4 KiB Windows console program from literal bytes using Python alone."""
from kernel3 import ROOT, V1, literal, read_hex, require

EXE = ROOT / "windows/astra3-sieve.exe"


def patch(data, old, new):
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    require(data.count(old) == 1, "Unexpected PE template")
    return data.replace(old, new)


def image():
    kernel, labels = literal()
    folder = V1 / "standalone"
    header, entry, data = (read_hex(folder / (part + ".hex")) for part in ("header", "entry", "data"))
    require((len(header), len(entry), len(data), labels["@wheel"]) ==
            (408, 355, 334, 0x85e), "PE template offsets")
    # .text grows to 3072 bytes. The data RVA stays at 0x2000.
    header = patch(header, "0b02 0000 00080000", "0b02 0000 000c0000")
    header = patch(header, "20150000 00100000", "001a0000 00100000")
    header = patch(header, "00080000 00100000 00080000", "000c0000 00100000 000c0000")
    header = patch(header, "00200000 00020000 000a0000", "00200000 00020000 000e0000")
    # The entry moves to 0x1a00 and checks CPUID.7.0:ECX bit 6 for VBMI2.
    entry = patch(entry, "4c8d25d50a0000", "4c8d25f5050000")
    entry = patch(entry, "0f83e5000000", "0f83ef000000")
    entry = patch(entry, "0f85d6000000", "0f85e0000000")
    entry = patch(entry, "0f85bb000000", "0f85c5000000 0fbae106 0f83bb000000")
    entry = patch(entry, "e87bfaffff", "e891f5ffff")  # sieve at 0x1000
    entry = patch(entry, "4d8dac248ef4ffff", "4d8dac245ef8ffff")  # wheel at 0x185e
    message = b"This build needs AVX-512F/BW/VBMI2, AVX2 and BMI1/2.\r\n"
    data = data[:0x120] + message
    entry = patch(entry, "bf2e000000", "bf" + len(message).to_bytes(4, "little").hex())
    code = kernel.ljust(0xa00, b"\0") + entry
    require(len(entry) == 365 and len(kernel) <= 0xa00 and len(code) <= 3072, "PE code offsets")
    return header.ljust(512, b"\0") + code.ljust(3072, b"\0") + data.ljust(512, b"\0")


def build():
    data = image()
    require(len(data) == 4096, "PE length")
    EXE.parent.mkdir(exist_ok=True, parents=True)
    EXE.write_bytes(data)
    print(f"Wrote {len(data)} bytes to {EXE}")


if __name__ == "__main__":
    build()
