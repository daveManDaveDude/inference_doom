# SPDX-License-Identifier: GPL-2.0-or-later
"""Package the prepared icon and property lists for the optional Finder app."""
from hashlib import sha1, sha256
from pathlib import Path
import plistlib
import struct
import zlib


def dibs(data):
    """Read the same four 32-bit Windows icon records as the PE build."""
    offset = 0
    result = {}
    for side in (16, 32, 48, 64):
        if struct.unpack_from('<IiiHH', data, offset) != (40, side, 2*side, 1, 32):
            raise ValueError('Unexpected icons.bin. Re-run python3 prepare.py.')
        offset += 40
        pixels = data[offset:offset+side*side*4]
        result[side] = [bytes((r, g, b, a)) for b, g, r, a in struct.iter_unpack('4B', pixels)]
        offset += len(pixels) + ((side+31)//32)*4*side
    return result


def png(pixels, side, scale):
    """Encode bottom-up DIB pixels in the PNG format used inside an ICNS file."""
    def chunk(tag, body):
        return (struct.pack('>I', len(body)) + tag + body +
                struct.pack('>I', zlib.crc32(tag+body)))

    size = side*scale
    rows = []
    for y in reversed(range(side)):
        row = b''.join(p*scale for p in pixels[y*side:(y+1)*side])
        rows.append((b'\0'+row)*scale)
    return (b'\x89PNG\r\n\x1a\n' +
            chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b''))


def icon(data):
    def record(tag, body):
        return tag + struct.pack('>I', 8+len(body)) + body

    pics = dibs(data)
    sizes = [(b'icp4', 16), (b'icp5', 32), (b'icp6', 64), (b'ic07', 128),
             (b'ic08', 256), (b'ic09', 512), (b'ic10', 1024)]
    return record(b'icns', b''.join(
        record(tag, png(pics[min(size, 64)], min(size, 64), max(size//64, 1)))
        for tag, size in sizes))


def resources(icons):
    """Return each file under Contents/ and the three CodeDirectory special slots."""
    info = Path(__file__).with_name('Info.plist').read_bytes()
    icns = icon(icons)
    name = 'Resources/DOOM.icns'
    legacy = sha1(icns).digest()
    seal = plistlib.dumps({
        'files': {name: legacy},
        'files2': {name: {'hash': legacy, 'hash2': sha256(icns).digest()}},
        'rules': {'^Resources/': True},
        'rules2': {'^.*': True, '^Info\\.plist$': {'omit': True, 'weight': 20},
                   '^Resources/': {'weight': 20}},
    })
    files = {'Info.plist': info, name: icns, '_CodeSignature/CodeResources': seal}
    return files, sha256(seal).digest() + bytes(32) + sha256(info).digest()
