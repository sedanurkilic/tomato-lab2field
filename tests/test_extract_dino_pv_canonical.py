import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))


class CanonicalDinoTests(unittest.TestCase):
    def test_manifest_checks_sort_and_identity(self):
        from extract_dino_pv_canonical import check_manifest
        rows = [{'image_id': 'plantvillage_a', 'sha256': 'a' * 64}, {'image_id': 'plantvillage_b', 'sha256': 'b' * 64}]
        check_manifest(rows, 2)
        with self.assertRaises(ValueError):
            check_manifest(rows[::-1], 2)
        with self.assertRaises(ValueError):
            check_manifest(rows[:1] * 2, 2)
        with self.assertRaises(ValueError):
            check_manifest([dict(rows[0], sha256='')], 1)
