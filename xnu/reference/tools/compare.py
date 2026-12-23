"""Compare arm64e Mach-O code sections from two local compile trials, ignoring debug paths."""
import sys,hashlib,json,struct
from pathlib import Path
if not __debug__:raise RuntimeError('Enable assertions')
prefix='obj/DEVELOPMENT_ARM64_VMAPPLE/'
objects=[prefix+part+'/DEVELOPMENT/'+name+'.o' for part,names in [('osfmk',['arm_init','arm_vm_init']),('pexpert',['device_tree','pe_identify_machine','pe_init'])]for name in names]
objects+=['trial-olivine/pe_identify_machine.o']+['driver-check/'+n+'.o'for n in ('ArmDTPlatform','ArmCpu','ArmCpuCatalog')]
def section(p):
 data=p.read_bytes()
 magic,arch,sub,kind,n,size=struct.unpack_from('<6I',data)
 assert (magic,arch,sub&0xffffff,kind)==(0xfeedfacf,0x100000c,2,1) and 32+size<=len(data)
 pos=32
 found=[]
 for _ in range(n):
  op,count=struct.unpack_from('<II',data,pos)
  assert 8<=count<=32+size-pos
  if op==0x19:
   total=struct.unpack_from('<I',data,pos+64)[0]
   assert count==72+80*total
   for j in range(total):
    s,seg,addr,length,off=struct.unpack_from('<16s16sQQI',data,pos+72+80*j)
    if (s.rstrip(b'\0'),seg.rstrip(b'\0'))==(b'__text',b'__TEXT'):
     assert length and off+length<=len(data)
     found.append(data[off:off+length])
  pos+=count
 assert pos==32+size and len(found)==1
 return found[0]
out=[]
for name in objects:
 a,b=[section(Path(root)/name) for root in sys.argv[1:]]
 out.append(dict(object=name,match=a==b,text_bytes=len(a),sha256=hashlib.sha256(a).hexdigest()))
print(json.dumps({'comparison':'__TEXT,__text only, before relocation','objects':out},indent=2))
sys.exit(any(not item['match'] for item in out))
