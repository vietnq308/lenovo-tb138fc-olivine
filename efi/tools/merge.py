"""Read the verified ZUI .820 board files and merge DTB0+DTBO9 in scratch only."""
import sys,hashlib,struct,subprocess,os
from pathlib import Path
from fdt import parse,u32
if not __debug__: raise RuntimeError("assertions required")
base=Path(__file__).resolve().parents[1]
def extract(images,out):
    hashes={name:d for d,name in (r.split() for r in (base/'fixtures/baseline.sha256').read_text().splitlines())}
    def image(name):
        b=(images/name).read_bytes()
        if hashlib.sha256(b).hexdigest()!=hashes[name]:raise ValueError('Input does not match TB138FC .820: '+name)
        return b
    b,o=image('boot_a.img'),image('dtbo_a.img')
    def word(i):return struct.unpack_from('<I',b,i)[0]
    assert b[:8]==b'ANDROID!' and word(40)==2 and word(36)==4096
    pos=4096+sum((word(i)+4095)&~4095 for i in [8,16,24,1632])
    assert u32(b,pos)==0xd00dfeed and u32(b,pos+4)<=word(1648)
    assert u32(o,0)==0xd7b7ab1e and u32(o,16)>9 and u32(o,12)>=32
    n,p=struct.unpack_from('>II',o,u32(o,20)+9*u32(o,12))
    assert p+n<=len(o) and u32(o,p)==0xd00dfeed
    parts=[b[pos:pos+u32(b,pos+4)],o[p:p+n]]
    for i,x in enumerate(parts):
        parse(x)
        (out/('base.dtb','mtp.dtbo')[i]).write_bytes(x)
    subprocess.run(['fdtoverlay','-i','base.dtb','-o','merged.dtb','mtp.dtbo'],cwd=out,check=True)
    return parse((out/'merged.dtb').read_bytes())
if __name__=='__main__':
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    t=extract(Path(sys.argv[1]),out)
    print('PASS .820 DTB 0 + DTBO 9, merged nodes',len(t))
