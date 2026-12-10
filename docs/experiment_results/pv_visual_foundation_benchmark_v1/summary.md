# PV visual foundation benchmark — incomplete

**FAIL / blocked.** The full six-candidate comparison and canonical selection have not been completed. The filesystem reported only 860 MiB free at preflight; the uncached large-model checkpoints exceed this capacity. The official DINOv3-L repository is manually gated, and no local Hugging Face token was found. No model substitution was made. Free sufficient storage and arrange authorized access before continuing; do not delete existing experiment artifacts.

The candidate identities and exact revisions selected before training are in `frozen_config.json`:

| Candidate | Model / revision | Status |
|---|---|---|
| DINOv2-B | `facebook/dinov2-base` / `f9e44c814b77203eaa57a6bdbbd535f21ede1415` | PV validation completed |
| DINOv2-L | `facebook/dinov2-large` / `47b73eefe95e8d44ec3623f8890bd894b6ea2d6c` | Not cached; blocked by space |
| DINOv3-L | `facebook/dinov3-vitl16-pretrain-lvd1689m` / `ea8dc2863c51be0a264bab82070e3e8836b02d51` | Not cached; manually gated and blocked by space |
| CLIP-L | `openai/clip-vit-large-patch14` / `32bd64288804d66eefd0ccbe215aa642df71cc41` | Not cached; blocked by space |
| DINOv2-L + CLIP-L | Concatenated per-backbone L2-normalized features | Components unavailable |
| DINOv2-L + DINOv3-L + CLIP-L | Concatenated per-backbone L2-normalized features | Components unavailable |

The common protocol was frozen before baseline training: L2-normalize every individual global backbone representation, concatenate for fusion, and use one `Linear(input_dim,6)` probe. AdamW lr 0.001, weight decay 0.0001, batch 256, 50 epochs maximum, patience 5, seeds 42/0/1. Selection is validation macro-F1 only. A fixed, label-independent random-projection capacity control is predeclared for any fusion exceeding its best constituent by at least 0.005 validation macro-F1. See `frozen_config.json`. No candidate has been selected and no PV test prediction or metric was computed in this workstream.

## DINOv2-B validation-only baseline

| Seed | Macro-F1 | Balanced accuracy | Accuracy | Selected epoch |
|---:|---:|---:|---:|---:|
| 42 | 0.919722 | 0.911561 | 0.927810 | 50 |
| 0 | 0.920375 | 0.911652 | 0.928630 | 49 |
| 1 | 0.920257 | 0.912205 | 0.927810 | 48 |

Validation macro-F1 mean ± sample SD: **0.920118 ± 0.000348**. The selected epochs are at or near the epoch limit, so optimization/convergence is a material concern and this score should not be treated as a definitive representation ranking. The protocol was not changed after observing these values. Seed JSON files contain per-class recall/F1, confusion matrices, histories and checkpoint hashes.

The frozen PV-matched representation is `[8096,768]` float32 from canonical DINO CLS, with per-row L2 normalization; artifact `artifacts/pv_visual_foundation_benchmark_v1/dinov2_b_matched_l2.pt`, SHA256 `d37156aff012e076cb124561655ccdc6a9300c05b5850f06925dfa88347fa84a`. The canonical input tensor SHA256 is `0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8`. Source ID alignment, shapes, finiteness, unit norms, validation predictions, and checkpoint hashes passed. Preprocessing is recorded in `dinov2_b_representation.json`.

No PlantDoc data was used or opened. The semantic branch was unchanged; no GPT calls, distillation, staging, commit, or push occurred. Three helper tests passed. PV test is held until all validation comparisons and any triggered capacity controls are complete and selection is durably locked.

## Corrected benchmark preflight

The later user-requested A2-style common-mapper benchmark is blocked before extraction and training: only 0.738 GiB was available, the large checkpoints were not found locally, and authorized DINOv3-L access could not be verified. The linear-probe results above are historical and **must not be used as the corrected benchmark baseline**. See `corrected_preflight.md` for the preconditions and status.
