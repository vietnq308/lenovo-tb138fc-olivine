"""Cross-check the archived TB138FC observations. No device, compiler or network needed."""
import json
import sys
import tomllib
from pathlib import Path

from cpu import report

ROOT = Path(__file__).resolve().parents[1]
MIB = 1024 * 1024


def read(name):
    return json.loads((ROOT / name).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ram(rows, descriptors):
    values = [[int(word, 16) for word in row] for row in rows]
    require(values[0] == [0x138FC, 0xA002], "wrong survey")
    total, splash = values[2]
    banks = values[3:]
    require(len(banks) == 2 and sum(n for _, n in banks) == total, "bank total")
    gap_start = sum(banks[0])
    gap_end = banks[1][0]
    require(gap_end - gap_start == 69 * MIB, "gap size")
    require(splash == 35 * MIB and 2560 * 1536 * 4 <= splash, "splash extent")
    for name, base, length, *_ in descriptors:
        require(length > 0 and (base + length <= gap_start or base >= gap_end),
                f"UEFI descriptor intersects RAM hole: {name}")
    require(any(row[1:3] == [0xd0000000, 384 * MIB] and row[-2] == 'Conv'
                for row in descriptors), "missing lab window")
    return gap_start, gap_end


def run():
    evidence = read('evidence/hardware.json')
    board = tomllib.loads((ROOT / 'efi/board.toml').read_text())
    inventory = report()
    require(board['board']['name'] == evidence['board'] == 'olivine', 'board mismatch')
    require(board['board']['os_profile'] == inventory['catalog']['os'], 'profile mismatch')
    display = read('efi/fixtures/a002.json')['display_hex']
    start, end = ram(display, read('efi/fixtures/uefi-map.json'))
    require(int(board['payload']['adt']['owned_memory_size'], 0) == 256 * MIB, 'owned span')
    require(int(board['payload']['dram_size'], 0) == 384 * MIB, 'DRAM window')
    print(f'A002  RAM hole [{start:#x}, {end:#x}) excluded from UEFI descriptors')
    uefi = evidence['B001']['observed']
    require(uefi['efi_gop'] == 'OK' and uefi['resolution'] == [2560, 1536], 'GOP')
    require(int(uefi['memory_map_count_hex'], 16) == uefi['memory_map_count'] == 49,
            'descriptor count')
    print('B001  EFI application reported GOP and 49 memory descriptors')
    f, g = evidence['F001'], evidence['G001']
    require(int(f['registers']['CNTFRQ'], 16) == 19200000, 'counter frequency')
    require(int(g['registers']['TCR_low32'], 16) >> 30 == 1, 'TG1 not 16 KiB')
    require(g['boot_cores_tested'] == 1 and g['arm_vm_init_entered']
            and not g['arm_vm_init_completed'], 'checkpoint boundary')
    require(not inventory['assessment']['boot_core_reports_pac_pair'], 'CPU report changed')
    print('G001  16 KiB upper translation, one EL1 core, no reported PAC pair')
    media = read('evidence/media.json')
    require(media['offline_hash_matches'] == g['readback_matched'] == f['readback_matched'] == 20,
            'readback items')
    require(media['checked_bytes'] == g['readback_bytes'] == f['readback_bytes'] == 461774848,
            'readback length')
    require(len(media['luns']) == 6 and all(v['gpt_mirror_ok'] for v in media['luns']),
            'recorded GPT pairs')
    print('F/G   Archived readback summaries agree on 20 items and 461,774,848 bytes')
    objs = read('xnu/reference/results/objects.json')
    sections = read('xnu/reference/results/compare.json')['objects']
    require(len(sections) == 9 and all(o['match'] for o in sections), 'text section comparison')
    require(not objs['linked_kernel'] and not evidence['native_macos_boot'], 'unexpected OS claim')
    print('K001  Nine code sections matched. The reference kernel did not link.')
    print('PASS  Archived records are consistent. Native macOS was not reached.')


if __name__ == '__main__':
    if sys.version_info < (3, 11):
        raise SystemExit('Requires Python 3.11 or newer')
    run()
