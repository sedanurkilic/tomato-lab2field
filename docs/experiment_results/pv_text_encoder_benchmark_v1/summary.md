# Frozen morphology text encoder benchmark

This PV-only benchmark compares frozen representations of the same 8,096 existing V2 `overall_summary` descriptions (5,670 train, 1,219 validation, 1,207 test). It does not generate descriptions, train fusion or cross-attention, or evaluate an external dataset. The original field-domain result remains unchanged.

## Protocol and decision

Five frozen 768D encoders used the same 4,614-parameter linear classifier and the existing semantic-linear protocol: AdamW, learning rate 0.001, weight decay 0.0001, batch 256, maximum 50 epochs, patience 5, strict best validation macro-F1, seeds 42/0/1. Models were ranked by mean validation macro-F1, with a deterministic model-ID tie break. The immutable validation decision is `validation_selection.json` (SHA256 `8d8a7556473f9ff00baad702ce089b2ad7671837420d7c1dcc0d6dc7ec722bc8`); it was created and independently replay-verified before test metrics were evaluated. It selects `Alibaba-NLP/gte-base-en-v1.5` revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`. The winner was not changed after test evaluation.

| Encoder | Validation macro-F1 42 / 0 / 1 | Mean ± sample SD | Test macro-F1 42 / 0 / 1 | Mean ± sample SD |
|---|---|---|---|---|
| SigLIP | .4453 / .4497 / .4485 | .4478 ± .0023 | .4424 / .4337 / .4310 | .4357 ± .0059 |
| E5 | .4471 / .4470 / .4529 | .4490 ± .0034 | .4197 / .4329 / .4299 | .4275 ± .0069 |
| BGE | .4936 / .4913 / .4923 | .4924 ± .0012 | .5105 / .5097 / .5100 | .5101 ± .0004 |
| GTE | .5161 / .5005 / .5233 | .5133 ± .0117 | .5398 / .5153 / .5444 | .5332 ± .0157 |
| Sentence-T5 | .4034 / .4102 / .4085 | .4074 ± .0036 | .4046 / .4091 / .4119 | .4085 ± .0037 |

Validation ranking: GTE > BGE > E5 > SigLIP > Sentence-T5. GTE leads each seed; E5 and SigLIP reverse in seed 0. GTE exceeds SigLIP by 0.0655 validation and 0.0975 test macro-F1. The rerun SigLIP test mean matches the historical semantic-linear baseline (0.4357). These results measure class information accessible from these embeddings by this fixed probe, not improved field robustness.

On matched test, GTE's mean recall versus SigLIP increases by 17.95 percentage points for leaf mold, 14.29 for tomato mosaic virus, and 14.02 for early blight; late-blight recall is unchanged. Corresponding F1 increases are 12.53, 14.67, and 18.14 points. `per_class_comparison.csv` includes all classes and both splits.

## Extraction and audit

Pinned model revisions, pooling, prefix and source hashes are in `frozen_config.json`, `model_file_manifest.json`, `gte_code_manifest.json`, and the individual audit JSONs. E5 uses its recommended `query: ` prefix and attention-masked mean; BGE and GTE use their documented CLS representation; Sentence-T5 uses its complete official SentenceTransformers module pipeline; all final vectors are L2 normalized. SigLIP retains its prior lossless chunked extraction unchanged. GTE's pinned legacy remote-code revision is `40ced75c3017eb27626c9d4ea981bde21a2662f4`; reviewed local files and their hashes are recorded. Four new embedding tensors and their ID metadata are under `artifacts/pv_text_encoder_benchmark_v1/`; SigLIP remains at `artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt`.

| Encoder | context limit | maximum untruncated tokens | would exceed limit | actually truncated |
|---|---:|---:|---:|---:|
| SigLIP | 64 | 76 | 84 | 0 (lossless chunks) |
| E5 | 512 | 84 | 0 | 0 |
| BGE | 512 | 82 | 0 | 0 |
| GTE | 8192 | 82 | 0 | 0 |
| Sentence-T5 | 256 | 91 | 0 | 0 |

The new encoders operate on whole descriptions, whereas 84 SigLIP texts use multiple chunks; this native-procedure difference is relevant to interpretation. All new tensors are finite, nonzero, unit normalized, and aligned to the same IDs; `embedding_verification.json` records hashes and alignment. All 30 prediction files were independently checked against frozen cohort IDs/labels and their saved metrics and confusion matrices were recomputed (`prediction_verification.json`). Validation and test CSVs contain mean and sample SD for macro-F1, balanced accuracy and accuracy; full seed/per-class metrics and predictions are saved alongside them. `scripts/summarize_pv_text_encoder_benchmark.py` regenerates the summary tables.

The full PV test set had been examined in earlier project work, so its present results are descriptive rather than an entirely untouched independent holdout. Most probes reached the 50-epoch budget (14 of 15); this was fixed beforehand and kept identical, but may limit the ranking under other budgets. Three seeds share the same cohort and do not justify statistical-significance claims. The frozen texts may contain description errors. The comparison does not establish causal model superiority outside this dataset or protocol.

For future exploration, recommend the GTE family: it is the validation winner and exposes token-level hidden states, but a sentence-level probe does not establish that those states improve a cross-modal model. No cross-attention or new fusion was implemented. Reproduction uses the pinned snapshots and project scripts; SentenceTransformers 5.1.2 was installed separately for extraction under `/private/tmp/pv_text_benchmark_deps` with no changes to the existing SigLIP artifacts. Source snapshots record the exact extraction script versions used. Model cards: https://huggingface.co/intfloat/e5-base-v2 ; https://huggingface.co/BAAI/bge-base-en-v1.5 ; https://huggingface.co/Alibaba-NLP/gte-base-en-v1.5 ; https://huggingface.co/sentence-transformers/sentence-t5-base .
