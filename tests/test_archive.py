"""Offline regression cases for published evidence and bounds checks."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import copy
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'efi/tools'))
import check
import cpu
from adt import decode


class EvidenceTests(unittest.TestCase):
    def test_snapshot(self):
        with redirect_stdout(StringIO()):
            check.run()

    def test_per_core_scope(self):
        data = cpu.report()
        self.assertEqual([4, 5, 6, 7], data['assessment']['arm_cortex_a77_by_midr'])
        self.assertFalse(data['assessment']['boot_core_reports_pac_pair'])
        self.assertFalse(data['assessment']['android_reports_paca'])
        self.assertFalse(data['assessment']['android_reports_pacg'])

    def test_identity_mismatch(self):
        data = copy.deepcopy(cpu.report())
        data['el1']['MIDR'] = '411fd0d0'
        with self.assertRaisesRegex(RuntimeError, 'identity'):
            cpu.evaluate(data)

    def test_incomplete_android_inventory(self):
        data = cpu.report()
        data['linux']['cores'].pop()
        with self.assertRaisesRegex(RuntimeError, 'missing CPU'):
            cpu.evaluate(data)

    def test_no_capacity_round_up(self):
        display = check.read('efi/fixtures/a002.json')['display_hex']
        display[2][0] = '200000000'
        with self.assertRaisesRegex(ValueError, 'total'):
            check.ram(display, check.read('efi/fixtures/uefi-map.json'))

    def test_overlap_of_reserved_gap(self):
        display = check.read('efi/fixtures/a002.json')['display_hex']
        descriptors = check.read('efi/fixtures/uefi-map.json')
        descriptors.append(['overlap', 0xbbaff000, 0x2000])
        with self.assertRaisesRegex(ValueError, 'intersects'):
            check.ram(display, descriptors)


class AppleTreeTests(unittest.TestCase):
    """Tiny generated inputs only. No Apple files required."""

    @staticmethod
    def root():
        return struct.pack('<II32sI4s', 1, 0, b'name', 2, b'/\0')

    def test_root(self):
        tree, offsets = decode(self.root())
        self.assertEqual(tree['']['name'], b'/\0')
        self.assertEqual(offsets['/name'], 44)

    def test_truncated_property(self):
        with self.assertRaises(AssertionError):
            decode(self.root()[:-4])

    def test_extra_data(self):
        with self.assertRaises(AssertionError):
            decode(self.root() + bytes(4))

    def test_duplicate_name(self):
        with self.assertRaises(AssertionError):
            decode(struct.pack('<II', 2, 0) + self.root()[8:] * 2)


if __name__ == '__main__':
    unittest.main()
