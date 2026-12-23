// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef OLI_SCREEN_H
#define OLI_SCREEN_H
typedef unsigned int OPIX;
typedef unsigned long long OWORD;
#define OFB ((volatile OPIX *)0x9C000000ULL)
#define OBG 0xff0b1422U
#define OW 0xfff0f6ffU
#define OM 0xff8fa9c4U
#define OC 0xff41e4ccU
#define OB 0xff162941U
static void OBox(OPIX x,OPIX y,OPIX w,OPIX h,OPIX c) {
  if(x>=2560 || y>=1536 || w>2560-x || h>1536-y) return;
  for(OPIX j=y;j<y+h;j++) for(OPIX i=x;i<x+w;i++) OFB[j*2560+i]=c;
}
static void OText(OPIX x,OPIX y,OPIX z,const char *s, OPIX c) {
  static const unsigned char glyphs[][7]={
   {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{30,1,1,14,1,1,30},
   {2,6,10,18,31,2,2},{31,16,16,30,1,1,30},{14,16,16,30,17,17,14},{31,1,2,4,8,8,8},
   {14,17,17,14,17,17,14},{14,17,17,15,1,1,14},
   {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{15,16,16,16,16,16,15},
   {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
   {15,16,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
   {7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
   {17,27,21,21,17,17,17},{17,25,25,21,19,19,17},{14,17,17,17,17,17,14},
   {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
   {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
   {17,17,17,17,17,10,4},{17,17,17,21,21,21,10},{17,17,10,4,10,17,17},
   {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},{1,2,2,4,8,8,16},{0,0,0,31,0,0,0},{0,0,0,0,0,0,4}
  };
  for(;*s;s++,x+=z*6) {
    char a=*s;
    int ix=a>='0'&&a<='9'?a-'0':a>='A'&&a<='Z'?a-'A'+10:a=='/'?36:a=='-'?37:a=='.'?38:-1;
    if(ix<0)continue;
    for(OPIX r=0;r<7;r++)for(OPIX k=0;k<5;k++)
      if(glyphs[ix][r]&(16U>>k))OBox(x+k*z,y+r*z,z,z,c);
  }
}
static inline void OHex(OPIX x,OPIX y,OPIX z,OWORD value,OPIX count,OPIX color) {
  char b[17];if(count>16)return;
  for(OPIX i=0;i<count;i++)b[count-1-i]="0123456789ABCDEF"[(value>>(4*i))&15U];
  b[count]=0;OText(x,y,z,b,color);
}
static inline void OStage(const char *s) {
  OBox(380,596,1800,344,OBG);
  OBox(380,596,12,344,OC);
  OText(480,662,9,"LENOVO  /  TB138FC     F001",OM);
  OText(480,795,12,s,OW);
  __asm__ volatile("dsb sy":::"memory");
}
static inline void OWait(unsigned int seconds) {
  OWORD f,start,t;
  __asm__ volatile("mrs %0, cntfrq_el0":"=r"(f));
  __asm__ volatile("mrs %0, cntvct_el0":"=r"(start));
  do { __asm__ volatile("isb\n mrs %0, cntvct_el0":"=r"(t)); }while(t-start<f*seconds);
}
static inline __attribute__((noreturn)) void OReset(void) {
  __asm__ volatile("msr daifset,#15\n dsb sy\n movz x0,#9\n movk x0,#0x8400,lsl #16\n mov x1,xzr\n mov x2,xzr\n mov x3,xzr\n smc #0\n 1: wfi\n b 1b":::"memory","x0","x1","x2","x3");
  __builtin_unreachable();
}
#endif
