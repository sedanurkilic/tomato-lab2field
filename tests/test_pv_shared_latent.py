import sys
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pv_shared_latent_teacher import Teacher, Unimodal, alignment_loss, joint_features
from pv_token_cross_attention import split_derangement


def test_joint_features_are_exact():
    v=torch.tensor([[1.,-2.]]); t=torch.tensor([[3.,4.]])
    assert torch.equal(joint_features(v,t),torch.tensor([[1.,-2.,3.,4.,2.,6.,3.,-8.]]))


def test_symmetric_infonce_uses_matched_diagonal():
    v=torch.eye(3); t=v.clone(); score=v@t.T/0.07
    expected=(torch.nn.functional.cross_entropy(score,torch.arange(3))+torch.nn.functional.cross_entropy(score.T,torch.arange(3)))/2
    assert torch.allclose(alignment_loss(v,t,0.07),expected)
    assert alignment_loss(v,t,0.07)<alignment_loss(v,t.roll(1,0),0.07)


def test_teacher_three_heads_gradients_and_shapes():
    m=Teacher();v=torch.randn(8,768);t=torch.randn(8,768); y=torch.arange(8)%6
    j,a,b,zv,zt=m(v,t);assert j.shape==a.shape==b.shape==(8,6) and zv.shape==zt.shape==(8,256)
    loss=torch.nn.functional.cross_entropy(j,y)+.25*torch.nn.functional.cross_entropy(a,y)+.25*torch.nn.functional.cross_entropy(b,y)+.10*alignment_loss(zv,zt,.07);loss.backward()
    assert all(x.grad is not None and torch.isfinite(x.grad).all() for x in m.parameters())


def test_control_projection_matches_teacher_branch():
    t=Teacher();a=Unimodal();assert list(t.visual_projection.state_dict())==list(a.projection.state_dict())


def test_derangement_stays_in_split():
    splits=['train']*4+['validation']*3+['test']*2;p=split_derangement(splits,2026)
    assert len(set(p))==len(p) and all(i!=j and splits[i]==splits[j] for i,j in enumerate(p))
