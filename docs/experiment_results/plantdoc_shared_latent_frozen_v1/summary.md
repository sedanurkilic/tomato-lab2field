# Frozen PlantDoc shared-latent field evaluation

**PASS WITH CONCERNS.** On the identical 599-image matched subset, T exceeds A2 and has a smaller PV-test-to-PlantDoc Macro-F1 gap in every seed. Mean field gain is +0.062026; mean gap reduction is +0.060716. PlantDoc has historical exposure in this project: this is a post-hoc exploratory field evaluation, not an untouched confirmatory benchmark. PlantDoc was not used to train or select the current A2/T checkpoints.

## Input and model integrity

- Frozen supported PlantDoc cohort: 603; 599 existing validated morphology summaries, four excluded after exhausted validation failures. A2 and T primary results use exactly the same 599 source IDs; A2 full-603 is sensitivity only. Exclusions need not be random.
- DINO `12dc720549a03a98cdf9cfd8cdda3db3b5a5a575b8874155ca3ef0109a91edf7`: `facebook/dinov2-base` revision `f9e44c814b77203eaa57a6bdbbd535f21ede1415`; frozen `[603,768]` CLS tensor and preprocessing verified against PV canonical settings.
- GTE `f0fb71ddcb21491a482a92faa8332bc036b5887cc8cb60f2d668addfe7432f75`: `Alibaba-NLP/gte-base-en-v1.5` revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`; `[599,768]` float32; exact prior `overall_summary`; final hidden-state CLS then row-wise L2 normalization; no prefix; no truncation, maximum 79 of 8192 tokens. Source IDs, text hashes, class mapping, finiteness and unit norms verified.
- PV validation-selected checkpoints and frozen model code were hash checked; no checkpoint reselection, retraining or tuning. Mapping CSVs preserve source IDs and the optional TS label-independent within-PlantDoc derangement.

## Primary matched results

| Seed | A2 PV F1 | A2 PD F1 | A2 gap | T PV F1 | T PD F1 | T gap | T−A2 PD | Gap reduction |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 42 | 0.990892 | 0.268445 | 0.722448 | 0.996261 | 0.345158 | 0.651103 | +0.076713 | +0.071345 |
| 0 | 0.993237 | 0.265762 | 0.727475 | 0.991882 | 0.304139 | 0.687743 | +0.038377 | +0.039732 |
| 1 | 0.995348 | 0.258726 | 0.736622 | 0.995263 | 0.329714 | 0.665549 | +0.070988 | +0.071073 |

PV is the corresponding historically exposed matched PV test score, not PV validation. Gap = PV test Macro-F1 − PlantDoc Macro-F1. Mean ± sample SD:
- A2 pv_macro_f1: 0.993159 ± 0.002229.
- A2 pd_macro_f1: 0.264311 ± 0.005019.
- A2 gap: 0.728848 ± 0.007186.
- A2 pd_balanced_accuracy: 0.334812 ± 0.005689.
- A2 pd_accuracy: 0.376183 ± 0.011116.
- T pv_macro_f1: 0.994469 ± 0.002295.
- T pd_macro_f1: 0.326337 ± 0.020717.
- T gap: 0.668132 ± 0.018456.
- T pd_balanced_accuracy: 0.384616 ± 0.015676.
- T pd_accuracy: 0.427379 ± 0.023669.
- T_minus_A2_pd: mean +0.062026 ± 0.020680 sample SD.
- gap_A2_minus_gap_T: mean +0.060716 ± 0.018174 sample SD.

## Per-seed field metrics

| Arm/head | Seed | Macro-F1 | Balanced accuracy | Accuracy |
|---|---:|---:|---:|---:|
| A2/visual | 42 | 0.268445 | 0.340953 | 0.388982 |
| A2/visual | 0 | 0.265762 | 0.333765 | 0.370618 |
| A2/visual | 1 | 0.258726 | 0.329719 | 0.368948 |
| T/joint | 42 | 0.345158 | 0.397354 | 0.445743 |
| T/joint | 0 | 0.304139 | 0.367109 | 0.400668 |
| T/joint | 1 | 0.329714 | 0.389385 | 0.435726 |
| B2/semantic | 42 | 0.392343 | 0.410124 | 0.462437 |
| B2/semantic | 0 | 0.390271 | 0.412521 | 0.454090 |
| B2/semantic | 1 | 0.361494 | 0.370721 | 0.430718 |
| TS/joint | 42 | 0.277982 | 0.339411 | 0.380634 |
| TS/joint | 0 | 0.223730 | 0.299264 | 0.325543 |
| TS/joint | 1 | 0.271930 | 0.337549 | 0.383973 |

All per-class recalls, per-class F1 values and confusion matrices for every seed and head are retained in `machine_summary.json`; predictions are in `predictions/`.

## Class and head comparisons

| Class | Mean PD T−A2 F1 | Mean PD T−A2 recall | Mean PV validation T−A2 F1 |
|---|---:|---:|---:|
| Tomato___Bacterial_spot | +0.023760 | +0.012461 | -0.002078 |
| Tomato___Early_blight | +0.061370 | +0.064394 | +0.001650 |
| Tomato___Late_blight | +0.024477 | -0.015291 | -0.002368 |
| Tomato___Leaf_Mold | +0.115190 | +0.113553 | -0.004646 |
| Tomato___Septoria_leaf_spot | +0.078223 | +0.086667 | -0.001310 |
| Tomato___Tomato_mosaic_virus | +0.069138 | +0.037037 | +0.014646 |

Leaf mold and Septoria drive the largest field F1 gains, although neither gained against A2 on PV validation. Early blight and mosaic virus improved on both PV validation and PlantDoc. All six mean field class F1 deltas were positive; late-blight mean recall nevertheless decreased.

- T internal joint head Macro-F1: seeds 0.345158, 0.304139, 0.329714; mean 0.326337 ± 0.020717.
- T internal visual head Macro-F1: seeds 0.294127, 0.288376, 0.324881; mean 0.302461 ± 0.019628.
- T internal semantic head Macro-F1: seeds 0.395824, 0.392250, 0.387855; mean 0.391976 ± 0.003992.
- Optional semantic-only B2 mean 0.381369 ± 0.017244; optional shuffled teacher TS 0.257881 ± 0.029730.

The T joint head exceeds its own visual head in every seed but trails its own semantic head and the separately trained B2 semantic-only control. The TS control also mismatches semantic supervision labels during its original training, so it does not isolate pairing alone.

## Full-cohort sensitivity and decision

A2 full-603 Macro-F1, seeds 42/0/1: 0.268779, 0.266112, 0.259122; mean 0.264671 ± 0.004987. Matched A2 mean is 0.264311; full/matched predictions for common IDs were identical.

The specified exploratory decision rule is met: field gains and gap reductions are positive in all three paired seeds, with a mean field gain of 0.062026. This supports investigating a later controlled image-only distillation, not a claim that it will succeed: the teacher depends on image-specific GPT morphology at evaluation, its joint head trails semantic-only predictions, the cohort is historically exposed, and three seeds share the same images. No significance claim is justified. Any later work must freeze its own protocol before new field assessment.

Frozen selection lock SHA256 `ef8daa367cc55218d670293345c0c7044c22456c557c7ccc741141eff03b3005`; source mapping `91196bfefb432852ac7fda5b098bccaae5bd131e60a487cf392d75408229c6a0`; TS permutation `8387d2eacd07e54cc902292f9dd4b0cd7db0a89545010511036a707dd68e810c`. See `preflight.json`, `gte_metadata.json`, `verification.json`, the saved GTE tensor under `artifacts/plantdoc_shared_latent_frozen_v1/`, and `machine_summary.json` for full evidence and checkpoint hashes. No tuning or retraining, GPT calls, description regeneration, distillation, staging, commit or push occurred.
