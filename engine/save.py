# SPDX-License-Identifier: GPL-2.0-or-later
"""Pointer-free quicksaves. Keep an instant RAM copy and a portable input history."""
from .layout import *
from .windows import kernel

MAGIC = 0x31534449  # IDS1
MAX_TICS = 131072
HEADER = 16 + inventory_size + MAXLINES
BYTES = HEADER + 12*MAX_TICS
tape = var('history',BYTES)
cache = var('saved_history',BYTES)
length, pos, count, handle = (var() for _ in range(4))


def emit():
    path = string('inference-doom.sav')
    temp = string('inference-doom.sav.tmp')
    fn('begin_history')
    mov(tape,MAGIC); mov(a,level); mov(tape+8,a)
    # The original slot held the skill alone. Its high bytes store the map trail.
    mov(a,completed); shl(a,8); bor(a,skill); mov(tape+12,a)
    mov(si,hp.p); mov(di,tape.p+16); mov(c,inventory_size//4); copy32()
    mov(c,MAXLINES//4); xor(a,a); fill32(); ret()

    fn('record')
    mov(a,tic); cmp(a,MAX_TICS); j('ae','done')
    mul(a,12)
    for off,src in [(0,buttons),(4,pressed),(8,turn)]:
        mov(c,src); mov(at(tape,a,1,HEADER+off),c)
    mark('done')
    ret()

    fn('save')
    mov(si,state_start.p); mov(di,save_slot.p); mov(c,state_size//4); copy32()
    mov(saved,1); mov(a,tic); cmp(a,MAX_TICS); j('a','memory')
    mul(a,12); add(a,HEADER); mov(tape+4,a); mov(length,a)
    mov(si,lines.p); mov(di,tape.p+16+inventory_size)
    mark('exploration')
    mov(a,m(si,L.seen)); byte(m(di),a); inc(di); add(si,L.size); cmp(si,line_end); j('b','exploration')
    mov(si,tape.p); mov(di,cache.p); mov(c,length); shr(c,2); copy32()
    kernel('CreateFileA',temp,0x40000000,0,0,2,128,0)
    cmp(a,-1); j('e','memory'); mov(handle,a)
    kernel('WriteFile',handle,cache.p,length,count.p,0); mov(b,a)
    kernel('CloseHandle',handle)
    test(b,b); j('z','memory')
    mov(a,count); cmp(a,length); j('ne','memory')
    kernel('MoveFileExA',temp,path,9); test(a,a); j('z','memory')
    notify('Game saved'); ret()
    mark('memory')
    notify('Saved for this session only'); ret()

    fn('load')
    cmp(saved,0); j('e','disk')
    mov(si,save_slot.p); mov(di,state_start.p); mov(c,state_size//4); copy32()
    cmp(tic,MAX_TICS); j('a','loaded')
    call('restore_history'); jmp('loaded')
    mark('disk')
    kernel('CreateFileA',path,0x80000000,1,0,3,128,0)
    cmp(a,-1); j('e','missing'); mov(handle,a)
    kernel('ReadFile',handle,cache.p,BYTES,count.p,0); mov(b,a)
    kernel('CloseHandle',handle)
    test(b,b); j('z','bad')
    cmp(count,HEADER); j('b','bad')
    cmp(cache,MAGIC); j('ne','bad')
    mov(a,count); cmp(a,cache+4); j('ne','bad')
    sub(a,HEADER); xor(d,d); mov(c,12); div(c); test(d,d); j('nz','bad')
    mov(a,cache+8); dec(a); cmp(a,9); j('ae','bad')
    u8(a,cache+12); one_of(a,SKILLS,'inventory'); jmp('bad')
    mark('inventory')
    # No addresses from disk. Only bounded scalar values and tic commands.
    for i,cap in enumerate([200,200,2,126,6,1,400,100,100,600,400,100,100,600,1]):
        cmp(cache+16+i*4,cap); j('a','bad')
    cmp(cache+16,0); j('e','bad')
    cmp(cache+32,0); j('e','bad')
    mov(a,cache+8); mov(level,a); u8(a,cache+12); mov(skill,a)
    mov(a,cache+12); shr(a,8); band(a,511); mov(completed,a)
    mov(si,cache.p+16); mov(di,hp.p); mov(c,inventory_size//4); copy32()
    call('load_level'); call('restore_history')
    push(buttons,pressed,turn,muted); mov(muted,1); mov(pos,HEADER)
    mark('replay')
    mov(a,pos); cmp(a,tape+4); j('ae','restore')
    cmp(hp,0); j('le','restore'); cmp(mode,0); j('ne','restore')
    for off,dst in [(0,buttons),(4,pressed),(8,turn)]:
        mov(c,at(tape,a,1,off)); mov(dst,c)
    call('simulate'); add(pos,12); jmp('replay')
    mark('restore')
    for dst in [muted,turn,pressed,buttons]:
        pop(a); mov(dst,a)
    mov(si,lines.p); mov(di,tape.p+16+inventory_size)
    mark('exploration')
    u8(a,m(di)); band(a,1); mov(m(si,L.seen),a)
    inc(di); add(si,L.size); cmp(si,line_end); j('b','exploration')
    mov(si,state_start.p); mov(di,save_slot.p); mov(c,state_size//4); copy32()
    mov(saved,1)
    mark('loaded')
    notify('Game loaded'); ret()
    mark('bad')
    notify('Invalid save file'); ret()
    mark('missing')
    notify('No quicksave yet'); ret()

    fn('restore_history')
    mov(si,cache.p); mov(di,tape.p); mov(c,cache+4); shr(c,2); copy32(); ret()
