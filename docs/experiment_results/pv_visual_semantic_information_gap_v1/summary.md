# PV visual–semantic information-gap audit

**Decision S2 — the frozen PV-only V3 pilot is justified as an information-quality test.** The near-ceiling visual model leaves too few errors to establish semantic complementarity reliably. This is not evidence that semantics is unnecessary, and the pilot cannot establish that V3 improves field robustness. V2/GTE and the selected visual representation remain frozen. The pilot was not run in this task.

## Alignment and method

Exactly 1,219 matched PV validation records were joined by `source_image_id`. For all three seeds, visual and existing B2 semantic-only prediction files contain the same unique IDs and ordering as the validation cohort; no missing, extra, duplicate, class-mismatched or semantic text-source-mismatched IDs were found. For every validation record, the provenance-selected, validation-passed original V2 structured response matches the matched `overall_summary` exactly. The V2 prompt, canonical GTE embedding, selected visual feature and frozen pilot prompt/cohort hashes match their expected values. See [alignment verification](alignment_verification.json).

The semantic comparator is the existing seed-matched **B2 semantic-only shared-latent classifier** using frozen GTE/V2 `overall_summary`; it is not a newly trained probe. The visual comparator is the selected three-backbone common-mapper checkpoint for each seed. Saved CSV predictions contain no confidence values. The observations show classifiers' agreement, not which words either classifier used. All visual-error summaries and original structured fields are in [visual_error_cases.csv](visual_error_cases.csv).

| Seed | Both correct | Visual correct / semantic wrong | Visual wrong / semantic correct | Both wrong |
|---:|---:|---:|---:|---:|
| 42 | 806 | 408 | 2 | 3 |
| 0 | 802 | 412 | 2 | 3 |
| 1 | 796 | 417 | 3 | 3 |
| Pooled image-seed observations | 2404 | 1237 | 7 | 9 |

The pooled denominator is 3,657 repeated image-seed observations, **not** 3,657 independent images. The seven visual-wrong/semantic-correct observations involve three unique images, of six unique visual-error images overall. Two images are visually wrong and semantically correct for all three seeds; one is wrong visually and correct semantically only in seed 1. The previous A2-based audit's six seed-42 rescues cannot be transferred to this stronger visual model.

## Every unique visual failure

The descriptions are model-generated reports, not independently adjudicated visual truth. They may contain cues relevant to a pair, but a correct semantic prediction does not show that those cues caused it.

| Source ID prefix (full IDs in CSV) | True → visual prediction (seeds with that error) | B2 semantic prediction 42 / 0 / 1 | V2 description and interpretation |
|---|---|---|---|
| `12d44671` | Early → Septoria (42,0,1) | Early / Early / Early | One circular lesion, dark center, yellow halo and edge location; no concentric rings stated. Potentially informative text; no causal attribution. |
| `60e0b3a3` | Early → Late (42,0,1) | Late / Late / Late | Large irregular left-side lesion and center/margin colors; original lesions field also reports smaller spots near edges, not explicit in summary. Both models wrong. |
| `73bbdca4` | Early → Mosaic (42,0,1) | Early / Early / Early | One small central lesion, darker center, slight puckering, and explicitly no visible mosaic-like mottling. Potentially informative negative and positive descriptions; grounding not established here. |
| `52a8729d` | Septoria → Bacterial (42,0,1) | Bacterial / Bacterial / Bacterial | Summary has concentrated spots and darker borders/lighter centers; structured field additionally says numerous, small and merging. Both models wrong. |
| `92a167f0` | Late → Early (42,0,1) | Bacterial / Bacterial / Bacterial | Summary has multiple spots, varying size and left-side distribution; original lesions field specifies small to medium. Both models wrong. |
| `7e944f67` | Late → Bacterial (1; visual correct 42,0) | Late / Late / Late | Irregular brown lesions near base, center/margin colors and surface changes. One seed-specific visual error; B2 correct. |

The reverse directions are tabulated separately: Septoria→Early, Mosaic→Early, and Bacterial→Septoria are absent, while Late→Early occurs in all three seeds; see [pair audit](confusion_pair_audit.csv) for precise directed counts. Zero is not evidence of general absence. No disease diagnosis was made from the descriptions. Four of these six error IDs belong to the previously frozen pilot; its selection used the older A2/B2 model and was not modified to fit the new errors.

## Pilot-cohort V2 information coverage

The 300-image pilot cohort is class-balanced and enriched with historical semantic errors; it is **not representative** of PV validation or field prevalence. As a reproducible screening aid, unvalidated, broad lexical markers were counted in the existing `overall_summary` and separately in the other V2 fields. These are marker rates, **not** rates of visible symptoms, correct descriptions, actual information loss or reliable field extraction. Marker matches can be negated, ambiguous or refer to an unrelated object. No-match means no match to these expressions, not an unknown clinical attribute. Unknown/ambiguous status and grounding were not manually assessed. Class-stratified counts, nonmatches and common marker wording appear in [coverage CSV](v2_information_coverage.csv); patterns are in the [audit script](../../../scripts/audit_pv_visual_semantic_information_gap_v1.py).

| Candidate field | Summary marker / 300 | Other structured fields marker / 300 | Structured marker with no summary marker / 300 |
|---|---:|---:|---:|
| lesion count | 188 | 243 | 57 |
| lesion relative size | 116 | 208 | 95 |
| symptom distribution | 283 | 299 | 16 |
| lesion organization | 2 | 33 | 31 |
| boundary definition | 12 | 42 | 33 |
| mottling scale | 9 | 5 | 5 |

The lexical mottling-scale proxy in particular often matches a size word near an unrelated spot mention, and cannot support a true scale-coverage estimate. The case-level contrasts above provide the stronger, still ungrounded, evidence that some structured wording is compressed in summaries. More structured output might improve consistency, but could also hallucinate, add noisy categories or reduce useful detail; the pilot must test that.

| V3 field | Current classification | Reason |
|---|---|---|
| lesion_count | STILL JUSTIFIED | Single/multiple cues occur in recurring cases; some structured count wording is omitted from summaries. |
| lesion_relative_size | STILL JUSTIFIED | Several cases use size; some specific size or additional spot wording is compressed. |
| symptom_distribution | WEAKLY JUSTIFIED | Location appears in the recurring summaries and the marker is common; standardization might help, but its omission is not established as a current visual failure. |
| lesion_organization | WEAKLY JUSTIFIED | One structured description says spots merge while its summary does not; no proof that this was visible or predictive. |
| boundary_definition | WEAKLY JUSTIFIED | Center/margin color is described, but visible transition sharpness is not consistently explicit; ground truth and utility unknown. |
| mottling_scale | CANNOT ASSESS BECAUSE VISUAL ERRORS ARE TOO FEW | One relevant summary says mottling was not visible; the lexical proxy is inadequate for determining scale or its visibility. |

Visibility remains separate quality metadata, not a new disease feature. These classifications justify evaluating the frozen schema, not modifying it or asserting that any particular field improves classification.

## Next step and safeguards

With separate authorization, run the **unchanged** frozen 300-image PV-only V3 protocol at `docs/experiment_results/pv_morphology_v3_pilot_v1/`, including the required independent blinded grounding audit before classification comparisons. Its last recorded state was 0 attempted, 0 generated, 300 pending; no generation occurred here. The exact model, temperature, output and cohort hashes remain frozen. No PlantDoc data was used for diagnosis, prompt development or this decision. Historical field results are exploratory context only. No new architecture, teacher, GPT call or distillation occurred.
