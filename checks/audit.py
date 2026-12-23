# SPDX-License-Identifier: GPL-2.0-or-later
"""Optional read-only disassembly audit of the finished Windows EXE."""
import argparse
import re
import subprocess

from .image import EXE, check_image, require, source_lines


def annotations():
    """Comments describe intended destinations. Only this check reads their meaning."""
    labels, targets, starts = {}, {}, {}
    owner = ''
    for pos, raw, note, origin in source_lines():
        if raw:
            starts[pos] = origin
        if note.startswith(('@', ':')):
            require(not raw, f'Expected a label on its own line in {origin}')
            if note.startswith('@'):
                owner = key = note.split()[0]
            else:
                key = owner + '.' + note[1:].split()[0]
            require(key not in labels, f'Duplicate {key} in {origin}')
            labels[key] = pos
        if note.startswith('>'):
            name = note[1:].split()[0]
            targets[pos + len(raw)] = (name if name.startswith('@') else owner + '.' + name, origin)
    return labels, targets, starts


def decode(objdump, base, code):
    command = [objdump, '-d', '-j', '.text', '-M', 'intel', '--insn-width=16', str(EXE)]
    try:
        listing = subprocess.check_output(command).decode('utf-8', errors='replace')
    except FileNotFoundError:
        raise SystemExit('Supply the path to GNU objdump with --objdump. Only this audit needs it.') from None
    expected = 0
    for line in listing.splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s*\t([0-9a-f ]+)\t(.*)', line)
        if not m:
            continue
        pos, raw, ins = int(m[1], 16) - base, bytes.fromhex(m[2]), m[3].strip()
        require(pos == expected and raw == code[pos:pos+len(raw)], f'Byte mismatch at {line}')
        require(ins and '(bad)' not in ins and '.byte' not in ins, f'Invalid instruction at {line}')
        yield pos, raw, ins
        expected += len(raw)
    require(expected == len(code), f'Decoded {expected} of {len(code)} bytes')


def audit(objdump, show_routines):
    base, code, relocations = check_image()
    labels, targets, starts = annotations()
    boundaries, addresses = set(), set()
    branches = 0
    for pos, raw, ins in decode(objdump, base, code):
        boundaries.add(pos)
        direct = re.fullmatch(r'(?:j\w+|call|loop\w*)\s+0x([0-9a-f]+)(?:\s+<.*>)?', ins)
        if direct:
            name, origin = targets.pop(pos + len(raw), (None, None))
            require(name in labels, f'Missing target at .text+{pos:#x} ({name})')
            require(int(direct[1], 16) == base + labels[name], f'{origin} missed {name}')
            branches += 1
        # The specified ranges contain the callback, IAT, globals and fixed tables.
        # The music flag and two packed cheat strings are numbers in the RAM range.
        for literal in re.findall(r'0x[0-9a-f]+', ins):
            number = int(literal, 16)
            if number in (0x800000, 0x921224, 0x922cc1):
                continue
            if (number == base + labels['@wndproc'] or 0x400290 <= number < 0x4003ac
                    or 0x410000 <= number < 0x410100
                    or 0x500000 <= number <= 0xa20000):
                field = raw.find(number.to_bytes(4, 'little'))
                require(field >= 0, f'Address missing from {ins}')
                addresses.add(pos + field)
    require(not targets, f'Unused branch annotations {targets}')
    for name, pos in labels.items():
        require(pos in boundaries, f'{name} splits an instruction')
    for pos, origin in starts.items():
        require(pos in boundaries, f'{origin} splits an instruction')
    require(addresses == relocations, f'Unexpected relocation offsets {addresses ^ relocations}')
    print(f'{len(boundaries):,} instructions, {branches:,} direct branches and calls, '
          f'{len(addresses):,} relocations checked')
    if show_routines:
        print('File       Preferred VA   Routine')
        for name, pos in labels.items():
            if '.' not in name:
                print(f'{pos+0x400:#08x}   {base+pos:#010x}     {name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--objdump', default='objdump', help='path to GNU objdump with PE32 support')
    parser.add_argument('--routines', action='store_true', help='also print routine offsets')
    options = parser.parse_args()
    audit(options.objdump, options.routines)
