"""Read-only source and checkpoint audit for frozen post-hoc field evaluation."""
import hashlib,json,sys
from collections import Counter
from pathlib import Path
import torch
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/plantdoc_external_frozen_v1'; O=R/'docs/experiment_results/plantdoc_shared_latent_frozen_v1'; P=R/'docs/experiment_results/pv_shared_latent_teacher_v1'; G=R/'artifacts/pv_text_encoder_benchmark_v1/models/gte'; GC=R/'artifacts/pv_text_encoder_benchmark_v1/gte_code'; VD=R/'artifacts/plantdoc_external_frozen_v1/dino_cls.pt'

def sha(p):
 h=hashlib.sha256();n=0;size=p.stat().st_size
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b);n+=len(b)
 if n!=size or not n:raise ValueError(f'Incomplete file read {p}: {n}/{size}')
 return h.hexdigest()

def load_frozen():
 sys.path.insert(0,str(R/'scripts'))
 from generate_plantdoc_semantics import replay,read_events
 from finalize_plantdoc_semantics import classify
 cohort=D/'cohort.jsonl';config=D/'frozen_config.json';journal=D/'semantic_attempts.jsonl';cfg=json.loads(config.read_text());status=json.loads((D/'semantic_coverage_status.json').read_text()); original=json.loads((D/'evaluation_plan.json').read_text()); summary=json.loads((R/'docs/experiment_results/dinov2_pv_canonical/summary.json').read_text()); lock=json.loads((P/'validation_selection_lock.json').read_text()); pconfig=P/'frozen_config.json'
 if sha(cohort)!=cfg['cohort_sha256'] or sha(cohort)!=status['cohort_sha256'] or sha(journal)!=status['journal_sha256'] or sha(config)!=original['frozen_config_sha256'] or sha(VD)!=original['dino_sha256']:raise ValueError('Frozen cohort/journal/DINO hash mismatch')
 rows=[json.loads(x) for x in cohort.read_text().splitlines()];ids=[r['source_image_id'] for r in rows];events=read_events();state=replay(rows,events,sha(config));valid,unresolved=classify(rows,state)
 if len(rows)!=603 or len(set(ids))!=603 or ids!=sorted(ids) or len(valid)!=599 or len(unresolved)!=4 or any(x['reason']!='exhausted_validation_failures' for x in unresolved):raise ValueError('Coverage partition mismatch')
 mids=[r['source_image_id'] for r,_ in valid]; texts=[a['validation']['fields']['overall_summary'] for _,a in valid]
 if len(set(mids))!=599 or any(not isinstance(t,str) or not t.strip() for t in texts):raise ValueError('Invalid frozen summaries')
 oldmeta=json.loads((R/'artifacts/plantdoc_external_frozen_v1/siglip_semantics.json').read_text())
 if oldmeta['row_to_source_image_id']!=mids or oldmeta['text_sha256']!=[hashlib.sha256(t.encode()).hexdigest() for t in texts] or oldmeta['journal_sha256']!=sha(journal):raise ValueError('Historical frozen summary hash mismatch')
 data=torch.load(VD,map_location='cpu',weights_only=True);v=data['features'];m=data['metadata']
 if v.shape!=(603,768) or v.dtype!=torch.float32 or not torch.isfinite(v).all() or not (v.norm(dim=1)>0).all():raise ValueError('Invalid DINO features')
 if (m['model'],m['revision'])!=('facebook/dinov2-base','f9e44c814b77203eaa57a6bdbbd535f21ede1415') or m['cohort_sha256']!=sha(cohort) or m['preprocessing']!=summary['preprocessing'] or m['checkpoint_files_sha256']!=summary['checkpoint_files_sha256']:raise ValueError('DINO preprocessing/provenance mismatch')
 for r,a in zip(rows,m['rows']):
  if any(r[k]!=a[k] for k in ('source_image_id','class_name','class_index','image_sha256','split')):raise ValueError('DINO metadata mismatch')
 for r in rows:
  if r['class_index']!=cfg['class_order'].index(r['class_name']):raise ValueError('Class mapping mismatch')
 if sha(pconfig)!=lock['config_sha256'] or sha(R/'scripts/pv_shared_latent_teacher.py')!=lock['model_code_sha256']:raise ValueError('Frozen PV config/code mismatch')
 checks={}
 for x in lock['models']:
  if x['kind'] not in ('A2','T','B2','TS'):continue
  if sha(R/x['checkpoint'])!=x['sha256']:raise ValueError('Checkpoint mismatch')
  checks[f"{x['kind']}_{x['seed']}"]=x['sha256']
 if len(checks)!=12:raise ValueError('Checkpoint selection incomplete')
 gm=json.loads((R/'docs/experiment_results/pv_text_encoder_benchmark_v1/model_file_manifest.json').read_text())['gte'];code=json.loads((R/'docs/experiment_results/pv_text_encoder_benchmark_v1/gte_code_manifest.json').read_text())
 if (gm['model'],gm['revision'])!=('Alibaba-NLP/gte-base-en-v1.5','a829fd0e060bb84554da0dfd354d0de0f7712b7f') or code['revision']!='40ced75c3017eb27626c9d4ea981bde21a2662f4':raise ValueError('GTE revision mismatch')
 for n,h in gm['files_sha256'].items():
  if sha(G/n)!=h:raise ValueError('GTE file mismatch '+n)
 for n,h in code['file_sha256'].items():
  if sha(GC/n)!=h:raise ValueError('GTE code mismatch '+n)
 report={'status':'pass','cohort_n':603,'valid_n':599,'excluded_n':4,'cohort_sha256':sha(cohort),'journal_sha256':sha(journal),'dino_sha256':sha(VD),'dino_shape':list(v.shape),'dino_preprocessing_matches_pv':True,'source_ids_unique_and_sorted':True,'frozen_text_hashes_match_historical_records':True,'class_mapping':'pass','valid_by_class':dict(Counter(r['class_name'] for r,_ in valid)),'checkpoint_sha256':checks,'pv_selection_lock_sha256':sha(P/'validation_selection_lock.json'),'pv_config_sha256':sha(pconfig),'gte_model':gm['model'],'gte_revision':gm['revision'],'gte_file_sha256':gm['files_sha256'],'gte_code_manifest':code}
 return rows,valid,unresolved,v,report

def main():
 *_,report=load_frozen();p=O/'preflight.json'
 with p.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print(json.dumps({k:report[k] for k in ('status','cohort_n','valid_n','excluded_n','dino_preprocessing_matches_pv','class_mapping','gte_revision')},indent=2))
if __name__=='__main__':main()
