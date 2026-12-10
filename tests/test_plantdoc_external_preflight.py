import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))


class PlantDocPreflightTest(unittest.TestCase):
    def test_cohort_partition_requires_unique_ids_and_classes(self):
        from prepare_plantdoc_external import validate_rows
        row={'image_id':'plantdoc_a','dataset':'plantdoc','split':'external_target_test','canonical_label':'A','sha256':'a'*64}
        validate_rows([row], {'A'}, expected=1)
        with self.assertRaises(ValueError): validate_rows([row,row], {'A'}, expected=2)
        with self.assertRaises(ValueError): validate_rows([dict(row, dataset='plantvillage')], {'A'}, expected=1)
        with self.assertRaises(ValueError): validate_rows([dict(row, canonical_label='B')], {'A'}, expected=1)
