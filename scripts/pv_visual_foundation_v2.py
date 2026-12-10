"""Fixed common visual mapper and predeclared fusion control."""
import math
import torch
from torch import nn
import torch.nn.functional as F

class Mapper(nn.Module):
 def __init__(self,input_dim):
  super().__init__();self.net=nn.Sequential(nn.Linear(input_dim,256),nn.LayerNorm(256),nn.GELU(),nn.Linear(256,6))
 def forward(self,x):return self.net(x)

def normalized(x):
 if x.ndim!=2 or not torch.isfinite(x).all() or not (x.norm(dim=1)>0).all():raise ValueError('Invalid features')
 return F.normalize(x,p=2,dim=1)

def fuse(features):
 if not features or any(len(x)!=len(features[0]) for x in features):raise ValueError('Inconsistent features')
 return torch.cat([normalized(x) for x in features],dim=1)

def duplicate_feature(x,dimension):
 z=normalized(x)
 if dimension<z.shape[1]:raise ValueError('Control dimension smaller than source')
 return z.repeat(1,math.ceil(dimension/z.shape[1]))[:,:dimension]

def processor_options(name):
 return {'local_files_only':True,'use_fast':name=='dinov3_l'}
