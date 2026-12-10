# PV token cross-attention implementation plan

Goal: compare frozen DINO image tokens alone (V), correctly paired GTE token states (M), and within-split deranged GTE states (S), with validation-only checkpoint selection and descriptive test evaluation.

1. Verify pinned model files, preprocessing, exact hidden-state shapes, no-truncation tokenizer and source hashes; measure resource feasibility before freezing training config.
2. Extract matched token states in source-ID order with per-row text hashes, masks, image checksums, and recorded model/code provenance; preserve existing pooled artifacts.
3. Test padding isolation, visual residual behavior, split-local derangements and reproducibility before any training. Fix one two-head 256-dimensional attention architecture. Mean-pool patch representations and add separately projected CLS; use the analogous representation for V. One linear six-class output per model.
4. Freeze optimizer and training parameters informed by existing PV conventions and measured memory. Train V/M/S with seeds 42, 0, 1; save best validation macro-F1 checkpoints and histories without test feedback. Lock all selections before test evaluation.
5. Report paired deltas, per-class metrics, masks, alignment and attention diagnostics; record checkpoints, predictions, hashes, limitations and session handoff. Do not use target-domain data, GPT calls or distillation.
