# PV DINO/GTE token cross-attention experiment

**PASS WITH CONCERNS.** The fixed PV validation experiment does not support a benefit from correctly paired morphology: M scored below both V and S for every paired seed. Test results are descriptive because this PV test set has historical exposure.

## Frozen inputs and design

- DINOv2 `facebook/dinov2-base` revision `f9e44c814b77203eaa57a6bdbbd535f21ede1415`; frozen last hidden states `[8096,257,768]`: one CLS and 256 patch tokens.
- GTE `Alibaba-NLP/gte-base-en-v1.5` revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`; frozen text token states `[8096,82,768]`, masks `[8096,82]`. All 8,096 descriptions used the exact frozen `overall_summary`; token lengths 24–82, no truncation. Padding was excluded with a key padding mask; saved attention diagnostics show zero weight on padding.
- V projects patches and CLS separately to 256, layer-normalizes patches, mean-pools them, adds projected CLS, and classifies with one linear layer. M and S use the same visual path but add one two-head patch-query/text-key-value cross-attention output residually before normalization and pooling; GTE tokens are projected 768→256. Trainable parameters: V 395,782; M/S 855,814.
- AdamW lr 0.001, weight decay 0.0001, batch 32, maximum 50 epochs, patience 5, seeds 42/0/1; strict validation macro-F1 improvement, earliest epoch on ties. Batch size was reduced from the pooled-feature convention for token-activation memory. The pre-training fixed choices are in `frozen_config.json`.
- S uses a deterministic label-independent derangement within each split, saved in `shuffled_mapping.csv`. All images and the full text-to-token source mapping passed integrity checks.

## Macro-F1 and selected epochs

| Arm | Seed | Validation | PV test (descriptive) | Selected epoch | Checkpoint SHA256 |
|---|---:|---:|---:|---:|---|
| V | 42 | 0.983907 | 0.984063 | 8 | `407c2be844d1ae108f7ccdb6db40023091c8d352f10cff22a187fa79bfc49278` |
| V | 0 | 0.980151 | 0.986312 | 9 | `20e72d1e1e40f526e1a06d162a602448fe3d801b1196938571b8092fcbc36831` |
| V | 1 | 0.978150 | 0.984205 | 5 | `aa3dfa1e07b7fc5a1da85e68d4a49210f9c7337fea35cb7f8863c13a806299f8` |
| M | 42 | 0.981449 | 0.990493 | 16 | `287720a3406e5e0b3f81c010b2de8fc7a8266b94ff496530f05e789d0567f8c4` |
| M | 0 | 0.980015 | 0.993359 | 10 | `41da178eac3e3be59037a756f417bf9568133cc02e9f6de2ee50fecea823d579` |
| M | 1 | 0.974115 | 0.977031 | 5 | `d7a8b8b588b4f89fac090d06a42cac8a27a4face4e15498889d48e05d3c4f111` |
| S | 42 | 0.983531 | 0.985954 | 12 | `7ad43738da9323f5b3eba0a764fe5fef37072ac565819b097c7046c33ea2c780` |
| S | 0 | 0.980800 | 0.984466 | 10 | `63b5292eb59cf378ba15d50166102b50febae537c739b06d3bf246f1b13102fc` |
| S | 1 | 0.976263 | 0.986887 | 7 | `79e6e747471d13802510f80ba81c6f64f8af6c53678c6a916c9cf2d6f81b3e85` |

Aggregate mean ± sample SD:
- validation V: 0.980736 ± 0.002923.
- validation M: 0.978526 ± 0.003887.
- validation S: 0.980198 ± 0.003671.
- test V: 0.984860 ± 0.001260.
- test M: 0.986961 ± 0.008718.
- test S: 0.985769 ± 0.001221.

Paired seed deltas (42, 0, 1):
- validation M−V: -0.002458, -0.000136, -0.004034; mean -0.002210, sample SD 0.001961.
- validation M−S: -0.002082, -0.000785, -0.002148; mean -0.001672, sample SD 0.000768.
- test M−V: +0.006430, +0.007047, -0.007174; mean +0.002101, sample SD 0.008038.
- test M−S: +0.004539, +0.008893, -0.009856; mean +0.001192, sample SD 0.009813.

## Validation class findings

| Class | M mean F1 | M−V mean F1 | M−S mean F1 | M−V mean recall |
|---|---:|---:|---:|---:|
| Tomato___Bacterial_spot | 0.99475 | +0.00100 | +0.00316 | -0.00313 |
| Tomato___Early_blight | 0.93267 | -0.00891 | -0.01187 | -0.01342 |
| Tomato___Late_blight | 0.97662 | -0.00394 | -0.00374 | +0.00465 |
| Tomato___Leaf_Mold | 0.99651 | -0.00118 | +0.00227 | -0.00233 |
| Tomato___Septoria_leaf_spot | 0.97651 | -0.00318 | -0.00285 | -0.00377 |
| Tomato___Tomato_mosaic_virus | 0.99410 | +0.00295 | +0.00300 | +0.00000 |

Early blight has the largest average F1 decrease against both controls. Bacterial spot and mosaic virus have small F1 gains versus both; these are descriptive class-level results across three seeds. Full per-class recall/F1 and confusion matrices are in the individual validation/test JSON files.

## Pathway use and historical comparison

- M seed 42: swapping to deranged validation text changed 0.902% of predictions; same-checkpoint swapped-text macro-F1 0.978927. This diagnostic was not used for selection.
- M seed 0: swapping to deranged validation text changed 0.738% of predictions; same-checkpoint swapped-text macro-F1 0.975408. This diagnostic was not used for selection.
- M seed 1: swapping to deranged validation text changed 0.984% of predictions; same-checkpoint swapped-text macro-F1 0.976041. This diagnostic was not used for selection.

Text changes can affect predictions, but the magnitude is small and this is not proof of beneficial pairing or visual grounding. Attention statistics are not lesion localization or causal explanations. The historical pooled DINO + SigLIP concatenation C had mean validation macro-F1 0.985445 under its prior protocol; current M is 0.978526. This cross-experiment comparison changes the text encoder, token interaction, batch size, and model capacity, so it does not isolate the effect of attention.

## Provenance and integrity

- DINO tokens SHA256 `faf62a21f1e95b9ba8318622c95dedd32d72190c763c6e6d51413f86e39a9512`; GTE tokens `79a8d1556efeb94404c148badb97a0484aed6e9a5ac3d1750838dcc13dd79af1`; GTE masks `63ac3eb6baafb116fae0856d68e49d4c31b82866a098a524b2583d3dae9605f1`. GTE CLS compared with the earlier pooled artifact: minimum cosine 0.999999583, max absolute difference 3.57627869e-07.
- All nine validation-selected checkpoint hashes, histories, validation predictions, split-local mapping, and test prediction metrics were checked. Validation choices were durably locked before any test prediction.
- Integrity incident: the original immutable validation lock recorded the empty-file digest for the nonempty permutation file, and the original test runner stopped at its first hash guard. A subsequent complete-read audit found that the actual mapping hash matched the independently recorded pre-training hash and the deterministic derivation, checked all nine selections and checkpoints, and wrote `validation_lock_integrity_addendum.json` before test evaluation. The original lock was preserved, selections were not changed, and no test prediction existed before the addendum. iCloud offloading was observed; its role in the transient short reads is plausible but not independently established. This provenance defect is why the outcome is PASS WITH CONCERNS.
- `machine_summary.json` contains the verified predictions-derived metrics and paired deltas; the prediction CSVs, histories, confusion matrices, selection lock, addendum, training runtime and model checkpoints are retained. Checkpoints are under `artifacts/pv_token_cross_attention_v1/checkpoints/`.

Limitations: three correlated seeds on one source-domain split are not a statistical test; visual versus cross-modal arms have different parameter counts; summaries are not independently verified visual ground truth; missing semantic records need not be random; and the test split has prior exposure. No field robustness claim follows. No PlantDoc data, GPT regeneration, distillation, architecture search, staging, commit, or push occurred.
