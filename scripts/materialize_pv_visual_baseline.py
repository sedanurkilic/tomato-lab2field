"""Save the benchmark's normalized, matched canonical DINOv2-B representation."""
import json,torch
from pathlib import Path
from pv_visual_foundation_probe import normalized
from run_pv_visual_baseline import sha,R,D,A,C,V

def main():
 cfg=json.loads((D/'frozen_config.json').read_text());raw=torch.load(V,map_location='cpu',weights_only=True);rows=[json.loads(x) for x in C.read_text().splitlines()];idx=raw['metadata']['matched_row_indices'];ids=[r['source_image_id'] for r in rows]
 if sha(C)!=cfg['cohort_sha256'] or sha(V)!='0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8' or [raw['metadata']['rows'][i]['source_image_id'] for i in idx]!=ids:raise ValueError('Source mismatch')
 x=normalized(raw['features'][idx]);path=A/'dinov2_b_matched_l2.pt';out=D/'dinov2_b_representation.json'
 if path.exists() or out.exists():raise FileExistsError('Refuse overwrite')
 meta={'model':cfg['models']['dinov2_b']['id'],'revision':cfg['models']['dinov2_b']['revision'],'source_artifact':str(V.relative_to(R)),'source_sha256':sha(V),'cohort_sha256':sha(C),'source_ids':ids,'pooling':'last hidden state CLS','normalization':'row-wise L2','shape':list(x.shape),'dtype':str(x.dtype),'preprocessing':raw['metadata']['preprocessing']}
 with path.open('xb') as f:torch.save({'features':x,'metadata':meta},f)
 report={k:v for k,v in meta.items() if k!='source_ids'};report['artifact']=str(path.relative_to(R));report['artifact_sha256']=sha(path);report['source_id_count']=len(ids)
 with out.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
