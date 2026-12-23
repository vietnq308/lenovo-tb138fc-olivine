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
U prepare_root(U boot,U va,U pa,U span,U table,U lr,U sctlr,U el) {
  const volatile U *args=(const volatile U *)boot;
  int ok=el==4 && !(sctlr&1) && lr==0xfffffe0007317cc4ULL &&
    va==0xfffffe0007004000ULL && pa>=0xd0000000 && pa<=0xd8000000 &&
    (pa&0x1ffffff)==0x1004000 && table==pa+0xfd000 && span==0x10000000 &&
    boot==pa+0xc94000 && !(boot&0x3fff) &&
    args[0]==0x20002 && args[1]==va && args[2]==pa && args[3]==span &&
    args[5]==0x9c000000 && args[7]==10240 && args[8]==2560 && args[9]==1536 &&
    args[0x2d8/8]==span && map_ok(table,pa,pa,0) && map_ok(table,va,pa,1);
  U tt0,tcr;
  __asm__ volatile("mrs %0,ttbr0_el1\n mrs %1,tcr_el1":"=r"(tt0),"=r"(tcr));
  if (!ok || tt0!=table || tcr!=0x22a517251aULL) {
    OStage("XNU TABLE CHECK FAILED");
    OWait(14);
    OReset();
  }
  // New 4 KiB root inside the allocated 256 MiB window, beyond all loaded segments.
  volatile U *root=(volatile U *)(pa+0xf00000);
  for(unsigned i=0;i<512;i++) root[i]=0;
  root[0]=(table+0x1000)|3;
  OStage("10   XNU BEFORE MMU");
  return (U)root;
}
static inline int maps(U v,U p) {
  U par;
  __asm__ volatile("at s1e1r,%1\n isb\n mrs %0,par_el1":"=r"(par):"r"(v):"memory");
  return !(par&1) && (par&0xfffffffff000ULL)==(p&~4095ULL) && !((v^p)&4095);
}
U verify_live(U dst,U src,U size,U sp,U fp,U lr,U pc,U pa) {
  const U va=0xfffffe0007004000ULL;
  U sctlr,tt0,tt1,tcr,el,vbar;
  __asm__ volatile("mrs %0,sctlr_el1\n mrs %1,ttbr0_el1\n mrs %2,ttbr1_el1\n mrs %3,tcr_el1\n mrs %4,CurrentEL\n mrs %5,vbar_el1"
    :"=r"(sctlr),"=r"(tt0),"=r"(tt1),"=r"(tcr),"=r"(el),"=r"(vbar));
  if (el!=4 || (sctlr&0x1005)!=0x1005 || tcr!=0x22a517251aULL ||
      tt0!=pa+0xfd000 || tt1!=pa+0xf00000 || vbar!=pa+0x318000 ||
      pa<0xd0000000 || pa>0xd8000000 || (pa&0x1ffffff)!=0x1004000 ||
      pc!=va+0x314004 || lr!=va+0x313cc4 || sp!=va+0x964000-128 || fp!=sp+112 ||
      src!=va+0xc94000 || dst!=va+0xfc4d8 || size!=0x2e0) return 0;
  const volatile U *args=(const volatile U *)src;
  if (args[0]!=0x20002 || args[1]!=va || args[2]!=pa || args[3]!=0x10000000 ||
      args[5]!=0x9c000000 || args[0x2d8/8]!=0x10000000 ||
      *(const volatile U *)(fp+8)!=lr ||
      *(const volatile U *)(va+0x11f108)!=0 ||
      *(const volatile unsigned char *)(va+0xfc4d0)!=0) return 0;
  return maps(pc,pa+0x314004) && maps(lr,pa+0x313cc4) && maps(src,pa+0xc94000)
      && maps(sp,pa+0x964000-128) && maps(pa+0x314004,pa+0x314004);
}
void render(U state,U a,U b,U c) {
  int ok=state==1, fault=state==2;
  OBox(112,90,2336,1356,OBG);
  OText(184,150,9,"LENOVO TB138FC    /    XNU 7195",OM);
  OText(2050,150,10,"E001",OC);
  OBox(184,280,2192,4,OB);
  OText(184,370,16,fault?"XNU EXCEPTION":"XNU ARM INIT",OW);
  OText(184,579,12,ok?"MMU ON / ENTRY OK":fault?"CHECK ESR AND ELR":"ENTRY CHECK FAILED",ok?OC:OW);
  OBox(184,755,2192,334,OB);
  OText(250,822,8,fault?"ESR":"SCTLR",OM);
  OText(925,822,8,fault?"ELR":"ARGS VA",OM);
  OText(1610,822,8,fault?"FAR":"PHYS BASE",OM);
  OHex(250,946,9,a,8,OW);
  OHex(925,946,9,b,8,OW);
  OHex(1610,946,9,c,8,OW);
  OText(184,1190,8,"STOPPED    /    MMU NOW OFF",OM);
  OText(184,1340,7,"AUTOMATIC RESTART",OM);
  __asm__ volatile("dsb sy":::"memory");
  for (unsigned i=0;i<14;i++) {
    OBox(1180+i*80,1344,64,18,OC);
    __asm__ volatile("dsb sy":::"memory");
    OWait(1);
  }
  OReset();
}
