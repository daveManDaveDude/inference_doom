/* Verification harness only. Check the seven non-stack general registers.
   The return and outer save frame also require a balanced stack. */
.text
.globl _verify_call
_verify_call:
    pushal
    movl 40(%esp),%esi
    movl $0xfedcba98,%eax
    movl $0x76543210,%ebx
    movl $0x9898edcb,%ecx
    movl $0x01234567,%edx
    movl $0x55aa55aa,%edi
    movl $0xaa55aa55,%ebp
    call *36(%esp)
    cmpl 40(%esp),%esi
    jne 1f
    cmpl $0xfedcba98,%eax
    jne 1f
    cmpl $0x76543210,%ebx
    jne 1f
    cmpl $0x9898edcb,%ecx
    jne 1f
    cmpl $0x01234567,%edx
    jne 1f
    cmpl $0x55aa55aa,%edi
    jne 1f
    cmpl $0xaa55aa55,%ebp
    jne 1f
    movl $1,28(%esp)
    popal
    ret
1:
    movl $0,28(%esp)
    popal
    ret
