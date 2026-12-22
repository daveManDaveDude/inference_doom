# SPDX-License-Identifier: GPL-2.0-or-later
"""Direct IA-32 byte emission. No instruction text, object files or toolchain."""
from dataclasses import dataclass
from itertools import count
import struct
from . import resources

HEADER_BYTES = 1024
BASE = 0x400000
TEXT = BASE + 0x1000
IAT = BASE + 0x40000
RAM = BASE + 0x50000
ROM = BASE + 0x500000

code = bytearray()
rom = bytearray()
ram_size = 0
relocs = []
labels = {}
branches = []
imports = {}
variables = {}
serial = count()
scope = ''
floats = {}


class VA(int):
    """An absolute address, to be rebased by the Windows loader."""
    def __add__(self, n):
        return VA(int(self) + n)


@dataclass(frozen=True)
class Reg:
    n: int


a, c, d, b, sp, bp, si, di = map(Reg, range(8))


@dataclass(frozen=True)
class M:
    base: Reg | None
    disp: int
    index: Reg | None = None
    scale: int = 1

    @property
    def p(self):
        assert self.base is self.index is None
        return self.disp

    def __add__(self, n):
        return M(self.base, self.disp + n, self.index, self.scale)


def m(base, disp=0, index=None, scale=1):
    if isinstance(base, Reg):
        return M(base, disp, index, scale)
    if isinstance(base, M):
        base = base.p
    return M(None, base + disp, index, scale)


def at(base, index, scale=4, disp=0):
    return m(base, disp, index, scale)


def align(n, k):
    return (n+k-1) & -k


def word(n):
    if isinstance(n, float):
        return struct.pack('<f', n)
    return struct.pack('<I', n & 0xffffffff)


def var(name=None, size=4):
    global ram_size
    addr = VA(RAM + ram_size)
    ram_size += align(size, 4)
    assert RAM + ram_size <= ROM
    if name:
        assert name not in variables, name
        variables[name] = addr
    return m(addr)


def reserve(n):
    ptr = VA(ROM + len(rom))
    rom.extend(bytes(align(n, 4)))
    return ptr


def blob(raw):
    ptr = reserve(len(raw))
    rom[ptr-ROM:ptr-ROM+len(raw)] = raw
    return ptr


def string(s):
    return blob(s.encode('ascii') + b'\0')


def put(where, *values):
    for value in values:
        if isinstance(value, VA):
            relocs.append(where-BASE)
        off = where-ROM
        assert 0 <= off <= len(rom)-4
        rom[off:off+4] = word(value)
        where += 4


def table(*values):
    ptr = reserve(len(values)*4)
    put(ptr, *values)
    return ptr


def fl(x):
    if x not in floats:
        floats[x] = m(blob(word(float(x))))
    return floats[x]


def raw(*xs):
    code.extend(xs)


def imm(n):
    if isinstance(n, VA):
        relocs.append(TEXT-BASE+len(code))
    code.extend(word(n))


def rm(reg, operand):
    """ModR/M, optional SIB, displacement."""
    field = (reg.n if isinstance(reg, Reg) else reg) << 3
    if isinstance(operand, Reg):
        raw(0xc0 | field | operand.n)
        return
    assert isinstance(operand, M), operand
    base, off, index = operand.base, operand.disp, operand.index
    if base is None:
        mod = 0
    elif not off and base != bp:
        mod = 0
    elif -128 <= off <= 127:
        mod = 1
    else:
        mod = 2
    bn = base.n if base else 5
    if index or base == sp:
        assert index != sp
        raw((mod << 6) | field | 4, {1:0, 2:64, 4:128, 8:192}[operand.scale]
            | ((index.n if index else 4) << 3) | bn)
    else:
        raw((mod << 6) | field | bn)
    if mod == 1:
        raw(off & 255)
    elif mod == 2 or base is None:
        imm(off)


def mov(dst, src):
    if isinstance(src, (int, float)):
        if isinstance(dst, Reg):
            raw(0xb8+dst.n)
        else:
            raw(0xc7); rm(0, dst)
        imm(src)
    elif isinstance(dst, Reg):
        raw(0x8b); rm(dst, src)
    else:
        assert isinstance(src, Reg)
        raw(0x89); rm(src, dst)


def lea(dst, src):
    raw(0x8d); rm(dst, src)


def byte(dst, src):
    if isinstance(src, int):
        raw(0xc6); rm(0, dst); raw(src & 255)
    else:
        assert src.n < 4
        raw(0x88); rm(src, dst)


def short(dst, src):
    raw(0x66, 0x89); rm(src, dst)


def u8(dst, src):
    raw(0x0f, 0xb6); rm(dst, src)


def u16(dst, src):
    raw(0x0f, 0xb7); rm(dst, src)


def i16(dst, src):
    raw(0x0f, 0xbf); rm(dst, src)


def alu(op, dst, src):
    if isinstance(src, int):
        if -128 <= src <= 127:
            raw(0x83); rm(op, dst); raw(src & 255)
        else:
            raw(0x81); rm(op, dst); imm(src)
    elif isinstance(dst, Reg):
        raw(3+8*op); rm(dst, src)
    else:
        assert isinstance(src, Reg)
        raw(1+8*op); rm(src, dst)


def add(dst, src): alu(0, dst, src)
def bor(dst, src): alu(1, dst, src)
def band(dst, src): alu(4, dst, src)
def sub(dst, src): alu(5, dst, src)
def xor(dst, src): alu(6, dst, src)
def cmp(dst, src): alu(7, dst, src)


def test(dst, src):
    if isinstance(src, int):
        raw(0xf7); rm(0, dst); imm(src)
    else:
        raw(0x85); rm(src, dst)


def shift(op, dst, src):
    raw(0xd3 if src == c else 0xc1); rm(op, dst)
    if src != c:
        raw(src)


def shl(dst, src): shift(4, dst, src)
def shr(dst, src): shift(5, dst, src)
def sar(dst, src): shift(7, dst, src)
def neg(dst): raw(0xf7); rm(3, dst)
def inc(dst): raw(0xff); rm(0, dst)
def dec(dst): raw(0xff); rm(1, dst)
def div(src): raw(0xf7); rm(6, src)


def mul(dst, src):
    if isinstance(src, int):
        raw(0x69); rm(dst, dst); imm(src)
    else:
        raw(0x0f, 0xaf); rm(dst, src)


def push(*args):
    for v in args:
        if isinstance(v, int):
            raw(0x68); imm(v)
        elif isinstance(v, Reg):
            raw(0x50+v.n)
        else:
            raw(0xff); rm(6, v)


def pop(*args):
    for r in args:
        raw(0x58+r.n)


def pushad(): raw(0x60)
def popad(): raw(0x61)
def copy32(): raw(0xf3, 0xa5)
def fill32(): raw(0xf3, 0xab)
def ret(): raw(0xc3)


def unique():
    return f'_{next(serial)}'


def mark(label):
    key = scope+'.'+label
    assert key not in labels, key
    labels[key] = len(code)


def fn(name):
    global scope
    scope = name
    assert name not in labels, name
    labels[name] = len(code)


def rel(key):
    branches.append((len(code), key))
    imm(0)


def call(name):
    raw(0xe8); rel(name)


def tail(name):
    raw(0xe9); rel(name)


cc = dict(o=0, b=2, ae=3, e=4, z=4, ne=5, nz=5, be=6, a=7,
          s=8, ns=9, p=10, l=12, ge=13, le=14, g=15)


def j(cond, label):
    raw(0x0f, 0x80+cc[cond]); rel(scope+'.'+label)


def jmp(label):
    raw(0xe9); rel(scope+'.'+label)


def cmov(cond, dst, src):
    raw(0x0f, 0x40+cc[cond]); rm(dst, src)


def api(dll, name, *args):
    key = (dll, name)
    ptr = imports.setdefault(key, VA(IAT+len(imports)*8))
    push(*reversed(args))
    raw(0xff); rm(2, m(ptr))


# Single precision SSE. Integer operands here designate XMM registers.
def sse(op, dst, src):
    if isinstance(src, float):
        src = fl(src)
    raw(0xf3, 0x0f, op)
    rm(dst, Reg(src) if isinstance(src, int) else src)


def fm(dst, src):
    if isinstance(dst, M):
        raw(0xf3, 0x0f, 0x11); rm(src, dst)
    else:
        sse(0x10, dst, src)


def fadd(dst, src): sse(0x58, dst, src)
def fsub(dst, src): sse(0x5c, dst, src)
def fmul(dst, src): sse(0x59, dst, src)
def fdiv(dst, src): sse(0x5e, dst, src)
def fmin(dst, src): sse(0x5d, dst, src)
def fmax(dst, src): sse(0x5f, dst, src)
def sqrt(dst, src): sse(0x51, dst, src)
def itof(dst, src): sse(0x2a, dst, src)
def ftoi(dst, src): sse(0x2c, dst, src)
def nearest(dst, src): sse(0x2d, dst, src)


def fcmp(dst, src):
    if isinstance(src, float):
        src = fl(src)
    raw(0x0f, 0x2e); rm(dst, Reg(src) if isinstance(src, int) else src)


def import_block():
    # Each IAT entry has its own zero terminator and descriptor.
    block = bytearray(8*len(imports) + 20*(len(imports)+1))
    start = 8*len(imports)
    names = {}
    for i, ((dll, name), ptr) in enumerate(imports.items()):
        if dll not in names:
            names[dll] = IAT-BASE+len(block)
            block.extend(dll.encode('ascii')+b'.dll\0')
        if len(block) & 1:
            block.append(0)
        struct.pack_into('<I', block, ptr-IAT, IAT-BASE+len(block))
        block.extend(b'\0\0'+name.encode('ascii')+b'\0')
        struct.pack_into('<5I', block, start+20*i, 0,0,0,names[dll],ptr-BASE)
    assert len(block) < RAM-IAT
    return block, (IAT-BASE+start, 20*(len(imports)+1))


def reloc_block():
    pages = {}
    for offset in sorted(relocs):
        pages.setdefault(offset & ~4095, []).append(0x3000 | (offset & 4095))
    data = bytearray()
    for page, offsets in pages.items():
        if len(offsets) & 1:
            offsets.append(0)
        data.extend(struct.pack('<II%dH' % len(offsets), page, 8+2*len(offsets), *offsets))
    return data


def executable(resource_tree):
    for pos, name in branches:
        struct.pack_into('<i', code, pos, labels[name]-pos-4)
    assert len(code) < IAT-TEXT
    idata, directory = import_block()
    reloc = reloc_block()
    icons_at = align(ROM+len(rom), 4096)
    rsrc = resources.pack(resource_tree, icons_at-BASE)
    rbase = align(icons_at+len(rsrc), 4096)
    sections = [
        (b'.text', TEXT, code, IAT-TEXT, 0x60000020),
        (b'.idata', IAT, idata, RAM-IAT, 0xc0000040),
        (b'.bss', RAM, b'', ROM-RAM, 0xc0000080),
        (b'.rdata', ROM, rom, len(rom), 0x40000040),
        (b'.rsrc', icons_at, rsrc, len(rsrc), 0x40000040),
        (b'.reloc', rbase, reloc, len(reloc), 0x42000040),
    ]
    output = bytearray(HEADER_BYTES)
    output[:2] = b'MZ'
    struct.pack_into('<I', output, 60, 128)
    struct.pack_into('<4sHHIIIHH', output, 128, b'PE\0\0', 0x14c, len(sections), 0,0,0,224,0x102)
    opt = 152
    struct.pack_into('<HBB9I6H4I2H6I', output, opt, 0x10b, 1,0,
                     align(len(code),512), sum(align(len(x[2]),512) for x in sections[1:]),
                     ROM-RAM, TEXT-BASE+labels['entry'], TEXT-BASE, IAT-BASE,
                     BASE,4096,512, 6,0,0,0,6,0,0,align(rbase+len(reloc)-BASE,4096),
                     HEADER_BYTES,0,2,0x140, 1<<20,4096,1<<20,4096,0,16)
    for i, pair in [(1,directory), (2,(icons_at-BASE,len(rsrc))),
                    (5,(rbase-BASE,len(reloc))), (12,(IAT-BASE,len(imports)*8))]:
        struct.pack_into('<II', output, opt+96+i*8, *pair)
    for i, (name, addr, data, size, flags) in enumerate(sections):
        struct.pack_into('<8s6I2HI', output, opt+224+40*i, name, size, addr-BASE,
                         align(len(data),512), len(output) if data else 0,0,0,0,0,flags)
        output.extend(data)
        output.extend(bytes(-len(output) % 512))
    return output
