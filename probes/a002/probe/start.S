// AArch64 Image, position independent. The only stack is inside this image.
.section .text.start,"ax"
.global _start
_start:
    b entry
    nop
    .quad 0x80000
    .quad image_size
    .quad 0xa
    .quad 0,0,0
    .ascii "ARM\x64"
    .long 0
entry:
    msr daifset, #0xf
    adr x1, stack_end
    mov sp, x1
    adr x1, _start
    bl inspect
.global delay
delay:
    mrs x1, cntfrq_el0
    mul x1,x1,x0
    mrs x2,cntvct_el0
1:  isb
    mrs x3,cntvct_el0
    sub x3,x3,x2
    cmp x3,x1
    b.lo 1b
.global reset
reset:
    movz x0,#9
    movk x0,#0x8400,lsl #16
    mov x1,xzr
    mov x2,xzr
    mov x3,xzr
    dsb sy
    smc #0
2:  wfi
    b 2b
.section .data.stack,"aw"
.balign 16
.space 16384
stack_end:
