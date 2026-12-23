"""Cross-check the generated hardware DTB against the complete stock Android tree."""
from fdt import parse,fmt
from pathlib import Path
import sys,struct,json,hashlib
if not __debug__:raise RuntimeError('assertions required')
r=Path(__file__).resolve().parents[1]
def nums(t):return tuple(z[0] for z in struct.iter_unpack('>I',t))
def regs(t):
    a=nums(t)
    assert len(a)%4==0
    return tuple((a[j]<<32)|a[j+1] for j in range(0,len(a),2))
def verify(o,s):
    assert o['/']['model']==b'Lenovo TB138FC\0'
    assert o['/']['compatible']==b'lenovo,olivine\0qcom,sm8250\0'
    assert o['/psci']['method']==s['/psci']['method']==b'smc\0'
    assert o['/cpus']['timebase-frequency']==s['/soc/timer']['clock-frequency']
    for i in range(8):
        key=f'/cpus/cpu@{i*256:x}'
        assert nums(o[key]['reg'])==(i*256,) and nums(s[key]['reg'])==(0,i*256)
        assert o[key]['unixnu,cluster-type']==(b'E\0' if i<4 else b'P\0')
    assert len([x for x in o if x.startswith('/cpus/cpu@')])==8
    assert o['/timer']['interrupts']==s['/soc/timer']['interrupts']
    assert o['/timer']['clock-frequency']==s['/soc/timer']['clock-frequency']
    g='/soc/interrupt-controller@17a00000'
    assert o[g]['redistributor-stride']==s[g]['redistributor-stride']
    assert o['/timer']['interrupt-parent']==o[g]['phandle']
    selected={'interrupt-controller@17a00000':'interrupt-controller@17a00000','spi@980000':'spi@980000','ufs@1d84000':'ufshc@1d84000','display@ae00000':'qcom,mdss_mdp@ae00000','gpu@3d00000':'qcom,kgsl-3d0@3d00000'}
    for left,right in selected.items():
        a,b=o['/soc/'+left],s['/soc/'+right]
        assert regs(a['reg'])==nums(b['reg']) and a['compatible']==b['compatible']
        if 'interrupts' in a:assert a['interrupts']==b['interrupts'] and a['interrupt-parent']==o[g]['phandle']
        if 'reg-names' in a:assert a['reg-names']==b['reg-names']
        if not left.startswith('interrupt-controller'):assert a['status']==b'disabled\0'
    t=o['/soc/spi@980000/touchscreen@0']
    for k in ('compatible','reg','spi-max-frequency','goodix,panel-max-x','goodix,panel-max-y'):
        assert t[k]==s['/soc/spi@980000/goodix-berlin@0'][k]
    assert t['status']==b'disabled\0'
    assert [x for x in o if 'unixnu,adt-name' in o[x]]==[g]
    a=json.loads((r/'fixtures/a002.json').read_text())
    total=int(a['display_hex'][2][0],16)
    banks=[tuple(int(x,16) for x in y) for y in a['display_hex'][3:]]
    assert sum(n for _,n in banks)==total
    base,size=regs(o['/memory@d0000000']['reg'])
    assert sum(v.get('device_type')==b'memory\0' for v in o.values())==1
    assert any(start<=base and base+size<=start+n for start,n in banks)
    m=json.loads((r/'fixtures/uefi-map.json').read_text())
    assert any(x[0]=='High RAM' and x[6]=='Conv' and x[1:3]==[base,size] for x in m)
    assert not any((start<base+size and start+n>base) for key,v in s.items() if key.startswith('/reserved-memory/') and 'reg' in v for start,n in struct.iter_unpack('>QQ',v['reg']))
    assert regs(s['/reserved-memory/cont_splash_region@9c000000']['reg'])==(0x9c000000,int(a['display_hex'][2][1],16))
    assert banks[1][0]-sum(banks[0])==0x4500000
    assert 2560*1536*4<0x2300000
def tests(d):
    s=parse((d/'merged.dtb').read_bytes())
    o=parse((d/'olivine.dtb').read_bytes())
    verify(o,s)
    print('PASS merged DTB0+DTBO9',len(s),'nodes. Eight MPIDRs, PSCI, timer, GIC and redistributor stride')
    print('PASS SPI, Goodix, UFS, DPU, GPU addresses and IRQs match Android. Disabled peripherals stay private')
    print('PASS memory in 384 MiB UEFI conventional RAM, splash and 69 MiB gap excluded')
    for key,prop,x in [('/memory@d0000000','reg',struct.pack('>QQ',0x80000000,0x980000000)),('/memory@d0000000','reg',struct.pack('>QQ',0xb0000000,0x18000000)),('/cpus/cpu@700','reg',bytes(4)),('/soc/ufs@1d84000','status',b'okay\0'),('/soc/spi@980000/touchscreen@0','compatible',b'novatek,nt36532\0'),('/timer','clock-frequency',struct.pack('>I',24000000))]:
        corrupt={**o,key:{**o[key],prop:x}}
        try:verify(corrupt,s)
        except AssertionError:print('PASS mismatch rejected',key,prop)
        else:raise RuntimeError('accepted mismatch')
if __name__=='__main__':tests(Path(sys.argv[1]))
