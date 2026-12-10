import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import torch


class ExactCapacityControlsTest(unittest.TestCase):
    def test_inputs_and_independent_branches(self):
        from run_pv_exact_controls import branch_inputs, build_exact
        from run_pv_matched_abc import Fusion
        visual=torch.tensor([[1.,2.]])
        self.assertTrue(torch.equal(branch_inputs('H',visual),visual))
        self.assertTrue(torch.equal(branch_inputs('G',visual),torch.zeros_like(visual)))
        model=build_exact()
        self.assertEqual(sum(p.numel() for p in model.parameters()),527622)
        self.assertEqual(list(model.state_dict()),list(Fusion().state_dict()))
        self.assertIsNot(model.visual[0].weight,model.semantic[0].weight)
        self.assertNotEqual(model.visual[0].weight.data_ptr(),model.semantic[0].weight.data_ptr())
