# SPDX-License-Identifier: GPL-2.0-or-later
"""Copy the literal file parts in order. Run prepare.py once for local game data."""
from pathlib import Path

root = Path(__file__).resolve().parent
native = root / 'native'
build = root / 'build'


def literal(path):
    return bytes.fromhex(''.join(line.partition('#')[0]
                                 for line in path.read_text(encoding='ascii').splitlines()))


if __name__ == '__main__':
    try:
        image = b''.join((
            literal(native / 'headers.hex'),
            literal(native / 'items.hex'),
            literal(native / 'drawing.hex'),
            literal(native / 'limits.hex'),
            literal(native / 'host.hex'),
            literal(native / 'header-padding.hex'),
            *(literal(path) for path in sorted((native / 'text').glob('*.hex'))),
            literal(native / 'alignment.hex'),
            literal(native / 'imports.hex'),
            (build / 'data/assets.bin').read_bytes(),
            literal(native / 'resources.hex'),
            (build / 'data/icons.bin').read_bytes(),
            literal(native / 'rebase.hex'),
            # Copy the data relocation blocks without their old file padding.
            (build / 'data/pointers.bin').read_bytes()[:0x19d18],
            literal(native / 'reloc-padding.hex'),
        ))
    except FileNotFoundError as error:
        raise SystemExit(f'Missing {error.filename}. Run python prepare.py first.') from None
    (build / 'DOOM.exe').write_bytes(image)
    print(f'Wrote {build / "DOOM.exe"} ({len(image):,} bytes)')
