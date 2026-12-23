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
  U dczid,isar0;
  __asm__ volatile("mrs %0,dczid_el0\n mrs %1,id_aa64isar0_el1":"=r"(dczid),"=r"(isar0));
  if ((dczid&31)!=4 || ((isar0>>20)&15)<2) {
    OStage("CPU BLOCK OR LSE");
    OWait(18);
    OReset();
  }
  if (!ok || tt0!=table || tcr!=0x226517251aULL) {
    OStage("XNU TABLE CHECK FAILED");
    OWait(14);
    OReset();
  }
  U mmfr;
  __asm__ volatile("mrs %0,id_aa64mmfr0_el1":"=r"(mmfr));
  U gran=(mmfr>>20)&15;
  if(gran!=1 && gran!=2) {
    OStage("NO 16K GRANULE");
    OWait(18);
    OReset();
  }
  // TTBR0 keeps the 4K identity map. TTBR1 uses 41-bit VA, 16K granule,
  // L1[0], L2[3..11] and nine L3 pages. Map exactly the owned window.
  U addr=pa+0xe00000;
  volatile U *root=(volatile U *)addr;
  for(unsigned i=0;i<11*2048;i++) root[i]=0;
  root[0]=(addr+0x4000)|3;
  for(unsigned j=0;j<9;j++)
    root[2048+3+j]=(addr+0x8000+0x4000*j)|3;
  for(unsigned i=0;i<16384;i++)
    root[4096+1025+i]=(pa+((U)i<<14))|0x603;
  __asm__ volatile("dsb sy":::"memory");
  OStage("10   XNU BEFORE MMU");
  return (U)root;
}
static inline int maps(U v,U p) {
  U par;
  __asm__ volatile("at s1e1r,%1\n isb\n mrs %0,par_el1":"=r"(par):"r"(v):"memory");
  return !(par&1) && (par&0xffffffffc000ULL)==(p&~16383ULL) && !((v^p)&16383);
}
static inline int missing(U v) {
  U par;
  __asm__ volatile("at s1e1r,%1\n isb\n mrs %0,par_el1":"=r"(par):"r"(v):"memory");
  return (par&1)!=0;
}
#define K 0xfffffe0007004000ULL
#define Q(o) (*(volatile const U *)(K+(o)))
#define W(o) (*(volatile const unsigned *)(K+(o)))
U verify_live(U maxmem,U args,U saved,U sp,U fp,U lr,U pc,U pa) {
  U sctlr,tt0,tt1,tcr,el,vbar,thread,daif;
  __asm__ volatile("mrs %0,sctlr_el1\n mrs %1,ttbr0_el1\n mrs %2,ttbr1_el1\n mrs %3,tcr_el1\n mrs %4,CurrentEL\n mrs %5,vbar_el1\n mrs %6,tpidr_el1\n mrs %7,daif"
    :"=r"(sctlr),"=r"(tt0),"=r"(tt1),"=r"(tcr),"=r"(el),"=r"(vbar),"=r"(thread),"=r"(daif));
  if (el!=4 || (sctlr&0x1005)!=0x1005 || tcr!=0x226517251aULL ||
      tt0!=pa+0xfd000 || tt1!=pa+0xe00000 || vbar!=pa+0x604000 ||
      pa<0xd0000000 || pa>0xd8000000 || (pa&0x1ffffff)!=0x1004000 ||
      pc!=K+0x600004 || lr!=K+0x3143a8 || sp!=K+0x964000-0x1f0 || fp!=sp+0x160 ||
      args!=K+0xfc4d8 || saved!=args || maxmem || !(daif&0x80) ||
      *(const volatile U *)(fp+8)!=lr) return 0x11;
  for (U i=0;i<0x2e0;i+=8)
    if (Q(0xfc4d8+i)!=Q(0xc94000+i)) return 0x12;
  if (Q(0xfc7b8)!=args || Q(0xfc4d8)!=0x20002 || Q(0xfc4e0)!=K ||
      Q(0xfc4e8)!=pa || Q(0xfc4f0)!=0x10000000) return 0x13;
  if (W(0x151240)!=1 || Q(0x151248)!=0x9c000000 || Q(0x1512d8)!=K+0xc98000 ||
      Q(0x1512e0)!=args || W(0x1512e8)!=968 || W(0x1511a8)!=1 ||
      Q(0x957680)!=0x17a00000 || W(0x92a518)!=19200000) return 0x14;
  if (W(0x11f5f0)!=1 || W(0x8d2128)!=0 || W(0xfc808)!=12 ||
      Q(0x901e28)!=pa+0x8d0170 || Q(0x901e30)!=K+0x8d0170 ||
      Q(0x8d0180)!=K+0x964000 || Q(0x8d0190)!=K+0x96c000) return 0x15;
  if (thread!=K+0x930188 || Q(0x8d01a0)!=thread || Q(0x930780)!=K+0x8d0170 ||
      Q(0x8ce0f8)!=thread+0x228 || Q(0x8d2130)==0) return 0x16;
  if (!maps(pc,pa+0x600004) || !maps(lr,pa+0x3143a8) || !maps(args,pa+0xfc4d8) ||
      !maps(thread,pa+0x930188) || !maps(sp,pa+0x964000-0x1f0)) return 0x17;
  if(!maps(K,pa) || !maps(K+0xfffffff,pa+0xfffffff) ||
     !missing(K-1) || !missing(K+0x10000000)) return 0x18;
  return 1;
}
void render(U code,U a,U b,U c,U midr) {
  int ok=code==1,fault=code==2;
  OBox(64,64,2432,1408,OBG);
  OText(280,144,10,"LENOVO    G001    /    XNU",OM);
  OBox(280,262,2000,5,OB);
  OText(284,332,15,fault?"XNU EXCEPTION":"XNU    16K MAP",OW);
  OText(284,500,12,ok?"16K HIGH MAP OK":fault?"ESR ELR FAR":"STATE CHECK FAILED",ok?OC:OW);
  OHex(2040,500,12,code,2,OC);
  OBox(248,656,2064,524,OB);
  OText(300,710,10,fault?"ESR":"ISAR1",OM);
  OHex(834,710,13,a,16,OW);
  OText(300,842,10,fault?"ELR":"ISAR2",OM);
  OHex(834,842,13,b,16,OW);
  OText(300,974,10,fault?"FAR":"TCR",OM);
  OHex(834,974,11,c,8,OW);
  OHex(1488,974,11,midr,8,OC);
  int pac1=(a&0xff0ULL) && (a&0xff000000ULL);
  int pac2=(b&0xf00ULL) && (b&0xf000ULL);
  if(ok) OText(400,1216,11,pac1||pac2?"PAC FIELDS PRESENT":"NO PAC PAIR",OC);
  else OText(400,1216,10,"STOPPED   /   AUTO RESTART",OM);
  __asm__ volatile("dsb sy":::"memory");
  for (unsigned i=0;i<24;i++) {
    OBox(280+i*80,1370,64,14,OC);
    __asm__ volatile("dsb sy":::"memory");
    OWait(1);
  }
  OReset();
}
