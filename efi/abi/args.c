// SPDX-License-Identifier: BSD-2-Clause-Patent
// Simulator-only reader, compiled against Apple's struct boot_args. No drivers or OS.
#include <stdint.h>
#include <stddef.h>
#include "boot12377.h"
_Static_assert(sizeof(boot_args)==0x480,"ABI size");
_Static_assert(offsetof(boot_args,deviceTreeP)==0x60,"ADT pointer");
_Static_assert(offsetof(boot_args,CommandLine)==0x6c,"cmdline");
_Static_assert(offsetof(boot_args,bootFlags)==0x470,"flags");
_Static_assert(offsetof(boot_args,memSizeActual)==0x478,"memory");
static uint64_t le(const uint8_t*p) {
 uint64_t n=0;for(int i=7;i>=0;i--)n=n*256+p[i];return n;
}
__attribute__((section(".text.start"))) unsigned inspect(const boot_args *a){
 if(a->Revision!=2 || a->Version!=2 || a->memSize!=0x10000000 || a->memSizeActual!=a->memSize || a->bootFlags) return 11;
 if(a->physBase<0xd0000000 || a->physBase>0xd8000000 || a->virtBase!=0xfffffe0007004000ULL) return 12;
 if(a->Video.v_baseAddr!=0x9c000000 || a->Video.v_width!=2560 || a->Video.v_height!=1536 || a->Video.v_depth!=32 || a->Video.v_rowBytes!=10240) return 13;
 if(a->CommandLine[0]!='-' || a->CommandLine[1]!='v' || a->CommandLine[2]) return 14;
 uint64_t off=(uint64_t)a->deviceTreeP-a->virtBase;
 if(a->deviceTreeLength!=TREE_LENGTH || off<0x8000 || off>0x10000000-TREE_LENGTH || (off&0x3fff) ||
    a->topOfKernelData<a->physBase+off+TREE_LENGTH || a->topOfKernelData>a->physBase+0x10000000) return 15;
 const uint8_t *tree=(const uint8_t*)(a->physBase+off);
 if(le(tree+MEMBASE)!=0xd0000000 || le(tree+WINDOW)!=0x10000000 || le(tree+MEMLEN)!=0x18000000) return 16;
 if(le(tree+GIC_RANGE+8)+le(tree+GIC_REG)!=0x17a00000 || le(tree+GIC_RANGE+8)+le(tree+GIC_REG+16)!=0x17a60000) return 17;
 unsigned v=0; for(unsigned i=0;i<256;i++) v|=tree[SEED+i];
 if(!v)return 18;
 return 0;
}
