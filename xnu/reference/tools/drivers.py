"""Compile only. Requires a trusted XNU build and its own clang-generated C++ options."""
from pathlib import Path
import os,hashlib,subprocess,sys,struct,json
if not __debug__:raise ValueError('Enable Python assertions')
k=Path(os.environ['KWORK']).resolve()
x=Path(os.environ['XNU']).resolve()
d=k/'obj/DEVELOPMENT_ARM64_VMAPPLE/iokit/DEVELOPMENT'
record=json.loads((d/'IOProviderPropertyMerger.cpo.json').read_text().strip().rstrip(','))
a=record['arguments']
assert a[:7]==[os.environ['DEVELOPER_DIR']+'/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang','-xc++',str(x/'iokit/Kernel/IOProviderPropertyMerger.cpp'),'-o','IOProviderPropertyMerger.cpo','--driver-mode=g++','-c']
assert d==Path(record['directory']) and '-mkernel' in a and 'ARM64_BOARD_CONFIG_VMAPPLE' in a
assert a[-1]=='--target=arm64e-apple-macosx15.5.0'
assert not any(i.startswith(('-load','-plugin','@','-fplugin','-fprofile','-include-pch','-MJ','-MD','-MF','-save-temps')) for i in a)
out=k/'driver-check'
out.mkdir(exist_ok=True)
targets={'ArmDTPlatform':'e8bd8d5de395c6cbc00d762c1bef57dbd15a448d','ArmCpu':'13a27d44b1693cfe9073af6ab6264f8a307eccf7','ArmCpuCatalog':'42c850d574d20ad2f4e0eda483b2238875b57111'}
result=[]
for tree,rev in targets.items():
 repo=k/tree
 assert subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()==rev
 assert not subprocess.check_output(['git','-C',repo,'status','--porcelain'])
 name=tree.removesuffix('Catalog')
 src=repo/(name+'.cpp')
 obj=out/(tree+'.o')
 argv=a.copy()
 argv[2],argv[4]=str(src),str(obj)
 p=subprocess.run(argv+['-I',str(x/'osfmk'),'-ferror-limit=4'],cwd=d,stderr=subprocess.PIPE,text=True)
 print(tree,rev,p.returncode,file=sys.stderr)
 print(p.stderr,file=sys.stderr)
 r=dict(driver=name,revision=rev,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),compiled=p.returncode==0,warning_count=p.stderr.count(': warning: '))
 if not p.returncode:
  data=obj.read_bytes()
  magic,cpu,sub,kind=struct.unpack_from('<4I',data)
  assert (magic,cpu,sub&0xffffff,kind)==(0xfeedfacf,0x100000c,2,1)
  syms=subprocess.check_output(['xcrun','nm','-gjU',obj],text=True).splitlines()
  assert any(name in sym for sym in syms)
  r.update(object_sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),arch='arm64e')
 result.append(r)
print(json.dumps(dict(compile_only=True,configuration='VMAPPLE reference, XNU 12377.121.6',drivers=result),indent=2))
sys.exit(any(not v['compiled'] for v in result))
