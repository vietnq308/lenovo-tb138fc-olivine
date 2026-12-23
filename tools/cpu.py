"""Collect a read-only CPU inventory on the already authorized olivine device.
No reboot, kernel or partition operations. No direct EL1 access.
"""
from pathlib import Path
import argparse,datetime,json,os,re,struct,subprocess,sys,tomllib,hashlib
if not __debug__:raise RuntimeError('Enable assertions')
def require(ok,desc):
 if not ok:raise RuntimeError(desc)
def adb(*args):
 return subprocess.check_output([os.environ.get('ADB','adb'),*args],timeout=12)
def shell(s):
 return adb('shell',s).decode().strip().splitlines()
def live():
 rows=[s for s in adb('devices').decode().splitlines()[1:] if s.strip()]
 require(len(rows)==1 and rows[0].endswith('\tdevice'),'Expected one authorized Android device')
 device=shell('getprop ro.product.model; getprop ro.product.device; getprop ro.build.display.id; getprop ro.boot.slot_suffix; getprop sys.boot_completed; uname -r; cat /sys/devices/system/cpu/online')
 require(device[:5]==['TB138FC','olivine','TB138FC_CN_OPEN_USER_Q00024.0_S_ZUI_14.0.820_ST_230117','_a','1'] and device[-1]=='0-7','Unsupported hardware state')
 caps=dict(struct.iter_unpack('<QQ',adb('exec-out','cat /proc/self/auxv')))[16]
 cores=[]
 for cpu in range(8):
  row=shell('cd /sys/devices/system/cpu/cpu%d && cat regs/identification/midr_el1 regs/identification/revidr_el1 topology/physical_package_id topology/core_id cpufreq/cpuinfo_max_freq && ls -1 regs/identification'%cpu)
  midr,revidr,package,core,khz,*files=row
  require(set(files)=={'midr_el1','revidr_el1'},'New identification registers available, review them')
  cores.append(dict(cpu=cpu,midr=hex(int(midr,16)),revidr=hex(int(revidr,16)),package=int(package),core=int(core),max_khz=int(khz)))
 return dict(observed=datetime.datetime.now().astimezone().isoformat(timespec='minutes'),android=device,at_hwcap=hex(caps),cores=cores)
def upstream(root):
 def source(name,digest):
  b=(root/name).read_bytes()
  require(hashlib.sha256(b).hexdigest()==digest,'Upstream changed, review before evaluating')
  return tomllib.loads(b.decode())
 devices=source('devices.toml','703f191f2e6d7c009a6dc130a2e9559796def98b9d3965cf78387922a9a8a1b8')['device']
 profile=source('profiles/os/macos-27.3-26C5035r/profile.toml','6b1c6b053d768fb5a7d992f713fe115195f7d6cc4eb6bb922802fe423bfbbe80')['os']
 group=[d for d in devices if d.get('soc','').upper() in ('SM8250','SM8250-AC')]
 return dict(os=profile['name'],arch=profile['arch'],xnu=profile['xnu_version'],records=len(devices),soc_records=len(group),soc_default_macos=[d['name'] for d in group if d.get('os_profile')==profile['name']],board_records=[d['name'] for d in devices if re.search('olivine|tb138fc',str(d),re.I)])
def evaluate(data):
 boot=data['el1']
 cpu=data['linux']['cores']
 require(len(cpu)==8 and [c['cpu'] for c in cpu]==list(range(8)),'missing CPU')
 require(int(boot['MIDR'],16)==int(cpu[0]['midr'],16),'boot CPU identity mismatch')
 a,b=[int(boot[k],16)for k in ('ISAR1','ISAR2')]
 supported=bool((((a>>4)&255) and ((a>>24)&255)) or (((b>>12)&15) and ((b>>8)&15)))
 hw=int(data['linux']['at_hwcap'],16)
 arm_cortex_a77=[c['cpu'] for c in cpu if (int(c['midr'],16)&0xff00fff0)==0x4100d0d0]
 require(data['catalog']['arch']=='arm64e','New architecture, inspect its requirements')
 return dict(el1_scope='one boot core, G001; MIDR and ISAR1 corroborated by F001',boot_core_reports_pac_pair=supported,android_reports_paca=bool(hw&(1<<30)),android_reports_pacg=bool(hw&(1<<31)),arm_cortex_a77_by_midr=arm_cortex_a77,registers_read_from_android=['MIDR','REVIDR'],eligibility='additional checks required' if supported else 'boot core fails required arm64e feature')
def report():
 root=Path(__file__).resolve().parents[1]
 data=json.loads((root/'tools/inventory.json').read_text())
 evidence=json.loads((root/'evidence/hardware.json').read_text())
 first,last=(evidence[k]['registers'] for k in ('F001','G001'))
 for key in ('ISAR1','MIDR'):
  require(first[key]==last[key],'Inconsistent EL1 reports')
 require({key:last[key] for key in ('ISAR1','ISAR2','MIDR')}==data['el1'],'G001 data mismatch')
 require(data['assessment']==evaluate(data),'Inconsistent assessment')
 return data

if __name__=='__main__':
 parser=argparse.ArgumentParser(description='Review the archived unit or inspect a separate Android device.')
 parser.add_argument('--read-device',action='store_true',help='Query a connected and previously authorized TB138FC using adb')
 parser.add_argument('--catalog',type=Path,help='Check a local upstream UniXNU tree against the recorded revision')
 args=parser.parse_args()
 data=report()
 if args.catalog:
  require(upstream(args.catalog)==data['catalog'],'Catalog mismatch')
 if args.read_device:
  # Do not attribute the original test tablet's EL1 observations to another device.
  sample=live()
  caps=int(sample['at_hwcap'],16)
  data={'current_android':sample,'android_paca':bool(caps&(1<<30)),'android_pacg':bool(caps&(1<<31)),
        'el1_measurements':None,'scope':'Android only. No kernel access or boot eligibility inference.'}
 print(json.dumps(data,indent=2))
