# SPDX-License-Identifier: GPL-2.0-or-later
"""Write the Apple Silicon game using only literal file parts and local data."""
import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / 'build'
MAC = ROOT / 'mac'


def part(path):
    return bytes.fromhex(''.join(line.partition('#')[0] for line in
                                 path.read_text(encoding='ascii').splitlines()))


def pad(data, size):
    if len(data) > size:
        raise ValueError(f'Part of {len(data):#x} bytes exceeds a {size:#x}-byte slot')
    return data + bytes(size - len(data))


def image(assets, special=b''):
    code = b''.join(part(path) for path in sorted((MAC / 'text').glob('*.hex')))
    body = b''.join((
        pad(part(MAC / 'header.hex'), 0x1000),
        pad(code, 0xb000),
        pad(part(MAC / 'constants.hex'), 0x4000),
        pad(part(MAC / 'imports.hex'), 0x4000),
        pad(assets, 0x828000),
        pad(part(MAC / 'fixups.hex'), 0x4000),
    ))
    # Page hashes authenticate the finished bytes, including the WAD data.
    signature = part(MAC / ('app-signature.hex' if special else 'signature.hex'))
    hashes = b''.join(sha256(body[i:i+4096]).digest() for i in range(0, len(body), 4096))
    return body + pad(signature + special + hashes, 0x108f0)


def write(path, data, mode=0o644):
    # Replace the inode so a running copy can keep its existing mappings.
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    new = Path(tmp.name)
    new.chmod(mode)
    new.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--standalone', action='store_true', help='skip the Finder app')
    args = parser.parse_args()
    assets = (BUILD / 'data/assets.bin').read_bytes()
    if sha256(assets).hexdigest() != '256b2d6ba5323f4520410a0f014236bd52533efd044c75af8ace625115119e4a':
        raise SystemExit('Unexpected assets.bin. Re-run python3 prepare.py.')
    target = BUILD / 'DOOM'
    write(target, image(assets), 0o755)
    print(f'Wrote {target} ({target.stat().st_size:,} bytes)')
    if not args.standalone:
        from mac.bundle import resources

        app = BUILD / 'Inference DOOM.app'
        files, special = resources((BUILD / 'data/icons.bin').read_bytes())
        for name, data in files.items():
            write(app / 'Contents' / name, data)
        write(app / 'Contents/MacOS/DOOM', image(assets, special), 0o755)
        print(f'Wrote {app}')


if __name__ == '__main__':
    try:
        main()
    except FileNotFoundError as error:
        raise SystemExit(f'Missing {error.filename}. Run python3 prepare.py first.') from None
