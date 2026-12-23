/* Only this separate benchmark is assembled. The original code under
 * test is included verbatim from a verified local Windows PE. */
.section .gtab,"dr"
.globl _arena
_arena:
.incbin "../DOOM.exe",0,0x400
.section .gtext,"xr"
.globl _original
.globl _engine_sound
#ifdef REPLAY
.globl _newgame
.globl _tick
.globl _mix
_newgame:
.incbin "../DOOM.exe",0x400,0x405
_tick:
.incbin "../DOOM.exe",0x805,0xece
#else
.space 0x12d3
#endif
_original:
.incbin "../DOOM.exe",0x16d3,0x1a6
#ifdef REPLAY
.incbin "../DOOM.exe",0x1879,0x8a7
/* The observer is solely in the replay harness's copy of the caller.
 * Its 5-byte call occupies the same space as actor_tick's normal call.
 * There is no recording instrumentation anywhere in the timed build. */
call _observe
.incbin "../DOOM.exe",0x2125,0x4d0
#else
.space 0x31f5-0x2479
#endif
_engine_sound:
.incbin "../DOOM.exe",0x25f5,0x2c
#ifdef REPLAY
_mix:
.incbin "../DOOM.exe",0x2621,0x1b1f
#endif

.section .gwork,"bw"
.space 0x500000
.section .gdata,"dr"
#ifdef REPLAY
.incbin "../DOOM.exe",0x4a00,8541184
#else
/* Only data actually dereferenced by the isolated routines. */
.incbin "../DOOM.exe",0x4a00,0x214
.org 0x57d00
.incbin "../DOOM.exe",0x4a00+0x57d00,4
.org 0x585bc
.incbin "../DOOM.exe",0x4a00+0x585bc,4
.org 0x9ef44
.incbin "../DOOM.exe",0x4a00+0x9ef44,4
#endif

.text
.globl _call_one
_call_one:
    pushl %esi
    movl 12(%esp),%esi
    call *8(%esp)
    popl %esi
    ret
#ifdef REPLAY
.globl _observe
_observe:
    pushal
    pushl %esi
    call _log_pickup
    addl $4,%esp
    popal
    ret
.globl _take_turn
_take_turn:
    pushal
    call _tick
    popal
    ret
.globl _start_level
_start_level:
    pushal
    cld
    call _newgame
    popal
    ret
.globl _audio_frame
_audio_frame:
    pushal
    movl $_arena+0x171000,%eax
    call _mix
    popal
    ret
.globl _picture
_picture:
    pushal
    call _newgame+0x2fa9
    popal
    ret
#endif

/* Read-only space in the harness for the combined PE base relocation list. */
.section .gfix,"dr"
#ifdef REPLAY
.space 0x22000
#else
.space 0x8000
#endif
