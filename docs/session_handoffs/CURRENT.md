# Current project handoff — 2026-12-11

Full durable history, scientific interpretation, hashes, exclusions and roadmap: `docs/experiment_results/research_roadmap_checkpoint_2026-12-11.md`. This file supersedes earlier status notes in `2026-12-08_session_closure.md`; those notes remain as history.

The frozen shared-latent teacher improved exploratory PlantDoc macro-F1 versus matched A2 (0.326337 versus 0.264311), but the semantic-only path was stronger and PlantDoc has historical exposure. The present direction is to strengthen the visual representation and assess morphology consistency independently; no causal or confirmatory robustness claim is established. Distillation is the last stage and remains deferred.

## Next authorized execution task

Resume the corrected **PV-only** visual benchmark. All four individual frozen backbone features have been extracted and verified under `artifacts/pv_visual_foundation_benchmark_v2/features/`; do not re-download or re-extract unless their integrity checks fail. No corrected candidate has been trained, no winner has been selected, and no PV test metric has been computed for this benchmark. The older 0.920118 linear probe is historical and is not the corrected baseline.

At this documentation checkpoint, `statvfs` reported 21.405 GiB free, above the required 20 GiB; recheck immediately before training. An HF token was configured, and gated DINOv3-L access was previously verified. Recheck the four feature hashes and source IDs against `docs/experiment_results/pv_visual_foundation_benchmark_v2/feature_verification.json`, and verify the frozen config before running:

```sh
python3 scripts/run_pv_visual_foundation_v2.py
```

This is the **next command after the user resumes execution**, not a command run in this documentation task. The script enforces the space gate, uses the common A2-style mapper and fixed 100-epoch/patience-10 PV-validation protocol, runs the predeclared capacity control if triggered, locks all validation selections and one canonical candidate before descriptive PV test. After completion, run `python3 scripts/summarize_pv_visual_foundation_v2.py` and verify results. If a run is interrupted, inspect outputs before taking any action that could overwrite them.

Then analyze visual/semantic errors and difficult disease pairs; if justified and explicitly authorized, run the already-frozen 300-image PV-only V3 pilot with blinded grounding review before classification analysis. That pilot is recorded at 0 attempted / 0 generated / 300 pending; the process at preparation lacked an API credential. Freeze visual and semantic choices before any new shared-latent teacher, and lock the teacher on PV before any post-hoc exploratory field evaluation. Distillation comes last, only if a teacher shows meaningful field benefit.

## Guardrails

No PlantDoc for model or prompt tuning; it is historically exposed, not untouched. Do not claim significance from three seeds, silently substitute a model, casually regenerate frozen descriptions, overwrite negative results, or discard hashes/exclusions. Agents must not stage, commit or push; the user handles Git manually. Tensor and model artifacts can be ignored by Git and need independent backup decisions.
