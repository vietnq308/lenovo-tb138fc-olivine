"""Match EFI components to the uncompressed FV and identify static EFI RNG references."""
import sys,uuid,hashlib
from pathlib import Path
if not __debug__: raise RuntimeError('assertions required')
def inspect(d):
    fv=(d/'FV/FVMAIN.Fv').read_bytes()
    gid=uuid.UUID('3152bca5-eade-433d-862e-c01cdc291f44').bytes_le
    for key in ['OlivineRngDxe','UniXNU','DarwinBoot','J716fIoConsoleBdsDxe']:
        image=(d/'AARCH64'/(key+'.efi')).read_bytes()
        assert fv.count(image)==1
        print('PASS',key,'one copy in FV')
    refs=[]
    for path in (d/'AARCH64').glob('*.efi'):
        data=path.read_bytes()
        if gid in data and data in fv:
            assert fv.count(data)==1 and data.count(gid)==1
            refs.append(path.stem)
    print('EFI RNG GUID in uncompressed FV:',fv.count(gid))
    print('EFI binaries with a direct reference:',sorted(refs))
    assert sorted(refs)==['J716fIoConsoleBdsDxe','OlivineRngDxe','SecurityStubDxe','VariableRuntimeDxe'] and fv.count(gid)==4
    print('PASS provider and consumer included. Hardware TRNG remains unverified.')
    print('FV SHA-256:',hashlib.sha256(fv).hexdigest())
if __name__=='__main__':inspect(Path(sys.argv[1]))
