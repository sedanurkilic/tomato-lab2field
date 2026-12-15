# Tomato disease research — durable checkpoint and roadmap

Checkpoint date: 2026-12-11. This is a documentation checkpoint, not a new experiment. Earlier experiment reports and negative results remain authoritative and unchanged. Values below are approximate where marked; consult the linked experiment directories for seed-level metrics, hashes and exclusions.

## Objective and protocol

Can image-specific visible semantic morphology provide complementary information to strong frozen visual representations and improve laboratory-to-field robustness in tomato leaf disease classification? A future image-only student may inherit useful multimodal teacher information, but **distillation is deferred until a teacher is scientifically strong enough** and is the last research stage.

Class-index order: `Tomato___Bacterial_spot`, `Tomato___Early_blight`, `Tomato___Late_blight`, `Tomato___Leaf_Mold`, `Tomato___Septoria_leaf_spot`, `Tomato___Tomato_mosaic_virus`. PV canonical split: train 5,692 / validation 1,221 / test 1,219. Frozen matched semantic cohort: train 5,670 / validation 1,219 / test 1,207 / total 8,096. Supported PlantDoc: 603 images, 599 valid frozen descriptions, four excluded. Standard seeds `[42,0,1]`; metrics macro-F1, balanced accuracy, accuracy, per-class recall and F1; sample SD uses `ddof=1`. Split, ID and exclusion provenance: `docs/experiment_results/pv_v2_matched_semantic_dataset/` and `docs/experiment_results/plantdoc_external_frozen_v1/`.

PlantDoc has historical project exposure. It is not untouched, and later field evaluations are post-hoc exploratory. Neither PlantDoc nor historically exposed PV test results may be used for model, prompt, architecture or hyperparameter selection. No significance claim follows from three seeds sharing the same data.

## Historical visual evidence

| Historical representation | Approx. PV macro-F1 | Approx. PD macro-F1 |
|---|---:|---:|
| EfficientNet RAW | 0.99586 | 0.23231 |
| Frozen DINOv2 ViT-B/14 CLS | 0.97885 | 0.29315 |
| Spatial attention, single query | 0.98917 | 0.29901 |
| Spatial attention, multi-agent N=4 | 0.99065 | 0.31215 |

These show strong laboratory scores and a substantial field gap, with some visual-transfer improvement. Spatial-attention experiments did not establish lesion localization or statistical significance. Historical protocols and samples differ; interpret their reported figures in their original contexts.

## Frozen morphology and first semantic/fusion line

GPT model snapshot `gpt-4.1-mini-2025-04-14`; frozen V2 prompt `data/pv_vlm_description_prompt_structured.txt`, SHA256 `4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c`. Six fields: `color_pattern`, `lesions_spots`, `center_border_internal_pattern`, `distribution`, `surface_deformation`, `overall_summary`. The model was asked for visible morphology with label hidden and no diagnosis; validation is not independent visual grounding. PV coverage: 8,132 total, 8,096 valid, 36 excluded. PlantDoc: 603 total, 599 valid, four excluded. Existing frozen descriptions and prompt must not be regenerated or modified casually; a new semantic pilot needs explicit approval.

SigLIP remains a historical semantic baseline. The matched PV semantic linear probe scored approximately 0.4357 on test. Initial pooled DINO + SigLIP fusion C scored approximately 0.9941 PV and 0.2720 PD, versus approximately 0.2850 PD for DINO linear A. Thus C did not improve overall field robustness versus A. Controls D (nonlinear visual), E (nonlinear semantic), F (shuffled semantics), G (zero semantics), H (duplicated DINO) showed PV fusion gains could not be isolated as semantic complementarity. Simple pooled concatenation was insufficient; preserve all artifacts and negative results. Sources: `docs/experiment_results/pv_matched_abc_v1/`, `pv_matched_controls_v1/`, `pv_matched_exact_controls_v1/`, and `plantdoc_external_frozen_v1/` under `docs/experiment_results/`.

## Text encoder selection and token interaction

Frozen V2 morphology text was compared with identical PV-only probes across SigLIP, E5, BGE, GTE and Sentence-T5. GTE was selected using **PV validation only**: `Alibaba-NLP/gte-base-en-v1.5`, revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`. Canonical PV morphology embedding `artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt`, `[8096,768]`, SHA256 `3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448`; final hidden-state CLS followed by row-wise L2 normalization. Descriptive GTE semantic PV test macro-F1 ≈0.5332. It made information in the same morphology text more accessible than SigLIP under the fixed probe, not a replacement for visual representation. See `docs/experiment_results/pv_text_encoder_benchmark_v1/`.

The PV-only token cross-attention experiment used frozen DINOv2 `[8096,257,768]` and GTE `[8096,82,768]` token tensors; 256D projections, two heads, visual patch queries and morphology keys/values, padding mask, residual visual path, mean patch pooling plus a separate projected DINO CLS contribution. Arms V visual, M correctly paired morphology, S shuffled morphology. Validation mean macro-F1 V 0.980736, M 0.978526, S 0.980198; M was below V and S in each paired seed. Swapping text in fixed M checkpoints changed about 0.74–0.98% of validation predictions, so text could affect outputs but gave no net benefit under this experiment. This is a negative result to preserve, not evidence about every possible interaction. See `docs/experiment_results/pv_token_cross_attention_v1/`.

## Shared-latent teacher and frozen field evaluation

Frozen DINO CLS 768 → Linear(768,256) → LayerNorm → GELU produces `z_v`; frozen GTE morphology 768 → an independent Linear(768,256) → LayerNorm → GELU produces `z_t`. Separate linear 256→6 visual and semantic heads supervise each branch. Joint feature `concat(z_v,z_t,|z_v-z_t|,z_v*z_t)` is 1,024D → Linear(1024,256) → GELU → Dropout(0.1) → Linear(256,6). Symmetric in-batch InfoNCE uses L2-normalized latents and fixed temperature 0.07. Total loss `1.0 L_joint + 0.25 L_visual + 0.25 L_semantic + 0.10 L_align`; batch 256. Arms A2 visual, B2 semantic, T matched teacher, TS shuffled teacher. The TS intervention also mismatched semantic-head labels, so it cannot isolate image pairing alone.

PV validation mean macro-F1: A2 0.986480, B2 0.613883, T 0.987462, TS 0.981941. T exceeded A2 in all seeds, but mean gain was only +0.000982. On validation, T matched cosine averaged 0.4732 versus 0.2079 for within-batch mismatches: alignment works as measured, but class structure may explain part of the gap, and no causal or instance-specific claim is established. Source: `docs/experiment_results/pv_shared_latent_teacher_v1/`.

Frozen post-hoc PlantDoc evaluation used the identical matched 599 images, with no retraining or tuning before field evaluation: A2 0.264311 ± 0.005019, T joint 0.326337 ± 0.020717; mean paired T−A2 +0.062026 ± 0.020680. Mean PV-test→PD gap: A2 0.728848 ± 0.007186, T 0.668132 ± 0.018456; mean gap reduction +0.060716 ± 0.018174. T improved in every seed, and all six mean class-level field F1 deltas were positive. B2 semantic-only PD ≈0.381369; T semantic head ≈0.391976; T joint ≈0.326337; A2 ≈0.264311. Morphology carries substantial field information, but visual representation quality and/or joint modality reliability/fusion are plausible bottlenecks, not proven causes. The teacher's joint output is below its semantic head; image-only student transfer is unproven. Source: `docs/experiment_results/plantdoc_shared_latent_frozen_v1/`.

## Morphology information-gap audit and frozen V3 pilot

Read-only PV validation seed-42 A2/B2 disagreement: visual correct / semantic wrong 403; visual wrong / semantic correct 6; both correct 802; both wrong 8. These counts were independently reproduced from the saved prediction CSVs at this checkpoint. Near-ceiling PV visual accuracy limits discovery of visual omissions. V2 requests many relevant concepts, but `overall_summary` represents some inconsistently. Candidate structured fields: `lesion_count`, `lesion_relative_size`, `symptom_distribution`, `lesion_organization`, `boundary_definition`, `mottling_scale`; keep visibility as separate quality metadata.

Candidate confusion cues, always conditional on what is actually visible: early blight versus Septoria—relative lesion size/count, separate versus merged lesions, rings, center/border contrast; bacterial spot versus Septoria—spot density/shape, center/border, surrounding discoloration, angularity; late blight—large irregular patches, extent, diffuse boundaries, and water-soaked appearance only when clearly discernible; mosaic—mottling scale/distribution, vein relationship and deformation. Do not infer diagnosis or invisible biological properties. These are audit candidates, not validated disease rules.

The separately frozen V3 pilot `docs/experiment_results/pv_morphology_v3_pilot_v1/` has 300 PV validation images (50/class), including all six seed-42 visual-wrong/semantic-correct cases. Prompt SHA256 `f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84`; cohort SHA256 `90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c`. Frozen snapshot `gpt-4.1-mini-2025-04-14`, temperature 0, `store=false`. **0 attempted, 0 generated, 300 pending** at the recorded freeze because an OpenAI API credential was unavailable to that process; current credentials were not checked in this documentation task. No PlantDoc was used for this pilot. A blinded independent grounding audit must precede classification comparison; the cohort is enriched and not population representative. Other historical experiment directories containing “V3” are distinct from this pilot and must not be mistaken for its output. No generation is authorized by this documentation task.

## Corrected visual-foundation benchmark: current state

Goal: strengthen the weak field-transfer visual pathway before the next shared-latent teacher. Candidates: DINOv2-B, DINOv2-L, DINOv3-L, CLIP ViT-L/14, DINOv2-L + CLIP-L, and DINOv2-L + DINOv3-L + CLIP-L. Individual raw global features use each model's own processor. Fusion independently L2-normalizes each backbone block and concatenates them. One common classifier for every candidate: Linear(input_dim,256) → LayerNorm → GELU → Linear(256,6). Frozen protocol: AdamW lr 0.001, weight decay 0.0001, batch 256, max 100 epochs, patience 10, seeds 42/0/1, selection by PV validation macro-F1. The predeclared conditional duplicate-feature dimension/capacity control and complexity preference are specified in `docs/experiment_results/pv_visual_foundation_benchmark_v2/frozen_config.json`. The earlier DINOv2-B linear-probe ≈0.920118 is historical only, had near-limit convergence and is **not the corrected A2-style baseline**.

All four individual raw feature tensors were extracted and independently verified; **do not re-download or re-extract unless integrity checks fail**:

| Model/revision | Shape | Saved artifact SHA256 |
|---|---|---|
| `facebook/dinov2-base` `f9e44c814b77203eaa57a6bdbbd535f21ede1415` | `[8096,768]` | `5e6ae9e7e4e49586440a3fa42993ea257f78c4f2062d8157a34cdca7d761f8d4` |
| `facebook/dinov2-large` `47b73eefe95e8d44ec3623f8890bd894b6ea2d6c` | `[8096,1024]` | `bc11d9b6753bd705b3754581df235f36585b8aed083ed35bd14224f9e056e85f` |
| `facebook/dinov3-vitl16-pretrain-lvd1689m` `ea8dc2863c51be0a264bab82070e3e8836b02d51` | `[8096,1024]` | `9c9b17865ebd0f7ae92d770503e75b4c905a6331f02985abae5a2c1fa4bfe37e` |
| `openai/clip-vit-large-patch14` `32bd64288804d66eefd0ccbe215aa642df71cc41` | `[8096,768]` | `dfa8ad8c9ec5187554a58d162efa89fe2b0eab29ddb6ce20d889482b39c98d9a` |

Files: `artifacts/pv_visual_foundation_benchmark_v2/features/{dinov2_b,dinov2_l,dinov3_l,clip_l}.pt`; full preprocessing and provenance in corresponding `docs/experiment_results/pv_visual_foundation_benchmark_v2/*_representation.json`; `feature_verification.json` records unique source ordering, finiteness, nonzero norms and repeat checks. DINOv3 requires its native fast processor; its initial slow-processor attempt failed before image processing and the original extractor was preserved. All four artifact SHA256 values were recomputed and matched at this documentation checkpoint.

Validation-only centered linear CKA: DINOv2-L/DINOv3-L 0.7810; DINOv2-L/CLIP-L 0.4249; DINOv3-L/CLIP-L 0.4497. CLIP is more representationally distinct, motivating a fusion test; this does **not** establish predictive complementarity. No corrected benchmark training, validation selection, capacity control, or descriptive PV test has occurred.

## Operational status and exact next steps

At this checkpoint `statvfs` reported **21.405 GiB available**, satisfying the 20 GiB gate at that instant; recheck immediately before training because space and iCloud availability can change. Hugging Face token is configured locally; gated DINOv3-L access was previously confirmed and the checkpoint was already downloaded. Do not record or print credentials. Git ignores important tensor/model artifacts; untracked files and local presence do not constitute a backup. The user controls backup and Git operations.

1. **First, on a future authorized execution turn:** recheck ≥20 GiB writable free space and all four saved feature hashes/source IDs against `feature_verification.json`; ensure the frozen config and code are intact. Resume using `python3 scripts/run_pv_visual_foundation_v2.py`. Do not run it during this documentation-only task. It trains six candidates and any predeclared triggered duplicate-feature capacity controls under the frozen PV-only protocol, locks validation-selected checkpoints and one visual choice before descriptive PV test. Run `python3 scripts/summarize_pv_visual_foundation_v2.py` after successful completion and verify report/lock. Do not use PlantDoc. Avoid overwriting existing output if a run is interrupted; inspect its state before resuming.
2. After selection, analyze PV visual errors, semantic errors, disagreements and difficult disease pairs. Decide whether the already-frozen V3 morphology candidate is justified.
3. If justified and explicitly authorized, run the frozen 300-image PV-only V2-versus-V3 pilot. Complete the independent blinded grounding audit before classification analysis; do not use PlantDoc to modify the prompt. Consider full V3 generation only after consistent grounded improvement.
4. Independently freeze selected visual and semantic representations before building the next shared-latent multimodal teacher. Any architecture change must be justified and logged before training. Preserve explicit shared mapping, separate visual/semantic supervision, joint classification and alignment; do not casually redesign fusion.
5. Only after PV-only teacher selection is locked, consider a single frozen post-hoc exploratory field evaluation against its corresponding visual-only control; PlantDoc cannot be called untouched or used for tuning.
6. **Last:** consider image-only distillation only if the teacher shows meaningful field-domain benefit, without assuming transfer will succeed.

## Scientific storyline and permanent guardrails

The progression is: strong lab scores and severe field degradation → DINO improves field transfer somewhat → spatial attention gives modest gains without solving the gap → GPT morphology adds a second information source → SigLIP semantic encoding is weak → pooled fusion fails to improve field robustness and capacity controls limit attribution → GTE improves access to morphology information → token cross-attention does not establish a matched-text benefit → explicit shared-latent mapping yields a small PV gain and a substantial but exploratory PD gain → semantic morphology is more field-informative than the current visual pathway → strengthen visual representation and morphology consistency independently → freeze both before rebuilding a teacher → defer distillation to the end.

Never use PlantDoc for model/prompt tuning; never claim it is untouched; never claim significance from n=3; never silently substitute models, casually regenerate descriptions, overwrite negative results, or discard provenance/exclusions. Agents must not stage, commit or push; the user performs Git operations manually after review.

## Superseding update: corrected visual benchmark completed

The preceding “current state” and “first next step” sections describe the pre-training checkpoint and are now historical. After a fresh 21.64 GiB preflight and re-verification of all four tensors, the corrected PV-only benchmark completed. Validation selected the individually normalized three-backbone DINOv2-L + DINOv3-L + CLIP-L fusion: macro-F1 `0.994618 ± 0.000319`, versus corrected DINOv2-B `0.987872 ± 0.001004` and best single DINOv3-L `0.991895 ± 0.000881`. Canonical `[8096,2816]` float32 feature artifact `artifacts/pv_visual_foundation_benchmark_v2/features/dinov2_l_dinov3_l_clip_l_canonical.pt` has SHA256 `e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428`; its selection lock predates descriptive PV test. The +0.002724 gain versus best single fell below the predeclared +0.005 duplicate-feature control trigger, so no capacity control ran; the larger mapper is a confound and predictive complementarity is unproven. Full evidence: `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md`.

The next planned step is now the structured PV visual/semantic error and disagreement analysis, not rerunning visual training. V3 generation and distillation remain deferred pending their respective explicit gates. PlantDoc was not used, the semantic branch was unchanged, and no GPT calls, distillation, staging, commit or push occurred in this benchmark.
