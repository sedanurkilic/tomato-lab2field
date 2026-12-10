# Canonical GTE morphology embedding verification

**PASS — reused the existing benchmark artifact.** Canonical artifact: `artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt`; SHA256 `3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448` (recomputed).

- Encoder: `Alibaba-NLP/gte-base-en-v1.5`, model revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`; implementation `Alibaba-NLP/new-impl` revision `40ced75c3017eb27626c9d4ea981bde21a2662f4`, as recorded in the benchmark manifest.
- Frozen morphology source: `docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl`, SHA256 `58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d`. Each tensor row's source ID and stored SHA256 of the exact `overall_summary` match the corresponding frozen record; 8,096 unique source IDs, in lexicographic order, with none missing or duplicated relative to the frozen cohort.
- Split counts: train 5,670; validation 1,219; test 1,207. The artifact does not store split, class, or class_index per row; obtain these by joining its ordered source IDs to the hash-verified frozen cohort. All six class-to-index mappings agree with the frozen cohort summary. This join preserves the benchmark's row order.
- Tensor: `[8096, 768]`, `torch.float32`; all values finite, all row norms nonzero and within 1e-6 of 1 (observed range 0.999999762–1.000000238).
- Extraction: unmodified `overall_summary`, no prefix, tokenizer padding with no truncation, model in evaluation mode; use the final hidden state at the first CLS token and apply row-wise L2 normalization. This is the benchmark's recorded GTE procedure; maximum token length 82, model limit 8,192, zero truncated. Model identity/revision, recorded model-file manifest, implementation manifest and extraction script hash agree with artifact metadata. Extraction recorded MPS, batch size 16, float32, deterministic algorithms and seed 0.
- Existing benchmark artifact reused; no embeddings regenerated. Verification ties text and metadata to the frozen matched artifact; it does not independently prove visual grounding of descriptions.

The frozen GPT morphology descriptions were not regenerated. The previously selected GTE encoder is now the canonical text representation for the next exploratory cross-modal stage.

No GPT call, PlantDoc use, or model training occurred. Existing SigLIP artifacts and results remain historical semantic-representation baselines and were not modified.
