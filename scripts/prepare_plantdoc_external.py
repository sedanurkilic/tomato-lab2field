"""Freeze six-class external evaluation cohort and selected source checkpoints."""
import csv,hashlib,json
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/experiment_results/plantdoc_external_frozen_v1'


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def validate_rows(rows,classes,expected=603):
    ids=[r['image_id'] for r in rows]
    if len(ids)!=expected or len(set(ids))!=expected: raise ValueError('Wrong or duplicate IDs')
    if any(r['dataset']!='plantdoc' or r['split']!='external_target_test' or r['canonical_label'] not in classes or len(r['sha256'])!=64 for r in rows): raise ValueError('Invalid cohort membership')


def main():
    manifest=ROOT/'manifests/primary_split_manifest.csv'; cfg=ROOT/'docs/experiment_results/pv_matched_abc_v1/config.json'; config=json.loads(cfg.read_text()); classes=config['classes']
    with manifest.open(newline='') as f: rows=sorted((r for r in csv.DictReader(f) if r['dataset']=='plantdoc' and r['primary_included'].lower()=='true'),key=lambda r:r['image_id'])
    validate_rows(rows,set(classes)); target=(ROOT/'data/processed/tomato_plantdoc').resolve()
    for r in rows:
        p=(ROOT/r['relative_path']).resolve()
        if not p.is_relative_to(target) or not p.is_file() or sha(p)!=r['sha256']: raise ValueError('Missing, non-target or changed image '+r['image_id'])
    records=[dict(source_image_id=r['image_id'],neutral_id=f'pd_eval_{i+1:05}',image_path=r['relative_path'],image_sha256=r['sha256'],split=r['split'],class_name=r['canonical_label'],class_index=classes.index(r['canonical_label'])) for i,r in enumerate(rows)]
    groups=[('ABC','pv_matched_abc_v1'),('F','pv_matched_controls_v1'),('HG','pv_matched_exact_controls_v1')]
    checkpoints={}
    for arms,experiment in groups:
        source=ROOT/'docs/experiment_results'/experiment/'summary.json'; results=json.loads(source.read_text())['results']
        for arm in arms:
            for seed in config['seeds']:
                path=ROOT/'artifacts'/experiment/f'{arm}_seed_{seed}.pt'; r=next(z for z in results if z['arm']==arm and z['seed']==seed)
                if sha(path)!=r['checkpoint_sha256']: raise ValueError('Checkpoint hash mismatch')
                checkpoints[f'{arm}_{seed}']=dict(path=str(path.relative_to(ROOT)),sha256=sha(path),selection_epoch=r['selected_epoch'],selection_val_macro_f1=r['validation_macro_f1'])
    dependencies={
       'prompt':('data/pv_vlm_description_prompt_structured.txt','4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c'),
       'validator':('scripts/run_pv_vlm_description_structured_pilot.py','c8f300c90f396bcbf8d3c4f4af37d2369363c94a2b68c7e9f35b768a1ffcc3ca'),
       'leakage_dependency':('scripts/run_pv_vlm_description_pilot.py','af2626382cfab2d52f443100de28ee2c89312a8ca06b8372a947488eeb6580ad'),
       'dino_weights':('artifacts/dinov2_pv_canonical/checkpoint/model.safetensors','d73036b56966966d07975d696bde331762f37297e2f095de8cea0040c3aa0841'),
       'siglip_helper':('scripts/siglip_text_encoding.py','f0e19faac750db70f39555815f50f67b53903b9678ea330bb5753433d7f7856a')}
    for name,(path,digest) in dependencies.items():
        if sha(ROOT/path)!=digest: raise ValueError('Frozen dependency mismatch: '+name)
    OUT.mkdir(parents=True,exist_ok=True)
    outputs=[OUT/'cohort.jsonl',OUT/'frozen_config.json']
    if any(p.exists() for p in outputs): raise FileExistsError('Frozen outputs exist; do not overwrite')
    with outputs[0].open('x') as f:
        for row in records: f.write(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n')
    summary=dict(experiment='plantdoc_external_frozen_v1',status='cohort_frozen_generation_not_started',
        counts=dict(total=len(rows),by_class=dict(Counter(r['canonical_label'] for r in rows))), class_order=classes,
        source_manifest_path=str(manifest.relative_to(ROOT)),source_manifest_sha256=sha(manifest),cohort_sha256=sha(outputs[0]),
        input_image_bytes_all_verified=True,checkpoints=checkpoints,source_config_sha256=sha(cfg),
        dependencies={k:dict(path=p,sha256=h) for k,(p,h) in dependencies.items()},
        dino=dict(model='facebook/dinov2-base',revision='f9e44c814b77203eaa57a6bdbbd535f21ede1415',processor='RGB; bicubic shortest edge 256; center crop 224; rescale 1/255; ImageNet mean/std; no augmentation',representation='last hidden state token 0'),
        semantic=dict(model='gpt-4.1-mini-2025-04-14',encoder='google/siglip-base-patch16-224',encoder_revision='7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed',field='overall_summary',encoding_rule='lossless_token_chunks_l2_each_equal_mean_final_l2_v1',retry='maximum 3 attempts; retry only completed exact-snapshot validation failures; no automatic retry for transport, incomplete or mismatch',image_cleaning='EXIF transpose, RGB, cleaned original dimensions, PNG; same encode_image helper'),
        evaluation='A/B/C/H/G/F on same valid semantic subset; A full cohort sensitivity; no selection or tuning on target',
        disclosure='PlantDoc was historically used for visual baselines and domain-shift diagnostics; not used for current prompt/semantic representation/ontology/fusion/control/hyperparameter/distillation design.',
        generation_status='not_started',metrics_computed=False,preparation_script_sha256=sha(Path(__file__)))
    with outputs[1].open('x') as f: json.dump(summary,f,indent=2); f.write('\n')
    print(json.dumps({k:summary[k] for k in ('counts','cohort_sha256','generation_status','metrics_computed')},indent=2))


if __name__=='__main__': main()
