"""Construct a zero-seed ADT template. EFI must supply 256 random bytes just before use."""
from pathlib import Path
import struct,tomllib,sys,os,hashlib
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
def decode(blob):
    nodes={};offsets={}
    def read(i,parent,depth):
        assert depth<16 and i+8<=len(blob)
        n,m=struct.unpack_from('<II',blob,i);i+=8
        props={};positions={}
        assert 1<=n<=512 and m<256
        for _ in range(n):
            a,z=struct.unpack_from('<32sI',blob,i);i+=36
            key=a.split(b'\x00')[0].decode()
            assert key and key not in props and z<=len(blob)-i
            props[key]=blob[i:i+z];positions[key]=i
            i+=(z+3)&~3
        path=(parent+'/'+props['name'].rstrip(b'\0').decode()) if depth else ''
        assert path not in nodes
        nodes[path]=props
        for k,v in positions.items():offsets[path+'/'+k]=v
        for _ in range(m):i=read(i,path,depth+1)
        return i
    assert read(0,'',0)==len(blob)
    return nodes,offsets
def build(dtb):
    from unixnu import devicetree as dt
    config=tomllib.loads((root/'board.toml').read_text())
    raw=dt.generate(dtb,config)
    n,o=decode(raw)
    assert n['']['model']==b'Lenovo TB138FC\0' and n['']['compatible']==b'lenovo,olivine\0qcom,sm8250\0'
    assert struct.unpack('<QQQ',n['/arm-io']['ranges'])==(0,0x17000000,0x1000000)
    assert struct.unpack('<QQQQ',n['/arm-io/intc']['reg'])==(0xa00000,65536,0xa60000,0x100000)
    assert struct.unpack('<Q',n['/arm-io/intc']['redistributor-stride'])[0]==0x20000
    assert n['/psci']['method']==b'smc\0'
    for i in range(8):
        c=n['/cpus/cpu'+str(i)]
        assert struct.unpack('<I',c['reg'])[0]==i*256
        assert struct.unpack('<I',c['timebase-frequency'])[0]==19200000
        assert c['state']==(b'waiting\0' if i else b'running\0')
        assert struct.unpack('<I',c['cluster-type'])[0]==ord('E' if i<4 else 'P')
    assert not any(p.startswith('/arm-io/') and p!='/arm-io/intc' for p in n)
    for k,x in [('dram-base',0xd0000000),('dram-size',0x18000000),('darwinboot-memory-size',0x10000000)]:
        assert struct.unpack('<Q',n['/chosen'][k])[0]==x
    assert len(n['/chosen']['random-seed'])==256
    seed=o['/chosen/random-seed']
    return raw[:seed]+bytes(256)+raw[seed+256:],seed
if __name__=='__main__':
    d=Path(sys.argv[1])
    a,pos=build(d/'olivine.dtb')
    assert build(d/'olivine.dtb')==(a,pos)
    (d/'tree.template').write_bytes(a)
    print("PASS Apple tree, GICv3, 8 CPU entries, PSCI, no storage or network, 256-byte placeholder",len(a),pos)
