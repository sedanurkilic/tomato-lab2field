"""Download only preflight-pinned PV visual backbone files into the project."""
import json
from pathlib import Path
from huggingface_hub import snapshot_download
R=Path(__file__).resolve().parents[1];pre=json.loads((R/'docs/experiment_results/pv_visual_foundation_benchmark_v2/preflight.json').read_text())
for key in ('dinov2_l','dinov3_l','clip_l'):
 m=pre['pinned_revisions'][key];out=R/'artifacts/pv_visual_foundation_benchmark_v2/models'/key
 if out.exists():raise FileExistsError('Refuse to merge into existing checkpoint directory: '+str(out))
 print('downloading',key,flush=True)
 snapshot_download(repo_id=m['model'],revision=m['revision'],local_dir=out,allow_patterns=['config.json','preprocessor_config.json','model.safetensors'],max_workers=2)
 print('downloaded',key,flush=True)
