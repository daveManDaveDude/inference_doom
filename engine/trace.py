# SPDX-License-Identifier: GPL-2.0-or-later
"""Native geometric queries for walls, line of sight, use and shooting."""
from .layout import *


class Hit:
    distance, line, near, far, u, size = range(0,24,4)


hits = var('hits', MAXLINES*Hit.size+4)
ox,oy,rx,ry,limit,hitend = (var() for _ in range(6))


def from_player():
    mov(a,px); mov(ox,a); mov(a,py); mov(oy,a)


def straight():
    from_player()
    mov(a,cs); mov(rx,a); mov(a,sn); mov(ry,a)


def emit():
    # Point (xmm0,xmm1) -> sector pointer eax. Leaf addresses are in RAM.
    fn('point')
    mov(a,bsp)
    mark('node')
    fm(2,1); fsub(2,m(a,Node.y)); fmul(2,m(a,Node.dx))
    fm(3,0); fsub(3,m(a,Node.x)); fmul(3,m(a,Node.dy))
    fcmp(2,3); mov(d,m(a,Node.right)); cmov('ae',d,m(a,Node.left))
    mov(a,d); cmp(a,VA(ROM)); j('ae','node')
    ret()

    # Intersect the half-open segments with O + t*R. Testing both endpoints
    # identically avoids cracks at shared vertices. Sort by positive depth.
    fn('trace')
    push(b,bp,si,di)
    mov(si,lines.p); mov(di,hits.p)
    fm(4,ox); fm(5,oy); fm(6,rx); fm(7,ry)
    mark('line')
    fm(0,m(si,L.x)); fsub(0,4)
    fm(1,m(si,L.y)); fsub(1,5)
    fm(2,1); fmul(2,6); fm(3,0); fmul(3,7); fsub(2,3)
    fm(3,m(si,L.y2)); fsub(3,5); fmul(3,6)
    # Reload relative y only on an intersection.
    fm(1,m(si,L.x2)); fsub(1,4); fmul(1,7); fsub(3,1)
    fcmp(2,0.); j('b','reverse')
    fcmp(3,0.); j('ae','next')
    mov(b,m(si,L.front)); mov(bp,m(si,L.back)); jmp('intersect')
    mark('reverse')
    fcmp(3,0.); j('b','next')
    mov(b,m(si,L.back)); test(b,b); j('z','next')
    mov(bp,m(si,L.front))
    mark('intersect')
    fm(1,m(si,L.y)); fsub(1,5); fmul(1,m(si,L.dx))
    fmul(0,m(si,L.dy)); fsub(1,0)
    fsub(2,3); fdiv(1,2)
    fcmp(1,0.00001); j('be','next')
    fcmp(1,limit); j('a','next')
    test(bp,bp); j('z','other')
    mov(bp,m(bp,Side.sector))
    mark('other')
    # Fraction along the directed sidedef, measured in map units.
    fdiv(3,2); fmul(3,-1.)
    cmp(b,m(si,L.front)); j('ne','back')
    fm(0,1.); fsub(0,3); fm(3,0)
    mark('back')
    fmul(3,m(si,L.length)); ftoi(d,3); add(d,m(b,Side.xoff))
    mov(c,di); add(di,Hit.size)
    mark('insert')
    cmp(c,hits.p); j('e','store')
    fcmp(1,m(c,-Hit.size)); j('ae','store')
    for off in range(0,Hit.size,4):
        mov(a,m(c,off-Hit.size)); mov(m(c,off),a)
    sub(c,Hit.size); jmp('insert')
    mark('store')
    fm(m(c,Hit.distance),1); mov(m(c,Hit.line),si)
    mov(m(c,Hit.near),b); mov(m(c,Hit.far),bp); mov(m(c,Hit.u),d)
    mark('next')
    add(si,L.size); cmp(si,line_end); j('b','line')
    mov(hitend,di); mov(m(di),0)
    pop(di,si,bp,b); ret()

    # Trace a 3D segment. Target in xmm0..2, start in ox,oy,xmm3.
    # eax = 1 if clear, otherwise zero. edx = blocking line, xmm0 = fraction.
    start_z,delta = var(),var()
    fn('sight')
    fsub(0,ox); fsub(1,oy); fsub(2,3)
    fm(rx,0); fm(ry,1); fm(start_z,3); fm(delta,2)
    mov(limit,1.); call('trace')
    mov(c,hits.p)
    mark('check')
    cmp(c,hitend); j('ae','clear')
    fm(0,m(c)); mov(d,m(c,Hit.far)); test(d,d); j('z','blocked')
    fm(1,0); fmul(1,delta); fadd(1,start_z)
    for i in range(2):
        if i:
            mov(d,m(c,Hit.near)); mov(d,m(d,Side.sector))
        itof(2,m(d,S.floor)); fcmp(1,2); j('be','blocked')
        itof(2,m(d,S.ceil)); fcmp(1,2); j('ae','blocked')
    add(c,Hit.size); jmp('check')
    mark('blocked')
    mov(d,m(c,Hit.line)); xor(a,a); ret()
    mark('clear')
    mov(a,1); xor(d,d); fm(0,1.); ret()
