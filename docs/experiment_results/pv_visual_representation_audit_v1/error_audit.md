# PV validation visual error audit

Scope: existing validation predictions only, on the same 1,219 matched PV images, seeds 42/0/1. The selected DINOv2-L + DINOv3-L + CLIP-L and corrected DINOv2-B use the frozen common mapper and respective validation-selected checkpoints. All six prediction files have 1,219 unique IDs and agree exactly with the matched cohort's validation IDs and class indices; the cohort and input file hashes are recorded in [decision_summary.json](decision_summary.json). The canonical 8,096 × 2,816 artifact SHA256 was recomputed and matches `e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428`.

| Seed | DINO-B errors | Fusion errors | Both correct | B wrong, fusion correct | B correct, fusion wrong | Both wrong |
|---:|---:|---:|---:|---:|---:|---:|
| 42 | 12 | 5 | 1205 | 9 | 2 | 3 |
| 0 | 14 | 5 | 1204 | 10 | 1 | 4 |
| 1 | 13 | 6 | 1203 | 10 | 3 | 3 |

The counts are paired within each seed; the same 1,219 images recur across seeds, so adding seeds would not create independent images. Six unique fusion error images occur overall; five recur in all three seeds. Per-seed directed error counts:

| True → predicted | 42 | 0 | 1 |
|---|---:|---:|---:|
| Early blight → Septoria | 1 | 1 | 1 |
| Early blight → Late blight | 1 | 1 | 1 |
| Early blight → Mosaic | 1 | 1 | 1 |
| Septoria → Bacterial spot | 1 | 1 | 1 |
| Late blight → Early blight | 1 | 1 | 1 |
| Late blight → Bacterial spot | 0 | 0 | 1 |

Thus true-class errors are Early 3/3/3, Late 1/1/2, Septoria 1/1/1, and Bacterial spot, Leaf Mold and Mosaic 0/0/0. There are no Mosaic↔Leaf Mold errors, no Bacterial spot→Septoria errors, and no Septoria→Early blight errors in these fusion predictions. These zeros refer only to this validation subset and do not establish general reliability.

For all seeds fusion fixed three Septoria→Early, three Early→Late and one Early→Bacterial B errors; it also fixed one Late→Septoria error in each. It fixed Late→Early in 1/2/1 cases for seeds 42/0/1, plus one seed-1 Septoria→Mosaic. Conversely, the recurring Late→Early fusion error was correctly classified by B in all seeds; Early→Late is a regression for seeds 42 and 1, and Late→Bacterial is a seed-1 regression. Full IDs and per-seed fixed/regressed lists are in the machine summary.

## Image-level review and limits

Four of six error images were directly inspected, selected after seeing their errors and labels. These are observations of appearances, not diagnosis, adjudication, localization, or evidence of what the classifier used:

- `12d44671…` (Early→Septoria, all seeds): one visually conspicuous round brown area with lighter surrounding color, on a leaf against a plain background. Lesion size, center/border and count could be useful review fields; this single image does not establish a small-lesion failure.
- `52a8729d…` (Septoria→Bacterial, all seeds): multiple dark areas and yellow/brown discoloration concentrated along part of the margin. Count, boundary and distribution could be reviewed, with visibility caveats.
- `73bbdca4…` (Early→Mosaic, all seeds): dark green leaf with limited conspicuous brown spotting in this view; texture and color vary across the leaf. Apparent low symptom visibility is a plausible review issue, not a verified error cause.
- `92a167f0…` (Late→Early, all seeds): mostly green leaf with darkened areas and a plain backdrop; visible symptom boundaries are not clear enough here to assert a diagnostic feature or cause.

The inspected samples all have controlled-looking backgrounds, but no paired background change, foreground mask, border score, saliency intervention or per-backbone token analysis was performed. Local/small-lesion, global color/texture, spatial-layout and background/framing sensitivity are therefore **unresolved**, not measured failure modes. Varying appearance across a few selected images is insufficient to justify a new spatial mechanism.

As a limited bridge to the next phase, independently trained historical B2 semantic-only classifiers got 2/5, 2/5 and 3/6 respective fusion errors correct for seeds 42/0/1. These are matched IDs from the existing B2 validation predictions, not a test of semantic causation or the new fusion teacher. Some errors are shared by visual and semantic predictions; overall B2 is much weaker on PV. A full paired disagreement audit and grounded description review remain necessary.

## Potential semantic fields to inspect

| Observed pair or question | Candidate observable fields, as hypotheses |
|---|---|
| Early/Septoria | lesion count and relative size; separate versus merging organization; center/border/internal pattern; spatial distribution |
| Septoria/Bacterial | spot count/density and shape, boundary definition, surrounding discoloration and distribution |
| Late/Early or Late/Bacterial | extent and distribution of irregular patches, boundary definition, visible center/border pattern |
| Early/Mosaic and general Mosaic | mottling scale and distribution, visible vein/interveinal relationship, deformation where clearly visible |
| Background/framing | visibility and image quality as separate metadata; not a disease descriptor or established shortcut |

The V3 pilot prompt and frozen V2 text remain unchanged. Candidate attributes should only be reviewed when visibly supported, without diagnosis or inference of invisible biological properties.
