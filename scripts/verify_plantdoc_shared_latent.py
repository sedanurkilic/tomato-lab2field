"""Audit saved field predictions, identity mapping, locked checkpoints and gap arithmetic."""
import csv,hashlib,json,statistics
from pathlib import Path
import numpy as np,torch
from sklearn.metrics import f1_score,recall_score,accuracy_score,balanced_accuracy_score,confusion_matrix
from preflight_plantdoc_shared_latent import R,O,P,sha,load_frozen
from pv_token_cross_attention import split_derangement

def metric(y,p):
 labels=list(range(6));return {'macro_f1':float(f1_score(y,p,labels=labels,average='macro',zero_division=0)),'balanced_accuracy':float(balanced_accuracy_score(y,p)),'accuracy':float(accuracy_score(y,p)),'per_class_f1':f1_score(y,p,labels=labels,average=None,zero_division=0).tolist(),'per_class_recall':recall_score(y,p,labels=labels,average=None,zero_division=0).tolist(),'confusion_matrix':confusion_matrix(y,p,labels=labels).tolist()}

def main():
 full,valid,excluded,v,audit=load_frozen();s=json.loads((O/'machine_summary.json').read_text());side=json.loads((O/'gte_metadata.json').read_text());gpath=R/'artifacts/plantdoc_shared_latent_frozen_v1/gte_embeddings.pt';data=torch.load(gpath,map_location='cpu',weights_only=True);x=data['embeddings'];m=data['metadata'];ids=[r['source_image_id'] for r,_ in valid];texts=[a['validation']['fields']['overall_summary'] for _,a in valid]
 assert audit==json.loads((O/'preflight.json').read_text()) and sha(gpath)==side['artifact_sha256']==s['gte_sha256'] and m['source_ids']==ids and m['text_sha256']==[hashlib.sha256(x.encode()).hexdigest() for x in texts]
 assert len(ids)==599 and x.shape==(599,768) and x.dtype==torch.float32 and torch.isfinite(x).all() and torch.allclose(x.norm(dim=1),torch.ones(599),atol=1e-6,rtol=0) and max(m['token_lengths'])<=m['max_supported_length'] and m['no_truncation']
 lookup={r['source_image_id']:r for r in full};perm=split_derangement(['plantdoc']*599,2026)
 with (O/'shuffled_mapping.csv').open(newline='') as f:shuffled=list(csv.DictReader(f))
 assert len(shuffled)==599 and all(z['source_image_id']==ids[i] and z['text_source_image_id']==ids[j] and i!=j for i,(z,j) in enumerate(zip(shuffled,perm)))
 assert sha(O/'shuffled_mapping.csv')==s['permutation_sha256'] and sha(O/'source_mapping.csv')==s['source_mapping_sha256'] and sha(O/'evaluation_plan.json')==s['plan_sha256'] and sha(P/'validation_selection_lock.json')==s['pv_selection_lock_sha256']
 for arm in ('A2','T','B2','TS'):
  for seed in (42,0,1):
   rec=s['results'][f'{arm}_seed_{seed}'];p=O/'predictions'/f'{arm}_seed_{seed}_matched.csv'
   with p.open(newline='') as f:pred=list(csv.DictReader(f))
   assert len(pred)==599
   for i,z in enumerate(pred):
    assert z['source_image_id']==ids[i] and int(z['class_index'])==lookup[ids[i]]['class_index'] and z['text_source_image_id']==('' if arm=='A2' else ids[perm[i]] if arm=='TS' else ids[i])
   for h,mtr in rec['plantdoc'].items():assert metric([int(z['class_index']) for z in pred],[int(z['predicted_'+h]) for z in pred])==mtr
   h='visual' if arm=='A2' else 'semantic' if arm=='B2' else 'joint';assert abs(rec['gap']-(rec['pv_test_macro_f1']-rec['plantdoc'][h]['macro_f1']))<1e-12
   if arm=='A2':
    with (O/'predictions'/f'A2_seed_{seed}_full.csv').open(newline='') as f:fp=list(csv.DictReader(f))
    assert len(fp)==603 and all(z['source_image_id']==r['source_image_id'] and int(z['class_index'])==r['class_index'] for z,r in zip(fp,full))
    assert metric([int(z['class_index']) for z in fp],[int(z['predicted_visual']) for z in fp])==rec['full_603'];byid={z['source_image_id']:z['predicted_visual'] for z in fp};assert all(z['predicted_visual']==byid[z['source_image_id']] for z in pred)
 for seed in (42,0,1):
  a=s['results'][f'A2_seed_{seed}'];t=s['results'][f'T_seed_{seed}'];p=s['paired'][str(seed)];assert abs(p['T_minus_A2_pd']-(t['plantdoc']['joint']['macro_f1']-a['plantdoc']['visual']['macro_f1']))<1e-12 and abs(p['gap_A2_minus_gap_T']-(a['gap']-t['gap']))<1e-12
 report={'status':'pass','matched_n':599,'full_n':603,'excluded_n':4,'all_checkpoint_hashes_verified':True,'gte_sha256':s['gte_sha256'],'gte_max_tokens':max(m['token_lengths']),'gte_truncation':0,'source_and_text_mapping':'pass','all_prediction_metrics_recomputed':True,'matched_full_A2_predictions_consistent':True,'gap_arithmetic':'pass','permutation_no_fixed_points':True,'historical_exposure':'post-hoc exploratory; not untouched confirmatory'}
 p=O/'verification.json'
 with p.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
