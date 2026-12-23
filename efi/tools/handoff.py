"""Run I001 AArch64 BDS, UniXNU and DarwinBoot on stub Boot Services. No hardware access."""
from pathlib import Path
import struct as st,sys,uuid,zlib
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import UC_ARM64_REG_X0 as X, UC_ARM64_REG_SP as SP, UC_ARM64_REG_LR as LR, UC_ARM64_REG_PC as PC
if not __debug__: raise RuntimeError('Enable assertions')
d=Path(sys.argv[1])
u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
r,w=u.reg_read,u.reg_write
def get(p,l):return bytes(u.mem_read(p,l))
put=u.mem_write
def read(p,l=8):return int.from_bytes(get(p,l),'little')
def store(p,v,l=8):put(p,v.to_bytes(l,'little'))
def guid(p):return str(uuid.UUID(bytes_le=get(p,16)))
def tag(p):return guid(p)[:8]
u.mem_map(0x1000000,0x4000000)
u.mem_map(0x9c000000,0xf00000)
sp=0x4ff0000
pool=0x2000000
def alloc(n,data=None):
 global pool
 p=pool
 pool+=(n+63)&~31
 assert pool<0x4900000
 if data:put(p,data)
 return p
def image(b,base):
 off=st.unpack_from('<I',b,60)[0]
 op=off+24
 assert b[off:off+6]==b'PE\0\0\x64\xaa'
 def ui(x):return st.unpack_from('<I',b,op+x)[0]
 put(base,b[:ui(60)])
 sect=op+st.unpack_from('<H',b,off+20)[0]
 for i in range(st.unpack_from('<H',b,off+6)[0]):
  addr,n,pos=st.unpack_from('<III',b,sect+40*i+12)
  put(base+addr,b[pos:pos+n])
 delta=base-st.unpack_from('<Q',b,op+24)[0]
 pos=base+ui(112+5*8)
 end=pos+ui(116+5*8)
 while pos<end:
  page=read(pos,4)
  size=read(pos+4,4)
  assert 8<=size<=end-pos
  for j in range(pos+8,pos+size,2):
   a=read(j,2)
   if a==0:continue
   assert a>>12==10
   target=base+page+(a&4095)
   store(target,read(target)+delta)
  pos+=size
 return base+ui(16),ui(56)
ST=alloc(160)
BS=alloc(512)
store(ST,0x5453595320494249)
store(ST+8,0x20046,4)
store(ST+88,alloc(240))
store(ST+96,BS)
store(BS,0x56524553544f4f42)
store(BS+8,0x20046,4)
traps=0x1800000
def stub(n):
 put(traps+4*n,b'\xc0\x03\x5f\xd6')
 return traps+4*n
for i in range(44):store(BS+24+8*i,stub(i))
uni=(d/'UniXNU.efi').read_bytes()
driver=(d/'DarwinBoot.efi').read_bytes()
kernel=(d/'fixture.macho').read_bytes()
adt=(d/'tree.template').read_bytes()
from adt import decode
import secrets
props,idx=decode(adt)
seed_at=idx['/chosen/random-seed']
assert props['/chosen']['random-seed']==bytes(256)
# Boot Services are stubs. The RNG driver is compiled ARM64 code.
rng_image=(d/'OlivineRngDxe.efi').read_bytes()
rng_base=0x1300000
rng_case=sys.argv[2] if len(sys.argv)>2 else 'fresh'
unavailable={'no_smccc':1,'old_smccc':1,'missing':2,'unsupported_version':2,'no_rnd64':3}
bad=['zero','ones','repeat','late_error','bad_status','exhausted','stall_error']
assert rng_case in [*unavailable,*bad,'fresh','retry','api']
requests=[]
chunks=[]
stalls=0
rng_used=0
efi_err=1<<63
pa=0xd1004000
u.mem_map(pa,0x10000000)
exited=False
allocated=False
loader=0
drive=(d/'J716fIoConsoleBdsDxe.efi').read_bytes()
entries={}
protos={}
def load(b,handle,parent,base):
 entry,size=image(b,base)
 entries[handle]=entry
 li=alloc(128)
 for pos,v in [(8,parent),(16,ST),(24,44),(64,base),(72,size)]:store(li+pos,v)
 protos[handle,'5b1b31a1']=li
load(drive,11,0,0x1000000)
load(rng_image,77,0,rng_base)
load(driver,66,0,0x1200000)
fv=alloc(104)
store(fv+16,stub(60))
store(fv+24,stub(61))
protos[44,'220e73b6']=fv
protos[44,'09576e91']=alloc(4,b'\x7f\xff\x04\x00')
gop=alloc(40)
store(gop+16,stub(62))
mode=alloc(48)
store(gop+24,mode)
store(mode+8,alloc(36,st.pack('<9I',0,2560,1536,1,0,0,0,0,2560)))
store(mode+16,36)
store(mode+24,0x9c000000)
store(mode+32,0xf00000)
bds=0
ticks=blts=0
notfound=(1<<63)+14
def service(k,a,b,c,e,f,g,h,j):
 global stalls,bds,ticks,blts,loader,exited,allocated
 assert not exited
 if k==2:
  assert not allocated and (a,b,c,read(e))==(2,1,0x10000,pa)
  print('PASS 256 MiB AllocateAddress inside reserved-checked RAM')
  allocated=True
  return 0
 if k==4:
  mm=st.pack('<IIQQQQQ',7,0,0xd0000000,0,0x18000,0x8,0) if not allocated else st.pack('<IIQQQQQ',1,0,pa,0,0x10000,0x8,0)
  old=read(a);store(a,len(mm));store(e,48);store(f,1,4)
  if old<len(mm):return (1<<63)+5
  put(b,mm);store(c,0x1234)
  return 0
 if k==26:
  assert a==66 and b==0x1234 and ticks==40 and blts>0 and allocated
  print('PASS UniXNU countdown, DarwinBoot protocol, Mach-O, ADT and ExitBootServices request')
  exited=True
  u.emu_stop()
  return 0
 if k==5:store(c,alloc(b))
 elif k in (6,8,10,11,29,30):pass
 elif k in (7,43):store(f,alloc(32))
 elif k==9:
  ticks+=1
  assert ticks<=60
  store(c,0)
 elif k==13:
  if tag(b)=='3152bca5':
   assert guid(b)=='3152bca5-eade-433d-862e-c01cdc291f44' and read(a)==77 and c==0
   assert rng_base<=e<rng_base+0x10000
   assert len(requests)==3 and (77,tag(b)) not in protos
  if not read(a):store(a,55)
  protos[read(a),tag(b)]=e
 elif k in (16,32):
  if (a,tag(b)) not in protos:return notfound
  store(c,protos[a,tag(b)])
 elif k==22:
  assert get(c,2)==b'\x04\x06'
  if b==11:
   assert tag(c+4)=='9b665204' and f==len(uni) and get(e,f)==uni
   print('PASS BDS LoadImage source buffer equals UniXNU.efi')
   load(uni,22,b,0x1100000)
   store(g,22)
  else:raise AssertionError('unexpected image')
 elif k==23:
  assert a==22
  u.emu_stop()
  return a
 elif k==36:
  handles=sorted(set(x for x,y in protos if not a or y==tag(b)))
  if not handles:return notfound
  store(e,len(handles));store(f,alloc(len(handles)*8,st.pack('<'+'Q'*len(handles),*handles)))
 elif k==37:
  if tag(a)=='3152bca5':
   if (77,tag(a)) not in protos:return notfound
   store(c,protos[77,tag(a)])
  elif tag(a)=='9042a9de':store(c,gop)
  elif tag(a)=='0f0a492e' and loader:store(c,loader)
  else:return notfound
 elif k==38:
  if tag(b)=='0f0a492e':loader=c
  else:bds=read(c)
 elif k==40:store(c,zlib.crc32(get(a,b)),4)
 elif k==61:
  if tag(b)=='9b665204' and c==0x10:buf=uni
  elif tag(b)=='b1188ae1' and c==0x19:buf=kernel
  else:raise AssertionError(('bad fv',tag(b),c))
  assert e==0
  store(f,alloc(len(buf),buf));store(g,len(buf))
 elif k==62:blts+=1
 elif k==28:
  assert a==50
  stalls+=1
  if rng_case=='stall_error':return efi_err+7
 else:raise AssertionError(('unexpected service',k))
 return 0
def on_stub(cpu,addr,size,unused):
 res=service((addr-traps)//4,*(r(X+i) for i in range(8)))
 w(X,res)
u.hook_add(UC_HOOK_CODE,on_stub,begin=traps,end=traps+0x400)
def run(addr,handle):
 w(SP,sp);w(LR,0x1900000);w(X,handle);w(X+1,ST)
 try:u.emu_start(addr,0x1900000,timeout=35000000)
 except Exception:
  print('pc',hex(r(PC)),'lr',hex(r(LR)))
  raise
 return r(X)
def smc(cpu,addr,size,unused):
 # Trap the one SMC instruction inside ArmSmcLib. No host SMC can run.
 fid,arg=r(X),r(X+1)
 assert not exited and not allocated and all(r(X+i)==0 for i in range(2,8))
 i=len(requests)
 requests.append((fid,arg))
 result=0
 for j in range(1,4):w(X+j,0)
 if i==0:
  assert (fid,arg)==(0x80000000,0)
  result={'no_smccc':-1,'old_smccc':0x10000}.get(rng_case,0x10001)
 elif i==1:
  assert (fid,arg)==(0x84000050,0)
  result={'missing':-1,'unsupported_version':0x20000}.get(rng_case,0x10000)
 elif i==2:
  assert (fid,arg)==(0x84000051,0xc4000053)
  result=-1 if rng_case=='no_rnd64' else 0
 else:
  assert fid==0xc4000053 and arg==192 and rng_case not in unavailable
  assert len(requests)<120
  if rng_case in ('exhausted','stall_error') and len(chunks)==3:result=-3
  elif rng_case=='late_error' and len(chunks)==10:result=-1
  elif rng_case=='bad_status':result=1
  elif rng_case=='retry' and i in (3,4,12):result=-3
  if result==0:
   block=secrets.token_bytes(24)
   if rng_case=='zero':block=bytes(24)
   if rng_case=='ones':block=b'\xff'*24
   if rng_case=='repeat' and chunks:block=chunks[-1]
   chunks.append(block)
   for j,val in enumerate(st.unpack('<QQQ',block)):w(X+3-j,val)
 w(X,result & 0xffffffff)
 w(PC,addr+4)
sites=[i for i in range(rng_base,rng_base+0x10000,4) if read(i,4)==0xd4000003]
assert len(sites)==1
u.hook_add(UC_HOOK_CODE,smc,begin=sites[0],end=sites[0])
status=run(entries[77],77)
rng=protos.get((77,'3152bca5'))
if rng_case in unavailable:
 assert status==efi_err+3 and rng is None and len(requests)==unavailable[rng_case]
else:
 assert status==0 and rng and len(requests)==3
 assert all(rng_base<=read(rng+j)<rng_base+0x10000 for j in (0,8))
if rng_case=='api':
 def invoke(func,*args):
  for j,v in enumerate(args):w(X+j,v)
  w(SP,sp);w(LR,0x1900000)
  u.emu_start(read(rng+func),0x1900000,count=100000,timeout=3000000)
  assert r(PC)==0x1900000
  return r(X)
 n=alloc(8);alg=alloc(16);other=alloc(16);buf=alloc(260)
 assert invoke(0,rng,n,0)==efi_err+5 and read(n)==16
 assert invoke(0,rng,0,alg)==efi_err+2
 assert invoke(0,rng,n,0)==efi_err+2
 assert invoke(0,rng,n,alg)==0 and guid(alg)=='e43176d7-b6e8-4827-b784-7ffdc4b68561'
 assert invoke(8,rng,other,10,buf)==efi_err+3
 assert invoke(8,rng,0,0,buf)==efi_err+2
 assert invoke(8,rng,0,10,0)==efi_err+2
 assert invoke(8,0,0,10,buf)==efi_err+2
 assert len(requests)==3
 for length in [1,7,8,23,24,25,48,49,255,256,257]:
  sent=b'!'*260
  put(buf,sent)
  start=len(chunks)
  assert invoke(8,rng,alg,length,buf+1)==0
  assert len(chunks)-start==(length+23)//24
  assert get(buf,260)==sent[:1]+b''.join(chunks[start:])[:length]+sent[1+length:]
 print('PASS EFI GetInfo, algorithm selection, invalid inputs and 11 unaligned lengths with guard bytes')
 sys.exit(0)
output=[]
def watch_rng(cpu,addr,size,unused):
 global rng_used
 assert (r(X),r(X+1),r(X+2))==(rng,0,256) and not rng_used
 output.append(r(X+3))
 assert get(output[0],256)==bytes(256)
 rng_used+=1
if rng:
 u.hook_add(UC_HOOK_CODE,watch_rng,begin=read(rng+8),end=read(rng+8))
assert run(entries[66],66)==0 and loader
assert run(entries[11],11)==0 and bds
if rng_case not in ('fresh','retry'):
 # Stop at the timer read of the firmware's local return/reset path.
 stop=[]
 def delay(u,addr,size,unused):
  stop.append(addr)
  u.emu_stop()
 for addr in range(0x1000000,0x1010000,4):
  if read(addr,4)&0xffffffe0==0xd53be000:u.hook_add(UC_HOOK_CODE,delay,begin=addr,end=addr)
 run(bds,0)
 assert stop and rng_used==int(rng_case not in unavailable)
 if rng_used:assert get(output[0],256)==bytes(256)
 assert stalls=={'exhausted':7,'stall_error':1}.get(rng_case,0)
 if rng_case=='late_error':assert len(chunks)==10
 if rng_case=='exhausted':assert len(requests)==14
 assert not allocated and not exited and 22 not in entries
 print('PASS EFI RNG',rng_case,'BDS aborted before loading UniXNU and before allocating the kernel window')
 sys.exit(0)
assert run(bds,0)==22
assert len(chunks)==11 and stalls==(3 if rng_case=='retry' else 0)
entropy=b''.join(chunks)[:256]
print('PASS OlivineRngDxe',rng_case,'firmware transport simulated, 11 blocks, retries',stalls)
assert run(entries[22],22)==0 and exited
pc=r(LR)
insn=bytes.fromhex('df4f03d5')
def at_enter(cpu,addr,size,opaque):
 if r(X+1)==pa+0x1000: u.emu_stop()
for i in range(0,0x10000,4):
 if get(0x1200000+i,4)==insn:u.hook_add(UC_HOOK_CODE,at_enter,begin=0x1200000+i,end=0x1200000+i)
u.emu_start(pc,0x1900000,timeout=5000000)
arg,entry,base,span,video,vlen=[r(X+i) for i in range(6)]
print('DarwinEnter',*[hex(i) for i in [arg,entry,base,span,video,vlen]])
assert entry==pa+0x1000 and base==pa and span==0x10000000 and video==0x9c000000 and vlen==0xf00000
assert read(arg)==0x20002 and read(arg+8)==0xfffffe0007004000 and read(arg+16)==pa and read(arg+24)==span
assert rng_used==1
assert read(arg+0x478)==span and read(arg+0x470)==0 and get(arg+108,3)==b'-v\0'
assert read(arg+0x68,4)==len(adt)
tree=read(arg+0x60)-read(arg+8)+pa
expected=adt[:seed_at]+entropy+adt[seed_at+256:]
assert get(tree,len(adt))==expected
assert get(entry,256)==kernel[4096:4096+256]
print('PASS unmodified DarwinBoot, boot_args 0x480, EFI RNG bytes verified, ADT length',len(adt))
def probe(code,mem=None):
 if mem is not None:
  at,data=mem
  orig=get(at,len(data))
  put(at,data)
 w(X,arg);w(SP,pa+0x200000);w(LR,0x1900000)
 u.emu_start(entry,0x1900000,count=50000,timeout=3000000)
 assert r(PC)==0x1900000 and r(X)==code,(hex(r(PC)),r(X),code)
 if mem is not None:put(at,orig)
probe(0)
print('PASS freestanding ARM64 test reader compiled with Apple xnu-12377.121.6 boot.h, Lenovo display, memory and interrupts')
for code,mem,why in [(11,(arg+0x478,bytes(8)),'missing memSizeActual'),(13,(arg+0x48,st.pack('<Q',1600)),'wrong display height'),(15,(arg+0x68,st.pack('<I',12)),'truncated tree'),(16,(tree+idx['/chosen/dram-size'],st.pack('<Q',0x980000000)),'Pipa memory span'),(17,(tree+idx['/arm-io/intc/reg'],bytes(8)),'bad GIC register'),(18,(tree+seed_at,bytes(256)),'zero RNG data')]:
 probe(code,mem)
 print('PASS rejected',why,code)
probe(0)
print('PASS clean replay after six negative cases. No XNU or OS executed.')
