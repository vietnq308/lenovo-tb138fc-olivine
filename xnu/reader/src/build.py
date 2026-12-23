"""Build the simulator's Apple interface test. No cross-compiled object is deployed."""
import hashlib,subprocess,sys,shutil,os
from pathlib import Path
if not __debug__: raise RuntimeError('Enable Python assertions')
root=Path(__file__).resolve().parent
x=Path(sys.argv[1]).resolve()/'pexpert'
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
inc=out/'inc'
files={
'gen/device_tree.c':'8dccf6192ddaf4c77e504912a44883447a2eae23e3c7f149e0b0997042903614',
'arm/pe_identify_machine.c':'f7a7bbd1d9102b538abf548715f7bd5f86c1ac90ef6473fb4f09c2659cd8a74d',
'pexpert/device_tree.h':'4778156e16addc5cd631be849e6cb72c2eed7c6de6346e3638e5e5756a31e37c',
'pexpert/pexpert.h':'ac8e38e00647ad7165a539cd4719cec4ab341668abe85d49e15ac9be6c672fbc',
'pexpert/arm64/boot.h':'479a74f100116358a0e425d8deefc62c5bcbee72e49e69721c9e2d9c53465cd3'}
for f,h in files.items():assert hashlib.sha256((x/f).read_bytes()).hexdigest()==h,f
for h in ['pexpert/protos.h','pexpert/arm/consistent_debug.h','pexpert/arm/protos.h','pexpert/arm64/board_config.h','kern/debug.h','kern/kern_types.h','kern/kalloc.h','kern/clock.h','kern/locks.h','machine/machine_routines.h','libkern/kernel_mach_header.h']:
 p=inc/h
 p.parent.mkdir(exist_ok=True,parents=True)
 p.write_text('/* Simulator only. See host.h for declarations. */\n')
shutil.copyfile(x/'pexpert/device_tree.h',inc/'pexpert/device_tree.h')
shutil.copyfile(x/'pexpert/arm64/boot.h',inc/'pexpert/boot.h')
s=(x/'pexpert/pexpert.h').read_text()
(inc/'pexpert/pexpert.h').write_text('#pragma once\n'+s[s.index('struct clock_frequency_info_t {'):s.index('struct timebase_freq_t {')])
print('PASS pinned xnu-12377.121.6 sources and headers',flush=True)
port='--olivine' in sys.argv[3:]
identify=x/'arm/pe_identify_machine.c'
if port:
 text=identify.read_text()
 at='\tgPEClockFrequencyInfo.bus_to_cpu_rate_num ='
 assert text.count(at)==1
 identify=out/'pe_identify_machine.c'
 identify.write_text(text.replace(at,(root/'clock.inc').read_text()+'\n'+at))
 print('TB138FC simulation only: conditional clock ratio handling')
for mode in (item for item in sys.argv[3:] if item!='--olivine'):
 assert mode in ['macosx','iphoneos','iphoneos-arm64e']
 sdk=mode.split('-')[0]
 arch='arm64e' if mode.endswith('-arm64e') else 'arm64'
 def run(*a):
  return subprocess.check_output(['xcrun','--sdk',sdk,*a],text=True).strip()
 print(sdk,run('--show-sdk-version'),run('clang','--version').splitlines()[0],flush=True)
 cflags=['clang','-arch',arch,'-isysroot',run('--show-sdk-path'),'-std=gnu17','-O1','-I'+str(inc),'-include',str(root/'host.h'),'-Werror','-fno-common','-D__APPLE_API_PRIVATE=1']
 if sdk=='iphoneos':cflags+=['-miphoneos-version-min=18.5']
 if sdk=='macosx':cflags+=['-fsanitize=integer-divide-by-zero','-fsanitize-trap=integer-divide-by-zero']
 if port:cflags+=['-DOLIVINE_TEST=1']
 objs=[]
 for src in [x/'gen/device_tree.c',identify,root/'reader.c']:
  obj=out/(mode+'-'+src.stem+'.o')
  run(*cflags,'-c',str(src),'-o',str(obj))
  objs.append(str(obj))
  assert run('lipo','-archs',str(obj))==arch
  print('PASS',sdk,src.name,arch,flush=True)
 if sdk=='macosx':
  run('clang','-arch','arm64','-isysroot',run('--show-sdk-path'),*objs,'-o',str(out/'reader'))
