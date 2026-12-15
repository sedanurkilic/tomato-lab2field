# Current project handoff — 2026-12-11

The full historical checkpoint and roadmap remain in `docs/experiment_results/research_roadmap_checkpoint_2026-12-11.md`. Its section saying the corrected visual benchmark is unstarted is now historical and superseded by this handoff and `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md`.

## Corrected PV visual benchmark — complete

All six candidates used the frozen common A2-style mapper, 100-epoch maximum, patience 10 and validation-only selection. The validation-selected canonical representation is **DINOv2-L + DINOv3-L + CLIP-L**, each block independently L2-normalized and concatenated: `artifacts/pv_visual_foundation_benchmark_v2/features/dinov2_l_dinov3_l_clip_l_canonical.pt`, float32 `[8096,2816]`, SHA256 `e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428`. Validation macro-F1 mean ± sample SD is `0.994618 ± 0.000319`, compared with corrected DINOv2-B `0.987872 ± 0.001004` and best single DINOv3-L `0.991895 ± 0.000881`. All 18 runs early-stopped before 100 epochs. The larger fusion mapper has 723,206 trainable parameters versus 264,454 for DINOv3-L. Its +0.002724 gain over the best single did not meet the predeclared +0.005 capacity-control trigger; no duplicate-feature control ran and the gain cannot be attributed uniquely to complementary features.

Validation-selection lock `docs/experiment_results/pv_visual_foundation_benchmark_v2/validation_selection_lock.json` SHA256 `acfdffb5c424d643b8c39f225cb95506d3b759c5fe42d8672821d8567e502915` preceded descriptive PV test. The historical 0.920118 linear probe was excluded. Full seed results, preprocessing, hashes, class findings, confusion matrices, CKA and test metrics: `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md` and `machine_summary.json`. No PlantDoc was used for this benchmark.

## Next research stage

Analyze PV visual and semantic errors, disagreements and difficult disease pairs to decide whether the independently frozen V3 morphology pilot is justified. Do not use PlantDoc for model or prompt tuning. The pilot `docs/experiment_results/pv_morphology_v3_pilot_v1/` remains recorded as 0 attempted / 0 generated / 300 pending; generation requires a future explicit execution request and its independent blinded grounding audit precedes classification analysis. Freeze visual and semantic choices before any new shared-latent teacher. Only after PV-only teacher selection is locked consider a single post-hoc exploratory field evaluation against its visual-only control. Distillation comes last, only if meaningful teacher field benefit is shown.

## Guardrails

PlantDoc has historical exposure and is not untouched; no significance claim from three seeds. Do not silently substitute models, casually regenerate frozen descriptions, overwrite negative results, or discard hashes/exclusions. Agents must not stage, commit or push; the user handles Git manually. Model and feature artifacts are Git-ignored and need independent backup decisions.


### 2026-12-11 — PV visual representation audit and decision

Outcome **A**: retain the selected frozen DINOv2-L + DINOv3-L + CLIP-L representation and stop visual architecture expansion for now. On the matched 1,219 PV validation images, fusion made 5/5/6 errors for seeds 42/0/1, with five recurring images and six unique images overall. Against corrected DINOv2-B it fixed 9/10/10 errors and regressed on 2/1/3. Directed remaining errors include Early→Septoria, Early→Late, Early→Mosaic, Septoria→Bacterial, and Late→Early, plus one seed-1 Late→Bacterial. The small, repeatedly examined sample does not establish local, spatial, texture or background causation. Four error images were inspected qualitatively; details and limitations are recorded in the audit.

The old DINOv2-B CLS/GAP, single-query and multi-agent comparisons are closed to routine repetition. Kernel guidance was deferred; RAW/leaf isolation and foreground/background reliance were planned but no completed comparison was found in the reviewed records, so those questions remain unresolved. Old B-only patch/attention artifacts cannot directly diagnose the three-backbone global fusion. No claim of lesion localization, causal explanation, predictive complementarity from CKA, or field robustness follows. No matched capacity control was run in the frozen benchmark, and this remains a limitation. Historical PlantDoc aggregates were consulted only to reconstruct history; they did not drive the decision.

Next: perform the PV-only, source-ID-aligned visual/semantic disagreement and information-gap analysis using frozen predictions and descriptions, then decide whether the already-frozen V3 pilot is justified. No prompt change or text generation is authorized by this audit. See `docs/experiment_results/pv_visual_representation_audit_v1/` for the historical matrix, error audit, decision, input hashes, and machine-readable IDs. No training, GPT calls, semantic changes, distillation, PlantDoc evaluation, staging, commit, or push occurred.


### 2026-12-11 — PV visual–semantic information-gap audit

Decision **S2**: the unchanged, already-frozen 300-image PV-only morphology V3 pilot is justified as a grounded information-quality test, subject to separate authorization; it was not executed. The selected three-backbone and existing B2 V2/GTE predictions align to 1,219 validation IDs. For seeds 42/0/1, both-correct counts are 806/802/796; visual-correct/semantic-wrong 408/412/417; visual-wrong/semantic-correct 2/2/3; both-wrong 3/3/3. Seven rescue image-seed observations involve three distinct images; only six unique visual-error images exist. Near-ceiling PV cannot reliably establish complementarity, and absence of many rescues is not evidence semantics is useless.

Original V2 responses show potentially relevant count, size, location and center/border cues on individual errors, including structured wording omitted from some summaries; neither causal utility nor visual grounding was established. Exploratory lexical markers on the enriched pilot cohort are unvalidated, can be negated or unrelated, and do not measure morphology prevalence or true information loss. Count and size remain justified for testing; distribution, organization and boundary are weakly justified; mottling scale cannot be assessed from so few errors. No prompt changes, PlantDoc-based selection, GPT calls, training or distillation. The blinded grounding audit must precede frozen pilot comparisons. See `docs/experiment_results/pv_visual_semantic_information_gap_v1/`.


### 2026-12-14 — Frozen PV morphology V3 pilot preflight blocked

The frozen prompt SHA256 `f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84`, cohort SHA256 `90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c`, and schema SHA256 `94228b58665afec808b67755aa31dbd6866d98d3d9657e730b1072197734d8dc` match the frozen protocol. Verified 300 unique matched PV validation image IDs, 50 per class, exact source class/path mappings, and all 300 image SHA256 values; no PlantDoc rows. Model remains `gpt-4.1-mini-2025-04-14`, temperature 0, store false.

**Blocked before generation:** `OPENAI_API_KEY` was unavailable in the executing process. This task made zero attempts or GPT calls; 300 remain pending and no validity or exclusion outcomes exist. Grounding, V2–V3 coverage, probe and canonicalization comparisons were not performed. No V3-A/B/C decision or full-PV authorization is supported. Next: configure the required variable in the process environment and rerun preflight, then execute the unchanged frozen pilot; the independent blinded grounding audit must precede downstream evaluation. No PlantDoc use, model or prompt changes, teacher training, distillation, staging, commit or push.


### 2026-12-15 — Representation inventory and continuation checkpoint

Recomputed SHA256 for the existing PV DINOv2-B, DINOv2-L, DINOv3-L, CLIP-L, canonical three-backbone fusion and GTE tensors, plus historical PlantDoc GTE; all seven match frozen records. See `docs/experiment_results/project_checkpoint_2026-12-15/artifact_inventory.json` and its README for paths, model revisions, recorded shapes, scores, limitations, scientific history and continuation. These files are gitignored under `artifacts/`; a hash inventory is not a backup and no independent copy has been verified. Keep source IDs, metadata, checkpoints and locks with any eventual verified backup.

The selected three-backbone visual PV validation Macro-F1 was 0.994618 ± 0.000319; existing GTE semantic B2 validation was 0.613883 ± 0.006898. Their protocols differ; field results for the selected visual representation are unavailable. V3 generation remains blocked in the last recorded execution, with 0/300 attempted; independently blinded grounding remains required before comparisons. No generation, training, stage, commit, push or Git identity change in this checkpoint.
