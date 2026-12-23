"""Offline GPT and digest audit. Does not open any physical device."""
import struct,json,hashlib,zlib,sys
from pathlib import Path
if not __debug__: raise RuntimeError('Enable assertions')
src=Path(sys.argv[1]);ref=Path(sys.argv[2])
index=(ref/'baseline.sha256').read_bytes()
assert index==(ref/'readback.sha256').read_bytes()
known={name:h for h,name in (line.split('  ') for line in index.decode().splitlines())}
assert len(known)==20
size=0
for name,digest in known.items():
 assert Path(name).name==name and (src/name).is_file()
 with (src/name).open('rb')as f:
  assert hashlib.file_digest(f,'sha256').hexdigest()==digest,name
 size+=(src/name).stat().st_size
assert size==461774848
print('PASS offline files match all 20 original and G001 readback hashes',size,file=sys.stderr)
def hdr(data):
 h=bytearray(data[:92])
 magic,rev,n,crc,res,lba,alt,first,last,guid,table,count,entry,pc=struct.unpack('<8sIIIIQQQQ16sQIII',h)
 assert magic==b'EFI PART' and rev==65536 and n==92 and res==0
 struct.pack_into('<I',h,16,0)
 assert zlib.crc32(h)==crc and 1<=count<=128 and entry==128
 return lba,alt,first,last,guid,table,count,entry,pc
luns=[]
for i in range(6):
 a=(src/f'gpt_main{i}.bin').read_bytes()
 b=(src/f'gpt_backup{i}.bin').read_bytes()
 assert len(a)==6*4096 and len(b)==5*4096
 x=hdr(a[4096:]);y=hdr(b[-4096:])
 assert x[0]==y[1]==1 and x[1]==y[0] and x[2:5]==y[2:5] and x[6:]==y[6:]
 assert x[5]==2 and y[5]==x[1]-4
 n=x[6]*x[7]
 buf=a[8192:8192+n]
 assert buf==b[:n] and zlib.crc32(buf)==x[8]
 first,last=x[2],x[3]
 entries=[]
 for pos in range(0,len(buf),128):
  row=buf[pos:pos+128]
  if row[:16]==bytes(16):continue
  m,t=struct.unpack_from('<QQ',row,32)
  assert first<=m<=t<=last
  name=row[56:].decode('utf-16-le').split('\x00')[0]
  entries.append((m,t,name))
 cur=first;gaps=[];parts={}
 for start,end,label in sorted(entries):
  assert cur<=start
  gaps.append((start-cur)*4096)
  cur=end+1
  if label in ('userdata','super','boot_a','boot_b','recovery_a','recovery_b','esp'):
   parts[label]=(end-start+1)*4096
 gaps.append((last-cur+1)*4096)
 luns.append(dict(lun=i,gpt_mirror_ok=True,partition_count=len(entries),largest_unallocated_bytes=max(gaps),selected_sizes_bytes=parts))
assert not luns[0]['largest_unallocated_bytes'] and luns[0]['selected_sizes_bytes']['recovery_a']==100*1024**2
print(json.dumps(dict(offline_hash_matches=20,checked_bytes=size,block_bytes=4096,luns=luns),indent=2))
