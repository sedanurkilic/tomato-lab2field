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
