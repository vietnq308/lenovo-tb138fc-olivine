// SPDX-License-Identifier: BSD-2-Clause-Patent
// Userspace definitions for isolated XNU property and clock tests. No kernel load.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <mach/vm_types.h>
#include <pexpert/boot.h>
#include <pexpert/pexpert.h>
#include <pexpert/device_tree.h>
// In a userspace test there is no kernel late-read-only memory section.
#define SECURITY_READ_ONLY_LATE(decl) decl
#define kalloc_type(type,flags) calloc(1,sizeof(type))
#define kfree_type(type,ptr) free(ptr)
__attribute__((noreturn)) void panic(const char *,...);
vm_offset_t pe_arm_get_soc_base_phys(void);
void pe_identify_machine(boot_args *);
struct tbd_ops { void (*fiq)(void); void *get_dec, *set_dec; };
typedef struct tbd_ops *tbd_ops_t;
void kprintf(const char *,...);
vm_offset_t ml_io_map(vm_offset_t,vm_size_t);
void ml_init_timebase(void *,tbd_ops_t,vm_offset_t,uint32_t);
