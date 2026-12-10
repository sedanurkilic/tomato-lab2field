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
