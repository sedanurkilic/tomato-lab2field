"""Evaluation-only PlantDoc CLS extraction using the frozen canonical DINO processor."""
import hashlib,io,json,platform,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs/experiment_results/plantdoc_external_frozen_v1'
ART=ROOT/'artifacts/plantdoc_external_frozen_v1'
CHECKPOINT=ROOT/'artifacts/dinov2_pv_canonical/checkpoint'


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def main():
    import numpy,torch,transformers,PIL
    from PIL import Image
    from transformers import AutoImageProcessor,Dinov2Model
    c=json.loads((DOCS/'frozen_config.json').read_text()); cohort=DOCS/'cohort.jsonl'
    if sha(cohort)!=c['cohort_sha256']: raise ValueError('Cohort changed')
    prov=json.loads((CHECKPOINT/'checkpoint_provenance.json').read_text())
    if prov['model']!=c['dino']['model'] or prov['revision']!=c['dino']['revision']: raise ValueError('DINO identity mismatch')
    for name,digest in prov['file_sha256'].items():
        if sha(CHECKPOINT/name)!=digest: raise ValueError('Checkpoint hash mismatch')
    rows=[json.loads(x) for x in cohort.read_text().splitlines()]
    if len(rows)!=603 or len({r['source_image_id'] for r in rows})!=603: raise ValueError('Cohort count')
    ART.mkdir(parents=True,exist_ok=True); output=ART/'dino_cls.pt'; sidecar=ART/'dino_cls_metadata.json'
    if output.exists() or sidecar.exists(): raise FileExistsError('Refusing overwrite')
    torch.manual_seed(0); torch.set_num_threads(4); torch.use_deterministic_algorithms(True)
    if not torch.backends.mps.is_available(): raise RuntimeError('MPS unavailable; use established runtime')
    processor=AutoImageProcessor.from_pretrained(CHECKPOINT,local_files_only=True,use_fast=False)
    model,loading=Dinov2Model.from_pretrained(CHECKPOINT,local_files_only=True,output_loading_info=True)
    if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs'): raise ValueError('Incomplete DINO model')
    model=model.to(device='mps',dtype=torch.float32).eval(); model.requires_grad_(False)
    vectors=[]; audit=[]; first=None; start=time.monotonic()
    with torch.inference_mode():
        for begin in range(0,len(rows),8):
            images=[]
            for j,r in enumerate(rows[begin:begin+8]):
                path=(ROOT/r['image_path']).resolve()
                if not path.is_relative_to((ROOT/'data/processed/tomato_plantdoc').resolve()): raise ValueError('Wrong image directory')
                raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=r['image_sha256']: raise ValueError('Image content mismatch')
                with Image.open(io.BytesIO(raw)) as im: images.append(im.convert('RGB'))
                audit.append(dict(row_index=begin+j,**r))
            pixels=processor(images=images,return_tensors='pt')['pixel_values'].to(device='mps',dtype=torch.float32)
            if first is None: first=pixels.clone()
            vector=model(pixel_values=pixels).last_hidden_state[:,0,:].detach().cpu()
            if vector.shape!=(len(images),768) or not torch.isfinite(vector).all() or not (vector.norm(dim=1)>0).all(): raise ValueError('Invalid output')
            vectors.append(vector)
        tensor=torch.cat(vectors); repeat=model(pixel_values=first).last_hidden_state[:,0,:].detach().cpu()
    if tensor.shape!=(603,768) or not torch.equal(tensor[:len(repeat)],repeat): raise ValueError('Shape or repeat mismatch')
    metadata=dict(source='frozen PlantDoc evaluation cohort',cohort_sha256=sha(cohort),model=prov['model'],revision=prov['revision'],checkpoint_files_sha256=prov['file_sha256'],preprocessing=processor.to_dict(),extra_image_transform='PIL RGB conversion; no EXIF transpose; no augmentation',representation='last_hidden_state[:,0,:]',rows=audit,shape=list(tensor.shape),dtype=str(tensor.dtype),device='mps',batch_size=8,threads=4,seed=0,deterministic_algorithms=True,repeat_first_batch_exact=True,torch_version=str(torch.__version__),transformers_version=transformers.__version__,numpy_version=numpy.__version__,pillow_version=PIL.__version__,python_version=platform.python_version(),extraction_code_sha256=sha(Path(__file__)),elapsed_seconds=time.monotonic()-start)
    with output.open('xb') as f: torch.save(dict(features=tensor,metadata=metadata),f)
    metadata['output_sha256']=sha(output)
    with sidecar.open('x') as f: json.dump(metadata,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps({k:metadata[k] for k in ('shape','dtype','output_sha256','elapsed_seconds')},indent=2))


if __name__=='__main__': main()
