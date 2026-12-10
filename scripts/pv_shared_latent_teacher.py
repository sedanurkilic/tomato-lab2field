"""Fixed aligned shared-latent PV teacher and unimodal controls."""
import torch
from torch import nn
import torch.nn.functional as F


def projection():
    return nn.Sequential(nn.Linear(768,256),nn.LayerNorm(256),nn.GELU())


def joint_features(v,t):
    return torch.cat((v,t,torch.abs(v-t),v*t),dim=-1)


def alignment_loss(v,t,temperature):
    if temperature<=0 or v.shape!=t.shape or v.ndim!=2 or v.shape[0]<2: raise ValueError('Invalid contrastive inputs')
    similarities=F.normalize(v,p=2,dim=1)@F.normalize(t,p=2,dim=1).T/temperature
    targets=torch.arange(v.shape[0],device=v.device)
    return (F.cross_entropy(similarities,targets)+F.cross_entropy(similarities.T,targets))/2


class Unimodal(nn.Module):
    def __init__(self):
        super().__init__();self.projection=projection();self.classifier=nn.Linear(256,6)
    def forward(self,x):return self.classifier(self.projection(x))


class Teacher(nn.Module):
    def __init__(self):
        super().__init__();self.visual_projection=projection();self.semantic_projection=projection()
        self.visual_head=nn.Linear(256,6);self.semantic_head=nn.Linear(256,6)
        self.joint_head=nn.Sequential(nn.Linear(1024,256),nn.GELU(),nn.Dropout(0.1),nn.Linear(256,6))
    def forward(self,v,t):
        zv=self.visual_projection(v);zt=self.semantic_projection(t)
        return self.joint_head(joint_features(zv,zt)),self.visual_head(zv),self.semantic_head(zt),zv,zt
