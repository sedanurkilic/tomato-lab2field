import sys
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pv_visual_foundation_probe import normalized, strict_best


def test_features_are_unit_normalized_per_row():
    assert torch.allclose(normalized(torch.tensor([[3.,4.],[0.,2.]])),torch.tensor([[.6,.8],[0.,1.]]))


def test_zero_and_nonfinite_features_are_rejected():
    for x in (torch.zeros(1,2),torch.tensor([[float('nan'),1.]])):
        try:normalized(x)
        except ValueError:pass
        else:raise AssertionError('invalid feature accepted')


def test_selection_uses_strict_improvement_and_earliest_tie():
    assert strict_best([.3,.5,.5,.4])==2
