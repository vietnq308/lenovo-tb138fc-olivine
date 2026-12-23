import struct, pathlib, re, hashlib
def u32(b,i):
    return struct.unpack_from('>I',b,i)[0]
def parse(b):
    magic,size,pos,names,rs,version,minver,cpu,nstrings,nstruct=struct.unpack_from('>10I',b)
    assert magic==0xd00dfeed and size<=len(b) and names+nstrings<=size and pos+nstruct<=size
    end=pos+nstruct
    tree={};stack=[]
    while pos+4<=end:
        code=u32(b,pos);pos+=4
        if code==1:
            e=b.index(0,pos,end)
            stack.append(b[pos:e].decode());pos=(e+4)&~3
            tree['/'.join(stack) or '/']={}
        elif code==2:stack.pop()
        elif code==3:
            n,s=struct.unpack_from('>II',b,pos);pos+=8
            p=names+s
            prop=b[p:b.index(0,p,names+nstrings)].decode()
            assert pos+n<=end
            tree['/'.join(stack) or '/'][prop]=b[pos:pos+n];pos=(pos+n+3)&~3
        elif code==4:pass
        elif code==9:return tree
        else: raise ValueError(code)
    raise ValueError('truncated FDT')
def fmt(x):
    if not x:return ''
    if x.endswith(b'\0') and re.fullmatch(rb'[\x20-\x7e\n\x00]+',x) and x[0]:return x[:-1].decode().replace('\0','|')
    if len(x)%4==0: return ' '.join(hex(i[0]) for i in struct.iter_unpack('>I',x))
    return x.hex()
def get_trees(boot,dtbo,idx=0,ov=9):
    b=pathlib.Path(boot).read_bytes();o=pathlib.Path(dtbo).read_bytes()
    assert b[:8]==b'ANDROID!' and struct.unpack_from('<I',b,40)[0]==2
    pg=struct.unpack_from('<I',b,36)[0]
    assert pg in [2048,4096,8192,16384,65536]
    start=pg+sum((struct.unpack_from('<I',b,f)[0]+pg-1)//pg*pg for f in (8,16,24,1632))
    dsize=struct.unpack_from('<I',b,1648)[0]
    assert start+dsize<=len(b)
    p=start
    for _ in range(idx):
        assert u32(b,p)==0xd00dfeed
        p+=u32(b,p+4)
    assert p+u32(b,p+4)<=start+dsize
    assert u32(o,0)==0xd7b7ab1e and 0<=ov<u32(o,16) and u32(o,12)>=32
    n,off=struct.unpack_from('>II',o,u32(o,20)+ov*u32(o,12))
    assert off+n<=len(o)
    return parse(b[p:p+u32(b,p+4)]),parse(o[off:off+n])
