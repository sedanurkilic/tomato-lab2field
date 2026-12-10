import sys
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pv_token_cross_attention import VisualOnly, CrossModal, split_derangement


def test_padding_cannot_change_predictions():
    torch.manual_seed(1)
    model=CrossModal().eval()
    visual=torch.randn(2,5,768); text=torch.randn(2,4,768)
    mask=torch.tensor([[1,1,0,0],[1,1,1,0]],dtype=torch.bool)
    altered=text.clone(); altered[~mask]=10000
    with torch.no_grad():
        assert torch.allclose(model(visual,text,mask),model(visual,altered,mask),atol=1e-6)


def test_cross_attention_zero_output_preserves_visual_residual():
    model=CrossModal().eval()
    with torch.no_grad():
        model.attn.out_proj.weight.zero_(); model.attn.out_proj.bias.zero_()
    visual=torch.randn(2,5,768); text=torch.randn(2,3,768); mask=torch.ones(2,3,dtype=torch.bool)
    with torch.no_grad():
        expected=model.head(model.visual_norm(model.visual_projection(visual[:,1:])).mean(1)+model.cls_projection(visual[:,0]))
        assert torch.allclose(model(visual,text,mask),expected,atol=1e-6)


def test_split_derangement_is_deterministic_and_never_crosses_split():
    splits=['train']*7+['validation']*4+['test']*3
    mapping=split_derangement(splits,42)
    assert mapping==split_derangement(splits,42)
    assert sorted(mapping)==list(range(len(splits)))
    assert all(i!=j and splits[i]==splits[j] for i,j in enumerate(mapping))


def test_optimizer_updates_attention_and_rejects_empty_text():
    model=CrossModal(); optimizer=torch.optim.AdamW(model.parameters(),lr=1e-3)
    visual=torch.randn(2,5,768); text=torch.randn(2,4,768); mask=torch.tensor([[True,True,False,False],[True,True,True,False]])
    before=model.attn.in_proj_weight.detach().clone()
    torch.nn.functional.cross_entropy(model(visual,text,mask),torch.tensor([0,1])).backward(); optimizer.step()
    assert not torch.equal(before,model.attn.in_proj_weight)
    try: model(visual,text,torch.zeros_like(mask))
    except ValueError: pass
    else: raise AssertionError('Empty attention masks must be rejected')


def test_batch_data_uses_assigned_text_and_its_attention_mask():
    import numpy as np
    from train_pv_token_cross_attention import batch_data
    visual=np.zeros((3,5,768),dtype=np.float32); text=np.zeros((3,4,768),dtype=np.float32)
    text[0]=10; text[1]=20; text[2]=30
    masks=np.array([[1,1,0,0],[1,1,1,0],[1,1,1,1]],dtype=bool)
    _,selected,mask=batch_data(np.array([0,2]),visual,text,masks,[2,0,1],'cpu')
    assert selected.shape==(2,4,768)
    assert selected[0,0,0].item()==30 and selected[1,0,0].item()==20
    assert mask.sum(1).tolist()==[4,3]


def test_checked_hash_rejects_a_short_read():
    import io,hashlib
    from evaluate_pv_token_locked import checked_stream_sha256
    try: checked_stream_sha256(io.BytesIO(b''),3)
    except ValueError: pass
    else: raise AssertionError('Premature EOF must fail closed')
    assert checked_stream_sha256(io.BytesIO(b'abc'),3)==hashlib.sha256(b'abc').hexdigest()
