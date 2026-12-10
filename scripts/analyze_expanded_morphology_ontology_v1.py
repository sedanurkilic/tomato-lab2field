"""Frozen, offline original-development ontology feasibility/ablation experiment.

Run from any directory with Python 3; standard library only. No inference or
training. Only declared original-development JSON/JSONL inputs are opened.
"""
import copy
import hashlib
import json
import re
import statistics
from collections import Counter
from pathlib import Path

import audit_v2_morphology_cue_coverage as historical
import audit_v2_canonical_information_loss as inventory
import analyze_canonical_morphology_representation as canonical

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'docs/experiment_results/pv_vlm_morphology_cue_audit'
INPUTS = {
    'v2': historical.SOURCE,
    'coverage': AUDIT / 'coverage_audit.json',
    'canonical': AUDIT / 'canonical_28d_diagnostic.json',
    'information_loss': AUDIT / 'information_loss_audit.json',
    'v2_field_reference': historical.SOURCE.with_name('field_diagnostics.json'),
}
OUTPUT = ROOT / 'docs/experiment_results/pv_vlm_expanded_ontology_v1/expanded_ontology_v1_diagnostic.json'
BLOCKS = {
    'pathology_appearance': list(canonical.CUES[:11]) + ['dark_brown_black_discoloration'],
    'count_size': ['multiple_lesions', 'numerous_lesions', 'small_lesion_size',
                   'medium_lesion_size', 'mixed_lesion_sizes'],
    'distribution_geometry': ['scattered_distribution', 'clustered_distribution',
                              'localized_distribution', 'widespread_distribution'],
    'leaf_relative_location': ['margin_associated', 'vein_associated'],
    'organization_texture_deformation': ['coalescing_lesions', 'rough_surface_texture',
                                         'leaf_curling', 'leaf_narrowing', 'other_leaf_deformation'],
}
CUES = tuple(c for block in BLOCKS.values() for c in block)
STATES = ('supported', 'uncertain', 'not_observed')
MAPPING = canonical.MAPPING
DEFERRED = {
    'uneven_distribution': 'Too generic; overlaps several distribution states.',
    'large_lesion_size': 'Redundant with compound large_irregular_blotches in v1.',
    'upper_leaf_associated': 'Orientation/framing shortcut risk; ambiguous leaf-relative meaning.',
    'central_associated': 'Leaf center versus lesion center and framing ambiguity.',
    'tip_associated': 'Deferred to avoid uncertain tip/edge distinctions in this first expansion.',
    'interveinal_associated': 'Deferred pending cleaner distinction from vein association and mottling.',
    'raised_surface_texture': 'Lighting, relief and deformation ambiguity.',
    'single_large_contiguous_lesion': 'Compound/redundant with size, blotch and organization concepts.',
    'patch_like_discoloration': 'Generic and overlaps yellowish patches and discoloration.',
}
# Freeze before extraction/metrics. Historical 13 unchanged cues retain legacy
# partial-evidence semantics (an explicitly documented exception to new-cue rules).
RULES = {}
for cue in CUES:
    if cue in historical.RULES:
        RULES[cue] = {
            'engine': 'historical.audit_fields',
            'positive_patterns': historical.RULES[cue]['full'],
            'partial_uncertain_patterns': historical.RULES[cue]['partial'],
            'fields': historical.FIELDS,
            'uncertainty_pattern': historical.WEAK,
            'negation_pattern': historical.NEG_PREFIX,
            'exclusions': 'Exact historical clause negation; full compound attributes required for supported.',
            'ambiguity_risk': 'Inherited bounded gaps, partial composite evidence and conservative negation scope.',
        }
    else:
        source = 'merging_coalescing_lesions' if cue == 'coalescing_lesions' else cue
        if source in inventory.RULES:
            spec = copy.deepcopy(inventory.RULES[source])
            RULES[cue] = {
                'engine': 'expanded_v1', 'positive_patterns': spec['patterns'],
                'fields': spec['fields'], 'guard': spec['guard'],
                'partial_uncertain_patterns': [], 'uncertainty_pattern': inventory.WEAK,
                'negation_pattern': inventory.NEG,
                'exclusions': 'No implication from another cue; explicit local text only.',
                'ambiguity_risk': spec['extraction_ambiguity_risk'] + ': bounded lexical scope; not syntax/image verified.',
            }

RULES['other_leaf_deformation'] = {
    'engine': 'expanded_v1', 'fields': inventory.SURFACE_FIELDS,
    'positive_patterns': [r'\b(?:wrinkl(?:ed|ing)|pucker(?:ed|ing)|shrivel(?:ed|ing)|buckl(?:ed|ing)|twist(?:ed|ing))\b'],
    'partial_uncertain_patterns': [], 'uncertainty_pattern': inventory.WEAK,
    'negation_pattern': inventory.NEG, 'guard': None,
    'exclusions': 'Generic deformation alone, irregular edges, curling and narrowing excluded; another explicit shape change required.',
    'ambiguity_risk': 'Generic deformation may describe curling; exclude it even if this loses unspecified shape evidence.',
}
# Count policy: explicit numerosity also supports multiplicity by the SAME text
# pattern, never by propagating a state from another cue. Plain plural alone is
# insufficient. This avoids assuming every plural generic reference is a count.
count_noun = r'\b(?:spots|lesions)\b'
RULES['numerous_lesions']['positive_patterns'] = [
    r'\b(?:numerous|many|abundant)\b[^.;]{0,70}' + count_noun,
    r'\bdens(?:e|ely)\b[^.;]{0,25}\b(?:spots|lesions)\b',
    r'\b(?:spots|lesions)\s+(?:are\s+)?densely\s+packed\b',
]
RULES['multiple_lesions']['positive_patterns'] = [
    r'\b(?:multiple|several|two|three|four|five|few)\b[^.;]{0,60}' + count_noun,
] + RULES['numerous_lesions']['positive_patterns']
RULES['multiple_lesions']['exclusions'] += ' Plain plural without explicit cardinality excluded; numerosity vocabulary explicitly included a priori.'
RULES['small_lesion_size']['exclusions'] += ' May overlap small_dark_spots; color is not required here.'
# Remove the inventory's upper-half coordinate alternative. Only leaf-relative
# margins/veins with lesion/color subject are admissible; lesion borders excluded.
RULES['margin_associated']['positive_patterns'] = [
    r'\b(?:near|along|on|towards?|at|including)\s+(?:the\s+)?leaf\s+(?:edges?|margins?)\b',
    r'\b(?:near|along|on|towards?|at|including)\s+(?:the\s+)?(?:edges?|margins?)\b',
    r'\b(?:leaf\s+)?(?:edges?|margins?)\s+and\s+tips?\b',
]
RULES['margin_associated']['exclusions'] += ' Image edges, lesion borders and deformation-only location excluded; unqualified edges require leaf context.'
RULES['rough_surface_texture']['exclusions'] += ' Rough wording only; no inference from lighting, wrinkling, raised areas or curling.'
RULES['coalescing_lesions']['exclusions'] += ' Mere multiplicity excluded; requires lesion/spot/blotch context.'
RULES['dark_brown_black_discoloration']['exclusions'] += ' Broad discoloration wording; no inference from dark lesion centers/borders alone.'
NEW_WEAK = inventory.WEAK[:-3] + r'|weak(?:ly)?)\b'
for spec in RULES.values():
    if spec['engine'] == 'expanded_v1':
        spec['uncertainty_pattern'] = NEW_WEAK
ABLATIONS = {
    'full': [],
    'A_remove_count_size': BLOCKS['count_size'],
    'B_remove_distribution': BLOCKS['distribution_geometry'],
    'C_remove_leaf_relative_location': BLOCKS['leaf_relative_location'],
    'D_remove_organization_texture': ['coalescing_lesions', 'rough_surface_texture'],
    'E_pathology_deformation_only': BLOCKS['count_size'] + BLOCKS['distribution_geometry']
                                  + BLOCKS['leaf_relative_location'] + ['coalescing_lesions', 'rough_surface_texture'],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(fields):
    """Text-only interface: never accepts image IDs or labels."""
    old = historical.audit_fields(fields)
    result = {c: copy.deepcopy(old[c]) for c in CUES if c in old}
    for cue, rule in RULES.items():
        if rule['engine'] != 'expanded_v1':
            continue
        evidence = []
        for field in rule['fields']:
            for snippet in inventory.split_clauses(fields[field]):
                lower = snippet.lower()
                for pattern in rule['positive_patterns']:
                    for match in re.finditer(pattern, lower):
                        prefix, suffix = lower[:match.start()], lower[match.end():]
                        neg = bool(re.search(inventory.NEG, prefix)) or bool(
                            re.match(r'\s*(?:is|are)\s+not\s+visible\b', suffix))
                        local = re.split(r',|\band\b|\bwith\b', prefix)[-1][-35:]
                        weak = bool(re.search(NEW_WEAK, local + ' ' + match.group()))
                        weak |= bool(re.search(r'\b(?:unclear|indistinct|not (?:clearly|distinctly) (?:visible|distinguishable))\b', suffix))
                        # Explicit weak positive phrasing is uncertain; bare
                        # 'not clearly visible' without a positive indication is
                        # still negated. Retain rejection for human audit.
                        weak |= bool(re.match(r'(?:fewer|less)\b', lower))
                        rejected = None
                        subject = r'\b(?:lesions?|spots?|blotches|discoloration|yellow(?:ing)?|color|mottl\w*|necrosis|necrotic|patches|damage)\b'
                        if rule.get('guard') == 'spatial':
                            if not re.search(subject, lower):
                                rejected = 'location_without_lesion_or_color_subject'
                            if cue == 'vein_associated' and re.match(r'fewer|less', lower):
                                rejected = 'reduced_presence_not_positive_vein_association'
                            if cue == 'margin_associated':
                                if re.search(r'\bimage\b', lower) or not re.search(r'\bleaf\b', fields[field].lower()):
                                    rejected = 'requires_leaf_context_and_no_image_edge'
                                if re.search(r'\b(?:lesion|spot)\s+(?:edges?|margins?)\b', match.group()):
                                    rejected = 'lesion_edge_not_leaf_margin'
                        if cue in ('scattered_distribution', 'clustered_distribution', 'localized_distribution',
                                   'widespread_distribution', 'coalescing_lesions') and not re.search(subject, lower):
                            rejected = 'requires_lesion_or_color_context'
                        if cue == 'coalescing_lesions' and not re.search(r'\b(?:lesions?|spots?|blotches)\b', lower):
                            rejected = 'requires_lesion_spot_or_blotch_context'
                        state = 'not_observed' if neg or rejected else ('uncertain' if weak else 'supported')
                        evidence.append(dict(field=field, snippet=snippet, matched_text=match.group(),
                                             pattern=pattern, state=state,
                                             reason=rejected or ('explicit_negative' if neg else 'weak_expression' if weak else 'explicit_positive')))
        result[cue] = {'state': next((s for s in STATES[:2] if any(e['state'] == s for e in evidence)), 'not_observed'),
                       'evidence': evidence, 'reason': 'matched_evidence' if evidence else 'no_pattern_match_in_applicable_fields'}
    return {c: result[c] for c in CUES}, old


def diagnostic(vectors, labels, ids, classes):
    zeros = [image_id for image_id, vector in zip(ids, vectors) if not any(vector)]
    if zeros:
        return {'status': 'stopped_zero_vectors', 'zero_vector_ids': zeros}
    confusion = [[0] * len(classes) for _ in classes]
    predictions = []
    for i, (v, label) in enumerate(zip(vectors, labels)):
        prototypes = {c: canonical.mean_vector([x for j, (x, y) in enumerate(zip(vectors, labels)) if j != i and y == c]) for c in classes}
        sizes = {c: sum(j != i and y == c for j, y in enumerate(labels)) for c in classes}
        assert sizes[label] == 4 and all(n == 5 for c, n in sizes.items() if c != label)
        assert all(any(p) for p in prototypes.values())
        scores = {c: canonical.cosine(v, prototypes[c]) for c in classes}
        tied = [c for c in classes if scores[c] == max(scores.values())]
        prediction = tied[0]
        predictions.append(dict(image_id=ids[i], predicted_class=prediction, cosine_scores=scores,
                                max_score_tied_classes=tied, prototype_image_counts=sizes))
        confusion[classes.index(label)][classes.index(prediction)] += 1
    recall, f1 = {}, []
    for k, c in enumerate(classes):
        tp = confusion[k][k]
        actual, predicted = sum(confusion[k]), sum(row[k] for row in confusion)
        recall[c] = tp / actual
        f1.append(2 * tp / (actual + predicted) if actual + predicted else 0.)
    return dict(status='completed', metrics=dict(accuracy=sum(confusion[k][k] for k in range(6))/30,
                macro_f1=statistics.mean(f1), balanced_accuracy=statistics.mean(recall.values())),
                per_class_recall=recall,
                confusion_matrix=dict(rows='ground_truth', columns='predicted', class_order=classes, counts=confusion),
                per_image=predictions, exact_prediction_tie_count=sum(len(p['max_score_tied_classes']) > 1 for p in predictions))


def activity(vectors, names):
    indices = [CUES.index(c) for c in names]
    supported = [sum(v[2*j] for j in indices) for v in vectors]
    uncertain = [sum(v[2*j+1] for j in indices) for v in vectors]
    return dict(supported=canonical.stats(supported), uncertain=canonical.stats(uncertain),
                total_active=canonical.stats([s+u for s, u in zip(supported, uncertain)]))


def top(profile, offset, names=CUES):
    ranked = sorted([dict(cue=c, frequency=profile[2*CUES.index(c)+offset]) for c in names], key=lambda r: -r['frequency'])
    ranked = [r for r in ranked if r['frequency'] > 0]
    cutoff = ranked[min(4, len(ranked)-1)]['frequency'] if ranked else 0
    return [r for r in ranked if r['frequency'] >= cutoff]


def main():
    raw = {k: path.read_bytes() for k, path in INPUTS.items()}
    rows = [json.loads(line) for line in raw['v2'].decode().splitlines() if line.strip()]
    refs = {k: json.loads(b) for k, b in raw.items() if k != 'v2'}
    expected = {f'pv_desc_{i:03d}' for i in range(1, 31)}
    indexed = {}
    for key, records in [('v2', rows)] + [(k, refs[k]['per_image']) for k in ('coverage', 'canonical', 'information_loss')]:
        assert len(records) == 30 and {r['image_id'] for r in records} == expected, key
        indexed[key] = {r['image_id']: r for r in records}
        counts = Counter(r['hidden_ground_truth_class'] for r in records)
        assert len(counts) == 6 and set(counts.values()) == {5}, (key, counts)
    assert len({r['source_image_id'] for r in rows}) == 30
    assert refs['coverage']['source_sha256'] == digest(raw['v2'])
    assert refs['canonical']['input_sha256'] == digest(raw['coverage'])
    for key, other in [('v2', 'v2'), ('coverage', 'coverage'), ('diagnostic', 'canonical')]:
        assert refs['information_loss']['inputs'][key]['sha256'] == digest(raw[other])
    assert tuple(refs['canonical']['cue_order']) == canonical.CUES
    assert refs['canonical']['state_mapping'] == MAPPING
    for row in rows:
        image_id = row['image_id']
        assert all(indexed[k][image_id]['hidden_ground_truth_class'] == row['hidden_ground_truth_class'] for k in indexed)
        assert row['experiment_id'] == 'pv_structured_v2_150_field_mean_v1'
        assert row['completed'] and row['parse_valid'] and row['validation_pass']
        assert set(row['fields']) == set(historical.FIELDS)
        assert all(isinstance(v, str) and v.strip() for v in row['fields'].values())
        old = indexed['coverage'][image_id]['cues']
        assert set(old) == set(canonical.CUES)
        assert indexed['canonical'][image_id]['vector_28d'] == [x for c in canonical.CUES for x in MAPPING[old[c]['state']]]
    classes = sorted(counts)
    assert refs['canonical']['protocol']['class_order'] == classes
    assert refs['v2_field_reference']['sample_count'] == 30 and refs['v2_field_reference']['class_order'] == classes
    assert len(CUES) == len(set(CUES)) == 28 and set(RULES) == set(CUES)
    for rule in RULES.values():
        for pattern in rule['positive_patterns']:
            re.compile(pattern)
    frozen = dict(cue_order=CUES, blocks=BLOCKS, rules=RULES, ablations=ABLATIONS)
    freeze_hash = digest(json.dumps(frozen, sort_keys=True).encode())
    print('Validation PASS: original 30 unique V2/source identities, 6 classes x 5; reference identity/label/hash chains match.', flush=True)
    print('Frozen before extraction/metrics:', freeze_hash, '\nCue order:', ', '.join(CUES), flush=True)
    # Neither labels nor IDs are supplied to either extraction engine.
    extracted = [extract(row['fields']) for row in rows]
    discrepancies, deformation_changes = [], []
    for row, (new, replay) in zip(rows, extracted):
        old = indexed['coverage'][row['image_id']]['cues']
        for cue in canonical.CUES:
            if replay[cue]['state'] != old[cue]['state']:
                discrepancies.append(dict(image_id=row['image_id'], cue=cue, frozen_state=old[cue]['state'], replay_state=replay[cue]['state']))
        for cue in set(CUES) & set(canonical.CUES):
            assert new[cue]['state'] == old[cue]['state'], (row['image_id'], cue)
        if new['other_leaf_deformation']['state'] != old['leaf_deformation']['state']:
            deformation_changes.append(dict(image_id=row['image_id'], historical_leaf_deformation=old['leaf_deformation']['state'],
                                            expanded_other_leaf_deformation=new['other_leaf_deformation']['state']))
    # Historical disagreements are reported, never silently overwritten.
    assert not discrepancies, f'Historical replay mismatch; stop: {discrepancies}'
    ids = [r['image_id'] for r in rows]
    labels = [r['hidden_ground_truth_class'] for r in rows]
    vectors = [[x for c in CUES for x in MAPPING[new[c]['state']]] for new, _ in extracted]
    assert all(len(v) == 56 and set(v) <= {0, 1} for v in vectors)
    assert all(not (v[j] and v[j+1]) for v in vectors for j in range(0, 56, 2))
    images = [dict(image_id=r['image_id'], source_image_id=r['source_image_id'], hidden_ground_truth_class=label,
                   cues=new, vector_56d=v) for r, label, (new, _), v in zip(rows, labels, extracted, vectors)]
    coverage = {}
    for cue in CUES:
        count = Counter(new[cue]['state'] for new, _ in extracted)
        active = count['supported'] + count['uncertain']
        coverage[cue] = {**{s+'_count': count[s] for s in STATES}, 'supported_or_uncertain_count': active,
                         'supported_or_uncertain_rate': active/30}
    total = [sum(v) for v in vectors]
    zero_cues = [c for c in CUES if coverage[c]['supported_or_uncertain_count'] == 0]
    sparsity = dict(by_block={b: activity(vectors, names) for b, names in BLOCKS.items()},
                    all_cues=activity(vectors, CUES), constant_zero_cues=zero_cues,
                    constant_zero_cue_count=len(zero_cues),
                    constant_zero_channel_count=sum(not any(v[j] for v in vectors) for j in range(56)),
                    highest_activity_image_ids=[i for i, n in zip(ids, total) if n == max(total)],
                    lowest_activity_image_ids=[i for i, n in zip(ids, total) if n == min(total)],
                    per_image_activity=[dict(image_id=i, supported=sum(v[::2]), uncertain=sum(v[1::2]), total=sum(v)) for i, v in zip(ids, vectors)],
                    mean_active_cue_fraction=statistics.mean(total)/28,
                    mean_active_channel_fraction=statistics.mean(total)/56,
                    density_interpretation='Descriptive fractions only; no tuned excessive-density threshold. Mutually exclusive channels cap channel occupancy at 50%.')
    results = {}
    for name, removed in ABLATIONS.items():
        masked = [[0 if CUES[j//2] in removed else x for j, x in enumerate(v)] for v in vectors]
        results[name] = dict(zeroed_cues=removed, dimensions_retained_as=56, **diagnostic(masked, labels, ids, classes))
    full = results['full']
    zeros = [i for i, v in zip(ids, vectors) if not any(v)]
    pairwise = {'status': 'stopped_zero_vectors'}
    if not zeros:
        same, different = [], []
        for i in range(30):
            for j in range(i+1, 30):
                (same if labels[i] == labels[j] else different).append(canonical.cosine(vectors[i], vectors[j]))
        assert len(same) == 60 and len(different) == 375
        pairwise = dict(same_class=canonical.stats(same), different_class=canonical.stats(different),
                        cosine_gap=statistics.mean(same)-statistics.mean(different))
    # Replay the historical diagnostic, rather than merely trusting its metrics.
    old_vectors = [indexed['canonical'][i]['vector_28d'] for i in ids]
    replay_diag = diagnostic(old_vectors, labels, ids, classes)
    assert replay_diag['metrics'] == refs['canonical']['metrics']
    assert replay_diag['confusion_matrix'] == refs['canonical']['confusion_matrix']
    for p in replay_diag['per_image']:
        old = indexed['canonical'][p['image_id']]
        assert p['predicted_class'] == old['predicted_class'] and p['cosine_scores'] == old['cosine_scores']
    summary_ref = next(r for r in refs['v2_field_reference']['single_field_results'] if r['name'] == 'overall_summary')
    expanded_only = [c for c in CUES if c not in canonical.CUES and c != 'other_leaf_deformation']
    profiles = {}
    for label in classes:
        profile = canonical.mean_vector([v for v, y in zip(vectors, labels) if y == label])
        combined = [profile[j] + profile[j+1] for j in range(0, 56, 2)]
        combined_profile = [x for value in combined for x in (value, 0)]
        profiles[label] = dict(image_count=5, mean_vector_56d=profile, top_supported=top(profile, 0),
                               top_uncertain=top(profile, 1), strongest_expanded_only=top(combined_profile, 0, expanded_only))
    comparisons = {'canonical_14cue_28d': refs['canonical']['metrics'],
                   'v2_overall_summary_siglip': {k: summary_ref[k] for k in ('accuracy', 'macro_f1', 'balanced_accuracy')}}
    confusion_changes = []
    if full['status'] == 'completed':
        for a, b in [(0, 4), (1, 2), (3, 5)]:
            for source, target in [(a, b), (b, a)]:
                confusion_changes.append(dict(true_class=classes[source], predicted_class=classes[target],
                    old_28d_count=refs['canonical']['confusion_matrix']['counts'][source][target],
                    expanded_56d_count=full['confusion_matrix']['counts'][source][target]))
    limitations = [
        'Source-side original 30-image development feasibility/ablation study, not confirmation or a final classifier.',
        'No new inference, SigLIP encoding, training, fusion, distillation, confirmation samples or PlantDoc access.',
        'not_observed means no positive textual support under these rules, never biological absence.',
        'Text evidence is not independently image-verified pathology truth; labels only aggregate after extraction.',
        'Inherited 13 cues preserve historical partial-evidence uncertainty, even where it lacks a hedge; new cues require explicit feature evidence.',
        'other_leaf_deformation intentionally changes the old generic deformation definition; comparison is not a pure append-only dimensional expansion.',
        'Regex bounded gaps and conservative negation may over-scope coordinated clauses, miss synonyms/long-distance hedges or associate different objects.',
        'The two-channel representation separates support/uncertainty; it does not weight confidence or model absence.',
        'Family removals are exploratory structure diagnostics; changes are not causal feature importance. Cues overlap and pairs are dependent.',
        'No significance, field robustness, domain-gap reduction, teacher quality or distillation benefit established.',
        'Cosine-gap magnitudes across representation spaces do not establish superiority; five examples/class yield unstable recalls.',
    ]
    scripts = [Path(__file__), Path(historical.__file__), Path(inventory.__file__), Path(canonical.__file__)]
    report = dict(experiment_id='pv_v2_expanded_morphology_geometry_ontology_v1', status=full['status'],
        experiment_date='2026-12-01', scope='source-side development representation feasibility and predefined exploratory ablations',
        inputs={k: dict(path=str(INPUTS[k].relative_to(ROOT)), sha256=digest(b)) for k, b in raw.items()},
        script_hashes={str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in scripts},
        validation=dict(image_count=30, unique_source_image_count=30, class_count=6, class_counts=dict(sorted(counts.items())),
                        same_original_development_ids=True, reference_hash_chains_match=True, old_28d_metrics_scores_predictions_reproduced=True),
        ontology=dict(version='Expanded Ontology v1', cue_order=CUES, families=BLOCKS, deferred_cues=DEFERRED,
                      feature_order=[f'{c}.{s}_channel' for c in CUES for s in STATES[:2]], state_mapping=MAPPING,
                      frozen_before_metrics_sha256=freeze_hash),
        extraction=dict(version='expanded_v1_rules_1', rules=RULES,
                        aggregation='supported > uncertain > not_observed across fields; negated/rejected matches retained.',
                        new_cue_negation='Clause prefix negation or immediate is/are not visible suffix wins; split using inventory.split_clauses.',
                        uncertainty='Local last 35 prefix characters after comma/and/with plus match; explicit weak suffix; fewer/less comparative uncertain.',
                        historical_semantics='Historical audit_fields is used unchanged for the 13 identically named cues. Full/partial and clause rules are preserved.',
                        explicit_overlap_policy='Numerosity vocabulary independently matches multiple and numerous; small dark spots may also match size. No automatic cue-state propagation.'),
        historical_comparison=dict(replayed_14cue_disagreements=discrepancies, shared_13cue_disagreements=[],
                                   intentional_deformation_definition_changes=deformation_changes,
                                   historical_states_and_files_modified=False),
        protocol=dict(class_order=classes, own_class_prototype_count=4, other_class_prototype_count=5,
                      prototypes='Arithmetic mean of raw binary vectors; exclude query from every class before cosine.',
                      tie_rule='Exact max: first class in sorted historical class order.', ddof=1,
                      pairwise='Unique unordered i<j pairs, no diagonal.', profile_top_rule='Top five positive frequencies including all fifth-place ties; expanded-only ranked by S+U.'),
        zero_vector_check=dict(count=len(zeros), image_ids=zeros), per_image=images, coverage=coverage, sparsity=sparsity,
        pairwise_geometry=pairwise, full_loo_diagnostic=full, ablations={k: v for k, v in results.items() if k != 'full'},
        per_class_profiles=profiles, development_references=comparisons, requested_confusion_changes=confusion_changes,
        limitations=limitations)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    print('Historical 14-cue replay disagreements:', discrepancies)
    print('Intentional other-deformation changes:', json.dumps(deformation_changes))
    print('Coverage S / U / not_observed / S+U:')
    for cue, c in coverage.items():
        print(cue, *[c[s+'_count'] for s in STATES], f"{c['supported_or_uncertain_rate']:.1%}")
    print('Sparsity:', json.dumps(sparsity))
    print('Pairwise:', json.dumps(pairwise))
    print('Class order:', classes)
    for name, r in results.items():
        print(name, json.dumps({k: v for k, v in r.items() if k != 'per_image'}))
    print('Development references:', json.dumps(comparisons))
    print('Confusion changes:', json.dumps(confusion_changes))
    print('Limitations:', '\n'.join(limitations))
    print('Output:', OUTPUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
