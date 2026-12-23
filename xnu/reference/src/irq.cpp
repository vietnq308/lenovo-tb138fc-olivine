// Host-only mapGic input test. No I/O register access and no kernel privileges.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
struct OSData {
  uint32_t n;
  uint8_t v[64];
  void load(){
    if(fread(&n,sizeof(n),1,stdin)!=1 || n>sizeof(v) || fread(v,1,n,stdin)!=n) exit(90);
  }
  uint32_t getLength(){return n;}
  const void* getBytesNoCopy(){return v;}
};
static OSData rangesIn,regionsIn,typeIn,strideIn;
static int gIODTPlane;
static uint64_t gRedistStride;
static uint32_t armcpu_gic_stride;
#define OSDynamicCast(type, obj) (obj)
struct IORegistryEntry {
  bool bus;
  static IORegistryEntry *fromPath(const char* p,int){
    static IORegistryEntry parent{true}, child{false};
    return !strcmp(p,"/arm-io")? &parent : !strcmp(p,"/arm-io/intc")? &child : nullptr;
  }
  OSData *getProperty(const char* k){
    if(bus) return !strcmp(k,"ranges")? &rangesIn:nullptr;
    if(!strcmp(k,"reg"))return &regionsIn;
    if(!strcmp(k,"compatible"))return &typeIn;
    if(!strcmp(k,"redistributor-stride"))return &strideIn;
    return nullptr;
  }
  void release(){}
};
struct ArmCpu { static bool mapGic(); };
#include "driver-input.inc"
  // End of driver validation. Require exact known olivine resources before any mapping.
  if (bus[0] || bus[1]!=0x17000000 || bus[2]!=0x1000000 ||
      bus[1]+regions[0]!=0x17a00000 || regions[1]!=0x10000 ||
      bus[1]+regions[2]!=0x17a60000 || regions[3]!=0x100000 ||
      armcpu_gic_stride!=0x20000 || regions[3]/armcpu_gic_stride!=8) exit(32);
  return true;
}
int main() {
  rangesIn.load(); regionsIn.load(); typeIn.load(); strideIn.load();
  if (getc(stdin)!=EOF) return 91;
  return ArmCpu::mapGic()?0:31;
}
