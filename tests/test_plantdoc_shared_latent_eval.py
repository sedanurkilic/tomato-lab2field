import sys
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from plantdoc_shared_latent_eval import cls_l2, verify_id_join, gap_quantities


def test_cls_pooling_uses_first_token_and_normalizes():
    hidden=torch.tensor([[[3.,4.],[100.,100.]],[[0.,2.],[5.,9.]]])
    assert torch.allclose(cls_l2(hidden),torch.tensor([[.6,.8],[0.,1.]]))


def test_join_rejects_duplicate_or_missing_identifiers():
    assert verify_id_join(['a','b'],['b','a'])==[1,0]
    for ids in (['a','a'],['a','c']):
        try:verify_id_join(['a','b'],ids)
        except ValueError:pass
        else:raise AssertionError('bad ID join accepted')


def test_gap_reduction_uses_matched_pv_and_pd_scores():
    delta,reduction=gap_quantities(.9,.7,.92,.75)
    assert abs(delta-.05)<1e-12 and abs(reduction-.03)<1e-12


def test_frozen_teacher_prediction_returns_all_heads_in_order():
    from plantdoc_shared_latent_eval import teacher_predictions
    from pv_shared_latent_teacher import Teacher
    torch.manual_seed(4);model=Teacher().eval();v=torch.randn(7,768);t=torch.randn(7,768)
    out=teacher_predictions(model,v,t,batch_size=3)
    with torch.inference_mode(): expected=model(v,t)
    for key,logits in zip(('joint','visual','semantic'),expected[:3]):assert torch.equal(out[key],logits.argmax(1))
