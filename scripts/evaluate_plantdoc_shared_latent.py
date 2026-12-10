"""Frozen post-hoc PlantDoc evaluation of PV-selected shared-latent checkpoints."""
import csv,hashlib,json,statistics
from pathlib import Path
import torch
from preflight_plantdoc_shared_latent import R,O,P,sha,load_frozen
from pv_shared_latent_teacher import Teacher,Unimodal
from pv_token_cross_attention import split_derangement
from run_pv_shared_latent_teacher import get_metrics
from plantdoc_shared_latent_eval import teacher_predictions,gap_quantities

A=R/'artifacts/plantdoc_shared_latent_frozen_v1'

def save(p,obj):
 with p.open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')

def write_predictions(p,rows,pred,textids):
 with p.open('x',newline='') as f:
  w=csv.writer(f);w.writerow(['source_image_id','text_source_image_id','class_index','predicted_joint','predicted_visual','predicted_semantic'])
  for i,r in enumerate(rows):w.writerow([r['source_image_id'],textids[i] if textids else '',r['class_index']]+[pred[k][i] if k in pred else '' for k in ('joint','visual','semantic')])

def main():
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 full,valid,excluded,v,audit=load_frozen()
 if audit!=json.loads((O/'preflight.json').read_text()):raise ValueError('Preflight changed')
 plan=O/'evaluation_plan.json';plan_sha=sha(plan);spec=json.loads(plan.read_text()); gpath=A/'gte_embeddings.pt';side=json.loads((O/'gte_metadata.json').read_text());g=torch.load(gpath,map_location='cpu',weights_only=True);S=g['embeddings'];m=g['metadata'];ids=[r['source_image_id'] for r,_ in valid];texts=[a['validation']['fields']['overall_summary'] for _,a in valid]
 if sha(gpath)!=side['artifact_sha256'] or m['source_ids']!=ids or m['text_sha256']!=[hashlib.sha256(t.encode()).hexdigest() for t in texts] or m['journal_sha256']!=audit['journal_sha256'] or (m['model'],m['revision'])!=(spec['gte_model'],spec['gte_revision']) or m['pooling']!='last hidden state first CLS token' or m['normalization']!='row-wise L2' or not m['no_truncation']:raise ValueError('GTE metadata mismatch')
 if S.shape!=(599,768) or S.dtype!=torch.float32 or not torch.isfinite(S).all() or not torch.allclose(S.norm(dim=1),torch.ones(599),atol=1e-6,rtol=0):raise ValueError('Invalid GTE vectors')
 lookup={r['source_image_id']:i for i,r in enumerate(full)};ix=torch.tensor([lookup[id] for id in ids]);rows=[full[i] for i in ix.tolist()];visual=v[ix];labels=[r['class_index'] for r in rows];fully=[r['class_index'] for r in full]
 if len(set(ids))!=599 or len(set(ix.tolist()))!=599 or len(excluded)!=4:raise ValueError('Matched identity mismatch')
 perm=split_derangement(['plantdoc']*599,2026)
 if len(set(perm))!=599 or any(i==j for i,j in enumerate(perm)):raise ValueError('Invalid permutation')
 mapping=O/'source_mapping.csv';shuffle=O/'shuffled_mapping.csv'
 with mapping.open('x',newline='') as f:
  w=csv.writer(f);w.writerow(['source_image_id','dino_row_index','gte_row_index','class_name','class_index','text_sha256']);w.writerows((r['source_image_id'],int(j),i,r['class_name'],r['class_index'],m['text_sha256'][i]) for i,(r,j) in enumerate(zip(rows,ix.tolist())))
 with shuffle.open('x',newline='') as f:
  w=csv.writer(f);w.writerow(['source_image_id','text_source_image_id']);w.writerows((ids[i],ids[j]) for i,j in enumerate(perm))
 lock=json.loads((P/'validation_selection_lock.json').read_text());pv=json.loads((P/'machine_summary.json').read_text());selected={(x['kind'],x['seed']):x for x in lock['models']};results={};out=O/'predictions';out.mkdir(exist_ok=False)
 for kind in ('A2','T','B2','TS'):
  for seed in (42,0,1):
   if sha(plan)!=plan_sha or sha(P/'validation_selection_lock.json')!=audit['pv_selection_lock_sha256']:raise ValueError('Frozen plan or selection lock changed')
   item=selected[kind,seed];p=R/item['checkpoint'];ck=torch.load(p,map_location='cpu',weights_only=True)
   if sha(p)!=item['sha256'] or (ck['kind'],ck['seed'],ck['epoch'])!=(kind,seed,item['epoch']) or ck['config_sha256']!=lock['config_sha256']:raise ValueError('Checkpoint mismatch')
   model=(Teacher() if kind in ('T','TS') else Unimodal()).eval();model.load_state_dict(ck['state_dict'])
   if kind in ('T','TS'):
    pred={k:x.tolist() for k,x in teacher_predictions(model,visual,S[torch.tensor(perm)] if kind=='TS' else S).items()}
   else:
    with torch.inference_mode():pred={'visual' if kind=='A2' else 'semantic':model(visual if kind=='A2' else S).argmax(1).tolist()}
   textids=[ids[j] for j in perm] if kind=='TS' else (ids if kind!='A2' else None);write_predictions(out/f'{kind}_seed_{seed}_matched.csv',rows,pred,textids)
   met={k:get_metrics(labels,x) for k,x in pred.items()};primary='visual' if kind=='A2' else ('semantic' if kind=='B2' else 'joint');pvrow=pv['results'][f'{kind}_seed_{seed}']
   if pvrow['checkpoint_sha256']!=item['sha256']:raise ValueError('PV checkpoint provenance mismatch')
   pvf=pvrow['test'][primary]['macro_f1'];record={'kind':kind,'seed':seed,'checkpoint_sha256':item['sha256'],'selected_epoch':item['epoch'],'pv_test_macro_f1':pvf,'plantdoc':met,'gap':pvf-met[primary]['macro_f1']}
   if kind=='A2':
    with torch.inference_mode():fp=model(v).argmax(1).tolist()
    if [fp[i] for i in ix.tolist()]!=pred['visual']:raise ValueError('A2 matched/full inconsistency')
    record['full_603']=get_metrics(fully,fp);write_predictions(out/f'A2_seed_{seed}_full.csv',full,{'visual':fp},None)
   results[f'{kind}_seed_{seed}']=record
 aggregates={}
 for kind in ('A2','T','B2','TS'):
  h='visual' if kind=='A2' else ('semantic' if kind=='B2' else 'joint');rr=[results[f'{kind}_seed_{z}'] for z in (42,0,1)];aggregates[kind]={}
  for label,vals in [('pv_macro_f1',[r['pv_test_macro_f1'] for r in rr]),('pd_macro_f1',[r['plantdoc'][h]['macro_f1'] for r in rr]),('gap',[r['gap'] for r in rr]),('pd_balanced_accuracy',[r['plantdoc'][h]['balanced_accuracy'] for r in rr]),('pd_accuracy',[r['plantdoc'][h]['accuracy'] for r in rr])]:aggregates[kind][label]={'mean':statistics.mean(vals),'sample_sd':statistics.stdev(vals)}
 paired={}
 for seed in (42,0,1):
  a=results[f'A2_seed_{seed}'];t=results[f'T_seed_{seed}'];delta,reduction=gap_quantities(a['pv_test_macro_f1'],a['plantdoc']['visual']['macro_f1'],t['pv_test_macro_f1'],t['plantdoc']['joint']['macro_f1']);paired[str(seed)]={'T_minus_A2_pd':delta,'gap_A2_minus_gap_T':reduction}
 summary={'scope':'post-hoc exploratory, historically exposed PlantDoc; no tuning or retraining','matched_n':599,'full_n':603,'excluded_n':4,'gte_sha256':sha(gpath),'dino_sha256':audit['dino_sha256'],'cohort_sha256':audit['cohort_sha256'],'journal_sha256':audit['journal_sha256'],'source_mapping_sha256':sha(mapping),'permutation_sha256':sha(shuffle),'plan_sha256':plan_sha,'pv_selection_lock_sha256':audit['pv_selection_lock_sha256'],'class_order':json.loads((R/'docs/experiment_results/plantdoc_external_frozen_v1/frozen_config.json').read_text())['class_order'],'results':results,'aggregates':aggregates,'paired':paired,'no_tuning_or_retraining':True}
 save(O/'machine_summary.json',summary);print(json.dumps({'aggregates':aggregates,'paired':paired},indent=2),flush=True)
if __name__=='__main__':main()
