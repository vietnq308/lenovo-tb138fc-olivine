// SPDX-License-Identifier: BSD-2-Clause-Patent
// Entered at common_start after XNU has built both translation trees, MMU off.
.section .text.entry,"ax"
.global checkpoint
checkpoint:
  mov x0,x20
  mov x1,x22
  mov x2,x23
  mov x3,x24
  mov x4,x25
  mov x5,x30
  mrs x6,sctlr_el1
  mrs x7,CurrentEL
  add x9,x23,#0x964,lsl #12
  mov sp,x9
  bl inspect_tables
1: wfi
  b 1b
