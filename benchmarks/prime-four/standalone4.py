"""Put the frozen kernel in the original one-pass Windows console program."""
import struct
import subprocess as sp
import sys

from kernel4 import OUT, V1, WORK, kernel3, literal, require

EXE = OUT / "astra4-sieve.exe"


def image():
    blob, labels = literal()
    header, entry, data = (bytearray(kernel3.read_hex(V1 / "standalone" / (f + ".hex")))
                           for f in ("header", "entry", "data"))
    require((len(header), len(entry), len(data)) == (408, 355, 334), "PE template changed")
    text_rva, entry_rva, data_rva = 0x1000, 0x4100, 0x5000
    text_size, data_size = 0x3400, 0x11000
    require(len(blob) <= entry_rva-text_rva and 0x8480+WORK <= data_size, "Memory bounds")
    require(0x200+1_000_000//30+2 <= 0x8480, "Output and scratch overlap")

    def patch(buf, offset, expected, value):
        require(struct.unpack_from("<I", buf, offset)[0] == expected, f"Field {offset:#x}")
        struct.pack_into("<I", buf, offset, value & 0xffffffff)

    # PE32+ optional header and directory RVAs.
    optional = 0x40 + 24
    patch(header, optional+4, 0x800, text_size)
    patch(header, optional+12, 0xde00, data_size-512)
    patch(header, optional+16, 0x1520, entry_rva)
    patch(header, optional+56, 0x10000, data_rva+data_size)
    for index, rva in ((1, 0x2000), (5, 0x20b0), (12, 0x2050)):
        patch(header, optional+112+index*8, rva, rva + data_rva-0x2000)
    text, section = header.index(b".text\0"), header.index(b".data\0")
    for offset in (8, 16):
        patch(header, text+offset, 0x800, text_size)
    patch(header, section+8, 0xe000, data_size)
    patch(header, section+12, 0x2000, data_rva)
    patch(header, section+20, 0xa00, 512+text_size)
    for offset, rva in ((0, 0x2030), (12, 0x2070), (16, 0x2050),
                        (48, 0x2080), (56, 0x2090), (64, 0x20a0),
                        (80, 0x2080), (88, 0x2090), (96, 0x20a0)):
        patch(data, offset, rva, rva + data_rva-0x2000)

    # Keep all OSXSAVE/XGETBV checks. Also require CPUID 7.0 EBX 31 (VL)
    # and ECX bits 1 (VBMI), 6 (VBMI2) and 8 (GFNI).
    require(entry.count(bytes.fromhex("28010140")) == 2, "CPUID mask")
    entry = entry.replace(bytes.fromhex("28010140"), bytes.fromhex("280101c0"))
    extra = bytes.fromhex("81e142010000 81f942010000 0f85bb000000")
    insert = entry.index(bytes.fromhex("0f85bb000000"))+6
    entry[insert:insert] = extra
    for branch, old in (("0f83", 0xe5), ("0f85", 0xd6), ("0f85", 0xbb)):
        at = entry.index(bytes.fromhex(branch) + old.to_bytes(4, "little"))
        patch(entry, at+2, old, old+len(extra))
    patch(entry, 7, 0xad5, data_rva-entry_rva-11)
    call = entry.index(bytes.fromhex("e87bfaffff"))
    patch(entry, call+1, 0xfffffa7b, text_rva-entry_rva-call-5)
    wheel = entry.index(bytes.fromhex("4d8dac248ef4ffff"))
    patch(entry, wheel+4, 0xfffff48e, text_rva+labels["@wheel"]-data_rva)
    message = b"This build needs AVX-512F/BW/VL/VBMI/VBMI2, GFNI, AVX2 and BMI1/2.\r\n"
    data[0x120:] = message
    patch(entry, entry.index(bytes.fromhex("bf2e000000"))+1, 46, len(message))
    code = blob.ljust(entry_rva-text_rva, b"\0") + entry
    require(len(code) <= text_size and len(data) <= 512, "PE alignment")
    return header.ljust(512, b"\0") + code.ljust(text_size, b"\0") + data.ljust(512, b"\0")


if __name__ == "__main__":
    raw = image()
    EXE.parent.mkdir(parents=True, exist_ok=True)
    EXE.write_bytes(raw)
    print("Wrote", len(raw), "bytes to", EXE)
    if sys.platform == "win32":
        text = sp.check_output([EXE], text=True)
        require(text.split() == "Astra sieve to 1000000 Primes 78498 Largest 999983 Sum 37550402023".split(),
                "Incorrect standalone output")
        print(text, end="")
