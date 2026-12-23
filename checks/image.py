# SPDX-License-Identifier: GPL-2.0-or-later
"""Read back the finished PE independently of the writer and the WAD converter."""
import hashlib
import struct

from .play import BUILD, ROOT

EXE = BUILD / 'DOOM.exe'
NATIVE = ROOT / 'native'
CODE_SHA256 = '994ec46d88082e87917ba281835685e6aae5cd5dfb1aa9b4c5896bd2693997cd'
EXE_SHA256 = 'f684f4fa2395ab91c9c21b44fd5c83ed432989384a99ba21ad3dbf0108a8d56c'


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def source_lines():
    """Return each original text line with its offset from the first instruction."""
    position = 0
    for path in sorted((NATIVE / 'text').glob('*.hex')):
        for i, line in enumerate(path.read_text(encoding='ascii').splitlines(), 1):
            literal, _, comment = line.partition('#')
            data = bytes.fromhex(literal)
            yield position, data, comment.strip(), f'{path.name}:{i}'
            position += len(data)


def relocations(raw, start, size):
    """Read IMAGE_REL_BASED_HIGHLOW entries. The zero entries are for alignment."""
    pos, end = start, start + size
    seen = set()
    while pos < end:
        page, length = struct.unpack_from('<II', raw, pos)
        require(page % 4096 == 0 and length >= 8 and length % 4 == 0 and pos + length <= end,
                f'Malformed relocation block at {pos:#x}')
        for word, in struct.iter_unpack('<H', raw[pos+8:pos+length]):
            if not word:
                continue
            rva = page + (word & 4095)
            require(word >> 12 == 3 and rva not in seen, f'Bad relocation at RVA {rva:#x}')
            seen.add(rva)
        pos += length
    return seen


def check_image():
    raw = EXE.read_bytes()
    pe, = struct.unpack_from('<I', raw, 60)
    signature, machine, count = struct.unpack_from('<4sHH', raw, pe)
    require(raw[:2] == b'MZ' and signature == b'PE\0\0' and machine == 0x14c, 'Expected x86 PE')
    opt = pe + 24
    entry, = struct.unpack_from('<I', raw, opt+16)
    base, = struct.unpack_from('<I', raw, opt+28)
    require(struct.unpack_from('<HH', raw, opt+44) == (2, 0), 'Incorrect image version')
    size, = struct.unpack_from('<H', raw, pe+20)
    flags, = struct.unpack_from('<H', raw, opt+70)
    require(base == 0x400000 and flags & 0x140 == 0x140, 'Expected ASLR and NX')
    sections = {}
    for i in range(count):
        name, length, rva, disk, offset, perms = struct.unpack_from(
            '<8sIIII12xI', raw, opt+size+40*i)
        require(offset + disk <= len(raw), f'Truncated section {name!r}')
        sections[name.rstrip(b'\0')] = (length, rva, disk, offset, perms)
    require([k for k, v in sections.items() if v[4] & 0x20000000] == [b'.text'],
            'Unexpected executable section')
    length, rva, disk, offset, perms = sections[b'.text']
    require((length, rva, disk, offset, perms) == (33003, 0x1000, 0x8200, 0x400, 0x60000020),
            'Wrong code length, address or permissions')
    code = raw[offset:offset+length]
    require(not any(raw[offset+length:offset+disk]), 'Nonzero file alignment bytes')
    labels = {}
    for pos, literal, note, origin in source_lines():
        require(code[pos:pos+len(literal)] == literal, f'Code differs from {origin}')
        if note.startswith('@'):
            labels[note] = pos
    require(pos + len(literal) == length, 'Incomplete literal code')
    require(entry == rva + labels['@entry'], 'Wrong entry point')
    require(hashlib.sha256(code).hexdigest() == CODE_SHA256, 'Code differs from v2.0.0')

    # The build has no symbol map or instruction encoder. Check actual file bytes.
    health = raw[0x40f:0x419]
    require(health == bytes.fromhex('c7050801500064000000') and code.count(health) == 4,
            'Missing health stores')
    call = raw[0x2ea3:0x2ea8]
    require(call == bytes.fromhex('e8e7030000') and
            0x2ea8 + int.from_bytes(call[1:], 'little', signed=True) == offset + labels['@fire'],
            'Wrong firing call')
    length, address, _, start, _ = sections[b'.reloc']
    require((address, length) == struct.unpack_from('<II', raw, opt+96+5*8),
            'Incorrect relocation directory')
    entries = relocations(raw, start, length)
    addresses = {v - rva for v in entries if rva <= v <= rva + len(code) - 4}
    data_size, data_rva, *_ = sections[b'.rdata']
    pointers = {v for v in entries if data_rva <= v <= data_rva + data_size - 4 and v % 4 == 0}
    require(len(addresses) == 2244 and len(pointers) == 50675 and
            len(entries) == len(addresses) + len(pointers), 'Unexpected rebasing entries')
    digest = hashlib.sha256(raw).hexdigest()
    require(digest == EXE_SHA256, f'EXE differs from v2.0.0, SHA-256 {digest}')
    print(f'{EXE.name} SHA-256 {digest}')
    print(f'{len(code):,} literal instruction bytes, {len(labels)} routines, '
          f'{len(addresses):,} absolute addresses')
    print(f'Health at 0x40f = {health.hex(" ")}. Firing call at 0x2ea3 = {call.hex(" ")}.')
    return base+rva, code, addresses


if __name__ == '__main__':
    check_image()
