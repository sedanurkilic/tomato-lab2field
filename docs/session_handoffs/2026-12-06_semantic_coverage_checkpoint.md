# Frozen V2 semantic coverage — session handoff

Checkpoint: 2026-12-06. This handoff records an offline replay of the durable journal and the state of the working tree; it is not a claim that any listed work has been committed.

## Research question and frozen direction

“Can image-specific semantic morphology provide complementary information to frozen visual representations and improve laboratory-to-field robustness in tomato leaf disease classification?”

PlantVillage image → frozen DINOv2 visual representation + frozen V2 image-specific morphology description → SigLIP semantic embedding → visual + semantic fusion teacher → knowledge distillation → image-only student → PlantDoc external evaluation.

Fusion and distillation have **not** been run. PlantDoc is excluded from current semantic, fusion, and distillation development, including model, prompt, and hyperparameter selection. Historical PlantDoc baseline exposure exists and must be acknowledged when interpreting later external results. Do not open new prompt, ontology, model, fusion, or distillation research branches.

## Frozen semantic protocol

- Prompt: `data/pv_vlm_description_prompt_structured.txt`, SHA-256 `4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c`.
- Exact requested and observed snapshot: `gpt-4.1-mini-2025-04-14`; strict six-field structured JSON; selected field `overall_summary`.
- Validator: `scripts/run_pv_vlm_description_structured_pilot.py`, SHA-256 `c8f300c90f396bcbf8d3c4f4af37d2369363c94a2b68c7e9f35b768a1ffcc3ca`; combined maximum 150 words, existing schema and leakage checks. The validator's leakage dependency is also frozen in the manifest.
- Requests contain the frozen prompt, neutral production ID and cleaned image bytes; ground-truth labels and source paths are withheld. Descriptions concern visible morphology, not diagnosis. A validation pass is not independent verification of visual grounding.
- At most three new production attempts per unresolved image. Retry only after a completed exact-snapshot response fails the unchanged validator. No automatic retry for transport, server, incomplete or model-mismatch outcomes; no truncation or manual repair.
- The exact frozen manifest is `docs/experiment_results/pv_v2_full_semantic_coverage/generation_manifest.json`; its `protocol_sha256` is `a89d2f25e877eb3dbbaa765683d53faa93a06824ecdb4eb9529830e0672a4427`. Its runner hash is historical provenance, not the current runner identity.

## Replay checkpoint

PlantVillage has 8,132 primary images: train 5,692, validation 1,221, test 1,219. Of these, 205 historical valid descriptions are reused and 7,891 new production descriptions passed validation: **8,096/8,132 valid**, 36 unresolved.

| Split | Valid | Total | Unresolved |
|---|---:|---:|---:|
| Train | 5,670 | 5,692 | 22 |
| Validation | 1,219 | 1,221 | 2 |
| Test | 1,207 | 1,219 | 12 |
| Total | 8,096 | 8,132 | 36 |

Unresolved partition: ordinary 0; exhausted after three failed validations 33; connection-error unknown quarantine 1; manual-interruption unknown quarantine 1; HTTP 500 terminal nonretryable 1; unclassified blocked 0; pending validation 0. All 99 recorded attempts on the 33 exhausted records failed `over_150_words`. The journal contains 8,264 reservations.

**Authoritative exact IDs and reasons:** `docs/experiment_results/pv_v2_full_semantic_coverage/coverage_summary.json` contains the `exhausted_unresolved_ids`, `quarantined_unknown_ids`, `quarantined_manual_interruption_ids`, `terminal_nonretryable_ids`, `blocked_unknown_or_nonretryable_ids`, and `persisted_response_pending_validation_ids` arrays. Match each source ID to the queue and production ID in `generation_manifest.json`, and to its exact attempt, validation error, quarantine or terminal event in `attempts.jsonl` in the same directory. Journal replay is required to verify these records and their provenance; the summary alone is not a substitute for the attempt history.

The connection-error quarantine (`pv_v2_prod_00497`) has an unknown remote outcome after `APIConnectionError` with null HTTP status. The explicit `InternalServerError`/HTTP 500 terminal record (`pv_v2_prod_01465`) is a distinct nonretryable category. The manual Ctrl+C interruption (`pv_v2_prod_01963`) left a reservation without a response, validation or transport event, so its remote outcome is unknown. All three remain unresolved; none was silently retried. Do not reclassify or resend them without an explicit reviewed decision.

`first_request_eligible = None`: semantic generation is **operationally complete under the frozen retry/error policy**, while literal semantic coverage is **not complete**. Do not assume unresolvedness is missing at random. The apparent `None` traversal bug was a comparison of an older 5,976-unresolved checkpoint with a journal that had continued to near-completion; current replay shows zero ordinary request-eligible unresolved records.

## Scientific interpretation and next session

Protocol-compliant generation for 8,096 images establishes available semantic text coverage, not improved classification, verified visual grounding, complementarity or field robustness. No full-coverage claim is justified.

**First task:** do not rerun semantic production. Verify and finalize a matched 8,096-image semantic dataset and exact exclusion accounting, including all 36 unresolved source IDs, their categories, split/class distributions, and the implications for matched comparisons. Preserve identities, source hashes and fixed split membership; do not assume missingness is random. Historical reused-valid source references and hashes are in the generation manifest; production-valid outputs and validation events are in the journal. Verify exact text/vector/DINO metadata alignment and actual visual-cache integrity before training.

Then encode valid `overall_summary` texts using frozen `google/siglip-base-patch16-224` and `scripts/siglip_text_encoding.py` with the existing lossless chunking and normalization method `lossless_token_chunks_l2_each_equal_mean_final_l2_v1`. Do not truncate descriptions.

After encoding, run the planned controlled source-only comparison, using the existing PV split protocol and seeds `[42, 0, 1]`: A. DINOv2 CLS-only, B. SigLIP semantic-only, C. DINOv2 CLS + SigLIP fusion teacher. Use PV validation Macro-F1 for checkpoint selection, with PV test evaluated after selection under the established protocol. Ensure comparisons use exactly matched eligible image IDs and record any necessary subset limitations. No PlantDoc results may guide model or hyperparameter selection.

Planned fusion architecture, not yet run: DINO CLS 768 → Linear 256 → LayerNorm → GELU; SigLIP text 768 → Linear 256 → LayerNorm → GELU; concatenate 512 → Linear 256 → GELU → Dropout → Linear 6. Both encoders remain frozen. Distillation starts only if the controlled fusion result provides sufficient evidence of complementary semantic information; otherwise inspect semantic redundancy/alignment on the source side.

## Reproducibility and working-tree state

Offline replay on this checkpoint: 24,791 journal events, 8,264 reservations; all observed response model versions matched the requested snapshot. Journal SHA-256 `a6c7fb293ddb521afc17df4612a9d8f5387fd54f3d17967ac895f2196ee2c368`; manifest file SHA-256 `cbb5f3b137e3ec37382e4b014f35fd373d319aab584084dac120455a560c19be`; coverage summary SHA-256 `6308e72c3d443762b2f6d84a837913a1da731359ccdffad79b081f3a3184efe5`. These identify the checkpoint; verify again before further work. The exact source snapshots and content-addressed execution provenance referenced by reservations are in the `execution_provenance/` directory. `requirements.txt` pins `Pillow==11.1.0`; ensure the active environment matches the pinned runtime before any future execution. Existing source/CLS cache paths and teacher gate are documented in `research_log.md` and `scripts/train_dino_v2_siglip_fusion_teacher.py`.

The relevant local changes are **not staged or committed**. At handoff creation `git status --short --untracked-files=all` showed:

```text
 M research_log.md
?? docs/experiment_results/dino_v2_siglip_fusion_teacher/summary.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/attempts.jsonl
?? docs/experiment_results/pv_v2_full_semantic_coverage/coverage_summary.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/generation_manifest.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/0f1b1de56931e963616154312cada84e017a95be6e66daed9fa208c18533119e.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/6482397763f26109195f6ad634ce46cd91d0de91006ff75351368cb411ffb95a.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/9ad1489d4542cdcc758553ec99d06d0a09243b0f1b3b57c24c15a038b237c46f.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/b8e99c7359714d233ce863ff1e3442406eb0325fdc4dab6baf9af62e7d5acd12.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/d5d7534cfc2cdd7a20fd3023205be7b4c3235a9d0f0eeeb44975663b929b7e78.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/df03fec0631e9ca4708b91ae690e00f55426a56d4341a734560f525d6fdb7a6a.json
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/source_snapshots/36376349a28674f9eec71b0d45e7e2ecc76b896bc318323294ae17a78891fc59.py
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/source_snapshots/8aca99fed569c78976059eca2f87e3b65df67d789133f8d3d83fad73b0c213ca.py
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/source_snapshots/a2e41bdf1958a00f1e7f9a0a45c284967f17d4f5110e90a133cc910b5db57c2f.py
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/source_snapshots/acb1c1274069781e62c1663dd53104405dbb37ce1b98c59e168e05ebf33d2c33.py
?? docs/experiment_results/pv_v2_full_semantic_coverage/execution_provenance/source_snapshots/f2ddd245bfab5d61ecc6cd63c97095b1198916e0924166e6cd1cef0a1cde74f7.py
?? docs/experiment_results/pv_vlm_expanded_ontology_v1/expanded_ontology_v1_diagnostic.json
?? scripts/analyze_expanded_morphology_ontology_v1.py
?? scripts/run_pv_v2_full_semantic_coverage.py
?? scripts/train_dino_v2_siglip_fusion_teacher.py
?? tests/test_pv_v2_full_semantic_coverage.py
?? docs/session_handoffs/2026-12-06_semantic_coverage_checkpoint.md
```

No separate current Engineer audit file was found in the working tree during this handoff; do not infer its contents. Relevant local tests: `python -m unittest discover -s tests -p 'test_pv_v2_full_semantic_coverage.py'` (44 passed at this checkpoint). A read-only replay/diagnostic is `python -B scripts/run_pv_v2_full_semantic_coverage.py --diagnose-pre-provenance`; do not use `--execute` for review.

## 2026-12-07 addendum — matched cohort materialized

The next scientific task above has been carried through to a matched PV cohort: `docs/experiment_results/pv_v2_matched_semantic_dataset/{matched_records.jsonl,excluded_records.jsonl,summary.json}`. The matched and excluded files have SHA-256 `58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d` and `9449f9b7c487d76a765f0fa058ff377af76b446c6d17007c31f2d52b0edaa357`, respectively. Offline manifest reconstruction and journal replay found 8,096 included (205 historical, 7,891 production) and 36 excluded, exactly partitioning the 8,132 PV manifest IDs, with frozen split/class and DINO metadata row alignment. See the new research-log entry and summary for category and split/class distributions. Missingness is not assumed random; actual DINO tensor integrity remains to be checked.

Use the same 8,096 IDs for all three later DINO-only, SigLIP-only and fusion comparisons. Record the requested DINO-only sensitivity comparison between the full PV test set and matched test subset; interpret any fusion gain with capacity controls. No training has been done.

The prepared offline extraction script is `scripts/extract_matched_v2_siglip.py`, pinned to `google/siglip-base-patch16-224` revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` and the established lossless helper. The project `.venv` lacks torch, transformers, numpy and sentencepiece; system Python has torch and SigLIP imports but lacks sentencepiece, and its offline tokenizer load fails. No model smoke test or embedding extraction has run. See the research log for the minimal environment repair to evaluate, then verify offline model loading and smoke-test before deciding on full extraction. No semantic production, PlantDoc use, fusion training, staging, commit or push was performed in this task.

## 2026-12-07 addendum — frozen SigLIP extraction complete

The earlier environment block above is superseded: project `.venv` imports the required dependencies, and the pinned model/tokenizer load offline. Full frozen SigLIP extraction completed for the matched 8,096 IDs. Local tensor: `artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt`, SHA-256 `36729f33302de7267e3cf2cf7a2fc21df2ebc99d6c250f9eca6127d5fa59e2c2`; metadata sidecar: the same path with `.json` appended. Independent result summary: `docs/experiment_results/pv_v2_matched_semantic_dataset/siglip_extraction_summary.json`. Shape 8,096 × 768 float32, CPU; 8,012 one-chunk and 84 two-chunk texts, no discarded content tokens. Saved vectors were finite, nonzero and unit norm within tolerance; fixed rows 0–2 reproduced bitwise. Exact matched ID, split, class, class index and PV DINO metadata row alignment passed. See the research log for environment and verification details.

Semantic embeddings are ready as inputs to the matched source-only A/B/C design, but **do not start training until actual visual-cache tensor integrity and encoder provenance are verified**. Use the same matched IDs for all arms, retain the DINO-only full-versus-matched PV test sensitivity check, and account for fusion-head capacity. No PlantDoc or semantic production was used and no training was performed during extraction.

## 2026-12-07 addendum — DINO CLS audit

The source-only audit is `PASS WITH CONCERNS`: `docs/experiment_results/pv_v2_matched_semantic_dataset/dino_cls_verification_summary.json`. `artifacts/dinov2_raw/cls_features.pt` is float32 `[8735,768]`, SHA-256 `fa7ba3b58b147b115922681619759d5774dc135e0da7cc8d37dc546ab7c9865f`; metadata has 8,735 rows. All 8,132 PV rows are finite and nonzero; 8,096 matched IDs align exactly with semantic order and unique PV metadata indices and splits/classes, excluding all 36 unresolved IDs. The A and C visual selection is the CLS tensor indexed by the ordered `dino_metadata_row_index` field in `matched_records.jsonl`; ordered-index SHA-256 `755dcef50ec09cbaf4a54beb28301b81b66a15356acbaf721c0ee4c321905b08`. Eight duplicate feature pairs each match a duplicated manifest image hash within one split/class. Target feature values were not inspected.

Historical records call the encoder frozen DINOv2 ViT-B/14, but the original feature-extraction code, checkpoint/source and revision, preprocessing, resolution, normalization, and cryptographic tensor-row-to-image binding are not available in the inspected project. Current file hashes do not prove origin. Before A/B/C training, resolve or explicitly accept those provenance limitations; do not assert that the cache's exact encoder or per-image provenance has been independently verified. No training was performed.

## 2026-12-07 addendum — canonical PV DINO CLS replacement

The historical cache provenance concern is addressed for future work by a newly extracted PV-only canonical cache. Model `facebook/dinov2-base`, pinned revision `f9e44c814b77203eaa57a6bdbbd535f21ede1415`, pretrained weights SHA-256 `d73036b56966966d07975d696bde331762f37297e2f095de8cea0040c3aa0841`. RGB; bicubic resize shortest edge 256; center crop 224; scale 1/255; ImageNet mean `[0.485,0.456,0.406]`, std `[0.229,0.224,0.225]`; no EXIF transpose or augmentation. CLS is last-hidden-state token 0. See `docs/experiment_results/dinov2_pv_canonical/summary.json` for complete processor/runtime details.

`artifacts/dinov2_pv_canonical/pv_cls_features.pt` is `[8132,768]` float32, SHA-256 `0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8`; its metadata sidecar is `artifacts/dinov2_pv_canonical/pv_cls_metadata.json`. Every PV image's bytes were checked against the frozen manifest; rows, paths, hashes, split/class/index and extraction provenance are recorded. All values are finite, rows nonzero, IDs and indices unique, and all 8,096 matched semantic IDs map one-to-one. The fixed first eight rows reproduced bitwise in a separate MPS process; cross-hardware bitwise reproducibility is not guaranteed. Historical-cache comparison is PV-only and descriptive: mean cosine 0.9999146, no exact rows; the old cache's provenance remains unresolved.

Use this new cache and its ordered `matched_row_indices` for the future A and C arms; B uses the unchanged matched semantic cache. Preserve the fixed splits, matched IDs, capacity controls, and the full-versus-matched PV test sensitivity check. No A/B/C training, PlantDoc use, or semantic change was performed.

## 2026-12-07 addendum — matched PV A/B/C experiment

Completed the source-only matched comparison, with frozen config and results in `docs/experiment_results/pv_matched_abc_v1/` and checkpoints in `artifacts/pv_matched_abc_v1/`. Same 5,670/1,219/1,207 matched PV train/validation/test IDs for all arms; seeds `[42,0,1]`; selection by PV validation macro-F1. A/B are linear 4,614-parameter heads; C is the specified fusion head, dropout 0.1, 527,622 parameters. The previously unspecified optimizer budget was fixed before training to existing DINO-probe AdamW 0.001, weight decay 0.0001, batch 256, max 50, patience 5. No PlantDoc was used.

Matched PV test macro-F1 mean ± sample SD: A `0.9798 ± 0.0052`, B `0.4357 ± 0.0059`, C `0.9941 ± 0.0045`; C > A for all seeds. All B runs reached epoch 50, so B convergence is unverified. Visual full versus matched PV test macro-F1 differs by only +0.00033 on average. Nine saved predictions/checkpoints were independently replayed. Results are suggestive of semantic utility but capacity and normalization confound complementarity; no field-robustness claim or significance claim is justified, and distillation should wait for appropriate controls. Paper tables and figures plus their generation/caption/limitation metadata are in `paper_assets/`; see the latest research-log entry for per-class and sensitivity details.

## 2026-12-07 addendum — nonlinear and shuffled-semantic controls

The matched PV D/E/F controls are complete in `docs/experiment_results/pv_matched_controls_v1/`, with selected checkpoints in `artifacts/pv_matched_controls_v1/`. The same split, features, seeds, optimizer and validation-selection protocol were used. F preserves each split's semantic multiset with a separately seeded within-split derangement, no fixed points; exact mappings and replay verification are recorded. A–F tables and control figures are in `docs/experiment_results/pv_matched_abc_v1/paper_assets/`.

Mean ± sample SD PV test macro-F1: C aligned `0.9941 ± 0.0045`; D nonlinear DINO `0.9903 ± 0.0022`; E nonlinear semantic `0.5630 ± 0.0173`; F shuffled fusion `0.9895 ± 0.0036`. C−D by seeds 42/0/1: `+0.00525/+0.00759/−0.00124`; C−F `+0.01174/+0.00239/−0.00026`. D/E have 264,710 parameters, C/F 527,622, so D is not an exact parameter match. Bacterial-spot recall favors C over both D and F for all seeds; other class behavior is mixed. The controls show that nonlinear visual capacity closes much of the original gap; alignment evidence is suggestive but not sufficiently stable to isolate complementarity or support distillation yet. No PlantDoc use, semantic changes, or distillation occurred. Details and limitations are in the latest research-log entry and `combined_summary.json`.

## 2026-12-07 addendum — exact-architecture controls and decision

H duplicated DINO and G zero semantic have been run with the exact C `Fusion` class, 527,622 trainable parameters each, fixed PV cohort/splits/seeds and original optimizer, stopping and validation-selection protocol. Full output: `docs/experiment_results/pv_matched_exact_controls_v1/`; checkpoints: `artifacts/pv_matched_exact_controls_v1/`. G's semantic input projection weights cannot affect its output for zero inputs despite being counted as trainable. H/G checkpoints and predictions replay exactly. No PlantDoc or distillation was used.

Matched PV test macro-F1 mean ± sample SD: C aligned `0.9941 ± 0.0045`, H duplicated DINO `0.9942 ± 0.0032`, G zero semantic `0.9957 ± 0.0007`, F shuffled semantic `0.9895 ± 0.0036`. Paired C−H for seeds 42/0/1 `+0.001453/−0.000275/−0.001491`; C−G `+0.002040/−0.000891/−0.006014`; C−F `+0.011739/+0.002389/−0.000260`. Bacterial recall is nonnegative against all controls in all seeds but often tied against H/G; no class strictly improves over every control in every seed. Evidence is insufficient to establish consistent semantic complementarity or justify distillation under the agreed decision rule. The earlier suggestion of possible complementarity is superseded by these controls. No claim about field robustness or statistical significance is justified. Exact-capacity tables and figures plus caption and limitation metadata are in `docs/experiment_results/pv_matched_abc_v1/paper_assets/`.

## 2026-12-07 addendum — PlantDoc external evaluation preflight, blocked before semantics

User explicitly authorized frozen, evaluation-only PlantDoc testing with no tuning/retraining/distillation. The 603-image supported cohort is frozen and image hashes verified: `docs/experiment_results/plantdoc_external_frozen_v1/cohort.jsonl`, SHA-256 `edc62b79ba33714baeb4534c459f857b38352a2191200cea22eb50c2d700b4bc`; class distribution and frozen selected checkpoints in `frozen_config.json`. Pinned canonical DINO CLS extraction completed with identical processor config: `artifacts/plantdoc_external_frozen_v1/dino_cls.pt` SHA-256 `12dc720549a03a98cdf9cfd8cdda3db3b5a5a575b8874155ca3ef0109a91edf7`, shape `[603,768]`, finite/nonzero, cohort order exact. No classification metrics have been computed.

Semantic generation is **not started**: no `OPENAI_API_KEY` in the active process, 0 reservations, 0 valid and 603 unattempted. The semantic generation manifest and empty journal are in the result directory. User was asked to make the key available securely in `/private/tmp/plantdoc_openai.env`, without pasting it in chat. Snapshot access remains unverified. The prepared generator, coverage/encoder and evaluation scripts have not been tested end-to-end against real target data; review, validate, and follow the frozen failure/retry policy before using them. PlantDoc images have variable dimensions; use the existing cleaned-image helper and do not silently apply the PV-specific 256×256 assertion. Final metrics, matched denominator, papers and distillation decision remain unavailable. Prior PlantDoc visual-baseline/domain-shift exposure must be disclosed. Do not tune, retrain, alter the frozen methods, or use pending target results for selection.

### Credential follow-up

User said `/private/tmp/plantdoc_openai.env` was ready, but its key assignment was verified empty without printing the value. The user was asked to populate it; no API request or target metric followed. An asset-generator smoke used synthetic data only; the real external generation/encoding/evaluation path remains untested end-to-end. Continue only after the key is configured and the frozen snapshot is verified, with no automatic retries for unknown outcomes.

## 2026-12-07 addendum — frozen PlantDoc external evaluation completed

The previous credential block is superseded. Frozen external evaluation completed without tuning, retraining or distillation: 603 supported PlantDoc images, 599 validated semantic records and four exhausted validation exclusions (two bacterial spot, two late blight). Journal and exact exclusion reasons: `docs/experiment_results/plantdoc_external_frozen_v1/semantic_verification.json`; 599 × 768 semantic tensor SHA-256 `63a811553ec151d0766e88aace442467bfdd1edb45c9854b80e4eab6a1970180`. Exact snapshot responses and no-truncation checks passed; 18 selected-checkpoint prediction sets replayed exactly. Full results/config/predictions and paper assets are in that result directory.

Matched PV / matched PlantDoc macro-F1 / PV→PlantDoc gap (mean): A `0.9798 / 0.2850 / 0.6947`; B `0.4357 / 0.2986 / 0.1371`; C `0.9941 / 0.2720 / 0.7222`; H `0.9942 / 0.2651 / 0.7291`; G `0.9957 / 0.2610 / 0.7347`; F `0.9895 / 0.2623 / 0.7272`. C−A target by seeds 42/0/1 `−0.02675/−0.03341/+0.02097`; C exceeds H/G/F on target in all three seeds, but does not beat A on average and has a larger, not reduced, gap. The primary robustness criterion is not met; do not recommend distillation on this result. Capacity-control differences are suggestive, not causal proof or a grounding audit. A full-vs-matched target sensitivity difference is +0.00033 mean. No significance claim; missingness may be nonrandom. PlantDoc was historically exposed in earlier visual baselines/domain-shift diagnostics, but not used to tune the current semantic/fusion/control methods. See latest research-log entry for class-level findings and limitations.

## 2026-12-07 addendum — final frozen thesis evidence

The primary experimental phase is complete and frozen. `docs/experiment_results/final_thesis_evidence_v1/` contains the generated eight tables, nine PNG/SVG figure pairs, scientific summary, machine-readable final summary and per-asset source/config/caption/limitation manifest. Generator: `scripts/build_final_thesis_package.py`. The PlantDoc `result_summary.json` points to this package. No retraining, tuning, architectural or prompt change, new target evaluation or distillation occurred in the packaging task.

Final primary conclusion: aligned DINOv2 + image-specific morphology fusion did **not** improve overall PV→PlantDoc robustness versus DINO-only: A target macro-F1 `0.2850 ± 0.0160`, C `0.2720 ± 0.0143`; A gap `0.6947 ± 0.0212`, C `0.7222 ± 0.0187`. B target `0.2986 ± 0.0034` has a smaller gap but a much lower PV starting score, so the gap is not proof of superior robustness. C beats H/G/F on target for each seed but not A overall; early-blight recall improves and septoria/leaf-mold recall decline. Three seeds share the target set and establish no significance. PlantDoc had historical exposure through prior visual baselines/domain-shift diagnostics, not current semantic/fusion tuning. Exclusions may be nonrandom and generated descriptions lack independent grounding verification. Do not pursue distillation on the current evidence.

### 2026-12-08 — PV text-encoder benchmark complete

The PV-only benchmark of frozen V2 descriptions selected `Alibaba-NLP/gte-base-en-v1.5` revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f` by mean validation macro-F1, before test evaluation. See `docs/experiment_results/pv_text_encoder_benchmark_v1/summary.md`, `validation_selection.json`, and the stored embeddings and predictions. Validation GTE 0.5133 ± 0.0117 vs SigLIP 0.4478 ± 0.0023; descriptive matched test GTE 0.5332 ± 0.0157 vs SigLIP 0.4357 ± 0.0059. All descriptions were retained without truncation, using each encoder's frozen native procedure. GTE is recommended for future token-level exploration, without claiming cross-modal or field-domain benefit. The previously frozen primary experiment and its negative overall field-robustness conclusion remain unchanged. PV test exposure in prior work and fixed 50-epoch limits constrain interpretation. No cross-attention, fusion, or distillation was trained in this benchmark.

### 2026-12-08 — Current closure / next-session entry point

Use `docs/session_handoffs/2026-12-08_session_closure.md` as the current consolidated handoff. It reconciles the 7 December user draft with the 8 December PV text-benchmark record, preserves the frozen negative external result and distinguishes the GTE validation selection from an untested, non-frozen post-hoc token-interaction proposal. First next step is a PV-only DINO/GTE token-shape and extraction audit; no training, model implementation, target-domain tuning or distillation is authorized by this closure. Key local embedding tensors are Git-ignored and need explicit preservation.
