# SPDX-License-Identifier: GPL-2.0-or-later
"""Inspect the literal arm64 source, Mach-O and optional Finder app without running them."""
import argparse
from hashlib import sha256
import plistlib
import struct

from .image import require
from .play import BUILD, ROOT

MAC = ROOT / 'mac'
EXE = BUILD / 'DOOM'
APP = BUILD / 'Inference DOOM.app'
CODE_SIZE = 0x5930
CODE_SHA256 = 'cedf3ce8b10c43165f7eff75e3a251e9f29ad14b7270ede9d1ce621db6ce804d'
EXE_SHA256 = '83fe223447d8317f27ea13fec7ecd2c1163e0065fc65bf74926c47cdb243cbd2'


def displacement(word):
    """Decode signed, PC-relative byte distances. None means no direct target."""
    def signed(value, width):
        sign = 1 << (width-1)
        return (value & (sign-1)) - (value & sign)

    if word & 0x7c000000 == 0x14000000:  # B, BL
        return 4*signed(word, 26)
    if word >> 24 == 0x54 or word & 0x7e000000 == 0x34000000:  # B.cond, CBZ, CBNZ
        return 4*signed(word >> 5, 19)
    if word & 0x7e000000 == 0x36000000:  # TBZ, TBNZ
        return 4*signed(word >> 5, 14)
    if word & 0x9f000000 == 0x10000000:  # ADR, used for the audio callback
        return 4*signed(word >> 5, 19) + ((word >> 29) & 3)
    return None


def audit(code):
    labels, targets = {}, {}
    pc, scope = 0, ''
    for path in sorted((MAC / 'text').glob('*.hex')):
        for line_no, line in enumerate(path.read_text(encoding='ascii').splitlines(), 1):
            data, _, note = line.partition('#')
            data, note = bytes.fromhex(data), note.strip()
            at = f'{path.name}:{line_no}'
            require(len(data) % 4 == 0 and data == code[pc:pc+len(data)], f'Bad code at {at}')
            if note.startswith(('@', ':')):
                if note.startswith('@'):
                    scope = name = note
                else:
                    name = scope + '.' + note[1:]
                require(not data and pc < len(code) and name not in labels, f'Invalid label at {at}')
                labels[name] = pc
            pc += len(data)
            if note.startswith('>'):
                name = note[1:].split()[0]
                require(data and pc-4 not in targets, f'Invalid target at {at}')
                targets[pc-4] = (name if name.startswith('@') else scope+'.'+name, at)

    require(pc == len(code) and labels['@entry'] == 0, 'Incomplete source or wrong entry point')
    for pc in range(0, len(code), 4):
        word, = struct.unpack_from('<I', code, pc)
        distance = displacement(word)
        if distance is not None:
            name, at = targets.pop(pc, (None, None))
            require(name in labels, f'Unknown destination at __text+{pc:#x}')
            require(pc+distance == labels[name], f'{at} missed {name}')
            continue
        require(pc not in targets, f'Unexpected target note at __text+{pc:#x}')
    require(not targets, f'Unused target notes {targets}')
    return {name: pos for name, pos in labels.items() if '.' not in name}


def layout(raw):
    magic, cpu, subtype, kind, count, size, flags, _ = struct.unpack_from('<8I', raw)
    require((magic, cpu, subtype, kind) == (0xfeedfacf, 0x100000c, 0, 2), 'Expected arm64 MH_EXECUTE')
    require(flags & 0x200000, 'Expected a position-independent image')
    segments, sections, commands = {}, {}, {}
    pos = 32
    for _ in range(count):
        cmd, n = struct.unpack_from('<II', raw, pos)
        require(n >= 8 and n % 8 == 0 and pos+n <= 32+size, 'Truncated load command')
        commands[cmd] = raw[pos+8:pos+n]
        if cmd == 0x19:
            name, addr, length, offset, disk, maximum, prot, nsects, _ = struct.unpack_from(
                '<16s4Q4I', raw, pos+8)
            name = name.rstrip(b'\0')
            require(offset+disk <= len(raw) and disk <= length and maximum == prot, 'Bad segment')
            require(addr % 16384 == offset % 16384 == 0, 'Unexpected page alignment')
            segments[name] = prot
            for i in range(nsects):
                section, parent, va, length, start = struct.unpack_from('<16s16sQQI', raw, pos+72+i*80)
                require(parent.rstrip(b'\0') == name and va >= addr, 'Invalid section')
                if start:
                    require(va-addr == start-offset and start+length <= offset+disk, 'Bad mapping')
                sections[section.rstrip(b'\0')] = (start, length, va)
        pos += n
    require(pos == size+32, 'Load command size mismatch')
    require(segments == {b'__PAGEZERO': 0, b'__TEXT': 5, b'__DATA': 3,
                         b'__GAME': 1, b'__LINKEDIT': 1}, 'Wrong segment permissions')
    require(struct.unpack('<QQ', commands[0x80000028]) == (0x1000, 0), 'Wrong LC_MAIN')
    require(sections[b'__text'] == (0x1000, CODE_SIZE, 0x100001000), 'Wrong code range')
    require(sections[b'__bss'] == (0, 0x500000, 0x100014000), 'Wrong zero-fill range')
    require(sections[b'__assets'] == (0x14000, 0x825400, 0x100514000), 'Wrong data mapping')
    return struct.unpack('<II', commands[0x1d])


def signature(raw, extra=b''):
    start, length = layout(raw)
    require(start == 0x840000 and start+length == len(raw), 'Incorrect signature range')
    blob = raw[start:]
    magic, used, count, kind, offset = struct.unpack_from('>5I', blob)
    require((magic, count, kind, offset) == (0xfade0cc0, 1, 0, 20), 'Wrong SuperBlob')
    directory = blob[offset:used]
    magic, size, version, flags, first, ident, special, pages, limit, *fmt = struct.unpack_from(
        '>9I4B', directory)
    require((magic, size, version, flags) == (0xfade0c02, len(directory), 0x20400, 2),
            'Expected an ad hoc CodeDirectory')
    require(fmt == [32, 2, 0, 12] and pages*4096 == limit == start, 'Wrong page hash coverage')
    require(directory[ident:].split(b'\0', 1)[0] == b'org.inference.doom', 'Wrong identifier')
    require(special*32 == len(extra) and directory[first-len(extra):first] == extra,
            'Wrong special slots')
    require(first+32*pages == size and not any(blob[used:]), 'Bad signature padding')
    for i in range(pages):
        hash_at = first+32*i
        require(sha256(raw[i*4096:(i+1)*4096]).digest() == directory[hash_at:hash_at+32],
                f'Invalid CodeDirectory hash for page {i}')


def check_app(raw):
    contents = APP / 'Contents'
    info = (contents / 'Info.plist').read_bytes()
    seal = (contents / '_CodeSignature/CodeResources').read_bytes()
    icon = (contents / 'Resources/DOOM.icns').read_bytes()
    require(plistlib.loads(info)['CFBundleExecutable'] == 'DOOM', 'Wrong app executable')
    require(plistlib.loads(seal)['files2']['Resources/DOOM.icns']['hash2'] == sha256(icon).digest(),
            'Icon digest mismatch')
    bundled = (contents / 'MacOS/DOOM').read_bytes()
    signature(bundled, sha256(seal).digest()+bytes(32)+sha256(info).digest())
    require(bundled[:0x840000] == raw[:0x840000], 'App and standalone payloads differ')
    print('Finder app matches the standalone payload, icon and resource seal verified')


def check_image(bundle=False):
    raw = EXE.read_bytes()
    signature(raw)
    code = raw[0x1000:0x1000+CODE_SIZE]
    routines = audit(code)
    require(not any(raw[0x1000+len(code):0xc000]), 'Nonzero padding after instructions')
    require(raw[0x14f0:0x14f8].hex() == '800c8052600a01b9', 'Wrong starting health')
    require(raw[0x2fd0:0x2fd4].hex() == 'da000094' and 0x1000+routines['@fire'] == 0x3338,
            'Wrong firing call')
    require(sha256(code).hexdigest() == CODE_SHA256, 'ARM instructions changed')
    require(sha256(raw).hexdigest() == EXE_SHA256, 'Mach-O differs from the reference build')
    print(f'{EXE.name} SHA-256 {EXE_SHA256}')
    direct = sum(displacement(w) is not None for w, in struct.iter_unpack('<I', code))
    print(f'{len(code):,} literal bytes, {len(code)//4:,} ARM instructions, {len(routines)} routines, '
          f'{direct:,} PC-relative targets verified')
    if bundle:
        check_app(raw)
    return routines


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routines', action='store_true', help='list routine offsets')
    parser.add_argument('--bundle', action='store_true', help='also check the Finder app')
    args = parser.parse_args()
    routines = check_image(args.bundle)
    if args.routines:
        for name, pos in routines.items():
            print(f'{pos+0x1000:#08x}  {name}')
