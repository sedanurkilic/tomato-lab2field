import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))


class ControlledComparisonTests(unittest.TestCase):
    def test_metrics_use_six_class_macro_and_confusion(self):
        from run_pv_matched_abc import metrics
        m = metrics([0, 0, 1, 1], [0, 1, 1, 1])
        self.assertAlmostEqual(m['accuracy'], .75)
        self.assertAlmostEqual(m['balanced_accuracy'], .75)
        self.assertEqual(m['confusion_matrix'][0][:2], [1, 1])
        self.assertAlmostEqual(m['per_class_recall'][0], .5)
        self.assertAlmostEqual(m['macro_f1'], (2/3 + .8) / 6)

    def test_architecture_parameter_counts(self):
        from run_pv_matched_abc import build_model
        self.assertEqual(sum(p.numel() for p in build_model('A').parameters()), 4614)
        self.assertEqual(sum(p.numel() for p in build_model('B').parameters()), 4614)
        self.assertEqual(sum(p.numel() for p in build_model('C').parameters()), 527622)
