"""Helpers for the frozen PlantDoc shared-latent evaluation."""
import torch
import torch.nn.functional as F


def cls_l2(hidden):
    if hidden.ndim!=3 or hidden.shape[1]<1:raise ValueError('Invalid token states')
    x=hidden[:,0,:]
    if not torch.isfinite(x).all() or not (x.norm(dim=1)>0).all():raise ValueError('Invalid CLS states')
    return F.normalize(x,p=2,dim=1)


def verify_id_join(reference,other):
    if len(reference)!=len(set(reference)) or len(other)!=len(set(other)) or set(reference)!=set(other):raise ValueError('Duplicate or missing IDs')
    lookup={x:i for i,x in enumerate(other)}
    return [lookup[x] for x in reference]


def gap_quantities(pv_a,pd_a,pv_t,pd_t):
    return pd_t-pd_a,(pv_a-pd_a)-(pv_t-pd_t)


def teacher_predictions(model,visual,semantic,batch_size=128):
    if visual.shape!=semantic.shape or visual.ndim!=2 or visual.shape[1]!=768 or batch_size<1:raise ValueError('Invalid input shapes')
    model.eval();out={k:[] for k in ('joint','visual','semantic')}
    with torch.inference_mode():
        for i in range(0,len(visual),batch_size):
            result=model(visual[i:i+batch_size],semantic[i:i+batch_size])
            for key,logits in zip(out,result[:3]):out[key].append(logits.argmax(dim=1).cpu())
    return {key:torch.cat(value) for key,value in out.items()}
