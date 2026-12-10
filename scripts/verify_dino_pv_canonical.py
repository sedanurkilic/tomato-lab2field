"""Verify PV-only canonical CLS artifact and compare old PV cache descriptively."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import torch
from extract_dino_pv_canonical import ROOT, OUT, DOCS, COHORT, MANIFEST, sha, WEIGHTS_SHA256


def main():
    path = OUT/'pv_cls_features.pt'
    side = OUT/'pv_cls_metadata.json'
    report = json.loads(side.read_text())
    artifact = torch.load(path,map_location='cpu',weights_only=True)
    x = artifact['features']; metadata = artifact['metadata']; rows=metadata['rows']
    assert sha(path)==report['tensor_file_sha256']
    assert all(report[k]==metadata[k] for k in metadata)
    assert tuple(x.shape)==(8132,768) and x.dtype==torch.float32 and torch.isfinite(x).all() and (x.norm(dim=1)>0).all()
    assert len(rows)==8132 and [r['row_index'] for r in rows]==list(range(8132))
    ids=[r['source_image_id'] for r in rows]
    assert len(set(ids))==8132 and ids==sorted(ids) and all(i.startswith('plantvillage_') for i in ids)
    assert metadata['checkpoint_files_sha256']['model.safetensors']==WEIGHTS_SHA256 and metadata['repeated_first_batch_exact']
    with MANIFEST.open(newline='') as f:
        source={r['image_id']:r for r in csv.DictReader(f) if r['dataset']=='plantvillage' and r['primary_included'].lower()=='true'}
    assert set(ids)==set(source)
    for row in rows:
        s=source[row['source_image_id']]
        assert (row['image_path'],row['image_sha256'],row['split'],row['class_name'])==(s['relative_path'],s['sha256'],s['split'],s['canonical_label'])
    matched=[json.loads(line) for line in COHORT.read_text().splitlines()]
    indices=metadata['matched_row_indices']; assert len(indices)==len(set(indices))==8096
    for m,i in zip(matched,indices):
        r=rows[i]
        assert (r['source_image_id'],r['split'],r['class_name'],r['class_index'],r['image_sha256'])==(m['source_image_id'],m['split'],m['class'],m['class_index'],m['image_sha256'])
    historical_path=ROOT/'artifacts/dinov2_raw/cls_features.pt'
    historic=torch.load(historical_path,map_location='cpu',weights_only=True)
    with (ROOT/'artifacts/dinov2_raw/metadata.csv').open(newline='') as f:
        old={r['image_id']:i for i,r in enumerate(csv.DictReader(f)) if r['dataset']=='plantvillage'}
    assert len(old)==8132 and set(old)==set(ids)
    old_pv=historic[torch.tensor([old[i] for i in ids])]
    assert torch.isfinite(old_pv).all() and (old_pv.norm(dim=1)>0).all()
    cosine=torch.nn.functional.cosine_similarity(x,old_pv,dim=1)
    norms=x.norm(dim=1)
    summary=dict(status='pass', model=metadata['model'],revision=metadata['revision'],architecture=metadata['architecture'],
        checkpoint_files_sha256=metadata['checkpoint_files_sha256'],preprocessing=metadata['preprocessing'],
        extra_image_transform=metadata['extra_image_transform'],representation=metadata['representation'],
        extraction_code_sha256=metadata['extraction_code_sha256'],manifest_sha256=metadata['manifest_sha256'],
        matched_dataset_sha256=metadata['matched_dataset_sha256'],tensor_path=str(path.relative_to(ROOT)),
        metadata_path=str(side.relative_to(ROOT)),tensor_sha256=sha(path),metadata_sha256=sha(side),shape=list(x.shape),dtype=str(x.dtype),
        finite=True,nonzero=True,unique_ids=True,unique_row_indices=True,metadata_tensor_rows_match=True,
        matched_rows=len(indices),matched_metadata_exact=True,split_counts=dict(Counter(r['split'] for r in rows)),
        norm_min=float(norms.min()),norm_max=float(norms.max()),
        historical_tensor_sha256=sha(historical_path),historical_comparison_scope='8132 PlantVillage IDs only, matched by ID; historical provenance unresolved',
        historical_exact_equal_rows=int((x==old_pv).all(dim=1).sum()), historical_cosine_min=float(cosine.min()),
        historical_cosine_mean=float(cosine.mean()),historical_cosine_median=float(cosine.median()),historical_cosine_max=float(cosine.max()),
        deterministic_algorithms=metadata['deterministic_algorithms'],repeated_first_batch_exact=metadata['repeated_first_batch_exact'],
        device=metadata['device'],threads=metadata['threads'],batch_size=metadata['batch_size'],elapsed_seconds=metadata['elapsed_seconds'],
        torch_version=metadata['torch_version'],transformers_version=metadata['transformers_version'],pillow_version=metadata['pillow_version'],
        limitations=['Exact cross-hardware bitwise reproducibility is not guaranteed; runtime/device and software versions are recorded.',
                     'Historical cache provenance is unresolved; cosine comparison is descriptive only.'],no_target_use=True,no_training=True)
    DOCS.mkdir(parents=True,exist_ok=True)
    result=DOCS/'summary.json'
    if result.exists(): raise FileExistsError(result)
    result.write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
