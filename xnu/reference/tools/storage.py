"""Compare stock olivine DTB (DTB 0 + DTBO 9) with the two I001 device descriptions offline."""
from pathlib import Path
import os,sys,tomllib,json,struct
if not __debug__:raise RuntimeError('Enable assertions')
i=Path(os.environ['I001']).resolve()
sys.path.insert(0,str(i/'tools'))
from fdt import parse
from adt import decode
f=Path(sys.argv[1])
assert f.is_file() and f.stat().st_size<16*1024*1024
stock=parse(f.read_bytes())
board=parse((Path(os.environ['BOARD_BUILD']).resolve()/'olivine.dtb').read_bytes())
tree,_=decode((Path(os.environ['BOARD_BUILD']).resolve()/'tree.template').read_bytes())
def strings(b):
 assert b.endswith(b'\x00')
 return b[:-1].decode().split('\x00')
def values(b):return [v for v, in struct.iter_unpack('>I',b)]
def describe(node):
 return dict(compatible=strings(node['compatible']),clocks=strings(node['clock-names']),reg_names=strings(node['reg-names']),reg32_cells=[hex(n) for n in values(node['reg'])],supplies=sorted(k for k in node if k.endswith('-supply')))
ctrl=stock['/soc/ufshc@1d84000']
phys=[v for v in stock.values() if v.get('phandle')==ctrl['phys']]
assert len(phys)==1
phy=phys[0]
assert ctrl['status']==phy['status']==b'ok\0'
assert ctrl['compatible']==b'qcom,ufshc\0' and phy['compatible']==b'qcom,ufs-phy-qmp-v4\0'
assert ctrl['reg'][-8:]==phy['reg'][-8:] and ctrl['reg'][:8]!=phy['reg'][:8]
assert ctrl['interrupts']==struct.pack('>III',0,265,4) and values(ctrl['lanes-per-direction'])==[2]
desc=board['/soc/ufs@1d84000']
assert ctrl['compatible']==desc['compatible'] and ctrl['interrupts']==desc['interrupts'] and desc['status']==b'disabled\0'
assert list(struct.unpack('>QQQQ',desc['reg']))==values(ctrl['reg'])
assert all('ufs' not in path.lower() and b'ufshc' not in props.get('compatible',b'') for path,props in tree.items())
components=tomllib.loads(Path(sys.argv[2]).read_text())['component']
drivers=[c for c in components if c['kind']=='driver' and 'ufs' in c['id'].lower()]
assert [c['id']for c in drivers]==['ShengUfs'] and drivers[0]['verified_devices']==['sheng']
print(json.dumps(dict(stock_host=describe(ctrl),stock_phy=describe(phy),lanes_per_direction=2,interrupt_cells=[0,265,4],shared_reg_name='ufs_ice',i001_status='disabled in FDT and absent from ADT',catalog=[{key:c[key] for key in ['id','scope','revision','hardware','board_dependencies','verified_devices']}for c in drivers],olivine_driver_verified=False,physical_access=False),indent=2))
