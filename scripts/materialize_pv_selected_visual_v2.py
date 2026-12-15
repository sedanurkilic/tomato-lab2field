"""Materialize the PV-validation-locked visual fusion without changing selection."""
import json,torch
from pathlib import Path
from run_pv_visual_foundation_v2 import R,D,A,C,sha
from pv_visual_foundation_v2 import fuse

def main():
 cfg=json.loads((D/'frozen_config.json').read_text());lock=json.loads((D/'validation_selection_lock.json').read_text());name=lock['selected_candidate'];parts=cfg['candidates'][name];rows=[json.loads(x) for x in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows];features=[]
 if sha(C)!=cfg['cohort_sha256'] or sha(D/'frozen_config.json')!=lock['config_sha256']:raise ValueError('Frozen config/cohort mismatch')
 for part in parts:
  p=A/'features'/f'{part}.pt'
  if sha(p)!=lock['feature_sha256'][part]:raise ValueError('Feature changed')
  d=torch.load(p,map_location='cpu',weights_only=True)
  if d['metadata']['source_ids']!=ids:raise ValueError('Source ID mismatch')
  features.append(d['features'])
 x=features[0] if len(parts)==1 else fuse(features)
 if not torch.isfinite(x).all() or x.shape[0]!=8096:raise ValueError('Invalid selected feature')
 path=A/'features'/f'{name}_canonical.pt';report=D/'canonical_representation.json'
 if path.exists() or report.exists():raise FileExistsError('Refusing overwrite')
 m={'candidate':name,'components':parts,'source_ids':ids,'shape':list(x.shape),'dtype':str(x.dtype),'normalization':cfg['single_feature_normalization'] if len(parts)==1 else cfg['fusion_normalization'],'cohort_sha256':cfg['cohort_sha256'],'component_sha256':{p:lock['feature_sha256'][p] for p in parts},'selection_lock_sha256':sha(D/'validation_selection_lock.json'),'config_sha256':lock['config_sha256']}
 with path.open('xb') as f:torch.save({'features':x,'metadata':m},f)
 out={k:v for k,v in m.items() if k!='source_ids'};out.update({'artifact':str(path.relative_to(R)),'artifact_sha256':sha(path),'source_id_count':len(ids)})
 with report.open('x') as f:json.dump(out,f,indent=2);f.write('\n')
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()
