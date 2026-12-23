// SPDX-License-Identifier: BSD-2-Clause-Patent
// Entered after the original set_mmu_ttb. Both SP values are kernel VAs.
.section .text.entry,"ax"
.global prepare, checkpoint, low, fault, vectors, before_wait
prepare:
  b setup
checkpoint:
  b arrived
setup:
  adr x9,vectors
  msr vbar_el1,x9
  isb
  mov x26,sp
  mov x27,x30
  add x9,x23,#0xf20,lsl #12
  mov sp,x9
  mov x0,x20
  mov x1,x22
  mov x2,x23
  mov x3,x24
  mov x4,x25
  mov x5,x30
  mrs x6,sctlr_el1
  mrs x7,CurrentEL
  bl prepare_root
  mov sp,x26
  mov x30,x27
  dsb sy
  b resume
// Entered in high VA space after the first nine instructions of arm_vm_init.
arrived:
  // x0=maxmem, x1=BootArgs, x28=BootArgs
  mov x2,x28
  mov x3,sp
  mov x4,x29
  mov x5,x30
  adr x6,checkpoint
  mov x7,x23
  bl verify_live
  // Hold diagnostic data in registers until the physical-address renderer takes over.
  mrs x1,id_aa64isar1_el1
  mrs x2,id_aa64mmfr0_el1
  mrs x3,cntfrq_el0
  mrs x4,midr_el1
  adr x9,low
  sub x9,x9,x22
  add x9,x9,x23
  br x9
// Always reached through the identity mapping.
fault:
  msr daifset,#15
  mov x0,#2
  mrs x1,esr_el1
  mrs x2,elr_el1
  mrs x3,far_el1
  mov x4,xzr
low:
  msr daifset,#15
  dsb sy
  mrs x9,sctlr_el1
  bic x9,x9,#1
  bic x9,x9,#4
  bic x9,x9,#0x1000
  msr sctlr_el1,x9
  isb
  tlbi vmalle1
  ic iallu
  dsb sy
  isb
  // Derive a fresh physical stack from PC, independent of the kernel registers.
  adr x9,prepare
  sub x9,x9,#0x600,lsl #12
  add x9,x9,#0xf40,lsl #12
  mov sp,x9
  b render
.section .vectors,"ax"
.balign 2048
vectors:
.rept 16
 b fault
 .space 124
.endr
