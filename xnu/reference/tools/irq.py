"""Probe a simulated EFI handoff with Apple's stock reader and the input portion of ArmCpu."""
import sys,os,struct,io,runpy,hashlib,tempfile,contextlib,subprocess
from pathlib import Path
if not __debug__:raise RuntimeError('Enable assertions')
root=Path(__file__).resolve().parents[1]
i,j,k,x=[Path(os.environ[v]).resolve() for v in ('I001','J001','KWORK','XNU')]
def sha(b):return hashlib.sha256(b).hexdigest()
for package in i,j:
 for line in (package/'SHA256SUMS').read_text().splitlines():
  digest,name=line.split('  ',1)
  p=(package/name).resolve()
  assert p.is_relative_to(package) and sha(p.read_bytes())==digest
sys.path.insert(0,str(i/'tools'))
from adt import decode
from fdt import parse
def run(w):
 for name in ['build.py','reader.c','host.h']:
  (w/name).write_bytes((j/'src'/name).read_bytes())
 source=(w/'reader.c').read_text()
 cut=' OpaqueDTEntryIterator it;'
 assert source.count(cut)==1
 source=source[:source.index(cut)].replace('void kprintf(const char *fmt,...) { exit(91); }','void kprintf(const char *fmt,...) {}')
 source+="""
 extern uint32_t pe_arm_init_interrupts(void *);
 DTEntry e = NULL;
 if (SecureDTFindEntry("interrupt-controller","master",&e)==kSuccess) return 35;
 if (SecureDTFindEntry("device_type","timer",&e)==kSuccess) return 36;
 if (pe_arm_init_interrupts(&a)!=0) return 37;
 return 0;
}
"""
 (w/'reader.c').write_text(source)
 subprocess.run([sys.executable,w/'build.py',x,w/'apple','macosx'],check=True)
 prefixes=[]
 for name,digest in [('ArmCpu','8c8948b6ad0ba0281495d9217538e5893ac4a17aa52910a133b9b964127f2fec'),('ArmCpuCatalog','917854c57b4e609eed29b2bf34fbca3048c5df222ff51c905e704b84465c72d0')]:
  text=(k/name/'ArmCpu.cpp').read_bytes()
  assert sha(text)==digest and b'kVirtualTimerPpi = 27;' in text
  start=text.index(b'bool ArmCpu::mapGic (void)\n{')
  end=text.index(b'  OSSharedPtr<IOMemoryDescriptor> distMemory',start)
  prefixes.append(text[start:end])
 assert prefixes[0]==prefixes[1]
 (w/'driver-input.inc').write_bytes(prefixes[0])
 print('PASS both pinned ArmCpu versions have identical mapGic input validation',sha(prefixes[0]))
 subprocess.run(['xcrun','--sdk','macosx','clang++','-std=c++17','-Wall','-Werror','-I',w,root/'src/irq.cpp','-o',w/'irq'],check=True)
 fdt=parse((Path(os.environ['BOARD_BUILD']).resolve()/'olivine.dtb').read_bytes())
 timer=fdt['/timer']
 assert timer['compatible']==b'arm,armv8-timer\0' and timer['clock-frequency']==struct.pack('>I',19200000)
 assert timer['interrupt-parent']==fdt['/soc/interrupt-controller@17a00000']['phandle']
 assert list(struct.iter_unpack('>III',timer['interrupts']))[2]==(1,11,0xff08) and 16+11==27
 print('PASS FDT virtual timer PPI 11 corresponds to INTID 27, clock 19.2 MHz')
 for mode in ('fresh','retry'):
  sys.argv=[str(i/'tools/handoff.py'),str(Path(os.environ['BOARD_BUILD']).resolve()),mode]
  log=io.StringIO()
  with contextlib.redirect_stdout(log):r=runpy.run_path(sys.argv[0],run_name='__main__')
  assert 'PASS clean replay' in log.getvalue()
  a=r['get'](r['arg'],0x480)
  t=r['get'](r['tree'],struct.unpack_from('<I',a,0x68)[0])
  tree,_=decode(t)
  assert t==r['expected'] and tree['/chosen']['random-seed']==r['entropy']
  subprocess.run([w/'apple/reader'],input=a+t,check=True)
  print('HOLD',mode,'stock XNU pe_arm_init_interrupts returned 0. No master tag or device_type timer. No MMIO calls.')
  g=tree['/arm-io/intc']
  data=[tree['/arm-io']['ranges'],g['reg'],g['compatible'],g['redistributor-stride']]
  def test(name,code,index=None,patch=b''):
   row=data.copy()
   if index is not None: row[index]=patch
   payload=b''.join(struct.pack('<I',len(v))+v for v in row)
   p=subprocess.run([w/'irq'],input=payload)
   assert p.returncode==code,(name,p.returncode,code)
   print('PASS',mode,name,'expected',code)
  test('ArmCpu data, exact TB138FC ranges and 8 redistributors',0)
  test('wrong type',31,2,b'arm,gic-v2\0')
  test('truncated regions',31,1,data[1][:-8])
  test('outside bus window',31,0,struct.pack('<QQQ',0,0x17000000,0x100000))
  test('wrong board base',32,0,struct.pack('<QQQ',0,0x18000000,0x1000000))
  test('different stride',32,3,struct.pack('<Q',0x30000))
  test('only 7 redistributors',32,1,data[1][:-8]+struct.pack('<Q',0xe0000))
 print('PASS host validation only. No physical mapping, interrupts, IOKit start or kernel boot.')
with tempfile.TemporaryDirectory(dir=k) as temp:run(Path(temp))
