# SPDX-License-Identifier: GPL-2.0-or-later
"""Optional file input/output on the same executable. No fabricated world states."""
from .windows import kernel
from .layout import *
from .audio import samples

fields = dict(tic=tic,level=level,skill=skill,x=px,y=py,feet=feet,angle=angle,hp=hp,armor=armor,
              keys=keys,weapon=weapon,weapons=weapons,bullets=ammo,shells=ammo+4,rockets=ammo+8,
              kills=kills,items=items,secrets=secrets,total_k=total_k,total_i=total_i,total_s=total_s,
              mode=mode,menu=menu,map=map_on,shots=shotcount,damage=hurt,bonus=bonus,
              boss=boss,nextmap=nextmap,paused=paused,selected=selected,choice=choice)
CAPTURE, LOG, SAMPLE = 0x80000000,0x40000000,0x20000000


def emit():
    source,dest,count,cmd,packet = var(),var(),var(),var(size=12),var(size=4*len(fields))

    def read(n):
        mov(b,n); call('read_packet')

    def write(addr,n):
        kernel('WriteFile',dest,addr,n,count.p,0); test(a,a); j('z','fail')
        cmp(count,n); j('ne','fail')

    fn('read_packet')
    # A byte-stream pipe may split a command across writes. A clean pipe
    # close is EOF, but a partial final command is rejected by the caller.
    xor(si,si)
    mark('more')
    mov(di,cmd.p); add(di,si)
    kernel('ReadFile',source,di,b,count.p,0); test(a,a); j('nz','part')
    cmp(replay,2); j('ne','error')
    kernel('GetLastError'); cmp(a,109); j('e','eof')  # ERROR_BROKEN_PIPE
    mark('error')
    kernel('ExitProcess',2)
    mark('part')
    mov(a,count); test(a,a); j('z','eof')
    add(si,a); sub(b,a); j('nz','more')
    mark('eof')
    mov(count,si); ret()

    fn('stream')
    kernel('GetStdHandle',-10); mov(source,a)
    kernel('GetStdHandle',-11); mov(dest,a)
    mov(replay,2); tail('read_commands')
    fn('playback')
    mov(replay,1)
    kernel('CreateFileA',string('controls.bin'),0x80000000,1,0,3,128,0)
    mov(source,a)
    fn('read_commands')
    read(12); cmp(count,12); j('ne','fail')
    cmp(cmd,0x4f4d4449); j('ne','fail')
    mov(a,cmd+4); cmp(a,1); j('b','fail'); cmp(a,9); j('a','fail'); mov(level,a)
    mov(a,cmd+8); one_of(a,SKILLS,'valid'); jmp('fail')
    mark('valid')
    mov(skill,a); call('new_game')
    cmp(replay,2); j('e','tick')
    kernel('CreateFileA',string('capture.bin'),0x40000000,0,0,2,128,0)
    cmp(a,-1); j('e','fail'); mov(dest,a)
    mark('tick')
    read(8); cmp(count,0); j('e','end'); cmp(count,8); j('ne','fail')
    cmp(cmd,-1); j('e','end')
    mov(a,cmd); band(a,0x1fffffff); mov(buttons,a)
    mov(a,cmd+4); mov(turn,a)
    call('tick')
    test(cmd,LOG); j('z','sound')
    for i,src in enumerate(fields.values()):
        mov(a,src); mov(packet+i*4,a)
    write(packet.p,4*len(fields))
    mark('sound')
    mov(a,samples.p); call('mix')
    test(cmd,SAMPLE); j('z','capture')
    cmp(replay,2); j('e','world')
    write(samples.p,630); jmp('capture')
    mark('world')
    # Stream telemetry, restricted to plain numbers. No native pointers.
    telemetry = var(size=32 + 16*MAXSECS + 24*MAXTHINGS)
    mov(di,telemetry.p)
    for src in [vx,vy,cooldown,gunoffset,god,waittime]:
        mov(a,src); raw(0xab)
    for start,end,stride in [(sectors,sec_end,S.size),(things,thing_end,T.size)]:
        mov(a,end); sub(a,start.p); xor(d,d); mov(c,stride); div(c); raw(0xab)
    for start,end,stride,offsets in [
            (sectors,sec_end,S.size,[S.floor,S.ceil,S.motion,S.target]),
            (things,thing_end,T.size,[T.x,T.y,T.z,T.hp,T.flags,T.kind])]:
        loop = unique()
        mov(si,start.p)
        mark(loop)
        for off in offsets:
            mov(a,m(si,off)); raw(0xab)
        add(si,stride); cmp(si,end); j('b',loop)
    sub(di,telemetry.p); write(telemetry.p,di)
    mark('capture')
    test(cmd,CAPTURE); j('z','tick')
    call('render')
    write(bgra.p,4*W*H); jmp('tick')
    mark('end')
    kernel('CloseHandle',source); kernel('CloseHandle',dest); kernel('ExitProcess',0)
    mark('fail')
    kernel('ExitProcess',2)
