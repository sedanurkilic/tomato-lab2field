# Project checkpoint — 2026-12-15

## Objective and current state

The project studies whether image-specific, visible morphology can complement frozen visual representations for tomato leaf disease classification and lab-to-field transfer. Any eventual image-only distillation is deferred until the multimodal teacher is scientifically credible. PV six-class matched semantic cohort: train 5,670; validation 1,219; test 1,207; total 8,096. PlantDoc has historical exposure and is exploratory, not an untouched confirmatory benchmark.

## Frozen representations and measurements

All metrics below are Macro-F1; seeds 42, 0, 1 and sample SD unless noted. PV test is descriptive after validation selection. Linear GTE text-probe and B2 use different classifiers and must not be directly treated as the same protocol.

| Representation / evaluation | PV validation | PV descriptive test | Historical PlantDoc matched-599 |
|---|---:|---:|---:|
| DINOv2-B visual, corrected common mapper | 0.987872 ± 0.001004 | 0.994737 ± 0.002441 | Not measured under this exact mapper |
| DINOv2-L visual | 0.991833 ± 0.000150 | 0.997554 ± 0.000614 | Not evaluated |
| DINOv3-L visual | 0.991895 ± 0.000881 | 0.997941 ± 0.000751 | Not evaluated |
| CLIP-L visual | 0.988213 ± 0.000867 | 0.986366 ± 0.002195 | Not evaluated |
| DINOv2-L + CLIP-L visual | 0.991758 ± 0.000407 | 0.994844 ± 0.002247 | Not evaluated |
| **Selected DINOv2-L + DINOv3-L + CLIP-L visual** | **0.994618 ± 0.000319** | **0.997353 ± 0.000017** | **Not evaluated** |
| GTE V2 summary, linear semantic benchmark | 0.5133 ± 0.0117 | 0.5332 ± 0.0157 | Not measured under this exact probe |
| GTE V2 summary, B2 semantic shared-latent classifier | 0.613883 ± 0.006898 | 0.592581 ± 0.006587 | 0.381369 ± 0.017244 |
| Historical DINOv2-B A2 visual control | 0.986480 ± 0.001562 | 0.993159 ± 0.002229 | 0.264311 ± 0.005019 |
| Historical DINOv2-B/GTE joint teacher | 0.987462 ± 0.002281 | 0.994469 ± 0.002295 | 0.326337 ± 0.020717 |

The selected visual representation is a frozen, independently L2-normalized concatenation, with a trained common 256D mapper; it was selected by PV validation. Its higher input dimension and mapper capacity prevent isolating a complementary-feature effect. No claim of new-visual field robustness is established. The historical teacher's semantic head scored 0.391976 ± 0.003992 on the same PlantDoc subset; its joint output was lower. Three seeds do not establish statistical significance.

Source reports: `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md`, `docs/experiment_results/pv_text_encoder_benchmark_v1/summary.md`, `docs/experiment_results/pv_shared_latent_teacher_v1/summary.md`, and `docs/experiment_results/plantdoc_shared_latent_frozen_v1/summary.md`.

## Decisions and preserved negative evidence

DINO-B CLS/GAP, single-query and multi-agent spatial comparisons are closed to routine repetition; kernel-guided and foreground/background studies were planned but no completed result was located. Old pooled DINO/SigLIP fusion did not improve the field comparison, and controls qualified its PV gain. GTE was selected on PV validation. Token cross-attention yielded lower validation performance than the visual-only and shuffled controls. Shared-latent mapping gave a small PV gain and a positive but post-hoc exploratory field difference versus its older A2 visual control. Keep these as historical evidence, not claims about the selected three-backbone visual representation.

The visual error audit chose to stop visual architecture expansion. The subsequent PV visual–semantic audit found visual-wrong/semantic-correct counts 2/2/3 on 1,219 validation IDs for seeds 42/0/1, only three unique images; it chose the unchanged V3 pilot as an information-quality test, not evidence of field benefit.

## Frozen V3 pilot and continuation

The PV-only V3 pilot remains ungenerated: 0 attempted, 300 pending at the latest recorded attempt. Prompt SHA256 `f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84`; cohort SHA256 `90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c`. Use `gpt-4.1-mini-2025-04-14`, temperature 0, store false, and the exact existing frozen schema, cohort and retry policy. A protocol-compatible, journaled runner must be prepared and tested before generation if not already available. Once credentials are available in the executing process, rerun all preflight checks; generation is authorized by the prior user instruction but must not run when the key is absent. Independent blinded grounding must be completed before classification comparison, as specified in the frozen protocol. No PlantDoc tuning, no full-PV V3 generation without separate authorization, no prompt changes after results, no teacher v2 yet, no distillation.

## Storage and backup status

`artifact_inventory.json` records seven existing PV/historical PD tensors with model revisions, recorded shapes and freshly recomputed SHA256 values. Their shapes rely on earlier verification; this checkpoint rehashed the exact bytes without reloading tensors. All seven paths are under gitignored `artifacts/` and are **not backed up merely because this document or its hashes are committed**. No independent copy or remote artifact backup was verified. Preserve the source-ID manifests, metadata, validation locks, predictions and selected checkpoints alongside tensors. An independent, access-controlled backup should copy the actual artifacts and related mapping/checkpoint files and then recompute hashes at the destination; storage destination and method remain to be agreed.

As last locally observed, HEAD and the locally cached `origin/main` point to `b3a902b`; this is not a live remote check. There are modified and untracked benchmark, audit, log and handoff files; inspect their actual contents before any Git operations. There is also a separate untracked root entry `V3`; its contents and suitability for tracking were not reviewed. Avoid blanket staging. The project user's Git account controls authorship; no changes to Git identity, authorship or contributor metadata were made in this checkpoint, and no staging, commit or push was performed.
