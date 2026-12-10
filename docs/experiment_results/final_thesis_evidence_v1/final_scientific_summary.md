# Frozen thesis evidence summary

The investigated aligned DINOv2 + image-specific morphology fusion did not improve overall PlantVillage-to-PlantDoc robustness relative to the DINO-only linear baseline. Matched PlantDoc macro-F1 was 0.2850 ± 0.0160 for DINO-only, 0.2986 ± 0.0034 for semantic-only, and 0.2720 ± 0.0143 for fusion; the paired PV-to-PlantDoc gaps were 0.6947 ± 0.0212, 0.1371 ± 0.0026, and 0.7222 ± 0.0187, respectively. Semantic-only starts from substantially lower PV performance, so its smaller gap is not proof of superior robustness.

Semantic-only embeddings retained uneven field-domain class information. The fusion improvement over DINO-only seen on PV did not persist on average in PlantDoc. Fusion exceeded H, G and F target controls in all three seeds, but not the original DINO baseline overall; this is suggestive relative to controls, not proof of causal, visually grounded semantic contribution. Early-blight recall improved under fusion relative to DINO-only, while septoria and leaf-mold recall declined.

Distillation is not scientifically justified by the current evidence because the teacher did not demonstrate improved overall field robustness over DINO-only. PlantDoc had prior exposure through visual baselines and domain-shift diagnostics, although it was not used to tune the current semantic/fusion pipeline. Three seeds reuse the same target images; semantic exclusions may be nonrandom, generated descriptions have not been independently verified for visual grounding, and one shuffled assignment was used per seed. No statistical significance or causal claim is made.

Future work, if separately specified, may investigate image grounding, class-specific failure mechanisms, and independent external validation. None was tested or tuned here.
