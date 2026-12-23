"""Host-only checks on a live I001 simulated handoff, with the fresh seed kept in memory."""
import os,sys,io,struct,subprocess,runpy,contextlib,hashlib
from pathlib import Path
if not __debug__:raise RuntimeError('Enable assertions')
base=Path(sys.argv[1]).resolve()
reader=Path(sys.argv[2]).resolve()
port=sys.argv[3:]==["--olivine"]
for line in (base/'SHA256SUMS').read_text().splitlines():
 h,f=line.split('  ',1)
 assert (base/f).resolve().is_relative_to(base) and hashlib.sha256((base/f).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base/'tools'))
from adt import decode
def trial(mode):
 sys.argv=[str(base/'tools/handoff.py'),str(Path(os.environ['BOARD_BUILD']).resolve()),mode]
 log=io.StringIO()
 with contextlib.redirect_stdout(log):
  result=runpy.run_path(sys.argv[0],run_name='__main__')
 assert 'PASS clean replay' in log.getvalue()
 get=result['get']
 a=get(result['arg'],0x480)
 t=get(result['tree'],struct.unpack_from('<I',a,0x68)[0])
 n,o=decode(t)
 assert t==result['expected'] and n['/chosen']['random-seed']==result['entropy']
 print('PASS read live DarwinBoot output from I001 simulation',mode,len(t),'bytes')
 def test(name,code,tree=t,args=a):
  p=subprocess.run([reader],input=args+tree,capture_output=True)
  if p.returncode!=code:
   raise RuntimeError((name,code,p.returncode,p.stdout,p.stderr))
  if p.stdout:print(p.stdout.decode(),end='')
  print('PASS',name,'expected return',code)
 test('Lenovo clock metadata',0 if port else 26)
 seed=n['/chosen']['random-seed']
 if mode=='retry':return seed
 def replace(buf,offset,data):
  assert 0<=offset<=len(buf)-len(data)
  return buf[:offset]+data+buf[offset+len(data):]
 for name,code,key,data in [
  ('wrong memory span',14,'/chosen/dram-size',struct.pack('<Q',0x980000000)),
  ('wrong CHRP bank size',15,'/chosen/nvram-bank-size',bytes(4)),
  ('empty entropy field',16,'/chosen/random-seed',bytes(256)),
  ('incorrect GICv3 mapping',18,'/arm-io/intc/reg',bytes(8)),
  ('incorrect final MPIDR',20,'/cpus/cpu7/reg',bytes(4)),
  ('incorrect timebase',24,'/cpus/cpu0/timebase-frequency',struct.pack('<I',24000000))]:
  test(name,code,replace(t,o[key],data))
 test('tablet height mismatch',11,args=replace(a,0x48,struct.pack('<Q',1600)))
 test('missing data',12,tree=t[:-4])
 # Synthetic controls exercise Apple's clock routine in separate processes only.
 # No control is serialized into the board description or a hardware image.
 def control(bus,cpu,width):
  start=o['/cpus/cpu0/name']-44
  end=o['/cpus/cpu0/cluster-type']+4
  total,kids=struct.unpack_from('<II',t,start)
  assert total==len(n['/cpus/cpu0']) and kids==0
  extra=b''.join(struct.pack('<32sI',name,width)+hz.to_bytes(width,'little') for name,hz in
    [(b'bus-frequency',bus),(b'clock-frequency',cpu)])
  c=replace(t,start,struct.pack('<I',total+2))
  c=c[:end]+extra+c[end:]
  assert len(decode(c)[0]['/cpus/cpu0'])==total+2
  args=replace(a,0x68,struct.pack('<I',len(c)))
  test('synthetic clocks '+str(8*width)+'-bit',0 if port or (bus and cpu) else 26,c,args)
 control(0,800000000,4)
 control(100000000,0,4)
 if port:control(9600000,800000000,4)
 control(100000000,800000000,4)
 control(200000000,1600000000,8)
 return seed
assert trial('fresh')!=trial('retry')
print('PASS fresh entropy per simulation. No device, OS image, live IRQs or kernel launch.')
