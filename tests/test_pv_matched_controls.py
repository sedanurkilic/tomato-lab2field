import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import numpy as np


class MatchedControlsTest(unittest.TestCase):
    def test_permutation_is_deterministic_splitwise_derangement(self):
        from run_pv_matched_controls import split_permutation
        splits={'train':np.array([0,1,2,3]),'validation':np.array([4,5,6]),'test':np.array([7,8,9])}
        p=split_permutation(splits,42,10)
        self.assertEqual(p.tolist(),split_permutation(splits,42,10).tolist())
        for ix in splits.values():
            self.assertEqual(set(p[ix]),set(ix))
            self.assertTrue(np.all(p[ix]!=ix))

    def test_control_parameter_counts(self):
        from run_pv_matched_controls import build_control
        self.assertEqual(sum(p.numel() for p in build_control('D').parameters()),264710)
        self.assertEqual(sum(p.numel() for p in build_control('E').parameters()),264710)
        self.assertEqual(sum(p.numel() for p in build_control('F').parameters()),527622)
