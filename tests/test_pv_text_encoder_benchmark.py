import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))


class TextBenchmarkTest(unittest.TestCase):
    def test_validation_ranking_and_tie_are_deterministic(self):
        from run_pv_text_encoder_probes import rank_validation
        rows={'z':[.5,.5,.5],'a':[.5,.5,.5],'b':[.7,.6,.5]}
        self.assertEqual(rank_validation(rows),['b','a','z'])

    def test_token_audit_rejects_overflow_instead_of_truncating(self):
        from extract_pv_text_encoders import validate_lengths
        self.assertEqual(validate_lengths([3,5],5)['would_truncate'],0)
        with self.assertRaises(ValueError): validate_lengths([3,6],5)
