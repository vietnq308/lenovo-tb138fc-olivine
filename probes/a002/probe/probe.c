// TB138FC pre-UEFI survey. No storage driver, no MMIO initialization.
// Incoming FDT is read-only. Draw within the inherited splash only after validation.
#include <stdint.h>
#include <stddef.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef unsigned char byte;
#define FB 0x9c000000ull
#define FRAME (2560u*1536u*4u)
#define END 0x300000000ull
static u32 rd(const byte *p) {
    return (u32)p[0]<<24 | (u32)p[1]<<16 | (u32)p[2]<<8 | p[3];
}
static u64 wide(const byte *p){return ((u64)rd(p)<<32) | rd(p+4);}
static int same(const byte *p, u32 n, const char *s){
    while(n && *s && *p==*s){p++;n--;s++;}
    return n && !*s && !*p;
}
static int overlap(u64 p,u64 n){
    return p < FB+FRAME && p+n > FB;
}
typedef struct {
    u64 bank[8],size[8],total,fbsize,initrd,limit;
    u32 n,chip,touch,splash,psci,covered,pstore,dfps,ufs,amp;
} Info;
static int scan(const byte *b, u32 total, Info *out) {
    u32 pos=rd(b+8),s=rd(b+12),sn=rd(b+32),bytes=rd(b+36);
    if (pos<40 || pos%4 || pos>=total || bytes>total-pos || s>=total || sn>total-s) return 0;
    u32 end=pos+bytes,depth=0,mem=0,res=0,splash=0,chosen=0,psci=0,spi=0,soc=0,pstore=0,dfps=0,i2c=0;
    while(pos+4<=end){
        u32 tag=rd(b+pos); pos+=4;
        if(tag==1){
            u32 z=pos;
            while(z<end && b[z]) z++;
            if(z==end || ++depth>64) return 0;
            #define NODE(name) same(b+pos,z-pos+1,name)
            if(depth==2){
                mem=NODE("memory")||NODE("memory@80000000");
                res=NODE("reserved-memory"); soc=NODE("soc");
                chosen=NODE("chosen"); psci=NODE("psci");
            }
            if(depth==3){
                splash=res && NODE("cont_splash_region@9c000000");
                spi=soc && NODE("spi@980000");
                i2c=soc && NODE("i2c@990000");
                if (soc && NODE("ufshc@1d84000")) out->ufs=1;
                pstore=res && NODE("pstore_region@b0000000");
                dfps=res && NODE("dfps_data_region@9e300000");
            }
            if(depth==4 && spi && NODE("goodix-berlin@0")) out->touch=1;
            if(depth==4 && i2c && NODE("cs35l43@40")) out->amp=1;
            pos=(z+4)&~3u;
        }else if(tag==2){
            if(!depth)return 0;
            depth--;
        }else if(tag==3){
            if(!depth || end-pos<8)return 0;
            u32 n=rd(b+pos),off=rd(b+pos+4);
            pos+=8;
            if(off>=sn || n>end-pos)return 0;
            const byte *v=b+pos;
            #define PROP(name) same(b+s+off,sn-off,name)
            if(depth==1 && PROP("qcom,msm-id") && n>=8)out->chip=rd(v);
            if(depth==2 && mem && PROP("reg")){
                if(n%16 || out->n)return 0;
                for(u32 j=0;j<n;j+=16){
                    u64 addr=wide(v+j),sz=wide(v+j+8);
                    if(!sz) continue;
                    if(addr<0x80000000ull || addr>=END || sz>END-addr || out->n>=8)return 0;
                    for(u32 k=0;k<out->n;k++)
                        if(addr<out->bank[k]+out->size[k] && addr+sz>out->bank[k])return 0;
                    out->bank[out->n]=addr;out->size[out->n++]=sz;out->total+=sz;
                    if(addr<=FB && addr+sz>=FB+FRAME)out->covered=1;
                }
            }
            if(depth==2 && psci && PROP("method"))out->psci=same(v,n,"smc");
            if(depth==3 && pstore && PROP("reg") && n==16)
                out->pstore=wide(v)==0xb0000000ull && wide(v+8)==0x100000;
            if(depth==3 && dfps && PROP("reg") && n==16)
                out->dfps=wide(v)==0x9e300000ull && wide(v+8)==0x100000;
            if(depth==3 && splash && PROP("reg") && n==16){
                out->splash=wide(v)==FB;out->fbsize=wide(v+8);
            }
            if(depth==2 && chosen && (PROP("linux,initrd-start")||PROP("linux,initrd-end"))){
                if(n!=4 && n!=8)return 0;
                u64 a=n==4?rd(v):wide(v);
                if(PROP("linux,initrd-start"))out->initrd=a;else out->limit=a;
            }
            pos=(pos+n+3)&~3u;
        }else if(tag==9)return depth==0;
        else if(tag!=4)return 0;
    }
    return 0;
}
static void box(u32 x,u32 y,u32 w,u32 h,u32 color){
    volatile u32 *fb=(volatile u32 *)(uintptr_t)FB;
    if(x>=2560||y>=1536||w>2560-x||h>1536-y)return;
    for(u32 j=y;j<y+h;j++)
        for(u32 i=x;i<x+w;i++)fb[j*2560+i]=color;
}
static void number(u32 x,u32 y,u64 value,u32 count){
    static const unsigned char font[][5]={{7,5,5,5,7},{2,6,2,2,7},{7,1,7,4,7},{7,1,7,1,7},
        {5,5,7,1,1},{7,4,7,1,7},{7,4,7,5,7},{7,1,2,2,2},{7,5,7,5,7},{7,5,7,1,7},
        {2,5,7,5,5},{4,4,7,5,7},{7,4,4,4,7},{1,1,7,5,7},{7,4,7,4,7},{7,4,7,4,4}};
    while(count--){
        for(u32 j=0;j<5;j++)for(u32 i=0;i<3;i++)
            if(font[value&15][j]&(4>>i))box(x+count*44+i*10,y+j*10,10,10,0xffffffff);
        value>>=4;
    }
}
u64 inspect(const byte *b,u64 here){
    u64 p=(uintptr_t)b;
    if((p&7) || p<0x80000000ull || p>END-40 || rd(b)!=0xd00dfeed)return 2;
    u32 total=rd(b+4);
    if(total<40 || total>0x1000000 || total>END-p)return 2;
    Info a;
    for(u32 i=0;i<sizeof(a);i++)((volatile byte*)&a)[i]=0;
    if(!scan(b,total,&a) || a.chip!=356 || !a.psci || !a.n)return 4;
    if(!a.splash || !a.covered || a.fbsize!=0x2300000 || !a.dfps || !a.pstore ||
       overlap(p,total) || overlap(here,65536) || a.limit<a.initrd || a.limit>END ||
       (a.limit>a.initrd && overlap(a.initrd,a.limit-a.initrd)))return 6;
    if(!a.touch || !a.ufs || !a.amp)return 8;
    // Both inputs must be inside declared memory and away from the framebuffer.
    u32 codeok=0,dtok=0;
    for (u32 i=0; i<a.n; ++i){
        u64 end=a.bank[i]+a.size[i];
        if(here>=a.bank[i] && here+65536<=end)codeok=1;
        if(p>=a.bank[i] && p+total<=end)dtok=1;
    }
    if(!codeok || !dtok || (here<p+total && p<here+65536))return 9;
    box(480,160,1600,1160,0xff101820);
    box(480,160,1600,20,0xff32e990);
    number(610,230,0x138fc,5);number(1470,230,0xa002,4);
    number(610,330,here,10); number(1470,330,p,10);
    number(610,430,a.total,10); number(1470,430,a.fbsize,10);
    for(u32 i=0;i<a.n;i++){
        number(610,560+90*i,a.bank[i],10);number(1470,560+90*i,a.size[i],10);
    }
    __asm__ volatile("dsb sy" ::: "memory");
    return 17;
}
