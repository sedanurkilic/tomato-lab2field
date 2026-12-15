#!/usr/bin/env python3
"""Read-only, source-ID-checked PV prediction and V2 lexical coverage audit."""
import collections, csv, hashlib, json, re
from pathlib import Path
P=Path('docs/experiment_results/pv_visual_semantic_information_gap_v1'); P.mkdir(exist_ok=True)
cohort=Path('docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl')
journal=Path('docs/experiment_results/pv_v2_full_semantic_coverage/attempts.jsonl')
pilot=Path('docs/experiment_results/pv_morphology_v3_pilot_v1/cohort.csv')
visual=Path('docs/experiment_results/pv_visual_foundation_benchmark_v2')
semantic=Path('docs/experiment_results/pv_shared_latent_teacher_v1')
seeds=(42,0,1)
labels=['Bacterial spot','Early blight','Late blight','Leaf Mold','Septoria leaf spot','Tomato mosaic virus']
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def csvread(p):
 with p.open(newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
 assert rows
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def unique(rows):
 ids=[r['source_image_id'] for r in rows]; assert len(ids)==len(set(ids));return ids
allrows=[json.loads(line) for line in cohort.open()];allids=unique(allrows); assert len(allrows)==8096
rows=[r for r in allrows if r['split']=='validation']; ids=unique(rows); assert len(ids)==1219
records={r['source_image_id']:r for r in rows}; expected=set(ids)
# Frozen artifacts are checked before results are generated.
checks={
 'visual':('artifacts/pv_visual_foundation_benchmark_v2/features/dinov2_l_dinov3_l_clip_l_canonical.pt','e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428'),
 'gte':('artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt','3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448'),
 'v2_prompt':('data/pv_vlm_description_prompt_structured.txt','4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c'),
 'v3_prompt':('docs/experiment_results/pv_morphology_v3_pilot_v1/prompt.txt','f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84'),
 'pilot':(str(pilot),'90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c'),
 'matched':(str(cohort),'58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d')}
for path,digest in checks.values():assert sha(path)==digest,path
# Recover the exact validation-passed structured record identified by source ID and attempt.
want={(r['source_image_id'],r['semantic_provenance']['attempt']) for r in rows}; fields={}
for line in journal.open():
 e=json.loads(line);key=(e.get('source_image_id'),e.get('attempt'))
 if e['event']=='validation' and key in want and e['validation']['validation_pass']:
  assert key not in fields; fields[key]=e['validation']['fields']
assert set(fields)==want
for r in rows:assert fields[(r['source_image_id'],r['semantic_provenance']['attempt'])]['overall_summary']==r['overall_summary']
inputs={str(journal):sha(journal)};vp={};sp={};alignment={}
for seed in seeds:
 vpath=visual/f'dinov2_l_dinov3_l_clip_l_seed_{seed}_validation_predictions.csv';spath=semantic/f'B2_seed_{seed}_validation_predictions.csv'
 vr=csvread(vpath);sr=csvread(spath);vids=unique(vr);sids=unique(sr)
 for p in (vpath,spath):inputs[str(p)]=sha(p)
 assert set(vids)==set(sids)==expected
 for r in vr:
  assert int(r['class_index'])==records[r['source_image_id']]['class_index'] and int(r['prediction']) in range(6)
 for r in sr:
  assert r['source_image_id']==r['text_source_image_id'] and r['split']=='validation' and int(r['class_index'])==records[r['source_image_id']]['class_index'] and int(r['predicted_semantic']) in range(6)
 vp[seed]={r['source_image_id']:int(r['prediction']) for r in vr};sp[seed]={r['source_image_id']:int(r['predicted_semantic']) for r in sr}
 alignment[str(seed)]={'missing_visual':len(expected-set(vids)),'missing_semantic':len(expected-set(sids)),'extra_visual':len(set(vids)-expected),'extra_semantic':len(set(sids)-expected),'duplicate_visual':len(vids)-len(set(vids)),'duplicate_semantic':len(sids)-len(set(sids)),'class_mismatch':0,'text_source_mismatch':0,'visual_order_equals_cohort':vids==ids,'semantic_order_equals_cohort':sids==ids,'visual_order_equals_semantic':vids==sids}
prows=csvread(pilot);pids=unique(prows); assert len(pids)==300 and set(pids)<=expected
assert collections.Counter(int(r['class_index']) for r in prows)=={i:50 for i in range(6)}
for r in prows:
 a=records[r['source_image_id']];assert r['split']=='validation' and int(r['class_index'])==a['class_index'] and r['class']==a['class'] and r['v2_summary_sha256']==hashlib.sha256(a['overall_summary'].encode()).hexdigest()
# Conservative lexical markers, not semantic annotation, grounding, prevalence or a validated extractor.
patterns={
 'lesion_count':r'\b(?:numerous|multiple|many|several|few|single|one|two|three|scattered|sparse|dense|densely)\b',
 'lesion_relative_size':r'\b(?:small|smaller|tiny|large|larger|big|medium|varying size|various sizes|different sizes|size varies)\b',
 'symptom_distribution':r'\b(?:scattered|distributed|distribution|localized|widespread|throughout|across|concentrated|primarily|mainly|mostly|edges?|margins?|tips?|centr(?:al|e|er)|entire|patchy)\b',
 'lesion_organization':r'\b(?:merg(?:e|ed|ing)|coalesc(?:e|ed|ing)|separate|separated|isolated|cluster(?:ed|s|ing)?|touch(?:ing)?|overlap(?:ping)?|discrete|group(?:ed|s)?)\b',
 'boundary_definition':r'\b(?:sharply? defined|well[- ]defined|poorly defined|ill[- ]defined|diffuse|blurred|indistinct|distinct (?:edges?|borders?|margins?|boundaries)|clear (?:edges?|borders?|margins?|boundaries)|sharp (?:edges?|borders?|margins?|boundaries)|irregular (?:edges?|borders?|margins?|boundaries))\b',
 'mottling_scale':r'\b(?:fine|coarse|large|small|larger|smaller)\b[^.;]{0,45}\b(?:mottl\w*|mosaic|patch\w*)\b|\b(?:mottl\w*|mosaic)\b[^.;]{0,45}\b(?:fine|coarse|large|small|larger|smaller)\b'}
pat={k:re.compile(v,re.I) for k,v in patterns.items()}
# Marker can include negation, ambiguity and unrelated mentions. Unknown means NOT ASSESSED.
coverage=[]
for field,rx in pat.items():
 for group in ['ALL']+labels:
  selected=[r for r in prows if group=='ALL' or labels[int(r['class_index'])]==group];n=len(selected); sm=st=only=0;examples=collections.Counter()
  for item in selected:
   rec=records[item['source_image_id']];f=fields[(rec['source_image_id'],rec['semantic_provenance']['attempt'])];summary=f['overall_summary'];other=' '.join(v for k,v in f.items() if k!='overall_summary')
   a=rx.search(summary);b=rx.search(other);sm+=bool(a);st+=bool(b);only+=bool(b and not a)
   if a:examples[a.group().lower()]+=1
  coverage.append({'field':field,'class':group,'n':n,'summary_marker_n':sm,'summary_marker_rate':round(sm/n,6),'summary_no_marker_n':n-sm,'structured_marker_n':st,'structured_marker_rate':round(st/n,6),'structured_marker_summary_no_marker_n':only,'ambiguity_negation_unknown':'not assessed; markers can be negated or unrelated','example_marker_wording':'; '.join(k for k,v in examples.most_common(5))})
write('v2_information_coverage.csv',coverage)
mat=[];errorids=set()
for seed in seeds:
 cnt=collections.Counter()
 for id in ids:
  y=records[id]['class_index'];v=vp[seed][id]==y;s=sp[seed][id]==y
  cnt['visual_correct_semantic_correct' if v and s else 'visual_correct_semantic_wrong' if v else 'visual_wrong_semantic_correct' if s else 'visual_wrong_semantic_wrong']+=1
  if not v:errorids.add(id)
 mat.append({'seed':seed,'n':len(ids),**{k:cnt[k] for k in ['visual_correct_semantic_correct','visual_correct_semantic_wrong','visual_wrong_semantic_correct','visual_wrong_semantic_wrong']}})
write('disagreement_by_seed.csv',mat)
cases=[]
for id in sorted(errorids):
 rec=records[id];f=fields[(id,rec['semantic_provenance']['attempt'])];y=rec['class_index'];c={'source_image_id':id,'true_class':labels[y],'image_path':rec['image_path'],'wrong_seeds':','.join(str(s) for s in seeds if vp[s][id]!=y),'visual_error_seed_count':sum(vp[s][id]!=y for s in seeds)}
 for s in seeds:c[f'visual_prediction_{s}']=labels[vp[s][id]];c[f'semantic_prediction_{s}']=labels[sp[s][id]];c[f'semantic_correct_{s}']=sp[s][id]==y
 c.update({'visual_confidence':'not available in saved prediction CSV','semantic_confidence':'not available in saved prediction CSV',**f});cases.append(c)
write('visual_error_cases.csv',cases)
# Directed pairs, including requested reversals even when absent.
pairs=[(1,4),(4,1),(1,2),(2,1),(1,5),(5,1),(4,0),(0,4),(2,0),(0,2)]
pairrows=[]
for y,p in pairs:
 subset=[c for c in cases if any(records[c['source_image_id']]['class_index']==y and vp[s][c['source_image_id']]==p for s in seeds)]
 pairrows.append({'true_class':labels[y],'visual_prediction':labels[p],**{f'count_seed_{s}':sum(records[id]['class_index']==y and vp[s][id]==p for id in ids) for s in seeds},'unique_source_ids':'; '.join(c['source_image_id'] for c in subset),'v2_summary_texts_json':json.dumps([c['overall_summary'] for c in subset],ensure_ascii=False),'interpretation':'Review actual V2 text; no causal or disease diagnosis inference' if subset else 'No observed case in selected validation predictions'})
notes={
 ('Early blight','Septoria leaf spot'):'One recurring case: summary explicitly says single, circular, dark center, yellow halo and localized; no lesion-relative measurement. Semantic B2 correct all seeds; causal attribution unproven.',
 ('Early blight','Late blight'):'One recurring case: large irregular lesion, center/margins and left-side distribution; structured lesions also mentions smaller edge spots absent from summary. Both models wrong all seeds.',
 ('Late blight','Early blight'):'One recurring case: summary describes multiple dark spots, varying size, dark centers, lighter margins and left distribution; structured lesions specifies small to medium. Both models wrong all seeds.',
 ('Early blight','Tomato mosaic virus'):'One recurring case: summary states one small lesion, localized position, darker center, slight puckering and no visible mottling; B2 correct all seeds; causal attribution unproven.',
 ('Septoria leaf spot','Bacterial spot'):'One recurring case: summary has concentrated spots and center/border; structured field adds numerous, small and merging spots. Both models wrong all seeds.',
 ('Late blight','Bacterial spot'):'One case seed 1: summary describes irregular lesions near base, center/margins and surface changes; B2 correct. Too few cases to interpret.'}
for r in pairrows:r['interpretation']=notes.get((r['true_class'],r['visual_prediction']),'No observed case in selected validation predictions; no inference about this direction.')
write('confusion_pair_audit.csv',pairrows)
align={'status':'PASS','matched_validation_rows':1219,'unique_ids':1219,'missing_cohort_ids':0,'duplicate_cohort_ids':0,'missing_structured_records':0,'duplicate_structured_records':0,'summary_mismatches':0,'class_mismatches':0,'pilot_rows':300,'pilot_class_counts':{str(i):50 for i in range(6)},'pilot_summary_hash_mismatches':0,'seeds':alignment,'canonical_artifact_hashes':{k:{'path':v[0],'sha256':v[1]} for k,v in checks.items()},'source_input_sha256':inputs,'join_rule':'source_image_id; exact class and summary equality; no positional join','semantic_classifier':'existing B2 GTE shared-latent semantic-only classifier; independent frozen seeds 42/0/1; validation-selected; no retraining'}
(P/'alignment_verification.json').write_text(json.dumps(align,indent=2)+'\n')
print(json.dumps({'matrices':mat,'coverage_all':[x for x in coverage if x['class']=='ALL'],'cases':cases,'ordering':alignment},indent=2))
