# PlantVillage aligned shared-latent teacher

**PASS WITH CONCERNS.** The fixed experiment completed with validation-only checkpoint selection. T slightly exceeded A2 in all three seeds and exceeded TS in all three, but the T−A2 gain is very small and TS also corrupts semantic-head label pairing. These observations motivate, but do not establish, a useful multimodal teacher.

## Frozen specification and integrity

- Frozen DINO CLS: `facebook/dinov2-base`, revision `f9e44c814b77203eaa57a6bdbbd535f21ede1415`; canonical tensor SHA256 `0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8`. Frozen GTE: `Alibaba-NLP/gte-base-en-v1.5`, revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`; canonical SHA256 `3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448`.
- 8,096 source IDs, train 5,670 / validation 1,219 / test 1,207; visual and text inputs each `[8096,768]`. Exact source ID, split, class, class index, image hash, text hash, model revision, ordering, tensor hash, dtype and finiteness were checked. `source_mapping.csv` and `shuffled_mapping.csv` preserve the joins.
- Two independent Linear(768,256) → LayerNorm → GELU projections; visual and semantic Linear(256,6) heads. Joint feature is `[z_v,z_t,abs(z_v−z_t),z_v*z_t]` followed by Linear(1024,256), GELU, dropout 0.1, Linear(256,6). A2/B2 contain 198,918 trainable parameters each; T/TS contain 661,778 each.
- `L_joint + 0.25 L_visual + 0.25 L_semantic + 0.10 L_align`; L_align is symmetric bidirectional in-batch cross-entropy over L2-normalized cosine similarities with fixed temperature 0.07. AdamW lr 0.001, weight decay 0.0001, batch 256, max 50 epochs, patience 5, seeds 42/0/1, CPU deterministic algorithms. Configuration and source/code hashes were fixed before training.
- TS uses a fixed label-independent source-ID derangement within each split, and retains image labels. This makes TS semantic-head supervision mismatched as well as removing correct image-text pairing; T−TS cannot isolate one effect from the other.

## Primary scores

| Arm | Seed | Validation macro-F1 | Test macro-F1* | Selected epoch | Checkpoint SHA256 |
|---|---:|---:|---:|---:|---|
| A2 | 42 | 0.987496 | 0.990892 | 14 | `d5deca012c113d0d12919a7e7f05ce6975f7042287d4afe564cba9254c8d639c` |
| A2 | 0 | 0.984682 | 0.993237 | 22 | `ba2a3ef0d9532823ce1f8850c261d15cb97544d9cda3c464022c14c6e0536a31` |
| A2 | 1 | 0.987261 | 0.995348 | 15 | `f8f6c719a3bbce03cdfdb2c58117ce9ab719cdcbd01bd34279305680ad659bef` |
| B2 | 42 | 0.620415 | 0.599112 | 14 | `41f4ebc6b51203a4d8878d645321ae543e7c88623ad6264a40f34892376fb53a` |
| B2 | 0 | 0.614564 | 0.592692 | 12 | `dcad08e509ff0e7c81424f1214d711ee1d00af0b3652ffd60b091456538416f2` |
| B2 | 1 | 0.606669 | 0.585940 | 9 | `d38d992a716995b7e8aac124345c8b905aa1f0f54c994741ec6e69d0f9365da7` |
| T | 42 | 0.988766 | 0.996261 | 11 | `c0bbe76fb0f86c50547525d86d7d91ac8e34e1e72d31181ea9d6db3f68658f4b` |
| T | 0 | 0.984829 | 0.991882 | 6 | `5beaf8ae3eb11f8440654e4e549419f03ae176a881a2d19e69af7e907f7a8bf3` |
| T | 1 | 0.988792 | 0.995263 | 17 | `cfa6d35d5659874f0a2c2115d87c8cd79c8aed61b8e5c3f3bd7426b387deaf7c` |
| TS | 42 | 0.975087 | 0.978435 | 3 | `d97ce9e9f1d700f6eb50b15c7630748aecc62da066a68839621d8485d17a3a4e` |
| TS | 0 | 0.982327 | 0.990385 | 10 | `b6f4d6599c372bd8834d9089907dd4be996d5268dcfc31f089d19bf403ecd810` |
| TS | 1 | 0.988407 | 0.992375 | 10 | `9e102f05d1c0d08a87f9c5ba07023acf8c30df86975b6ed2249009f1572a4288` |

*PV test is descriptive because of historical exposure. All 12 checkpoints were selected with validation only, hash checked, and durably locked before any test prediction.

Mean ± sample SD:
- validation A2: 0.986480 ± 0.001562.
- validation B2: 0.613883 ± 0.006898.
- validation T: 0.987462 ± 0.002281.
- validation TS: 0.981941 ± 0.006668.
- test A2: 0.993159 ± 0.002229.
- test B2: 0.592581 ± 0.006587.
- test T: 0.994469 ± 0.002295.
- test TS: 0.987065 ± 0.007540.

Paired deltas, seeds 42 / 0 / 1:
- validation T−A2: +0.001270, +0.000147, +0.001531; mean +0.000982, sample SD 0.000735.
- validation T−TS: +0.013678, +0.002502, +0.000385; mean +0.005522, sample SD 0.007143.
- test T−A2: +0.005368, -0.001355, -0.000085; mean +0.001310, sample SD 0.003572.
- test T−TS: +0.017826, +0.001497, +0.002888; mean +0.007404, sample SD 0.009053.

## Head and alignment diagnostics

| Arm | Seed | Joint F1 | Visual F1 | Semantic F1 | Joint balanced accuracy | Joint accuracy | Assigned cosine | Off-diagonal cosine | Joint CE | Visual CE | Semantic CE | Alignment CE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| T | 42 | 0.988766 | 0.984049 | 0.614760 | 0.988402 | 0.988515 | 0.475311 | 0.205100 | 0.043026 | 0.054302 | 0.902819 | 3.653288 |
| T | 0 | 0.984829 | 0.975353 | 0.587137 | 0.986594 | 0.984413 | 0.452607 | 0.222735 | 0.055126 | 0.076489 | 0.962148 | 3.930222 |
| T | 1 | 0.988792 | 0.983953 | 0.621024 | 0.987376 | 0.988515 | 0.491573 | 0.195849 | 0.044849 | 0.051716 | 0.925899 | 3.495506 |
| TS | 42 | 0.975087 | 0.970894 | 0.075996 | 0.973967 | 0.977851 | 0.188307 | 0.188272 | 0.083499 | 0.116580 | 1.677090 | 5.523075 |
| TS | 0 | 0.982327 | 0.982891 | 0.110337 | 0.982867 | 0.984413 | 0.166271 | 0.166866 | 0.048898 | 0.054077 | 1.688858 | 5.552452 |
| TS | 1 | 0.988407 | 0.981699 | 0.139750 | 0.990256 | 0.990156 | 0.168102 | 0.168547 | 0.041450 | 0.050027 | 1.693853 | 5.546593 |

In T, held-out matched-pair cosine exceeds within-batch off-diagonal cosine for every seed (mean 0.4732 versus 0.2079). TS assigned pairs average 0.1742 versus 0.1746 off diagonal. This demonstrates separation under this batch-based diagnostic; it does not prove instance-specific alignment beyond shared class information or establish a change from an unmeasured initialization baseline. TS assigned pairs are deliberately mismatched. The T joint head exceeds its own visual and semantic heads in all seeds; T visual-head mean macro-F1 0.981118, semantic 0.607640, joint 0.987462.

## Class-level validation F1 differences

| Class | T−A2 | T−TS |
|---|---:|---:|
| Tomato___Bacterial_spot | -0.002078 | +0.002067 |
| Tomato___Early_blight | +0.001650 | +0.016381 |
| Tomato___Late_blight | -0.002368 | -0.001232 |
| Tomato___Leaf_Mold | -0.004646 | -0.004646 |
| Tomato___Septoria_leaf_spot | -0.001310 | +0.003015 |
| Tomato___Tomato_mosaic_virus | +0.014646 | +0.017544 |

The mean T−A2 improvement is concentrated in mosaic virus (+0.014646) and early blight (+0.001650); four other classes decline, most for leaf mold (−0.004646). Per-class F1, recall and confusion matrices for every head and split are in the seed JSON files.

## Interpretation and limitations

The consistent but ~0.001 mean validation gain over the strong A2 baseline is small; the stronger T−TS pattern is compatible with useful pairing but is confounded by the deliberately mismatched semantic CE labels in TS. Three seeds on one split are not independent datasets or a significance test. The multimodal head exceeds its own heads, but T has much more capacity than A2 and the descriptions are not independently verified visual ground truth. Semantic missingness need not be random. These results provide a limited rationale for a later strictly frozen, post-hoc exploratory field evaluation, not proof that the teacher is stronger in the field or a confirmatory robustness claim. No model or protocol change should be selected using that later field evaluation.

The frozen config SHA256 is `8ed530dcac9f36c1c2b57d94cfadeec1f8b0630ab1f836c644b7d3d7f097808a`; the validation lock SHA256 is `ef8daa367cc55218d670293345c0c7044c22456c557c7ccc741141eff03b3005`; the saved permutation SHA256 is `261b153e7e3dd8597f45cb0e2ed2c00045557821c7060d337e002d1d18c29a1a`. `machine_summary.json`, per-seed histories/predictions, input verification, and `artifacts/pv_shared_latent_teacher_v1/checkpoints/` contain the complete evidence. No PlantDoc was used, GPT was not called, descriptions were not regenerated, and no distillation, staging, commit or push occurred.
