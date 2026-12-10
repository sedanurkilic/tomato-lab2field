import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))


class MatchedDatasetTests(unittest.TestCase):
    def test_partition_rejects_overlap_and_missing(self):
        from materialize_matched_v2_dataset import check_partition
        check_partition({'a', 'b'}, ['a'], ['b'])
        with self.assertRaises(ValueError):
            check_partition({'a', 'b'}, ['a'], ['a'])
        with self.assertRaises(ValueError):
            check_partition({'a', 'b'}, ['a'], [])
        with self.assertRaises(ValueError):
            check_partition({'a', 'b'}, ['a', 'a'], ['b'])

    def test_extraction_input_rejects_changed_or_duplicate_ids(self):
        from extract_matched_v2_siglip import validate_rows
        rows = [{'source_image_id': 'a', 'overall_summary': 'visible leaf'},
                {'source_image_id': 'b', 'overall_summary': 'brown spots'}]
        validate_rows(rows, expected_count=2)
        with self.assertRaises(ValueError):
            validate_rows(rows[::-1], expected_count=2)
        with self.assertRaises(ValueError):
            validate_rows(rows[:1] * 2, expected_count=2)
        with self.assertRaises(ValueError):
            validate_rows([dict(rows[0], overall_summary='')], expected_count=1)

    def test_audit_metadata_rejects_duplicate_dino_rows(self):
        from extract_matched_v2_siglip import audit_rows
        rows = [dict(source_image_id='plantvillage_a', split='train', **{'class': 'a'}, class_index=0, dino_metadata_row_index=1),
                dict(source_image_id='plantvillage_b', split='test', **{'class': 'b'}, class_index=1, dino_metadata_row_index=2)]
        audit_rows(rows)
        rows[1]['dino_metadata_row_index'] = 1
        with self.assertRaises(ValueError):
            audit_rows(rows)
