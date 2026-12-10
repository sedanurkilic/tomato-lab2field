import sys
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pv_visual_foundation_v2 import Mapper,fuse,duplicate_feature

def test_mapper_has_exact_a2_structure():
 m=Mapper(7); assert isinstance(m.net[0],torch.nn.Linear) and (m.net[0].in_features,m.net[0].out_features)==(7,256)
 assert isinstance(m.net[1],torch.nn.LayerNorm) and isinstance(m.net[2],torch.nn.GELU) and isinstance(m.net[3],torch.nn.Linear)
 assert m(torch.randn(3,7)).shape==(3,6)

def test_fusion_normalizes_each_block_independently():
 x=torch.tensor([[3.,4.]]);y=torch.tensor([[0.,2.,0.]])
 assert torch.allclose(fuse([x,y]),torch.tensor([[.6,.8,0.,1.,0.]]))

def test_duplicate_control_reaches_exact_dimension():
 x=torch.tensor([[3.,4.]]);assert torch.allclose(duplicate_feature(x,5),torch.tensor([[.6,.8,.6,.8,.6]]))

def test_mapper_matches_existing_a2_for_same_weights():
 from pv_shared_latent_teacher import Unimodal
 a=Unimodal().eval();m=Mapper(768).eval()
 m.net[0].load_state_dict(a.projection[0].state_dict());m.net[1].load_state_dict(a.projection[1].state_dict());m.net[3].load_state_dict(a.classifier.state_dict())
 x=torch.randn(5,768)
 with torch.inference_mode():assert torch.equal(a(x),m(x))

def test_dinov3_uses_fast_only_checkpoint_processor():
 from pv_visual_foundation_v2 import processor_options
 assert processor_options('dinov3_l')=={'local_files_only':True,'use_fast':True}
 assert processor_options('dinov2_l')=={'local_files_only':True,'use_fast':False}
