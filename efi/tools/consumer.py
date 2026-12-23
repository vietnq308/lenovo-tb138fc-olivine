"""Build our own minimal AArch64 MH_EXECUTE fixture for the UEFI RAM protocol."""
from pathlib import Path
import sys,struct,os,subprocess,hashlib
from adt import decode
if not __debug__:raise RuntimeError('assertions required')
r=Path(__file__).resolve().parents[1];b=Path(sys.argv[1]).resolve()
llvm=Path(os.environ.get('LLVM_BIN',Path.home()/'Library/Android/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/darwin-x86_64/bin'))
def run(*a):subprocess.run([llvm/a[0],*a[1:]],cwd=b,check=True)
h=Path(sys.argv[2]).read_bytes().rstrip()+b'\n'
assert hashlib.sha256(h).hexdigest()=='479a74f100116358a0e425d8deefc62c5bcbee72e49e69721c9e2d9c53465cd3'
(b/'boot12377.h').write_bytes(h)
# The non-KERNEL struct declaration only needs stdint and stddef. No debug facilities.
(b/'pexpert/arm').mkdir(exist_ok=True,parents=True)
for name in ['consistent_debug.h','protos.h']:(b/'pexpert/arm'/name).write_text('/* no declarations used by boot_args */\n')
temp=(b/'tree.template').read_bytes()
n,p=decode(temp)
macros={k:p[v] for k,v in dict(MEMBASE='/chosen/dram-base',MEMLEN='/chosen/dram-size',WINDOW='/chosen/darwinboot-memory-size',GIC_RANGE='/arm-io/ranges',GIC_REG='/arm-io/intc/reg',SEED='/chosen/random-seed').items()}
macros['TREE_LENGTH']=len(temp)
run('clang','--target=aarch64-none-elf','-march=armv8-a','-mstrict-align','-mgeneral-regs-only','-I.',*[f'-D{k}={v}' for k,v in macros.items()],'-Os','-fpie','-ffreestanding','-fno-builtin','-fno-stack-protector','-c',r/'abi/args.c','-o','args.o')
run('ld.lld','-T',r/'abi/args.ld','args.o','--oformat=binary','-o','args.bin')
a=(b/'args.bin').read_bytes()
assert 16<len(a)<0x3000
v=0xfffffe0007004000
# A single RX segment, LC_UNIXTHREAD and an original return-only test function.
data=bytearray(0x4000)
struct.pack_into('<8I',data,0,0xfeedfacf,0x100000c,0,2,2,360,0,0)
struct.pack_into('<II16sQQQQIIII',data,32,25,72,b'__TEXT',v,len(data),0,len(data),5,5,0,0)
struct.pack_into('<4I',data,104,5,288,6,68)
struct.pack_into('<Q',data,104+272,v+0x1000)
data[0x1000:0x1000+len(a)]=a
(b/'fixture.macho').write_bytes(data)
print('PASS XNU 12377.121.6 boot_args 0x480, AArch64 ABI reader only, bytes',len(a))
