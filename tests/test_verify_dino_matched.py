import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))


class DINOAlignmentTest(unittest.TestCase):
    def test_rejects_wrong_label_and_duplicate_feature_index(self):
        from verify_dino_matched import verify_matched_metadata
        source = {'source_image_id': 'plantvillage_a', 'split': 'train', 'class': 'A', 'class_index': 0, 'dino_metadata_row_index': 2}
        metadata = {2: {'dataset': 'plantvillage', 'image_id': 'plantvillage_a', 'split': 'train', 'canonical_label': 'A', 'label': '0'}}
        verify_matched_metadata([source], metadata)
        wrong = dict(source, **{'class': 'B'})
        with self.assertRaises(ValueError):
            verify_matched_metadata([wrong], metadata)
        with self.assertRaises(ValueError):
            verify_matched_metadata([source, source], metadata)
