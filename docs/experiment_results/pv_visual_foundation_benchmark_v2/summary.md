# Corrected PV visual foundation benchmark — feature extraction complete, training blocked

**FAIL / incomplete.** The corrected benchmark has not been trained or selected. The initial preflight recorded 21.514 GiB free and verified authenticated access to all pinned revisions, including official DINOv3-L. After the 3.86 GiB of large checkpoint downloads and model extraction, `statvfs` reported 12.7 GiB free. The user requires at least 20 GiB before training; the runner enforces that condition and was checked to stop without optimization when free space was below it. Restore at least 20 GiB of writable free space, recheck the gate, then resume. No previous artifacts were deleted.

## Frozen models and completed feature artifacts

All tensors contain 8,096 sorted unique source IDs, are float32, finite and nonzero, and passed independent checksum and mapping checks. The recorded input preprocessing includes all normalization/resampling flags in each `*_representation.json`.

| Candidate | Repository and revision | Shape | Global feature and preprocessing | Artifact SHA256 |
|---|---|---|---|---|
| DINOv2-B | `facebook/dinov2-base` `f9e44c814b77203eaa57a6bdbbd535f21ede1415` | `[8096,768]` | CLS; shortest-edge 256, center crop 224 | `5e6ae9e7e4e49586440a3fa42993ea257f78c4f2062d8157a34cdca7d761f8d4` |
| DINOv2-L | `facebook/dinov2-large` `47b73eefe95e8d44ec3623f8890bd894b6ea2d6c` | `[8096,1024]` | CLS; shortest-edge 256, center crop 224 | `bc11d9b6753bd705b3754581df235f36585b8aed083ed35bd14224f9e056e85f` |
| DINOv3-L | `facebook/dinov3-vitl16-pretrain-lvd1689m` `ea8dc2863c51be0a264bab82070e3e8836b02d51` | `[8096,1024]` | CLS; checkpoint-native fast processor, resize 224×224 | `9c9b17865ebd0f7ae92d770503e75b4c905a6331f02985abae5a2c1fa4bfe37e` |
| CLIP-L | `openai/clip-vit-large-patch14` `32bd64288804d66eefd0ccbe215aa642df71cc41` | `[8096,768]` | Projected image embedding; shortest-edge 224, center crop 224 | `dfa8ad8c9ec5187554a58d162efa89fe2b0eab29ddb6ce20d889482b39c98d9a` |

Artifacts are in `artifacts/pv_visual_foundation_benchmark_v2/features/`. Raw global outputs are retained for single-backbone candidates. Fusion is predeclared as independent row-wise L2 normalization followed by concatenation: DINOv2-L + CLIP-L is 1,792D; the three-backbone fusion is 2,816D. The native DINOv3 processor is fast-only: an initial attempt using a generic slow processor stopped before processing images; the native processor was then used, and the initial extractor source was preserved. Every completed extraction passed a repeated first-batch check. See `feature_verification.json` and the individual representation metadata.

## Fixed training and selection protocol

`frozen_config.json` specifies the same `Linear(input_dim,256) → LayerNorm → GELU → Linear(256,6)` mapper for all candidates, AdamW lr 0.001, weight decay 0.0001, batch 256, maximum 100 epochs, patience 10, and seeds 42/0/1. This intentionally differs from the earlier 50-epoch/patience-5 project default. The old 0.920118 normalized linear-probe result is historical and excluded as a baseline. Validation Macro-F1 is the selection metric. If a fusion beats the best individual by at least 0.005 mean validation Macro-F1, a predeclared same-mapper duplicate-feature dimensionality control is required. A fusion gain under 0.001 over the best single is treated as trivial for the predeclared complexity preference. No validation results exist yet, and no candidate or checkpoint has been selected. PV test remains unevaluated until all selections and any required capacity controls are locked.

## Representation diagnostic

Pre-training centered linear CKA on the same PV validation subset, diagnostic only: DINOv2-L/DINOv3-L `0.7810`; DINOv2-L/CLIP-L `0.4249`; DINOv3-L/CLIP-L `0.4497`. Lower similarity is consistent with representational diversity, but does not demonstrate complementary predictive information or establish a winner. Full pairwise values are in `feature_similarity_pretraining.json`.

No PlantDoc data was opened or used, the semantic branch was unchanged, no GPT calls or distillation occurred, and nothing was staged, committed or pushed.

## 2026-12-11 documentation checkpoint

The earlier 12.7 GiB space blocker above is historical: `statvfs` reported 21.405 GiB free during the documentation checkpoint. This satisfies the 20 GiB gate at that instant, but it must be rechecked immediately before training. All four feature artifact hashes above were freshly recomputed and matched. No corrected training, validation selection, capacity control or PV test evaluation occurred during the checkpoint. The current entry point is `docs/session_handoffs/CURRENT.md`; the full roadmap is `docs/experiment_results/research_roadmap_checkpoint_2026-12-11.md`.


## 2026-12-11 completed corrected benchmark

**PASS WITH CONCERNS.** All six candidates were trained using the fixed common mapper. Validation selected the DINOv2-L + DINOv3-L + CLIP-L representation before descriptive PV test evaluation. The earlier blocked status above is historical.

| Candidate | Dim | Parameters | Validation 42 / 0 / 1 | Validation mean ± sample SD | Test mean ± sample SD | Selected epochs 42 / 0 / 1 |
|---|---:|---:|---|---|---|---|
| dinov2_b | 768 | 198918 | 0.989030 / 0.987325 / 0.987261 | 0.987872 ± 0.001004 | 0.994737 ± 0.002441 | 20 / 31 / 15 |
| dinov2_l | 1024 | 264454 | 0.991914 / 0.991924 / 0.991660 | 0.991833 ± 0.000150 | 0.997554 ± 0.000614 | 24 / 20 / 34 |
| dinov3_l | 1024 | 264454 | 0.992856 / 0.991701 / 0.991126 | 0.991895 ± 0.000881 | 0.997941 ± 0.000751 | 31 / 15 / 28 |
| clip_l | 768 | 198918 | 0.989165 / 0.988006 / 0.987469 | 0.988213 ± 0.000867 | 0.986366 ± 0.002195 | 25 / 19 / 11 |
| dinov2_l_clip_l | 1792 | 461062 | 0.991413 / 0.992206 / 0.991653 | 0.991758 ± 0.000407 | 0.994844 ± 0.002247 | 8 / 22 / 14 |
| dinov2_l_dinov3_l_clip_l | 2816 | 723206 | 0.994802 / 0.994802 / 0.994250 | 0.994618 ± 0.000319 | 0.997353 ± 0.000017 | 16 / 21 / 26 |

All 18 runs stopped under the fixed patience rule before the 100-epoch maximum. Complete histories and per-seed metrics, checkpoint hashes, prediction CSVs, and the validation lock are retained in this directory. Test is descriptive because PV test has historical exposure.

| Candidate | Mean validation balanced accuracy ± SD | Mean validation accuracy ± SD | Paired validation Δ vs DINOv2-B, seeds 42 / 0 / 1 |
|---|---|---|---|
| dinov2_b | 0.988835 ± 0.000859 | 0.989336 ± 0.000820 | +0.000000 / +0.000000 / +0.000000 |
| dinov2_l | 0.992004 ± 0.000514 | 0.992617 ± 0.000000 | +0.002883 / +0.004600 / +0.004399 |
| dinov3_l | 0.992354 ± 0.001197 | 0.992617 ± 0.000820 | +0.003826 / +0.004377 / +0.003865 |
| clip_l | 0.988057 ± 0.000577 | 0.987695 ± 0.000820 | +0.000135 / +0.000681 / +0.000208 |
| dinov2_l_clip_l | 0.992409 ± 0.000324 | 0.992890 ± 0.000474 | +0.002382 / +0.004882 / +0.004392 |
| dinov2_l_dinov3_l_clip_l | 0.995241 ± 0.000335 | 0.995625 ± 0.000474 | +0.005772 / +0.007478 / +0.006989 |

### Validation per-class results

Mean F1 / mean recall across seeds, in class-index order (bacterial spot, early blight, late blight, leaf mold, Septoria, mosaic virus). Per-seed per-class values and confusion matrices are in `machine_summary.json` and validation JSONs.

| Candidate | Bacterial | Early | Late | Leaf mold | Septoria | Mosaic |
|---|---|---|---|---|---|---|
| dinov2_b | 0.9969 / 1.0000 | 0.9640 / 0.9575 | 0.9901 / 0.9919 | 1.0000 / 1.0000 | 0.9880 / 0.9836 | 0.9883 / 1.0000 |
| dinov2_l | 0.9958 / 1.0000 | 0.9785 / 0.9664 | 0.9924 / 0.9919 | 1.0000 / 1.0000 | 0.9931 / 0.9937 | 0.9912 / 1.0000 |
| dinov3_l | 0.9953 / 0.9979 | 0.9809 / 0.9754 | 0.9902 / 0.9930 | 0.9977 / 0.9953 | 0.9962 / 0.9925 | 0.9912 / 1.0000 |
| clip_l | 0.9927 / 0.9979 | 0.9687 / 0.9687 | 0.9837 / 0.9826 | 0.9930 / 0.9930 | 0.9912 / 0.9862 | 1.0000 / 1.0000 |
| dinov2_l_clip_l | 0.9979 / 1.0000 | 0.9752 / 0.9687 | 0.9913 / 0.9895 | 1.0000 / 1.0000 | 0.9950 / 0.9962 | 0.9912 / 1.0000 |
| dinov2_l_dinov3_l_clip_l | 0.9979 / 1.0000 | 0.9865 / 0.9799 | 0.9959 / 0.9954 | 1.0000 / 1.0000 | 0.9962 / 0.9962 | 0.9912 / 1.0000 |

### Error and complementarity interpretation

Selected fusion mean per-class F1 change versus DINOv2-B: bacterial +0.001040, early blight +0.022523, late blight +0.005787, leaf mold +0.000000, Septoria +0.008230, mosaic +0.002898. The gain is concentrated most in early blight, with smaller gains in several classes; leaf mold did not improve on average.

Mean validation confusion counts per seed for baseline versus selected fusion: early blight→Septoria 1→1; Septoria→early blight 3→0; bacterial→Septoria 0→0; Septoria→bacterial 1→1. Counts are small and all seeds share the same images.

The selected fusion improved over the strongest single backbone (DINOv3-L, mean 0.991895) by +0.002724 validation macro-F1, and over DINOv2-B by +0.006746. Its 723,206-parameter mapper is much larger than DINOv3-L’s 264,454 parameters. The predeclared duplicate-feature capacity control was triggered only for a gain ≥0.005 over the best single; this gain was below that threshold, so no such control ran. Consequently the result does not isolate representational complementarity from increased input dimension/capacity. The predeclared <0.001 trivial-gain preference did not apply; the fusion was selected by the locked validation rule.

Validation-only centered linear CKA: DINOv2-L/DINOv3-L 0.7810, DINOv2-L/CLIP-L 0.4249, DINOv3-L/CLIP-L 0.4497. CLIP differs representationally, but CKA does not establish causal predictive complementarity. The 2,816D fusion is modestly stronger on this source split; no field-robustness claim follows.

### Locked canonical representation and integrity

Canonical artifact: `artifacts/pv_visual_foundation_benchmark_v2/features/dinov2_l_dinov3_l_clip_l_canonical.pt`; shape `[8096,2816]`, float32, SHA256 `e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428`. Its three blocks are individually L2-normalized and concatenated without final normalization. Exact equality to an independent reconstruction, source IDs, shape and SHA256 passed.
Validation-selection lock SHA256 `acfdffb5c424d643b8c39f225cb95506d3b759c5fe42d8672821d8567e502915`; frozen config SHA256 `e08bd734fa4ab61632ec31935d2d25890afec8cdcd6091621dece717a3ae5514`. The previous space-blocked section is historical: immediately before training 21.64 GiB was available and all four input hashes, model revisions, ordered IDs and source image hashes were rechecked. The previous 0.920118 linear probe was not used.

PlantDoc was not used or opened in this benchmark; no semantic branch changes, GPT calls, distillation, staging, commits or pushes occurred.
