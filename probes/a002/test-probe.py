"""Run the real AArch64 survey up to the final PSCI call with synthetic hardware data."""
from pathlib import Path
if not __debug__: raise RuntimeError("Enable assertions")
from struct import pack,unpack_from
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_READ, UC_PROT_EXEC, UC_PROT_WRITE
from unicorn.arm64_const import UC_ARM64_REG_X0,UC_ARM64_REG_PC
root=Path(__file__).resolve().parent / 'build'
syms={s[2]:int(s[0],16) for s in (l.split() for l in (root/'symbols').read_text().splitlines())}
kernel=(root/'probe.bin').read_bytes()
assert kernel[56:60]==b'ARMd' and unpack_from('<Q',kernel,16)[0]==len(kernel)==syms['stack_end']
fb=0x9c000000
def word(n):return pack('>I',n)
def align(x):return x+b'\0'*(-len(x)%4)
def node(k,b):return word(1)+align(k.encode()+b'\0')+b+word(2)
def reg(a,n):return pack('>QQ',a,n)
def fixture(chip=356,mem=0x200000000,screen=fb,touch=True,overlap=False,smc=b'smc\0',rawmem=None,dfps=0x9e300000,pstore=0xb0000000,amp=True,ufs=True):
    tab=bytearray()
    def prop(k,v):
        pos=len(tab);tab.extend(k.encode()+b'\0')
        return word(3)+word(len(v))+word(pos)+align(v)
    children=prop('qcom,msm-id',word(chip)+word(0x20001))
    children+=node('memory',prop('reg',reg(0x80000000,mem) if rawmem is None else rawmem))
    children+=node('psci',prop('method',smc))
    children+=node('reserved-memory',node('cont_splash_region@9c000000',prop('reg',reg(screen,0x2300000)))+
                   node('dfps_data_region@9e300000',prop('reg',reg(dfps,0x100000)))+
                   node('pstore_region@b0000000',prop('reg',reg(pstore,0x100000))))
    bus=node('spi@980000',node('goodix-berlin@0',b'')) if touch else b''
    if ufs:bus+=node('ufshc@1d84000',b'')
    if amp:bus+=node('i2c@990000',node('cs35l43@40',b''))
    children+=node('soc',bus)
    if overlap:children+=node('chosen',prop('linux,initrd-start',word(fb))+prop('linux,initrd-end',word(fb+4096)))
    data=node('',children)+word(9)
    return pack('>10I',0xd00dfeed,56+len(data)+len(tab),56,56+len(data),40,17,16,0,len(tab),len(data))+bytes(16)+data+tab
def trial(label,dt,expected,base=0xa0080000,fdt=0xa1f00000,check_values=False):
    machine=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    machine.mem_map(base,(len(kernel)+4095)&~4095)
    machine.mem_write(base,kernel)
    machine.mem_protect(base,0x1000,UC_PROT_READ|UC_PROT_EXEC)
    machine.mem_map(fdt,(len(dt)+4095)&~4095,UC_PROT_READ)
    machine.mem_write(fdt,dt)
    machine.mem_map(fb,2560*1536*4,UC_PROT_READ|UC_PROT_WRITE)
    machine.reg_write(UC_ARM64_REG_X0,fdt)
    machine.emu_start(base,base+syms['delay'],count=35000000)
    assert machine.reg_read(UC_ARM64_REG_PC)==base+syms['delay']
    v=machine.reg_read(UC_ARM64_REG_X0)
    assert v==expected,(label,v,expected)
    mark=machine.mem_read(fb+4*(160*2560+480),4)
    if v==17: assert mark==pack('<I',0xff32e990)
    else: assert not any(machine.mem_read(fb,2560*1536*4))
    if check_values:
        font=[[7,5,5,5,7],[2,6,2,2,7],[7,1,7,4,7],[7,1,7,1,7],[5,5,7,1,1],[7,4,7,1,7],[7,4,7,5,7],[7,1,2,2,2],[7,5,7,5,7],[7,5,7,1,7],[2,5,7,5,5],[4,4,7,5,7],[7,4,4,4,7],[1,1,7,5,7],[7,4,7,4,7],[7,4,7,4,4]]
        def read_number(x,y,n):
            seq=''
            for digit in range(n):
                cells=[]
                for row in range(5):
                    bits=0
                    for col in range(3):
                        px=x+44*digit+10*col+5
                        py=y+10*row+5
                        pixel=machine.mem_read(fb+4*(py*2560+px),4)
                        bits=(bits<<1)|int(pixel==bytes([255])*4)
                    cells.append(bits)
                seq+=format(font.index(cells),'X')
            return seq
        for y,left,right in [(230,'138FC','A002'),(330,'00A0080000','00AFDFE000'),(430,'01FBB00000','0002300000'),(560,'0080000000','003BB00000'),(650,'00C0000000','01C0000000')]:
            assert read_number(610,y,len(left))==left and read_number(1470,y,len(right))==right
        print('PASS all ten displayed values match the A002 photograph')
    # Do not simulate waiting or issue a reset. Check the instruction and argument.
    stop=base+syms['reset']+24
    machine.emu_start(base+syms['reset'],stop,count=7)
    assert machine.reg_read(UC_ARM64_REG_X0)==0x84000009 and machine.mem_read(stop,4)==bytes.fromhex('030000d4')
    print('PASS',label,'delay',v,'seconds')
trial('valid synthetic TB138FC',fixture(),17)
trial('relocated binary',fixture(),17,0xb2080000)
trial('invalid magic',bytes(80),2)
trial('invalid structure',fixture()[:8]+word(0xffffffff)+fixture()[12:],4)
trial('wrong chip',fixture(chip=999),4)
trial('empty RAM',fixture(mem=0),4)
trial('missing PSCI SMC',fixture(smc=b'hvc\0'),4)
trial('wrong display address',fixture(screen=fb+4096),6)
trial('initrd collision',fixture(overlap=True),6)
trial('memory outside display',fixture(mem=0x1000000),6)
trial('wrong touch interface',fixture(touch=False),8)

trial('wrong DFPS address',fixture(dfps=0x9e400000),6)
trial('wrong pstore address',fixture(pstore=0xb2000000),6)
trial('missing amp',fixture(amp=False),8)
trial('missing UFS node',fixture(ufs=False),8)
trial('non-contiguous memory banks',fixture(rawmem=reg(0x80000000,0x80000000)+reg(0x110000000,0x170000000)),17)
trial('RAM gap at DTB',fixture(rawmem=reg(0x80000000,0x21000000)+reg(0xb0000000,0x170000000)),9)
trial('RAM gap at probe',fixture(rawmem=reg(0x80000000,0x20000000)+reg(0xa1000000,0x170000000)),9)
trial('overlapping banks',fixture(rawmem=reg(0x80000000,0x80000000)+reg(0x90000000,0x170000000)),4)
trial('too many banks',fixture(rawmem=b''.join(reg(0x80000000+i*0x10000000,0x10000000) for i in range(9))),4)
