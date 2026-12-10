"""Common PV-only normalized-feature linear probe helpers."""
import torch
import torch.nn.functional as F

def normalized(x):
    if x.ndim!=2 or not torch.isfinite(x).all() or not (x.norm(dim=1)>0).all():raise ValueError('Invalid features')
    return F.normalize(x,p=2,dim=1)

def strict_best(scores):
    if not scores:raise ValueError('Empty scores')
    return 1+max(range(len(scores)),key=scores.__getitem__)
