"""Build one modified C unit only, against the Apple-generated reference headers."""
import os,sys,hashlib,subprocess,json,struct
from pathlib import Path
if not __debug__:raise RuntimeError('assertions required')
here=Path(__file__).resolve().parents[1]
k=Path(os.environ['KWORK']).resolve()
x=Path(os.environ['XNU']).resolve()
ref=k/'obj/DEVELOPMENT_ARM64_VMAPPLE'
w=k/'trial-olivine'
w.mkdir(exist_ok=True)
assert (x/'pexpert/arm/pe_identify_machine.c').is_file()
file=x/'pexpert/arm/pe_identify_machine.c'
config=ref/'pexpert/DEVELOPMENT/pe_identify_machine.o.json'
cmd=json.loads(config.read_text().strip().rstrip(','))
a=cmd['arguments']
assert a[0]==os.environ['DEVELOPER_DIR']+'/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang'
assert Path(cmd['directory'])==config.parent and a[2:6]==[str(file),'-o','pe_identify_machine.o','-c']
assert '-mkernel' in a and 'ARM64_BOARD_CONFIG_VMAPPLE' in a
assert a[-1]=='--target=arm64e-apple-macosx15.5.0'
assert not any(i.startswith(('-load','-plugin','@','-fplugin','-fprofile')) for i in a)
assert hashlib.sha256(file.read_bytes()).hexdigest()=='f7a7bbd1d9102b538abf548715f7bd5f86c1ac90ef6473fb4f09c2659cd8a74d'
at='\tgPEClockFrequencyInfo.bus_to_cpu_rate_num ='
text=file.read_text()
assert text.count(at)==1
source=w/file.name
source.write_text(text.replace(at,(here/'src/clock.inc').read_text()+'\n'+at))
out=w/'pe_identify_machine.o'
a[2]=str(source);a[4]=str(out)
subprocess.run(a,check=True,cwd=config.parent)
def check(p,symbol):
 data=p.read_bytes()
 magic,cpu,sub,kind=struct.unpack_from('<4I',data)
 assert (magic,cpu,sub&0xffffff,kind)==(0xfeedfacf,0x100000c,2,1)
 syms=subprocess.check_output(['xcrun','nm','-gjU',p],text=True).splitlines()
 assert '_'+symbol in syms,(p.name,symbol,syms[:15])
 print('PASS',p.stem,symbol,'arm64e Mach-O object',len(data),file=sys.stderr)
 return dict(name=p.name,symbol=symbol,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
files=[check(ref/part/'DEVELOPMENT'/(s+'.o'),sym)for part,s,sym in [('osfmk','arm_init','arm_init'),('osfmk','arm_vm_init','arm_vm_init'),('pexpert','device_tree','SecureDTInit'),('pexpert','pe_identify_machine','pe_identify_machine'),('pexpert','pe_init','PE_init_platform')]]
adapted=check(out,'pe_identify_machine')
assert adapted['sha256']!=files[3]['sha256']
note=dict(platform='VMAPPLE DEVELOPMENT',compile_target='arm64e-apple-macosx15.5.0',source='ac9718fb1af618d5ce8678d0dc6e8a58f252216f',xnu='12377.121.6',unmodified=files,clock_trial=adapted,linked_kernel=False,hardware_target_ready=False,tablet_write_count=0)
print(json.dumps(note,indent=2))
