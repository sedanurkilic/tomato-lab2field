"""Fetch exact frozen benchmark snapshots without loading or executing model code."""
import json
from pathlib import Path
from huggingface_hub import snapshot_download

ROOT=Path(__file__).resolve().parents[1]
config=json.loads((ROOT/'docs/experiment_results/pv_text_encoder_benchmark_v1/frozen_config.json').read_text())
for name in ('e5','bge','gte','sentence_t5'):
    item=config['model_revisions'][name]; target=ROOT/'artifacts/pv_text_encoder_benchmark_v1/models'/name
    print('Downloading',name,item['id'],item['revision'],flush=True)
    snapshot_download(repo_id=item['id'],revision=item['revision'],local_dir=target,
        allow_patterns=['*.json','*.safetensors','*.txt','*.model','*.py','*.bin'],
        ignore_patterns=['onnx/*','openvino/*','*.onnx','pytorch_model.bin','tf_model.h5','flax_model.msgpack'])
    print('Downloaded',name,flush=True)
