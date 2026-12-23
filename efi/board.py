"""Generate the I001 UniXNU olivine target in a clean disposable uefi-j716f checkout."""
from pathlib import Path
import json,os,shutil,subprocess
root=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError("Enable assertions")
src=Path(os.environ["SOURCES"]).resolve()
tree=src/'uefi-j716f'
def rev(cwd):
    return subprocess.check_output(['git','rev-parse','HEAD'],cwd=cwd,text=True).strip()
assert rev(tree)=='247bce6b5454237165e1aef3c168ca018d56c075'
assert rev(src/'mu')=='cfb93724a06ff86ff5ba971413368a7809ee42a5'
assert rev(src/'UniXNU')=='484b8a6c688ff05271750ee98a81ebfb4a422453'
dest=tree/'Platforms/Lenovo/olivinePkg'
if dest.exists(): raise SystemExit('Use a fresh disposable checkout for board generation.')
shutil.copytree(dest.with_name('j716fPkg'),dest,ignore=shutil.ignore_patterns('tests','*.md','DeviceBuild.py'))
for file in list(dest.rglob('*')):
    if not file.is_file() or file.suffix=='.json':continue
    s=file.read_text().replace('j716fPkg/', 'olivinePkg/').replace('j716f.fdf','olivine.fdf')
    if file.suffix=='.dsc':
        s=s.replace('= j716f\n','= olivine\n').replace('Build/j716fPkg','Build/olivinePkg')
        s=s.replace('F8033398-C96B-45AC-B35D-10223A06A3A6','597B7593-7528-4221-AB4D-8455A3055E95')
        s=s.replace('Xiaoxin Pad Pro 2021','Xiaoxin Pad Pro 2022').replace('"j716f"','"olivine"')
        s=s.replace('TB-J716F','TB138FC').replace('J716F UniXNU','TB138FC bring-up').replace('PcdFrameBufferHeight|1600','PcdFrameBufferHeight|1536')
        s=s.replace('PcdCPUCoresStackBase|0x9FF90000','PcdCPUCoresStackBase|0xA0800000')
    if file.name in ('FrameBufferSerialPortLib.c','J716fInheritedFb.c'):
        s=s.replace('!= 1600','!= 1536').replace('2560x1600','2560x1536').replace('J716F V8','OLIVINE')
    if file.name=='MemoryMapLib.c':
        s=s.replace('{"UEFI Stack", 0x9FF90000, 0x00040000, AddMem, SYS_MEM, SYS_MEM_CAP, BsData','{"Former Stack", 0x9FF90000, 0x00040000, AddMem, SYS_MEM, SYS_MEM_CAP, Reserv')
        s=s.replace('  {"Kernel", 0xA0000000, 0x10000000,', '''  {"Loader", 0xA0000000, 0x00800000, AddMem, SYS_MEM, SYS_MEM_CAP, Reserv, WRITE_BACK_XN},
  {"UEFI Stack", 0xA0800000, 0x00040000, AddMem, SYS_MEM, SYS_MEM_CAP, BsData, WRITE_BACK_XN},
  {"Kernel", 0xA0840000, 0x0F7C0000,''')
        s=s.replace('{"Boot Log",','{"Reserved pstore",')
        s=s.replace('Fixed reservations: TB-J716F ZUI 13.0.430 XBL/DTB.', 'TB138FC 8 GiB A002. No descriptor in the measured 69 MiB gap.')
        s=s.replace('0xB0080000, 0x0CB80000','0xB0100000, 0x0BA00000')
        s=s.replace('0x80884000, 0x00010000','0x80880000, 0x00014000')
        s=s.replace('0x9C000000, 0x02400000','0x9C000000, 0x02300000')
        s=s.replace('  {"DBI Dump"', '  {"DFPS", 0x9E300000, 0x00100000, AddMem, MEM_RES, UNCACHEABLE, Reserv, UNCACHED_UNBUFFERED_XN},\n  {"DBI Dump"')
        s=s.replace('  {"Low RAM 1"', '  {"Pstore tail", 0xB0080000, 0x00080000, AddMem, MEM_RES, UNCACHEABLE, Reserv, UNCACHED_UNBUFFERED_XN},\n  {"Low RAM 1"')
        s=s.replace('0xD0000000, 0x128000000, AddMem, SYS_MEM, SYS_MEM_CAP, Conv, WRITE_BACK_XN','0xD0000000, 0x18000000, AddMem, SYS_MEM, SYS_MEM_CAP, Conv, WRITE_BACK_XN')
    file.write_text(s)
    if file.stem=='j716f':file.rename(file.with_name('olivine'+file.suffix))
# Keep the vendor-specific code in its original package. Do not install its UFS hooks.
def filtered(rel,patterns):
    p=tree/rel
    old=subprocess.check_output(['git','show','HEAD:'+rel],cwd=tree).decode()
    if p.read_text()!=old:raise RuntimeError('Modified checkout: '+rel)
    p.write_text(''.join(line for line in old.splitlines(True) if not any(q in line for q in patterns)))
sec='Silicon/Silicium/SiliciumPkg/Sec/Sec'
filtered(sec+'.c',['J716fR35','J716FR35'])
filtered(sec+'.inf',['J716fR35'])
lib='Silicon/Qualcomm/KonaPkg/Library/PlatformSecLib/'
filtered(lib+'PlatformSecLib.inf',['R35','ArmSmmuDetachLib'])
filtered(lib+'PlatformSec.c',['J716fR35','ArmSmmuDetachLib','Capture/maintain','  DisableWatchDogTimer ();'])
cfg=tree/'Resources/Configs'
(cfg/'olivine.toml').write_text((cfg/'j716f.toml').read_text().replace('Experimental diagnostic placement','TB138FC I001 placement'))
import re
rows=[]
for line in (dest/'Library/MemoryMapLib/MemoryMapLib.c').read_text().splitlines():
    m=re.search(r'\{"([^"]+)", (0x[0-9a-fA-F]+), (0x[0-9a-fA-F]+), (.*)\}',line)
    if m:rows.append([m[1],int(m[2],16),int(m[3],16),*m[4].split(', ')])
assert len(rows)>30
assert all(b[1]>=a[1]+a[2] for a,b in zip(rows,rows[1:]) if a[1]>=0x80000000)
assert all(base+size <= 0xBBB00000 or base >= 0xC0000000 for _,base,size,*rest in rows)
assert next((r[1],r[2]) for r in rows if r[0]=='Low RAM 1')==(0xB0100000,0x0BA00000)
assert next(row[2] for row in rows if row[0]=='Display Reserved')>=2560*1536*4
(dest/'memory-map.json').write_text(json.dumps(rows,indent=2)+'\n')
handoff=dest/'Library/J716fEarlyHandoffLib'
shutil.copyfile(root/'OlivineGuard.h',handoff/'OlivineGuard.h')
p=handoff/'J716fEarlyHandoff.c'
text=p.read_text().replace('EFI_STATUS EFIAPI\nPrepareEarlyHandoff', '#include "OlivineGuard.h"\n\nEFI_STATUS EFIAPI\nPrepareEarlyHandoff')
text=text.replace('0xbcc00000ULL','0xbbb00000ULL').replace('0x200000000ULL','0x280000000ULL')
text=text.replace('Known physical banks, including the 52 MiB hole; never SKU rounding.', 'TB138FC A002 handoff. Reject the measured 69 MiB gap.')
assert '0xbbb00000ULL' in text and '0x280000000ULL' in text and '0xbcc00000ULL' not in text
text=text.replace('  End = mFdt + mFdtSize;', '''  if (!OlivineCheck (Fdt)) {
    return Reject ("olivine platform or RAM layout mismatch");
  }
  End = mFdt + mFdtSize;''')
assert 'OlivineCheck (Fdt)' in text and 'OlivineGuard.h' in text
p.write_text(text)
p=tree/(sec+'.c')
text=p.read_text().replace('  HandoffStatus = PrepareEarlyHandoff (gSecEntryArg0);','''  HandoffStatus = PrepareEarlyHandoff (gSecEntryArg0);
  // Do not touch the inherited framebuffer or log on an invalid platform.
  if (EFI_ERROR (HandoffStatus)) {
    CpuDeadLoop ();
    return;
  }''')
p.write_text(text)
# Give the Mu hardware reset interface a matching INF. Use the existing PSCI implementation.
reset=src/'mu/ArmPkg/Library/ArmPsciResetSystemLib'
desc=(reset/'ArmPsciResetSystemLib.inf').read_text()
desc=desc.replace(' = ResetSystemLib\n',' = HwResetSystemLib\n').replace('31db596f-cc80-47fd-849f-e6be5e9f7560','f4286a51-941c-43be-8790-3d00038a4504').replace(' = ArmPsciResetSystemLib\n',' = OlivineHwResetLib\n')
assert ' = HwResetSystemLib' in desc
(reset/'OlivineHwResetLib.inf').write_text(desc)
p=tree/'Silicon/Silicium/SiliciumPkg/SiliciumPkg.dsc.inc'
p.write_text(p.read_text().replace('HwResetSystemLib|ArmPkg/Library/ArmPsciResetSystemLib/ArmPsciResetSystemLib.inf','HwResetSystemLib|ArmPkg/Library/ArmPsciResetSystemLib/OlivineHwResetLib.inf'))
# Only one local filesystem, provided by BDS in RAM.
p=dest/'olivine.dsc'
s=p.read_text().split('[Components]')[0]+'''[Components]
  olivinePkg/Drivers/J716fInheritedFbDxe/J716fInheritedFbDxe.inf
  olivinePkg/Drivers/OlivineRngDxe/OlivineRngDxe.inf
  olivinePkg/Drivers/J716fIoConsoleBdsDxe/J716fIoConsoleBdsDxe.inf
  DarwinBootPkg/Driver/DarwinBoot.inf
  UniXNUPkg/Application/UniXNU/UniXNU.inf
'''
assert 'PcdCPUCoresStackBase|0xA0800000' in s
p.write_text(s)
for name in ('ENTRY_V15_DXE.inc','ENTRY_V15_APRIORI.inc'):
    p=dest/'Include'/name
    s=''.join(line for line in p.read_text().splitlines(True) if not any(bad in line for bad in ['#','!','UniXNU','J716fKeys','J716fHandoffDiagnostics','J716fR35Record','/Disk/','FatPkg/','/Console/']))
    before='  INF olivinePkg/Drivers/J716fIoConsoleBdsDxe/'
    assert s.count(before)==1
    s=s.replace(before,'  INF olivinePkg/Drivers/OlivineRngDxe/OlivineRngDxe.inf\n'+before)
    if name=='ENTRY_V15_DXE.inc':s+='  INF UniXNUPkg/Application/UniXNU/UniXNU.inf\n'
    p.write_text(s)
shutil.copytree(root/'OlivineRngDxe',dest/'Drivers/OlivineRngDxe')
d=dest/'Drivers/J716fIoConsoleBdsDxe'
shutil.copyfile(root/'screen.h',d/'screen.h')
shutil.copyfile(root/'RamMenu.c',d/'J716fIoConsoleBds.c')

buf=(root/'unixnu.toml').read_bytes()
assert 0<len(buf)<4096
(d/'TomlBytes.h').write_text('STATIC CONST UINT8 mConfig[]={'+','.join(str(n) for n in buf)+'};\n')
p=d/'J716fIoConsoleBdsDxe.inf'
s=p.read_text().replace('  J716fIoConsoleBds.c','  J716fIoConsoleBds.c\n  TomlBytes.h\n  screen.h')
s=s.replace('[LibraryClasses]', '[LibraryClasses]\n  BaseLib').replace('[Guids]','[Guids]\n  gEfiFileInfoGuid')
s=s.replace('[Protocols]','[Protocols]\n  gUniXNULoaderProtocolGuid\n  gEfiRngProtocolGuid\n  gEfiSimpleFileSystemProtocolGuid\n  gEfiLoadedImageProtocolGuid')
p.write_text(s)
p=tree/(sec+'.c')
shutil.copyfile(root/'screen.h',p.parent/'screen.h')
s='#include "screen.h"\n'+p.read_text()
s=s.replace('  EarlyLogSecCapture ();','').replace('  RamLogReset ();','  OStage("01   EDK II SEC");').replace('  EarlyLogSecPublish ();','  OStage("02   DXE MEMORY");')
s=s.replace('    CpuDeadLoop ();','    OStage("SEC HANDOFF REJECT"); OWait(8); OReset();')
s=s.replace('  SecMain (HandoffStatus);','  SecMain (HandoffStatus);\n  OStage("SEC RETURNED"); OWait(8); OReset();')
s=s.replace('  Status = LoadDxeCoreFromFv (NULL, 0);','  OStage("02   LOAD DXE CORE");\n  Status = LoadDxeCoreFromFv (NULL, 0);')
p.write_text(s)
assert next(r[1] for r in rows if r[0]=='UEFI Stack')==0xA0800000
assert not any(r[0]=='Boot Log' for r in rows)
p=dest/'olivine.dsc'
p.write_text(''.join(line for line in p.read_text().splitlines(True) if 'gAdvLoggerPkgTokenSpaceGuid.' not in line and 'gUniXNUPkgTokenSpaceGuid.' not in line))
assert (dest/'Include/ENTRY_V15_DXE.inc').read_text().count('UniXNUPkg/Application/UniXNU/UniXNU.inf')==1
assert (dest/'olivine.dsc').read_text().count('UniXNUPkg/Application/UniXNU/UniXNU.inf')==1
# I001, apply only to fresh source checkouts. No persistent configuration.
import hashlib,zlib
driver=src/'UniXNU/drivers/DarwinBoot'
assert rev(driver)=='28bf7aead2e1aa5db8433c58db5d3c9bad8bc71d'
dd=driver/'DarwinBootPkg/Driver'
assert any(row[1:3]==[0xd0000000,0x18000000] and row[-2]=='Conv' for row in rows)
b=Path(os.environ['BOARD_BUILD']).resolve()
k=(b/'fixture.macho').read_bytes()
assert len(k)==16384 and k[:4]==bytes.fromhex('cffaedfe')
adt=(b/'tree.template').read_bytes()
assert 0<len(adt)<65536
seed=adt.index(b'random-seed'+bytes(21)+bytes.fromhex('00010000'))+36
assert adt[seed:seed+256]==bytes(256) and seed+256<len(adt)
(tree/'I001.macho').write_bytes(k)
with (d/'TomlBytes.h').open('a') as f:
 f.write('STATIC UINT8 mTree[]={'+','.join(str(n) for n in adt)+'};\n')
 f.write(f'#define TREE_SEED {seed}U\n#define KERNEL_BYTES {len(k)}\n#define KERNEL_CRC 0x{zlib.crc32(k):08x}U\n')
p=dest/'olivine.fdf'
mark='  !include olivinePkg/Include/ENTRY_V15_DXE.inc'
assert mark in p.read_text()
p.write_text(p.read_text().replace(mark,mark+'''
  FILE FREEFORM = B1188AE1-C80B-4129-9431-475BE18173AE {
    SECTION RAW = I001.macho
  }'''))
assert 'CommandLine[1024]' in (dd/'BootArgs.h').read_text()
assert (dd/'BootArgs.h').read_bytes()==subprocess.check_output(['git','show','HEAD:DarwinBootPkg/Driver/BootArgs.h'],cwd=driver)
assert not subprocess.check_output(['git','status','--porcelain'],cwd=driver)
print("PASS stock DarwinBoot unmodified, board-specific EDK II BDS and firmware tree")
