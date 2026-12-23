// SPDX-License-Identifier: BSD-2-Clause-Patent
#include "screen.h"
typedef unsigned long long U;
static int map_ok(U tables,U va,U pa,unsigned root) {
  const volatile U *l1=(const volatile U *)(tables+4096*root);
  U leaf=tables+4096*(2+root);
  const volatile U *l2=(const volatile U *)leaf;
  U l1i=(va>>30)&511;
  U l2i=(va>>21)&511;
  if(l2i>384) return 0;
  for (U i=0;i<512;i++) {
    U expected=0;
    if(i>=l2i && i<l2i+128) expected=((pa&~0x1fffffULL)+((i-l2i)<<21))|0x601;
    if (l1[i]!=(i==l1i?(leaf|3):0) || l2[i]!=expected) return 0;
  }
  return 1;
}
void inspect_tables(U boot,U va,U pa,U span,U table,U lr,U sctlr,U el) {
  const volatile U *args=(const volatile U *)boot;
  int ok=el==4 && !(sctlr&1) && lr==0xfffffe0007317cc4ULL &&
    va==0xfffffe0007004000ULL && pa>=0xd0000000 && pa<=0xd8000000 &&
    (pa&0x1ffffff)==0x1004000 && table==pa+0xfd000 && span==0x10000000 &&
    boot>pa && boot<pa+span-0x2e0 && !(boot&0x3fff) &&
    args[0]==0x20002 && args[1]==va && args[2]==pa && args[3]==span &&
    args[5]==0x9c000000 && args[7]==10240 && args[8]==2560 && args[9]==1536 &&
    args[0x2d8/8]==span && map_ok(table,pa,pa,0) && map_ok(table,va,pa,1);
  OBox(112,90,2336,1356,OBG);
  OText(184,150,9,"LENOVO TB138FC    /    DARWINBOOT",OM);
  OText(2050,150,10,"D001",OC);
  OBox(184,280,2192,4,OB);
  OText(184,370,17,"XNU 7195.81.3",OW);
  OText(184,579,12,ok?"XNU TABLES OK":"XNU TABLE CHECK FAILED",ok?OC:OW);
  OBox(184,755,2192,334,OB);
  OText(250,822,8,"BOOT ARGS",OM);
  OText(925,822,8,"PHYS BASE",OM);
  OText(1610,822,8,"L1 TABLE",OM);
  OHex(250,946,9,boot,8,OW);
  OHex(925,946,9,pa,8,OW);
  OHex(1610,946,9,table,8,OW);
  OText(184,1190,8,"STOP BEFORE MMU    /    ARM64",OM);
  OText(184,1340,7,"AUTOMATIC RESTART",OM);
  __asm__ volatile("dsb sy":::"memory");
  for (unsigned i=0;i<14;i++) {
    OBox(1180+i*80,1344,64,18,OC);
    __asm__ volatile("dsb sy":::"memory");
    OWait(1);
  }
  OReset();
}
