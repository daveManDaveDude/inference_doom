# SPDX-License-Identifier: GPL-2.0-or-later
"""Player-centred automap, with mapped lines recorded by the world renderer."""
from .layout import *


def emit():
    scales = table(*(1./(1<<i) for i in range(6)))
    fn('automap')
    mov(di,pixels.p); xor(a,a); mov(c,W*VIEW//4); fill32()
    mov(a,zoom); fm(7,at(scales,a))
    mov(si,lines.p)
    mark('line')
    test(m(si,L.flags),128); j('nz','next')
    mov(b,96); cmp(m(si,L.seen),0); j('ne','seen')
    cmp(reveal,0); j('e','next'); jmp('draw')
    mark('seen')
    mov(b,176); cmp(m(si,L.back),0); j('e','draw')
    test(m(si,L.flags),32); j('nz','draw')
    mov(b,231); cmp(m(si,L.trigger),USE); j('e','draw')
    mov(a,m(si,L.front)); mov(a,m(a,Side.sector))
    mov(d,m(si,L.back)); mov(d,m(d,Side.sector))
    mov(b,64); mov(c,m(a,S.floor)); cmp(c,m(d,S.floor)); j('ne','draw')
    mov(b,231); mov(c,m(a,S.ceil)); cmp(c,m(d,S.ceil)); j('e','next')
    mark('draw')
    fm(0,m(si,L.x)); fsub(0,px); fmul(0,7); fadd(0,160.)
    fm(1,py); fsub(1,m(si,L.y)); fmul(1,7); fadd(1,84.)
    fm(2,m(si,L.dx)); fmul(2,7); fm(3,m(si,L.dy)); fmul(3,7); fmul(3,-1.)
    call('segment')
    mark('next')
    add(si,L.size); cmp(si,line_end); j('b','line')
    mov(b,4)
    for x1,y1,x2,y2 in [(-9.,0.,12.,0.),(12.,0.,4.,6.),(12.,0.,4.,-6.),(-9.,0.,-12.,4.),(-9.,0.,-12.,-4.)]:
        for offset,x,y in [(0,x1,y1),(2,x2-x1,y2-y1)]:
            fm(offset,cs); fmul(offset,x); fm(4,sn); fmul(4,y); fsub(offset,4)
            fm(offset+1,sn); fmul(offset+1,-x); fm(4,cs); fmul(4,y); fsub(offset+1,4)
        fadd(0,160.); fadd(1,84.); call('segment')
    ret()

    fn('segment')
    fm(4,2); fmul(4,2); fm(5,3); fmul(5,3); fadd(4,5); sqrt(4,4); ftoi(c,4); inc(c)
    itof(4,c); fdiv(2,4); fdiv(3,4); inc(c)
    mark('pixel')
    nearest(a,0); cmp(a,W); j('ae','skip')
    nearest(d,1); cmp(d,VIEW); j('ae','skip')
    mul(d,W); add(a,d); byte(at(pixels,a,1),b)
    mark('skip')
    fadd(0,2); fadd(1,3); dec(c); j('nz','pixel')
    ret()
