/* Separate single-step pass, never linked into the timing program. */
.text
.globl _step_call
.globl _step_end
_step_call:
    pushl %esi
    movl 12(%esp),%esi
    movl %esi,%ecx
    pushfl
    orl $0x100,(%esp)
    popfl
    call *8(%esp)
_step_end:
    popl %esi
    ret
