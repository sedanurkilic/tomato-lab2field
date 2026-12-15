# Tez çalışması — oturum kapanışı ve devam kaydı

**Kayıt tarihi:** 8 Aralık 2026, Europe/Istanbul. Kullanıcının kapanış taslağında 7 Aralık tarihi vardı; repo günlüğünde ana deney ve dış değerlendirme 7 Aralık, PV metin-encoder benchmark kaydı ise 8 Aralık olarak yer alıyor. Bu nedenle tek bir 7 Aralık tarihi bütün çalışmayı doğru kapsamıyor. Saat sınırına yakın kayıtlar için araştırma günlüğündeki tarihler esas alınmıştır.

## Soru, kapsam ve korunacak veri

Ana soru, görüntüye özgü semantik morfolojinin frozen görsel temsillere göre PlantVillage (PV) → PlantDoc (PD) laboratuvar-saha geçişinde dayanıklılığı artırıp artırmadığıdır. PV üzerinde yüksek skor tek başına ana hedef değildir. GPT-4.1-mini'ye hastalık sınıfı verilmeden görünür morfoloji betimletilmiş; frozen V2 yapılandırılmış yanıtın `overall_summary` alanı kullanılmıştır. Üretilmiş metinler ve önceki tüm SigLIP artifact'ları değişmeden korunur; GPT'ye hastalık tahmini yaptırılmış olduğu varsayılmamalıdır. Metinlerin görsel olarak doğru/grounded olduğu bağımsız biçimde kanıtlanmış değildir.

PV kapsamı 8.132 görüntü, 8.096 geçerli semantik kayıt ve 36 dışlamadır; matched bölünme 5.670 train / 1.219 validation / 1.207 testtir. Kayıt: `docs/experiment_results/pv_v2_matched_semantic_dataset/`. Daha önce tamamlanmış frozen external değerlendirmede desteklenen PD 603, valid 599, dışlanan 4'tür (iki bacterial spot, iki late blight); karşılaştırmalar 599 ortak örneğe dayanır. Eksikliklerin rastgele olduğu varsayılmadı. Bu kapanış çalışmasında PD verisi işlenmedi, yalnızca daha önce kaydedilmiş sonuç özetlerine başvuruldu.

## Tamamlanmış ana deney ve düzeltilmiş yorum

İlk C yöntemi, görüntü ID'si üzerinden eşleşmiş DINO CLS ve SigLIP pooled text vektörlerine ayrı öğrenilmiş projeksiyonlar uygulayan **projected feature-concatenation / late fusion** modelidir. İki encoder frozen'dır; explicit cross-attention, patch–text token etkileşimi veya bağımsız bir visual grounding gösterimi yoktur. Projeksiyonların ve ortak sınıflandırıcının öğrenilmesi, örneklerin ID ile eşlenmesi ve implicit etkileşimden farklı bir explicit token alignment kanıtı değildir.

A/B doğrusal başlıkları 4.614, C ve mimari kontroller H/G/F 527.622 trainable parametredir. PV test Macro-F1, ortalama ± örneklem SD: A DINO `0.9798 ± 0.0052`, B SigLIP `0.4357 ± 0.0059`, C `0.9941 ± 0.0045`, H çift DINO `0.9942 ± 0.0032`, G sıfır semantik `0.9957 ± 0.0007`, F karıştırılmış semantik `0.9895 ± 0.0036`. C > A sonucu tek başına semantik katkı göstermez; C, H ve G'yi seed'ler boyunca tutarlı geçmemiştir. G'de semantik projeksiyonun sıfır girdiyle çarpılan ağırlıkları sayılmış olsa da çıktıyı etkilemez; eşit parametre sayısı eşit işlevsel kapasite demek değildir. Kaynaklar: `docs/experiment_results/pv_matched_abc_v1/`, `docs/experiment_results/pv_matched_controls_v1/`, `docs/experiment_results/pv_matched_exact_controls_v1/`.

Frozen dış değerlendirme ortalamaları:

| Model | PV Macro-F1 | PD Macro-F1 | PV→PD gap |
|---|---:|---:|---:|
| A DINO-only | 0.9798 | 0.2850 | 0.6947 |
| B semantic-only | 0.4357 | 0.2986 | 0.1371 |
| C eşleşmiş fusion | 0.9941 | 0.2720 | 0.7222 |
| H çift DINO | 0.9942 | 0.2651 | 0.7291 |
| G sıfır semantik | 0.9957 | 0.2610 | 0.7347 |
| F karıştırılmış semantik | 0.9895 | 0.2623 | 0.7272 |

Önceden belirlenmiş genel saha robustness ölçütü karşılanmadı: C, A'yı ortalamada geçmedi ve daha küçük gap göstermedi. B'nin gap'inin küçük olması, çok daha düşük PV başlangıcı nedeniyle tek başına üstün robustness kanıtı değildir. B saha metinlerinde sınıfla ilişkili bilgi taşır. C, PD'de H/G/F'yi üç seed'in her birinde geçmiştir; bu, ilgili kontrol karşılaştırmalarında semantik katkı olasılığıyla uyumlu bir gözlemdir, fakat nedenselliği veya görsel grounding'i kanıtlamaz. C−A PD recall ortalamaları early blight `+0.1061`, late blight `+0.0183`, septoria `−0.0711`, leaf mold `−0.0440`; etkiler sınıflara ve seed'e göre değişir. Üç seed aynı saha kümesini paylaşır; istatistiksel anlamlılık iddiası yapılmaz. Kaynak: `docs/experiment_results/plantdoc_external_frozen_v1/result_summary.json`; dondurulmuş ana tez paketi: `docs/experiment_results/final_thesis_evidence_v1/`.

PlantDoc geçmişte görsel baseline ve domain-shift incelemelerinde görülmüştü; tarihsel olarak hiç kullanılmamış değildir. İlk frozen semantik/fusion hattının seçimi veya tuning'i için kullanılmadığı önceki kayıtlarda belirtilmiştir. **Artık sonuçları görülmüş olduğundan**, bundan sonraki yöntemler post-hoc exploratory extension olarak belirtilmeli; PD mimari seçimi, hiperparametre ayarı, model seçimi veya tekrar-deneme için kullanılmamalıdır. Gerçekten bağımsız saha doğrulaması için gelecekte ayrı, bağımsız bir benchmark gerekir. Hiçbir yeni yöntem geliştirme kararı bu kayıtta performans olarak doğrulanmış sayılmaz.

Distillation başlatılmadı: mevcut concat teacher, DINO-only'ye kıyasla genel saha dayanıklılığı göstermedi. Yalnızca ileride uygun biçimde doğrulanmış bir multimodal teacher oluşursa, bağımsız deployment uzantısı olarak yeniden değerlendirilebilir.

## PV frozen text-encoder benchmark

Mevcut frozen metinler ve matched PV kümesi üzerinde beş frozen encoder aynı 768→6 doğrusal probe ile karşılaştırıldı. Seed'ler `42,0,1`; AdamW lr `0.001`, weight decay `0.0001`, batch `256`, max `50` epoch, patience `5`, validation Macro-F1 ile seçim. GTE seçim kararı test sonuçları değerlendirilmeden önce validation ortalamasına göre `docs/experiment_results/pv_text_encoder_benchmark_v1/validation_selection.json` içinde kilitlendi (SHA256 `8d8a7556473f9ff00baad702ce089b2ad7671837420d7c1dcc0d6dc7ec722bc8`).

| Encoder | Validation Macro-F1 | Matched test Macro-F1 |
|---|---:|---:|
| SigLIP | 0.4478 ± 0.0023 | 0.4357 ± 0.0059 |
| E5 | 0.4490 ± 0.0034 | 0.4275 ± 0.0069 |
| BGE | 0.4924 ± 0.0012 | 0.5101 ± 0.0004 |
| **GTE** | **0.5133 ± 0.0117** | **0.5332 ± 0.0157** |
| Sentence-T5 | 0.4074 ± 0.0036 | 0.4085 ± 0.0037 |

GTE `Alibaba-NLP/gte-base-en-v1.5`, revision `a829fd0e060bb84554da0dfd354d0de0f7712b7f`, her validation seed'inde ilk sıradaydı; SigLIP'e göre validation farkı +0.0655, betimleyici test farkı +0.0975. Bu, **sabit probe altında GTE kodlamasının aynı metindeki sınıf bilgisini daha erişilebilir kıldığını** gösterir; SigLIP'in ilk fusion sistemindeki nedensel bottleneck olduğunu veya GTE'nin saha robustness'ını artıracağını kanıtlamaz. 14/15 koşu 50 epoch sınırına ulaştı; PV test daha önce projede incelenmişti. Üç seed ortak veri kullanır. Hiçbir metin truncate edilmedi; SigLIP'te 84 metin eski lossless chunking ile işlendi, diğer encoder girdileri limitlerine sığdı. Farklı modellerin kendi önerilen pooling/prefix işlemleri kullanıldı. Ayrıntılar, tüm model revision'ları, token audit'i ve tablo/prediction'lar: `docs/experiment_results/pv_text_encoder_benchmark_v1/summary.md` ve aynı dizindeki `frozen_config.json`.

Mevcut SigLIP embedding'i `artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt`, SHA256 `36729f33302de7267e3cf2cf7a2fc21df2ebc99d6c250f9eca6127d5fa59e2c2`; yeni GTE sentence embedding'i `artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt`, SHA256 `3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448`. Canonical DINO CLS `artifacts/dinov2_pv_canonical/pv_cls_features.pt`, SHA256 `0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8`; pinned model ve ön işleme `docs/experiment_results/dinov2_pv_canonical/summary.json` içinde. GTE'nin reviewed legacy kod revision'ı `40ced75c3017eb27626c9d4ea981bde21a2662f4`; kod ve hash kayıtları `docs/experiment_results/pv_text_encoder_benchmark_v1/gte_code_manifest.json`. Sentence-T5 extraction için geçici `/private/tmp/pv_text_benchmark_deps` kullanılmıştır; geçici dizinin gelecekte var kalacağı varsayılmamalıdır.

## Yeni yönün gerekçesi ve sınırı

Bu gözlemler, pooled text + DINO CLS concatenation yaklaşımının neden A'yı saha genelinde geçmediğini araştırmayı motive eder. Olası açıklamalar: pooled gösterimlerde yerel bilginin sıkışması; DINO CLS'nin ilgili yerel ayrıntıları sınırlı yansıtması; SigLIP'in bu PV metin probe'unda GTE'den zayıf kalması; token düzeyinde açık etkileşim olmaması; source objective'in görsel kola aşırı dayanması; sınıfa/örneğe bağlı semantik katkı veya modaliteler arası rekabet. Bunlar **hipotezdir**, deneysel neden-sonuç bulgusu değildir. Feature concatenation'ın dolaylı etkileşimleri öğrenemeyeceği de iddia edilmemelidir.

GTE, PV validation ile seçilmiş gelecek metin encoder adayıdır. Yeni mimaride GTE kullanma yönü kullanıcının önerisidir; önceki SigLIP sonuçları korunur ve karşılaştırma dışına atılmaz. Sentence-level probe başarısı token-level temsilin cross-attention için üstünlüğünü veya saha kazancını göstermiyor. DINO patch tokenları ile GTE token hidden state'leri arasında minimal explicit interaction ve görsel residual pathway araştırma adayıdır; cross-attention, residual uygulaması, classifier, convolution kullanımı, token seçimi ve mimari ayrıntılar **seçilmiş, freeze edilmiş veya uygulanmış değildir**. Bu kayıtta yeni teacher, deployment pipeline veya garantili etkileşim yoktur.

## Sonraki oturumun ilk işi

Eğitim veya mimari uygulamadan önce yalnızca **PV-only DINO/GTE token-level tasarım ve uygunluk audit'i** yap: frozen DINO revision ve preprocessing ile CLS/patch sayısı, boyutu ve deterministic extraction koşullarını; pinned GTE tokenizer, hidden-state boyutu, maskeler, uzunluk/truncation ve pooled gösterimle ilişkisini doğrula. Yerel artifact'ların yalnızca pooled/CLS içerip içermediğini ve tokenların yeniden çıkarılıp çıkarılmayacağını doğrula. Daha sonra minimal bir mimari ve kontrolleri için açık bir protokol hazırlanabilir; burada hiçbiri frozen değildir. Gelecekte test-time morphology, eğer gerçekten uygulanırsa, aynı test görüntüsünden ve etiketsiz üretilmelidir; bu bir plan varsayımıdır, mevcut deploy edilmiş sistem değildir. PD ile hiçbir tuning yapılmaz ve önceki frozen çalışma değiştirilmez.

## Git ve doğrulama durumu

Bu kapanış öncesi `git status --short` iki tracked değiştirilmiş dosya (`research_log.md`, `docs/session_handoffs/2026-12-06_semantic_coverage_checkpoint.md`) ve birçok untracked deney dizini/script/test gösteriyordu. Bu yeni handoff da untracked olacaktır. Özellikle DINO, SigLIP ve GTE tensor dosyaları `.gitignore` kapsamındadır ve normal `git status` çıktısında görünmez; yerel varlıkları tek başına Git ile yedeklendikleri anlamına gelmez. Kullanıcı gelecekte kendi yedekleme/versioning kararını vermelidir; hiçbir şey silinmedi, stage/commit/push yapılmadı.

Önceki benchmark kapanışında 62 local test ve `git diff --check` geçti; bu tarihsel doğrulama kaydıdır, bu dokümantasyon oturumunda eğitim/benchmark yeniden çalıştırıldığı anlamına gelmez. `research_log.md` ve mevcut checkpoint bu kayda işaret eder.


## 2026-12-09 Canonical GTE morphology representation

The frozen GPT morphology descriptions were not regenerated. The previously selected GTE encoder is now the canonical text representation for the next exploratory cross-modal stage. The existing benchmark artifact `artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt` was reused; fresh SHA256 `3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448`. All 8,096 ordered IDs and exact summary hashes match the frozen cohort (train 5,670; validation 1,219; test 1,207); tensor is finite float32 `[8096, 768]` with unit norms. Split/class/index metadata must be joined from the hash-verified matched records by source ID. Pooling is last hidden state first CLS token, then row-wise L2 normalization. See `docs/experiment_results/pv_text_encoder_benchmark_v1/canonical_gte_verification.md` for verification and provenance. No GPT call, PlantDoc use, or training occurred; SigLIP artifacts and results remain historical baselines.

## 2026-12-09 PV token cross-attention preflight — blocked

The requested PV-only cross-attention experiment has not run. DINO/GTE checkpoint weights, the GTE implementation, and a sampled matched PV image are iCloud dataless placeholders; reads did not complete. Restore them locally before verifying actual token shapes, validating extraction, freezing the experiment config, and training. Preliminary model code and architecture tests exist; they are not an experiment result. See `docs/experiment_results/pv_token_cross_attention_v1/summary.md`. No PlantDoc, GPT call, text regeneration, distillation or training occurred.

## Resumed PV token experiment

Inputs were restored; preflight and full token extraction/verification passed. DINO saved shape `[8096,257,768]`, GTE `[8096,82,768]`, masks `[8096,82]`; the frozen config and verification artifacts are under `docs/experiment_results/pv_token_cross_attention_v1/`. V/M/S training was started, and final selection and test evaluation are pending. The 2026-12-09 blocked note above is historical. No PlantDoc, GPT calls, text regeneration, or distillation.

Progress update: all V seeds and M seed 42 completed validation selection; M seed 0 is in progress. Remaining M and S runs, the nine-checkpoint selection lock, descriptive PV test evaluation, and final audit are pending. Do not interpret partial results as the experiment outcome. The running process uses `scripts/train_pv_token_cross_attention.py`; the saved checkpoints and histories must be preserved if interrupted.

Later progress: all V and M seeds completed validation selection and saved their histories, checkpoints, and predictions. S shuffled-control runs are underway; the selection lock and PV test evaluation remain pending.

## 2026-12-10 Completed PV token interaction experiment

All V/M/S seeds, validation-only checkpoint selection, and descriptive matched PV test evaluation are complete; previous in-progress notes above are historical. Validation mean ± sample SD: V `0.980736 ± 0.002923`, M `0.978526 ± 0.003887`, S `0.980198 ± 0.003671`; M is below both V and S for each of the three paired seeds. The fixed-M text swap changed 0.74–0.98% of validation predictions, but correct pairing did not provide a net validation benefit. Test means V/M/S `0.984860/0.986961/0.985769` are descriptive and mixed by seed; historical test exposure precludes a fresh confirmatory claim. Do not infer field robustness.

The original selection lock contained an empty-file permutation digest; the first test hash guard stopped before predictions. All checkpoint selections and hashes, validation predictions, and the exact permutation were independently audited, and the permutation matched its pre-training digest before test evaluation. The original lock remains intact with `validation_lock_integrity_addendum.json` documenting the correction. See `docs/experiment_results/pv_token_cross_attention_v1/summary.md` and `machine_summary.json` for the full evidence and limitations. No PlantDoc, GPT calls, text regeneration, distillation, staging, commit, or push occurred.

## 2026-12-10 — Shared-latent teacher PV results

The fixed shared-latent DINO CLS/GTE experiment completed. Validation macro-F1 mean ± sample SD: A2 `0.986480 ± 0.001562`, B2 `0.613883 ± 0.006898`, T `0.987462 ± 0.002281`, TS `0.981941 ± 0.006668`; T exceeds A2 and TS in all three seeds, but its mean gain over A2 is only `+0.000982`. T's internal joint head exceeds its own visual and semantic heads in every seed. Validation matched cosine averaged `0.4732` versus `0.2079` off diagonal; class-based alignment remains a possible explanation. The TS control also corrupts semantic-head supervision by retaining image labels, so its gap does not isolate pairing alone. All 12 selections were locked before descriptive PV test evaluation; the test is historically exposed. `docs/experiment_results/pv_shared_latent_teacher_v1/summary.md` records the frozen config, seed outputs, hashes, diagnostics and limits. A later field evaluation would be post-hoc exploratory and must use a frozen model; no robustness claim is made. No PlantDoc, GPT call, text regeneration, distillation, architecture search, stage, commit or push occurred.

## 2026-12-10 — PlantDoc shared-latent evaluation preflight blocked

The user authorized a frozen post-hoc PlantDoc field evaluation of PV-selected A2/T. The PV lock, config, model code and all checkpoint hashes passed, but the PlantDoc cohort, semantic journal and DINO tensor, and the pinned GTE files, are iCloud dataless placeholders whose reads did not complete. No PlantDoc GTE embedding, model inference, field metric, or gap calculation has been produced. Restore the four directories listed in `docs/experiment_results/plantdoc_shared_latent_frozen_v1/summary.md`, then verify the frozen cohort/records, encode the 599 summaries using the canonical GTE CLS/L2 procedure, and evaluate the 599 matched subset plus A2 full-603 sensitivity without tuning. The evaluation plan and preliminary helper tests are saved. Historical PlantDoc exposure makes this post-hoc exploratory. No training, GPT calls, text regeneration, distillation, staging, commit or push occurred.

## Frozen PlantDoc shared-latent evaluation — completed

The previously blocked evaluation resumed after local restoration and is complete. Identical matched 599: A2 PD Macro-F1 `0.264311 ± 0.005019`, T `0.326337 ± 0.020717`; paired field gains `+0.076713, +0.038377, +0.070988` and paired PV-test-to-PD gap reductions `+0.071345, +0.039732, +0.071073` (seeds 42/0/1). A2 full-603 mean `0.264671 ± 0.004987`. T's internal semantic head and the B2 semantic-only control both outperform its joint head on PD, so successful image-only transfer is not established. The 599 frozen summaries were encoded with pinned GTE CLS/L2; SHA256 `f0fb71ddcb21491a482a92faa8332bc036b5887cc8cb60f2d668addfe7432f75`; no truncation. Provenance, checkpoints, ID alignment, predictions and gap arithmetic were audited. Full report: `docs/experiment_results/plantdoc_shared_latent_frozen_v1/summary.md`.

This meets the user-specified exploratory field criterion and supports investigating—not assuming success of—a later controlled distillation. PlantDoc has historical exposure; this is post-hoc exploratory, not untouched confirmation, and was not used to train or select current checkpoints. The earlier blocked note above is historical. No tuning, retraining, GPT calls, text regeneration, distillation, staging, commit or push occurred.

## PV visual foundation benchmark — blocked; baseline only

A new PV-only visual-backbone workstream is under way. Less than 1 GiB disk was free, the large DINOv2-L, DINOv3-L and CLIP-L checkpoints were not cached, and official DINOv3-L is manually gated with no local HF token. User was asked to free at least 10 GiB and arrange DINOv3 access; no substitute was chosen. `docs/experiment_results/pv_visual_foundation_benchmark_v1/frozen_config.json` fixes one L2-normalized linear-probe protocol, validation selection, and a conditional random-projection capacity control before any training. The DINOv2-B validation seed scores are `0.919722/0.920375/0.920257` (mean `0.920118 ± 0.000348`), selected epochs `50/49/48`; convergence is a concern. Do not select a winner or evaluate PV test until all six candidates and any triggered capacity controls are complete and selection is locked. See that directory's `summary.md` for hashes and remaining requirements. PlantDoc was not used, semantic branch was not changed, and there were no GPT calls, distillation, staging, commits or pushes.

## Corrected PV visual benchmark — preflight blocked

The user replaced the historical linear-probe protocol with a common A2-style mapper for all six candidates, maximum 100 epochs and patience 10. The old `0.920118` result is historical and is **not** the corrected baseline. Preflight stopped before extraction or training: only 0.738 GiB was available (20 GiB required), none of the large checkpoints was found in the project/HF cache, and no local HF token was available to verify access to the manually gated official DINOv3-L. Do not substitute DINOv3-L. After storage and access are provided, redo preflight and revision verification, freeze a new corrected config, and only then train. See `docs/experiment_results/pv_visual_foundation_benchmark_v1/corrected_preflight.md`. No PlantDoc use, semantic change, GPT calls, distillation, staging, commit or push occurred.


## 2026-12-10 — PV morphology V3 pilot pre-generation freeze (blocked)

User authorized a PV-only 300-image V3 pilot. Frozen cohort, prompt, schema, generation settings, 30-image class-balanced grounding sample, fixed probe split and protocol are recorded under `docs/experiment_results/pv_morphology_v3_pilot_v1/`. Cohort SHA256 `90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c`; prompt SHA256 `f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84`. Image bytes were verified against all 300 PV source hashes. Model snapshot `gpt-4.1-mini-2025-04-14`, temperature 0, store false, bounded retries; visibility excluded from primary semantic text. Grounding audit precedes evaluation.

No `OPENAI_API_KEY` is configured in this process: 0 requests attempted; 300 pending, 0 exclusions. No generation, grounding, V3 embeddings or classifier evaluation occurred. V2 remains unchanged. No PlantDoc used for selection or prompt; no distillation, staging, commit or push. Resume only after approved API credentials are made available without placing them in project files.

## Corrected PV visual benchmark — resumed

The user restored space and Hugging Face authentication. Fresh preflight reported 21.514 GiB and authenticated access to the exact gated DINOv3-L revision; all four pinned revisions resolved. Large model checkpoint downloads were started, and raw matched DINOv2-B CLS features were materialized under `artifacts/pv_visual_foundation_benchmark_v2/`. The corrected A2-style common mapper, 100-epoch/patience-10 protocol is in `docs/experiment_results/pv_visual_foundation_benchmark_v2/frozen_config.json`. The old linear probe is historical and excluded. No corrected training or test evaluation has started. Check that 20 GiB is still available immediately before training, since downloads consume space; complete pinned-weight verification, feature extraction, candidate training, capacity control if triggered, and validation lock before PV test. No PlantDoc, semantic changes, GPT calls, distillation, stage, commit or push occurred.

Further corrected visual benchmark progress: all three large checkpoints were downloaded at the pinned revisions and their weight hashes matched. Matched raw feature extraction completed and was independently checked for DINOv2-B `[8096,768]` SHA256 `5e6ae9e7e4e49586440a3fa42993ea257f78c4f2062d8157a34cdca7d761f8d4`, DINOv2-L `[8096,1024]` `bc11d9b6753bd705b3754581df235f36585b8aed083ed35bd14224f9e056e85f`, and DINOv3-L `[8096,1024]` `9c9b17865ebd0f7ae92d770503e75b4c905a6331f02985abae5a2c1fa4bfe37e`. DINOv3 required its native fast processor; its first attempt stopped before image processing and was corrected. CLIP-L extraction is underway. Available space dropped below the required 20 GiB during downloads; training is blocked until it is restored. No corrected training or test evaluation has occurred.

## Corrected PV visual benchmark — all features ready, training blocked

All pinned checkpoints and four raw matched PV feature tensors are now downloaded/extracted and independently verified. Exact revisions, dimensions, preprocessing, paths and hashes are in `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md` and `feature_verification.json`. DINOv3-L uses the checkpoint's native fast processor; its failed slow-processor attempt stopped before images and the earlier extraction script is preserved. The predeclared validation-only CKA shows CLIP is less similar to the DINO family, but this is diagnostic and not predictive evidence. No corrected training, selection, capacity control or PV test evaluation occurred. Free space fell from 21.514 to about 12.7 GiB during downloads/model load; the user's 20 GiB pre-training requirement is not met. Restore at least 20 GiB and run `scripts/run_pv_visual_foundation_v2.py` under its frozen common-mapper config, then verify and summarize all results. The older 0.920118 linear probe is historical and excluded. No PlantDoc use, semantic changes, GPT calls, distillation, staging, commits or pushes occurred.

## 2026-12-11 — Current durable checkpoint

The current entry point is `docs/session_handoffs/CURRENT.md`; full research history, limitations, exact artifacts/hashes and roadmap are consolidated in `docs/experiment_results/research_roadmap_checkpoint_2026-12-11.md`. Earlier incomplete or blocked notes above are historical where superseded. At this checkpoint disk availability was 21.405 GiB, a local HF token was configured, and all four saved visual-feature SHA256 values matched. Corrected visual benchmark training remains unstarted; no representation has been selected and PV test remains unevaluated in that benchmark. On a later authorized execution turn, recheck ≥20 GiB free, feature hashes and IDs, then run `python3 scripts/run_pv_visual_foundation_v2.py` under the frozen config. Do not re-extract unless checks fail. The separate V3 pilot remains recorded as 0 attempted / 300 pending; the original process lacked API credentials. Distillation remains the final stage, contingent on a scientifically strong teacher. No PlantDoc tuning; field results are historically exposed and exploratory. No training, GPT calls, field evaluation, architecture change, distillation, stage, commit or push occurred in this documentation task.

## 2026-12-11 — Corrected visual benchmark completed

The corrected PV-only benchmark is complete and its earlier blocked/in-progress notes above are historical. Validation selected DINOv2-L + DINOv3-L + CLIP-L mean macro-F1 `0.994618 ± 0.000319`, versus corrected DINOv2-B `0.987872 ± 0.001004` and best single DINOv3-L `0.991895 ± 0.000881`. The selected 2,816D canonical tensor is `artifacts/pv_visual_foundation_benchmark_v2/features/dinov2_l_dinov3_l_clip_l_canonical.pt`, SHA256 `e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428`. The predeclared duplicate-feature capacity control did not trigger because the best-single gain `+0.002724` was below `+0.005`; the larger 723,206-parameter mapper remains a confound. PV test was evaluated only after validation selection lock and is descriptive. Full report `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md`. Next is the separately requested structured PV visual/semantic error analysis; do not use PlantDoc for tuning. No PlantDoc use, semantic branch changes, GPT calls, distillation, stage, commit or push occurred in this benchmark.
