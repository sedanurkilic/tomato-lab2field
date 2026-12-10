import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))


class ThesisPackageTests(unittest.TestCase):
    def test_coverage_counts_and_overlap_are_checked(self):
        from build_final_thesis_package import partition_counts
        included=[{'source_image_id':'a','split':'train','class_name':'x'}]
        excluded=[{'source_image_id':'b','split':'train','class_name':'x'}]
        self.assertEqual(partition_counts(included,excluded)['train']['total'],2)
        with self.assertRaises(ValueError): partition_counts(included,included)
        with self.assertRaises(ValueError): partition_counts(included+included,excluded)

    def test_seed_summary_uses_sample_sd(self):
        from build_final_thesis_package import mean_sd
        mean,sd=mean_sd([1,2,3])
        self.assertEqual(mean,2)
        self.assertEqual(sd,1)
