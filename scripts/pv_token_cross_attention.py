"""Single PV token interaction architecture and split-local negative control."""
import random
from collections import defaultdict
import torch
from torch import nn


def split_derangement(splits, seed):
    groups=defaultdict(list)
    for i,split in enumerate(splits): groups[split].append(i)
    result=list(range(len(splits))); rng=random.Random(seed)
    for split,indices in sorted(groups.items()):
        if len(indices)<2: raise ValueError('Cannot derange split: '+str(split))
        shuffled=indices.copy(); rng.shuffle(shuffled)
        for pos,idx in enumerate(shuffled): result[idx]=shuffled[(pos+1)%len(shuffled)]
    return result


class VisualOnly(nn.Module):
    def __init__(self):
        super().__init__()
        self.visual_projection=nn.Linear(768,256)
        self.cls_projection=nn.Linear(768,256)
        self.visual_norm=nn.LayerNorm(256)
        self.head=nn.Linear(256,6)
    def forward(self,visual):
        patches=self.visual_norm(self.visual_projection(visual[:,1:]))
        return self.head(patches.mean(1)+self.cls_projection(visual[:,0]))


class CrossModal(VisualOnly):
    def __init__(self):
        super().__init__()
        self.text_projection=nn.Linear(768,256)
        self.attn=nn.MultiheadAttention(256,2,batch_first=True,dropout=0.0)
    def forward(self,visual,text,mask,return_attention=False):
        if mask.dtype!=torch.bool or not mask.any(dim=1).all(): raise ValueError('invalid text mask')
        patches=self.visual_projection(visual[:,1:]); text=self.text_projection(text)
        guided,weights=self.attn(patches,text,text,key_padding_mask=~mask,need_weights=return_attention)
        logits=self.head(self.visual_norm(patches+guided).mean(1)+self.cls_projection(visual[:,0]))
        return (logits,weights) if return_attention else logits
