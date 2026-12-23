// SPDX-License-Identifier: BSD-2-Clause-Patent
#include "host.h"
clock_frequency_info_t gPEClockFrequencyInfo;
void panic(const char *fmt,...) { fputs("XNU property check failed\n",stderr); exit(90); }
void kprintf(const char *fmt,...) { exit(91); }
vm_offset_t ml_io_map(vm_offset_t a,vm_size_t n) { exit(92); }
void ml_init_timebase(void *a,tbd_ops_t o,vm_offset_t b,uint32_t x) { exit(93); }
void fleh_fiq_generic(void) { exit(94); }
_Static_assert(sizeof(boot_args)==0x480, "unexpected boot_args");
static _Alignas(16) uint8_t tree[65536];
static DTEntry node(const char *path) {
 DTEntry result=0;
 if(SecureDTLookupEntry(NULL,path,&result)!=kSuccess || !result) exit(21);
 return result;
}
static const void *prop(DTEntry e,const char *name,unsigned size) {
 const void *p=0;
 unsigned n=0;
 if(SecureDTGetProperty(e,name,&p,&n)!=kSuccess||!p||n!=size) exit(22);
 return p;
}
static int eq(DTEntry e,const char *key,const char *value) {
 unsigned n=(unsigned)strlen(value)+1;
 return !memcmp(prop(e,key,n),value,n);
}
static uint32_t u32(DTEntry e,const char *key) {
 uint32_t v;memcpy(&v,prop(e,key,4),4);return v;
}
static uint64_t u64(DTEntry e,const char *key) {
 uint64_t v;memcpy(&v,prop(e,key,8),8);return v;
}
static uint64_t rate(DTEntry e,const char *key) {
 const void *p=0;
 unsigned n=0;
 if(SecureDTGetProperty(e,key,&p,&n)!=kSuccess)return 0;
 if(n==4)return u32(e,key);
 if(n==8)return u64(e,key);
 exit(23);
}
int main(void){
 boot_args a;
 if(fread(&a,1,sizeof(a),stdin)!=sizeof(a)||a.Version!=2||a.Revision!=2||a.bootFlags||
    a.virtBase!=0xfffffe0007004000ULL||a.memSize!=0x10000000||a.memSizeActual!=a.memSize||
    a.physBase<0xd0000000||a.physBase>0xd8000000)return 10;
 if(a.Video.v_width!=2560||a.Video.v_height!=1536||a.Video.v_rowBytes!=10240||
    a.Video.v_baseAddr!=0x9c000000||a.Video.v_depth!=32)return 11;
 size_t n=a.deviceTreeLength;
 uint64_t off=(uintptr_t)a.deviceTreeP-a.virtBase;
 if(n<64||n>sizeof(tree)||off<0x8000||(off&0x3fff)||off>a.memSize-n||
    a.topOfKernelData<a.physBase+off+n||a.topOfKernelData>a.physBase+a.memSize||
    fread(tree,1,n,stdin)!=n||getc(stdin)!=EOF)return 12;
 SecureDTInit(tree,n);
 if(!eq(node("/"),"model","Lenovo TB138FC")) return 13;
 DTEntry chosen=node("/chosen"),cpus=node("/cpus"),io=node("/arm-io"),intc=node("/arm-io/intc");
 node("/defaults");node("/options");
 if(u64(chosen,"dram-base")!=0xd0000000||u64(chosen,"dram-size")!=0x18000000||
    u64(chosen,"darwinboot-memory-size")!=a.memSize)return 14;
 if(u32(chosen,"nvram-bank-size")!=8192)return 15;
 prop(chosen,"nvram-proxy-data",8192);
 const uint8_t *seed=prop(chosen,"random-seed",256);
 uint8_t live=0;
 for(int i=0;i<256;i++)live|=seed[i];
 if(!live)return 16;
 if(!eq(io,"device_type","arm-io")||!eq(intc,"compatible","arm,gic-v3")||
    !eq(node("/psci"),"method","smc"))return 17;
 uint64_t ranges[3],regs[4];
 memcpy(ranges,prop(io,"ranges",24),24);memcpy(regs,prop(intc,"reg",32),32);
 if(ranges[0]||ranges[1]!=0x17000000||ranges[2]!=0x1000000||regs[0]!=0xa00000||
    regs[1]!=0x10000||regs[2]!=0xa60000||regs[3]!=0x100000||
    u64(intc,"redistributor-stride")!=0x20000||pe_arm_get_soc_base_phys()!=ranges[1])return 18;
 OpaqueDTEntryIterator it;
 if(SecureDTInitEntryIterator(cpus,&it)!=kSuccess)return 19;
 unsigned count=0;
 DTEntry cpu,boot=NULL;
 while(SecureDTIterateEntries(&it,&cpu)==kSuccess) {
  if(count>=8||u32(cpu,"reg")!=count*256||!eq(cpu,"state",count?"waiting":"running")||
     u32(cpu,"cluster-type")!=(count<4?'E':'P'))return 20;
  if(u32(cpu,"timebase-frequency")!=19200000)return 24;
  if(!count)boot=cpu;
  ++count;
 }
 if(count!=8||!boot)return 25;
 printf("PASS XNU SecureDT and SoC base, %u CPUs, 19200000 Hz, GICv3, PSCI, RAM, chosen and framebuffer\n",count);
 // Gate before the stock ratio division. Never manufacture a board clock.
 uint64_t bus=rate(boot,"bus-frequency"),core=rate(boot,"clock-frequency");
#ifndef OLIVINE_TEST
 if(!bus||!core) {
  printf("HOLD pe_identify_machine: cpu0 bus-frequency=%s clock-frequency=%s\n",
       bus?"present":"absent/zero",core?"present":"absent/zero");
  return 26;
 }
#endif
 pe_identify_machine(&a);
 if(gPEClockFrequencyInfo.timebase_frequency_hz!=19200000||
    gPEClockFrequencyInfo.bus_frequency_hz!=bus||gPEClockFrequencyInfo.cpu_frequency_hz!=core)return 27;
 if(!gPEClockFrequencyInfo.bus_to_cpu_rate_den||!gPEClockFrequencyInfo.bus_to_dec_rate_den)return 28;
 if(bus<19200000){
  if(gPEClockFrequencyInfo.bus_to_cpu_rate_num||gPEClockFrequencyInfo.bus_to_dec_rate_num)return 29;
 } else {
  if(gPEClockFrequencyInfo.bus_to_cpu_rate_num!=2*core/bus||
     gPEClockFrequencyInfo.bus_to_cpu_rate_den!=2||
     gPEClockFrequencyInfo.bus_to_dec_rate_num!=1||
     gPEClockFrequencyInfo.bus_to_dec_rate_den!=bus/19200000)return 30;
 }
 printf("PASS pe_identify_machine timebase 19200000, input bus %llu, CPU %llu (0 means unknown)\n",bus,core);
 return 0;
}
