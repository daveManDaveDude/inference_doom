# SPDX-License-Identifier: GPL-2.0-or-later
"""Read back the finished PE independently of the writer and the WAD converter."""
import hashlib
import struct

from .play import BUILD, ROOT

EXE = BUILD / 'DOOM.exe'
NATIVE = ROOT / 'native'
CODE_SHA256 = '15c05c7b0914f37f8b8f2f8f48b19965702a610cdad83c606ea3daa91b3bcb6b'
EXE_SHA256 = 'b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807'
ASSETS_SHA256 = '256b2d6ba5323f4520410a0f014236bd52533efd044c75af8ace625115119e4a'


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


def check_layout(raw):
    """Check the on-disk and mapped PE ranges before comparing build-specific bytes."""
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
    require(struct.unpack_from('<II', raw, opt+32) == (4096, 512), 'Wrong PE alignment')
    image_size, header_size = struct.unpack_from('<II', raw, opt+56)
    require(header_size == 0x400, 'Wrong header size')
    next_rva, next_offset = 0x1000, header_size
    sections = {}
    for i in range(count):
        name, length, rva, disk, offset, perms = struct.unpack_from(
            '<8sIIII12xI', raw, opt+size+40*i)
        require(rva == next_rva, f'Gap or overlap before {name!r}')
        next_rva += (max(length, disk) + 4095) & ~4095
        if disk:
            require(offset == next_offset and disk % 512 == 0, f'Bad raw layout for {name!r}')
            next_offset += disk
        sections[name.rstrip(b'\0')] = (length, rva, disk, offset, perms)
    require(next_offset == len(raw) and next_rva == image_size, 'Wrong file or image size')
    require([k for k, v in sections.items() if v[4] & 0x20000000] == [b'.text'],
            'Unexpected executable section')
    length, address, *_ = sections[b'.reloc']
    require((address, length) == struct.unpack_from('<II', raw, opt+96+5*8),
            'Incorrect relocation directory')
    return base, entry, sections


def check_image():
    raw = EXE.read_bytes()
    base, entry, sections = check_layout(raw)
    length, rva, disk, offset, perms = sections[b'.text']
    require((length, rva, disk, offset, perms) == (15680, 0x1000, 0x3e00, 0x400, 0x60000020),
            'Wrong code length, address or permissions')
    require(raw[0x42c0:0x43c4] == raw[0x4800:0x4904], 'Import table copies differ')
    for name, start, end in [('items', 0x290, 0x300), ('drawing', 0x300, 0x344),
                             ('limits', 0x344, 0x362), ('host', 0x362, 0x3ac)]:
        lines = (NATIVE / (name + '.hex')).read_text(encoding='ascii').splitlines()
        require(raw[start:end] == bytes.fromhex(''.join(s.partition('#')[0] for s in lines)),
                f'Wrong table at {start:#x} ({name})')
    require(not any(raw[0x3ac:offset]), 'Nonzero header padding')
    code = raw[offset:offset+length]
    require(not any(raw[offset+length:offset+disk]), 'Nonzero file alignment bytes')
    labels = {}
    for pos, literal, note, origin in source_lines():
        require(code[pos:pos+len(literal)] == literal, f'Code differs from {origin}')
        if note.startswith('@'):
            labels[note] = pos
    require(pos + len(literal) == length, 'Incomplete literal code')
    require(entry == rva + labels['@entry'], 'Wrong entry point')
    require(hashlib.sha256(code).hexdigest() == CODE_SHA256, 'Code differs from optimised build')

    # The build has no symbol map or instruction encoder. Check actual file bytes.
    health = raw[0x401:0x40b]
    require(health == bytes.fromhex('bf08015000 31c0 b064 ab'), 'Missing starting health')
    call = raw[0x196c:0x1971]
    require(call == bytes.fromhex('e844020000') and
            0x1971 + int.from_bytes(call[1:], 'little', signed=True) == offset + labels['@fire'],
            'Wrong firing call')
    require(struct.unpack_from('<I', raw, 0x3952)[0] == base + rva + labels['@wndproc'],
            'Wrong window callback')
    length, _, disk, start, _ = sections[b'.reloc']
    require(not any(raw[start+length:start+disk]), 'Nonzero relocation padding')
    entries = relocations(raw, start, length)
    addresses = {v - rva for v in entries if rva <= v <= rva + len(code) - 4}
    data_size, data_rva, disk, start, _ = sections[b'.rdata']
    require(hashlib.sha256(raw[start:start+disk]).hexdigest() == ASSETS_SHA256,
            'Shared assets differ from v2.1.0')
    pointers = {v for v in entries if data_rva <= v <= data_rva + data_size - 4 and v % 4 == 0}
    require(len(addresses) == 564 and len(pointers) == 50675 and
            len(entries) == len(addresses) + len(pointers), 'Unexpected rebasing entries')
    digest = hashlib.sha256(raw).hexdigest()
    require(digest == EXE_SHA256, f'EXE differs from optimised build, SHA-256 {digest}')
    print(f'{EXE.name} SHA-256 {digest}')
    print(f'{len(code):,} literal instruction bytes, {len(labels)} routines, '
          f'{len(addresses):,} absolute addresses')
    print(f'Health at 0x401 = {health.hex(" ")}. Firing call at 0x196c = {call.hex(" ")}.')
    return base+rva, code, addresses


if __name__ == '__main__':
    check_image()
