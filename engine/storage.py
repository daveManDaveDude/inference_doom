# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only game data and Windows rebasing records for its internal pointers."""
import struct


class Address(int):
    """A pointer in a map, sprite table or another data record."""
    def __add__(self, displacement):
        return Address(int(self) + displacement)


START = 0xa00000
data = bytearray(0x20000)
pointers = set()


def word(n):
    if isinstance(n, float):
        return struct.pack('<f', n)
    return struct.pack('<I', n & 0xffffffff)


def reserve(n):
    start = Address(START + len(data))
    data.extend(bytes((n+3) & ~3))
    return start


def blob(raw):
    ptr = reserve(len(raw))
    data[ptr-START:ptr-START+len(raw)] = raw
    return ptr


def string(s):
    return blob(s.encode('ascii') + b'\0')


def put(where, *values):
    for value in values:
        off = where-START
        if where % 4 or off < 0 or off+4 > len(data):
            raise ValueError(f'Invalid data offset {off:x}')
        if isinstance(value, Address):
            pointers.add(where-0x400000)
        data[off:off+4] = word(value)
        where += 4


def table(*values):
    ptr = reserve(len(values)*4)
    put(ptr, *values)
    return ptr


def rebasing_records():
    """Only for the data section. No access to the game's instruction bytes."""
    pages = {}
    for rva in sorted(pointers):
        pages.setdefault(rva & ~4095, []).append(0x3000 | (rva & 4095))
    for page, entries in pages.items():
        if len(entries) & 1:
            entries.append(0)
        yield struct.pack('<II%dH' % len(entries), page, 8+2*len(entries), *entries)
