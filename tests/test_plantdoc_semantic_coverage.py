import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))


class CoverageTest(unittest.TestCase):
    def test_not_attempted_and_exhausted_are_distinct(self):
        from finalize_plantdoc_semantics import classify
        cohort=[{'source_image_id':'a','neutral_id':'n1','class_name':'x'}, {'source_image_id':'b','neutral_id':'n2','class_name':'x'}]
        state={'a':[], 'b':[{'validation':{'validation_pass':False}} for _ in range(3)]}
        valid,excluded=classify(cohort,state)
        self.assertEqual(valid,[])
        self.assertEqual([r['reason'] for r in excluded],['not_attempted','exhausted_validation_failures'])
