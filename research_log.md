# Research Log

## Tez İçin Biriken Ana Bulgular

- [x] Lab-to-field gap
- [ ] Frozen DINOv2 vs EfficientNet
- [ ] RAW vs LEAF
- [ ] GAP vs Single-Query Attention
- [ ] Single-Query vs Multi-Agent
- [ ] Vanilla Agent vs Kernel-Guided Agent
- [ ] Foreground/background attention analizi

---

## Günlük Kayıtlar

Bu dosya projenin tek ilerleme günlüğüdür. Yeni fazların ilerleme kayıtları buraya eklenir; ayrı `.md` faz raporları oluşturulmaz.

## 2026-10-06

### Bugün ne yaptık?

`MASTER_RESEARCH_PROTOCOL.md` ve mevcut Phase 0 manifest/özet çıktıları incelendi. Daha önce tamamlanan veri denetiminin sonuçları bu ilk günlük kaydında bir araya getirildi; bugün yeniden denetim veya model çalıştırması yapılmadı. Projenin tek ilerleme günlüğü olarak `research_log.md` oluşturuldu. Kaldırılması istenen iki eski checkpoint raporu işlem başında zaten mevcut değildi.

### Ne öğrendik?

- PlantVillage: 10 sınıf, 16.011 görüntü.
- PlantDoc: 9 sınıf, 746 görüntü.
- Toplam 16.757 görüntü manifestlendi.
- Görüntü geçerlilik kontrollerinde teknik hata bulunmadı: dosya açma, pozitif boyut, bütünlük ve RGB dönüşümü kontrollerinde 0 geçersiz görüntü raporlandı.
- SHA-256 ile exact duplicate kontrolü yapıldı. PlantVillage içinde 14, PlantDoc içinde 3 duplicate group bulundu; toplam 17 grup, 34 görüntü içeriyor.
- Veri setleri arasında exact duplicate bulunmadı. Bu sonuç near-duplicate bulunmadığı anlamına gelmez; near-duplicate taraması yapılmadı.
- PlantDoc içinde bir duplicate grubunda `bacterial spot` ve `Septoria` arasında label conflict bulundu. Aynı içerik farklı hastalık etiketleri altında yer alıyor.
- Dokuz klasör adı iki veri setinde ortak. Target Spot yalnızca PlantVillage'da bulunuyor (1.404 görüntü). PlantDoc spider mites sınıfı yalnızca 2 görüntü içeriyor.
- Canonical class intersection henüz dondurulmadı; mevcut mapping önerileri kullanıcı onayı bekliyor.
- Henüz train/val/test split oluşturulmadı.
- Henüz hiçbir model eğitilmedi.

### Tez için olası bulgular

Şu anki sonuçlar veri denetimi bulgularıdır; lab-to-field gap, temsil üstünlüğü veya attention kazancı hakkında deneysel sonuç yoktur. Bu nedenle ana bulgu listesinde hiçbir kutu işaretlenmedi.

PlantDoc'taki düşük sınıf örnek sayıları ve çelişkili etiketli exact duplicate, ileride sınıf bazlı metriklerin yorumunu etkileyebilir. Veri setleri arasında exact duplicate bulunmaması, incelenen dosyalarda tam kopya kaynaklı alanlar arası sızıntı saptanmadığını gösterir; tüm olası sızıntıları dışlamaz. PlantDoc dış hedef test kümesi olarak korunmalı ve model/preprocessing seçiminde kullanılmamalıdır.

### Teknik notlar

- Bilgi kaynakları: `manifests/audit_summary.json`, `manifests/phase_0_finalization_summary.json`, `manifests/class_counts_summary.csv`, `manifests/candidate_label_mapping.csv` ve `manifests/duplicate_group_summary.csv`.
- Manifestlerde `image_id`, `dataset`, `relative_path`, `original_label`, `sha256`, `canonical_label`, `split` ve `duplicate_group_id` alanları bulunur. `original_label` mevcut processed klasör adıdır. `canonical_label` ve `split` henüz boştur.
- Duplicate grup kimliği `dup_sha256_<tam içerik SHA-256>` olarak deterministik üretilir; tekil görüntülerde alan boştur. Kopyalar otomatik dışlanmadı.
- Etiket çelişkisi grubu: `dup_sha256_e23a29c94b58aac28e92f57f95eb6f53e99c874323cb2b90ebd327085721574e`. PlantDoc bacterial spot klasöründeki `test_tomato_V8.jpg` ile Septoria klasöründeki `train_tomato_V8.jpg` aynı içeriğe sahiptir. Dosya adlarındaki train/test önekleri yeni bir split ataması değildir.
- Muhafazakâr kesişim önerisi 6 sınıftır: Bacterial spot, Early blight, Late blight, Leaf Mold, Septoria leaf spot ve Two-spotted spider mite. Healthy ve Yellow Leaf Curl Virus için semantik kaynak doğrulaması; mosaic virus için protokol aday listesini genişletme onayı bekleniyor. Bunlar öneridir, onaylanmış sınıf kümesi değildir.
- Veri dosyaları, manifest CSV'leri ve Phase 0 denetim scriptleri korundu. Model kodu, split veya training üretilmedi/başlatılmadı.
- Mevcut audit scriptleri eski checkpoint `.md` raporlarını yeniden üretebilir; bu kayıt sırasında çalıştırılmadı. İleride kullanılacak raporlama akışı bu tek günlük kuralına uyarlanmalıdır.

### Sıradaki adım

Healthy ve yellow virus kaynak etiketlerinin anlamını doğrulamak, mosaic virus kapsam kararını netleştirmek ve PlantDoc'taki bacterial spot/Septoria etiket çelişkisi için belgelenmiş bir karar hazırlamak. Ardından önerilen canonical class intersection kullanıcı onayına sunulmalı; onay gelmeden sınıf kümesi dondurulmamalıdır. Split oluşturma ve model eğitimi bu aşamada yapılmayacaktır. Sonraki ilerleme kayıtları yalnızca bu dosyaya eklenecektir.

### Ek ilerleme notu — canonical eşleşme kontrolü

2026-10-06: Protokolün sınıf kesişimi kuralları, iki görüntü manifestindeki gerçek sınıf sayımları ve yerel statistics.txt özgün etiketleri karşılaştırıldı. Mapping düzeyinde güvenilir ortak sınıflar `approved` olarak önerildi: Bacterial spot (2127/110), Early blight (1000/88), Late blight (1909/111), Leaf Mold (952/91), Septoria leaf spot (1771/151), Two-spotted spider mite (1676/2) ve Tomato mosaic virus (373/54); sayılar PlantVillage/PlantDoc sırasındadır. Mosaic virus özgün etiketlerde iki tarafta da açıkça vardır; protokolün başlangıç aday listesi nihai liste olmadığı için semantik olarak ortak sınıf önerisine eklendi. Bu öneri önceki 6 sınıflık muhafazakâr öneriyi 7 sınıfa genişletir.

Healthy (1591/63) ve Yellow Leaf Curl Virus (3208/76) `needs_review`: PlantDoc özgün etiketleri sırasıyla `Tomato leaf` ve `Tomato leaf yellow virus` olduğundan anlamları kesinleşmedi. Target Spot (1404/0) ortak değildir ve önerilen kesişimde yer almaz. `approved` burada sınıf eşleşmesinin değerlendirmesidir; kullanıcı onayıyla canonical kümenin dondurulduğu veya tüm görüntü etiketlerinin doğrulandığı anlamına gelmez. Bacterial spot/Septoria duplicate label conflict için ayrıca karar gerekir. Canonical küme dondurulmadı; manifestler ve veriler değiştirilmedi; split veya training yapılmadı. Yeni `.md` raporu oluşturulmadı. Sıradaki adım iki belirsiz eşleşmeyi doğrulamak ve 7 sınıflık öneriyi kullanıcı onayına sunmaktır.

### Ek günlük kayıt — primary sınıf kümesi ve source split

2026-10-06: Kullanıcının açık onayıyla primary canonical küme şu 6 sınıf olarak donduruldu: `Tomato___Bacterial_spot`, `Tomato___Early_blight`, `Tomato___Late_blight`, `Tomato___Leaf_Mold`, `Tomato___Septoria_leaf_spot`, `Tomato___Tomato_mosaic_virus`. Bu karar önceki kesişim önerilerinin yerini alır. Güncel sözleşme `manifests/primary_class_set.json` içindedir; eski Phase 0 özetleri tarihsel audit kayıtları olarak korunur.

Tam envanter PV 16.011 / PD 746; primary kapsam PV 8.132 / PD 605 görüntüdür. PV için seed 42 ile sınıf bazında 70/15/15 split üretildi: train 5.692, validation 1.221, test 1.219. Tam sayı kotaları sınıf başına largest remainder ile hesaplandı; eşit kalanlarda train/validation/test sırası kullanıldı. Duplicate grupları bölünmeden atandı. Bu aşamada tek split seed'i 42 kullanıldı; protokoldeki 0 ve 1 seed'leri için ek split üretilmedi.

PlantDoc bölünmedi; primary görüntüler `external_target_test` olarak işaretlendi. Bacterial spot/Septoria label-conflict duplicate grubunun iki görüntüsü yalnızca primary target evaluation'dan dışlandı, etiket düzeltilmedi ve dosya silinmedi. Final target evaluation 603 görüntüdür (bacterial spot 109, early blight 88, late blight 111, leaf mold 91, Septoria 150, mosaic virus 54).

Yeni `manifests/primary_split_manifest.csv` tam 16.757 satırı korur; kapsam dışı ve dışlanan görüntüler `primary_included=False` ve `exclusion_reason` ile belirtilir, split alanları boştur. İlk audit görüntü manifestleri değiştirilmedi. Sınıf bazlı sayımlar `manifests/primary_class_split_counts.csv`, doğrulama özeti `manifests/primary_split_summary.json` içindedir. Yeniden üretim scripti `scripts/create_primary_splits.py` yalnızca metadata yazar. PV duplicate_group_id ve SHA-256 düzeyinde split leakage olmadığı, PV/PD arasında exact duplicate olmadığı, iki conflict görüntüsünün evaluation'a alınmadığı ve yeniden çalıştırmanın aynı dosya içeriklerini ürettiği doğrulandı. Model eğitilmedi; yeni `.md` raporu oluşturulmadı.

### EfficientNet-B0 RAW baseline — deney başlangıcı, 2026-10-06

Kullanıcı talimatıyla ilk gerçek deney başlatıldı. Sabit config: 224 input, deterministic eval resize 256 + center crop, ImageNet normalization; train RandomResizedCrop(scale 0.8–1.0) ve horizontal flip 0.5. AdamW lr=0.0001, weight_decay=0.0001, batch=32, max_epochs=30, patience=5; scheduler yok. Seed 42/0/1 aynı splitleri kullanır. Altı sınıf, split ayrıklığı, duplicate leakage ve 603 target kontrolü geçti. Sandbox dışında MPS erişimi doğrulandı ve torchvision ImageNet ağırlıkları indirildi. Checkpoint yalnızca PV validation Macro-F1 ile seçilecek; PlantDoc final değerlendirme dışında kullanılmayacak. Henüz sonuç yoktur; tez bulgusu ileri sürülmedi.

### EfficientNet-B0 RAW baseline — 2026-10-06

Aynı dondurulmuş splitlerle seed 42, 0, 1 çalıştırıldı. Config: `configs/efficientnet_b0_raw.json`; checkpoint seçimi yalnızca PV validation Macro-F1 ile yapıldı.

- Seed 42: source Macro-F1 0.9962, target Macro-F1 0.1790, delta 0.8172.
- Seed 0: source Macro-F1 0.9956, target Macro-F1 0.2407, delta 0.7550.
- Seed 1: source Macro-F1 0.9957, target Macro-F1 0.2772, delta 0.7185.

Üç seed Macro-F1 ortalaması ± örnek std: PV test **0.99586 ± 0.00032**, PlantDoc **0.23231 ± 0.04961**; delta **0.76355 ± 0.04990**. Bu RAW baseline, mevcut benchmarkta belirgin lab-to-field performans düşüşü gösterdi; nedenine ilişkin nedensellik iddiası yoktur. Tüm metriklerin mean/std değerleri `results/efficientnet_b0_raw/summary.json` ve `summary.csv` içindedir.

PlantDoc ortalama recall: Bacterial spot **%1.83**, Early blight **%55.30**, Late blight **%82.58**, Leaf Mold **%2.20**, Septoria **%36.89**, mosaic virus **%4.94**. En zayıf sınıf Bacterial spot, en güçlü sınıf Late blight. Confusion matrixler düşük recall sınıflarının çoğunlukla Early/Late blight olarak tahmin edildiğini gösteriyor. En iyi epochlar seed 42/0/1 için 11/19/12; eğitimler 16/24/17 epochta erken durdu.

Delta tanımlayıcı alan kaymasıdır, nedensellik iddiası değildir. Sıradaki adım bu baseline sonuçlarını incelemektir; başka deney başlatılmadı.

Üç checkpoint, validation seçim kriteri, her seed için 1219 source test ve 603 target tahmin satırı, tahminlerden yeniden hesaplanan metrikler ve split manifest hashinin değişmediği doğrulandı. Çalıştırma hatası veya gözlenen runtime uyarısı yok; MPS için determinism mümkün olduğu ölçüde, warn_only modunda uygulandı. Config, kod ve sürüm bilgileri sonuç metadata’sında kayıtlıdır.

### DINOv2 RAW baseline — 2026-10-06

#### Bugün ne yaptık?

Frozen DINOv2 ViT-B/14 backbone ile 6 sınıflık primary benchmark üzerinde RAW baseline çalışması tamamlandı. Backbone tamamen frozen kaldı; CLS ve GAP temsilleri üzerinde ayrı `Linear(768 -> 6)` probe'lar seeds 42, 0, 1 ile eğitildi. Bu kayıt kullanıcı tarafından sağlanan gerçek deney sonuçlarını belgelemek için eklendi; bu günlük güncellemesinde yeni eğitim çalıştırılmadı.

#### Ne öğrendik?

Üç seed için bildirilen mean ± std sonuçları:

| RAW baseline | PV test Macro-F1 | PlantDoc Macro-F1 | ΔMacro-F1 |
|---|---|---|---|
| EfficientNet-B0 | 0.99586 ± 0.00032 | 0.23231 ± 0.04961 | 0.76355 ± 0.04990 |
| DINOv2 CLS | 0.97885 ± 0.00187 | 0.29315 ± 0.02131 | 0.68570 ± 0.01944 |
| DINOv2 GAP | 0.97825 ± 0.00727 | 0.24874 ± 0.00378 | 0.72951 ± 0.01096 |

CLS, PlantDoc Macro-F1 ortalamasında EfficientNet'e göre yaklaşık **+6.1 yüzde puan** (6.084), GAP'e göre yaklaşık **+4.4 yüzde puan** (4.441) daha yüksek. DINOv2'nin iki probe'u da EfficientNet'ten daha düşük source-domain Macro-F1'e rağmen daha yüksek target-domain Macro-F1 gösterdi; GAP'in EfficientNet'e göre target farkı yaklaşık +1.6 yüzde puandır.

#### Tez için olası bulgular

Bu benchmarkta yüksek source-domain performansı daha yüksek target-domain performansıyla birlikte gitmedi. Frozen DINOv2 CLS, karşılaştırılan üç RAW baseline arasında en yüksek ortalama PlantDoc Macro-F1 ve en küçük ortalama lab-to-field gap gösterdi; ancak CLS'de bile ΔMacro-F1 0.68570 olduğundan ciddi transfer kaybı devam ediyor. Bu sonuçlar deneysel gözlemdir; nedensel açıklama veya istatistiksel anlamlılık iddiası değildir.

#### Teknik notlar

Checkpoint seçimi yalnız PlantVillage validation Macro-F1'e göre yapıldı. PlantDoc yalnız external target evaluation için kullanıldı. ΔMacro-F1, PV source test Macro-F1 eksi PlantDoc Macro-F1 olarak raporlandı. Backbone güncellenmedi; öğrenilen bileşen yalnızca linear probe'dur. Verilen aggregate sonuçlar kaydedildi; bu güncellemede seed bazlı dosyalar yeniden doğrulanmadı.

#### Sıradaki adım

Mevcut CLS/GAP tahminleri üzerinden sınıf bazlı recall ve hata örüntülerini inceleyerek farkın hangi sınıflarda oluştuğunu belgelemek; yöntem veya checkpoint seçimini PlantDoc sonuçlarına göre değiştirmemek. Bu kayıt sırasında başka deney başlatılmadı.

### DINOv2 PCA diagnostik analizi — 2026-10-14

#### Bugün ne yaptık?

Cached frozen DINOv2 CLS ve GAP feature'ları (her görüntü için 768 boyut) üzerinde sade bir PCA diagnostik analizi yapıldı. CLS ve GAP için ayrı `PCA(n_components=2)` kullanıldı. PCA yalnızca PlantVillage train (n=5692) üzerinde fit edildi; PlantVillage validation fit'e dahil edilmedi. PlantVillage test (n=1219) ve PlantDoc external target test (n=603) aynı source-fitted PCA uzayına yalnızca transform edildi. Her representation için renk = sınıf, işaret = domain (PV test `o`, PlantDoc `x`) olan birer scatter figürü üretildi (`docs/figures/dinov2_pca/`, script: `scripts/analyze_dinov2_pca.py`). Yeni model eğitilmedi.

#### Ne öğrendik?

Source-fitted PCA'da açıklanan varyans:

| Representation | PC1 | PC2 | PC1+PC2 |
|---|---|---|---|
| CLS | 13.0% | 8.1% | 21.1% |
| GAP | 16.2% | 7.1% | 23.3% |

Nitel (görsel) gözlemler:
- GAP PCA'da PlantVillage ve PlantDoc örnekleri, özellikle PC1 boyunca, CLS'ye göre daha belirgin bir domain ayrımı gösteriyor.
- CLS PCA'da source ve target örnekleri daha fazla örtüşüyor.
- Sınıflar ilk iki PCA boyutunda temiz biçimde ayrışmıyor.

Bu nitel gözlem, mevcut field sonuçlarıyla uyumlu: PlantDoc Macro-F1 CLS 0.29315 ± 0.02131, GAP 0.24874 ± 0.00378. Bu bir uyum gözlemidir; nedensel açıklama veya istatistiksel test değildir.

#### Tez için olası bulgular

PCA bulgusu, Single-Query Attention deneyini motive eden diagnostik bir gözlemdir; tek başına bir sonuç değildir. Sınıfların ilk iki bileşende ayrışmaması, DINOv2'nin sınıfları ayıramadığı anlamına gelmez: iki bileşen CLS için yalnızca %21.1, GAP için %23.3 toplam varyansı gösteriyor ve linear probe 768 boyutun tamamını kullanıyor (PV test Macro-F1 ≈ 0.98). Bu analizden "background shortcut kanıtlandı" ya da "CLS domain invariant" gibi sonuçlar çıkarılmamalıdır.

#### Teknik notlar

- Fit seti: `dataset == "plantvillage"` ve `split == "train"`; transform edilen setler: `split == "test"` ve `split == "external_target_test"`. Validation hiçbir aşamada kullanılmadı.
- Çalıştırma öncesi shape (8735×768) ve split sayıları (5692/1221/1219/603, 6 sınıf) assert ile doğrulandı.
- Renk paleti matplotlib `tab10`; sınıf renkleri iki figürde aynı. Renk körlüğü doğrulaması yapılmadı.
- Gözlemler iki 2B projeksiyonun görsel incelemesine dayanır; domain ayrımı için nicel bir ölçü hesaplanmadı.
- Feature dosyaları (`artifacts/`) gitignore'da ve değiştirilmedi.

#### Sıradaki adım

PCA diagnostik gözlemini motivasyon olarak kullanarak Single-Query Attention deneyini tasarlamak. Yöntem veya checkpoint seçimi PlantDoc sonuçlarına göre değiştirilmeyecek; PlantDoc yalnızca final external target değerlendirmesinde kullanılacak.

### Single-Query Attention baseline — 2026-10-14

#### Bugün ne yaptık?

Cached frozen DINOv2 patch tokenları üzerinde Single-Query Attention baseline'ı seeds 42, 0, 1 ile çalıştırıldı. Amaç, GAP'teki eşit ağırlıklı patch ortalaması yerine tek learnable query ile öğrenilmiş, düzgün olmayan (non-uniform) spatial ağırlıklandırmanın etkisini izole etmekti. Bu deney, PCA diagnostik gözleminden motive edilmiştir.

Protokol:
- Frozen DINOv2 patch tokenları kullanıldı; patch tensor shape `[8735, 256, 768]`. DINOv2 backbone yeniden eğitilmedi.
- Tek trainable query `[768]`, sıfır initialize edildi. Başlangıç aggregation'ı tam uniform 1/256, yani GAP-equivalent pooling.
- Final classifier `Linear(768 -> 6)`. Toplam trainable parametre: 5382.
- AdamW, learning rate 1e-3, weight decay 1e-4; batch size 64, max epoch 50, early stopping patience 5.
- Model seçimi yalnız PlantVillage validation Macro-F1 ile yapıldı. PlantDoc yalnız final external target evaluation'da kullanıldı.
- Patch cache `mmap=True` ile batch bazında okundu.

#### Ne öğrendik?

Seed bazlı sonuçlar:

| Seed | Best epoch | PV Macro-F1 | PlantDoc Macro-F1 | ΔMacro-F1 |
|---|---|---|---|---|
| 42 | 24 | 0.98805 | 0.31100 | 0.67705 |
| 0 | 24 | 0.98814 | 0.29533 | 0.69281 |
| 1 | 19 | 0.99133 | 0.29070 | 0.70063 |

3-seed mean ± örnek std:

| Metrik | PV test | PlantDoc |
|---|---|---|
| Macro-F1 | 0.98917 ± 0.00187 | 0.29901 ± 0.01064 |
| Balanced accuracy | 0.98698 ± 0.00205 | 0.35961 ± 0.00839 |
| Accuracy | 0.99152 ± 0.00095 | 0.41183 ± 0.00957 |

ΔMacro-F1: 0.69016 ± 0.01201.

PlantDoc Macro-F1 baseline karşılaştırması:

| Model | PlantDoc Macro-F1 |
|---|---|
| DINOv2 GAP | 0.24874 ± 0.00378 |
| DINOv2 CLS | 0.29315 ± 0.02131 |
| Single-Query Attention | 0.29901 ± 0.01064 |

PlantDoc Single-Query mean per-class recall: Bacterial spot 0.0612, Early blight 0.4242, Late blight 0.9640, Leaf Mold 0.1209, Septoria leaf spot 0.5689, Tomato mosaic virus 0.0185.

#### Tez için olası bulgular

- Single-Query, GAP'e göre yaklaşık +5.03 yüzde puan daha yüksek PlantDoc Macro-F1 verdi. Başlangıçta GAP-equivalent olan modelde tek query'nin öğrenilmesiyle bu fark oluştu.
- CLS'ye göre üç-seed ortalama fark yalnızca yaklaşık +0.59 yüzde puan. Bu nedenle Single-Query CLS'den üstün değildir; CLS ile karşılaştırılabilir field performansı verdi ve GAP'i belirgin biçimde geçti.
- Seed bazında (aynı seed numaralı CLS değerleriyle) Single-Query seed 42 ve 0'da çok az daha düşük (0.31100 vs 0.31209; 0.29533 vs 0.29729), seed 1'de daha yüksek (0.29070 vs 0.27008). CLS'ye karşı tutarlı bir seed davranışı yok.
- Single-Query'nin PV Macro-F1'i CLS'den yüksek (0.98917 vs 0.97885), ancak field kazancı aynı ölçüde artmadı. Source iyileşmesi ile field robustness birebir aynı şey değildir.
- ΔMacro-F1 0.69016 ile büyük lab-to-field kaybı sürüyor.
- PlantDoc başarısı sınıflar arasında çok dengesiz: Late blight güçlü (0.9640), Bacterial spot (0.0612) ve Tomato mosaic virus (0.0185) çok zayıf.

Bu bulgular deneysel gözlemlerdir; istatistiksel anlamlılık veya nedensel açıklama iddiası yoktur.

#### Teknik notlar

- Preflight (tek batch): query forward öncesi tam sıfır, ilk forward'da attention min/max 1/256, attention toplamları 1, query gradient normu > 0, trainable parametre sayısı 5382, tüm patch tensörün RAM/GPU kopyası oluşmadı.
- Her seed için attention weight dosyaları başarıyla kaydedildi: PV test `[1219, 256]`, PlantDoc `[603, 256]` (image_id ve metadata satır indeksleriyle). İleride spatial-focus analizinde kullanılacak; bu aşamada modelin neye baktığına dair yorum yapılmadı.
- Çalışma MPS üzerinde yaklaşık 870 s sürdü (3 seed). Çalıştırma hatası yok.
- Karşılaştırılan CLS/GAP değerleri `docs/experiment_results/dinov2_raw/seed_results.csv` ile uyumludur.
- Checkpoint, prediction ve attention dosyaları `results/single_query_attention/` altında kalır (gitignore'da); yalnızca `seed_results.csv` ve `summary.json` `docs/experiment_results/single_query_attention/` altına değiştirilmeden arşivlendi.
- Script: `scripts/run_single_query_attention.py` (değiştirilmedi).

#### Sıradaki adım

Single-Query bulgusunu temel alarak Multi-Agent Attention deney tasarımının belirlenmesi.


### Multi-Agent Attention baseline ve agent-collapse diagnostiği — 2026-10-14

#### Bugün ne yaptık?

Single-Query Attention baseline'ı yalnızca query sayısı artırılarak genişletildi: cached frozen DINOv2 patch tokenları üzerinde 4 learnable query ile Multi-Agent Attention (N=4) seeds 42, 0, 1 ile çalıştırıldı. Ardından üç seed'in PlantVillage test attention weights'i üzerinde post-hoc agent-collapse diagnostiği yapıldı. Diagnostik yalnız PlantVillage test üzerinde yapıldı; PlantDoc attention kullanılmadı. Bu kayıt sırasında yeni deney çalıştırılmadı.

Deney protokolü:
- Frozen DINOv2 patch tokenları `[8735, 256, 768]`; backbone eğitilmedi.
- 4 learnable query `[4, 768]`, init Normal(0, 0.02).
- Attention scores `[B, 4, 256]`, softmax yalnız patch boyutunda.
- Her agent için pooled representation `[B, 4, 768]`.
- Agent çıktıları concatenate edilmedi; `mean(dim=1)` ile `[B, 768]` representation üretildi.
- Classifier `Linear(768 -> 6)`; toplam trainable parametre 7686.
- Seeds [42, 0, 1]; AdamW, lr 1e-3, weight decay 1e-4; batch size 64; max epoch 50; patience 5.
- Model seçimi yalnız PlantVillage validation Macro-F1 ile yapıldı. PlantDoc yalnız final external evaluation'da kullanıldı.
- Patch cache `mmap=True` ile okundu.

#### Ne öğrendik?

Seed bazlı sonuçlar:

| Seed | Best epoch | PV Macro-F1 | PlantDoc Macro-F1 | ΔMacro-F1 |
|---|---|---|---|---|
| 42 | 19 | 0.99007 | 0.33623 | 0.65384 |
| 0 | 21 | 0.99007 | 0.30200 | 0.68807 |
| 1 | 35 | 0.99180 | 0.29821 | 0.69359 |

3-seed mean ± örnek std:

| Metrik | PV test | PlantDoc |
|---|---|---|
| Macro-F1 | 0.99065 ± 0.00100 | 0.31215 ± 0.02095 |
| Balanced accuracy | 0.98854 ± 0.00128 | 0.36409 ± 0.01959 |
| Accuracy | 0.99316 ± 0.00095 | 0.40962 ± 0.02231 |

ΔMacro-F1: 0.67850 ± 0.02154.

PlantDoc Macro-F1 baseline karşılaştırması:

| Model | PlantDoc Macro-F1 |
|---|---|
| DINOv2 GAP | 0.24874 ± 0.00378 |
| DINOv2 CLS | 0.29315 ± 0.02131 |
| Single-Query Attention | 0.29901 ± 0.01064 |
| Multi-Agent Attention (N=4) | 0.31215 ± 0.02095 |

PlantDoc mean per-class recall: Bacterial spot 0.1223, Early blight 0.4621, Late blight 0.9550, Leaf Mold 0.1355, Septoria leaf spot 0.4911, Tomato mosaic virus 0.0185.

Agent-collapse diagnostiği (PlantVillage test, attention shape her seed için `[1219, 4, 256]`; 1219 görüntü × 6 agent çifti; üç seed birleşik):
- Pairwise Total Variation: 0.35612 ± 0.22081.
- Pairwise centered cosine (uniform 1/256 çıkarıldıktan sonra): 0.61815 ± 0.37656.
- Normalized attention entropy: 0.85749 ± 0.08302.
- Agent (0,3) çifti üç seed'de de neredeyse aynı attention pattern'ını öğrendi: TV yaklaşık 0.013–0.016, centered cosine yaklaşık 0.999.
- Diğer bazı agent çiftleri belirgin biçimde farklı spatial weighting pattern'leri öğrendi (ör. (0,2) ve (2,3) çiftlerinde TV yaklaşık 0.48–0.70).
- Sanity check'ler: attention toplamları patch boyutunda yaklaşık 1, NaN/Inf yok, hiçbir agent çifti test setinde birebir (`torch.equal`) aynı değil.

#### Tez için olası bulgular

- Multi-Agent, şimdiye kadar karşılaştırılan modeller arasında en yüksek ortalama PlantDoc Macro-F1'i verdi: GAP'e göre yaklaşık +6.34, CLS'ye göre yaklaşık +1.90, Single-Query'ye göre yaklaşık +1.31 yüzde puan.
- Aynı seed'lerde Multi-Agent, Single-Query'den daha yüksek PlantDoc Macro-F1 verdi: seed 42 +0.02523, seed 0 +0.00667, seed 1 +0.00751.
- Yalnız üç seed olduğu ve std değerleri görece yüksek olduğu için (CLS ve Single-Query farkları std aralığında) istatistiksel üstünlük iddiası yoktur.
- Single-Query ile Multi-Agent arasında query sayısının yanında initialization da değişti (sıfır init vs Normal(0, 0.02)); Single-Query başlangıçta tam uniform (GAP-equivalent), Multi-Agent hafifçe non-uniform başladı. Bu nedenle performans farkı yalnızca "dört query etkisi" olarak yorumlanamaz.
- ΔMacro-F1 0.67850 ile büyük lab-to-field kaybı sürüyor.
- PlantDoc başarısı sınıflar arasında hâlâ ciddi biçimde dengesiz: Late blight güçlü (0.9550), Tomato mosaic virus (0.0185), Bacterial spot (0.1223) ve Leaf Mold (0.1355) çok zayıf.
- Diagnostik, (0,3) çiftinde partial agent redundancy / partial collapse gösteriyor; dört agent'ın tamamı collapse etmedi. Diğer çiftler farklı spatial weighting pattern'leri öğrendi. Kesin bir bağımsız pattern sayısı iddia edilmez.
- Normalized entropy genel olarak yüksek kaldığından attention hâlâ görece diffuse. Bu diagnostik agent'ların lesion bölgelerini bulduğunu göstermez; spatial içerik (foreground/background) analizi yapılmadı.

Bu bulgular deneysel gözlemlerdir; istatistiksel anlamlılık veya nedensel açıklama iddiası yoktur.

#### Teknik notlar

- Script: `scripts/run_multi_agent_attention.py` (preflight ve eğitim sırasında değiştirilmedi). Tek batch preflight'ta query'ler birbirinden farklı, gradient'ler sıfırdan büyük ve birbirine çok yakın, trainable parametre 7686 olarak doğrulandı.
- Çalışma MPS üzerinde yaklaşık 14 dk 20 sn sürdü (3 seed). Çalıştırma hatası yok.
- Seed 42 ve 0'ın PV test metrikleri 5 hane aynı (farklı epoch'larda seçilmiş checkpoint'ler, validation Macro-F1 değerleri farklı).
- Attention dosyaları her seed için PV test `[1219, 4, 256]` ve PlantDoc `[603, 4, 256]` olarak kaydedildi (`image_id` ve metadata satır indeksleriyle). Agent-collapse diagnostiği yalnız PV test dosyaları üzerinde, scratchpad'de tek seferlik kodla çalıştırıldı; diagnostik için ayrı dosya oluşturulmadı, sonuçlar yalnızca bu günlükte tutulur.
- Checkpoint, prediction ve attention dosyaları `results/multi_agent_attention/` altında kalır (gitignore'da); yalnızca `seed_results.csv` ve `summary.json` `docs/experiment_results/multi_agent_attention/` altına içerikleri değiştirilmeden kopyalandı.

#### Sıradaki adım

Spatial-attention branch is considered sufficiently characterized at this stage. Kernel-Guided Attention will not be pursued in the current scope. The next methodological direction is semantic disease-morphology guidance using externally grounded pathology descriptions and frozen visual representations.

### 2026-10-19 — Frozen pathology text prototypes

- `data/pathology_morphology_prompts.txt` frozen as the sole source of morphology text; contents unchanged, exactly 3 sentences per class for 6 classes in the expected source order. Source SHA-256 is stored in the artifact.
- Encoder: Hugging Face `google/siglip-base-patch16-224`, pinned revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; fully frozen, `eval()`, `torch.inference_mode()`, official `get_text_features` API. Each sentence encoded separately on CPU in float32 with deterministic algorithms and one thread; no truncation.
- Construction: sentence-level L2 normalization → class-wise mean over 3 sentences → final L2 normalization.
- Result: normalized sentence embeddings `[6, 3, 768]`; final prototypes `[6, 768]`, saved to `artifacts/pathology_text/pathology_text_prototypes_siglip.pt`. Final norms approximately 1 (maximum absolute deviation < 1e-6); NaN/Inf checks passed. Cosine similarities were diagnostic only and did not change source text or prototypes.
- Artifact/source matching and mean/normalization reconstruction passed; repeated offline extraction produced bitwise identical sentence embeddings and prototypes. Parser rejection checks passed for wrong order, missing/extra classes or sentences, and text before a header.
- No image data, PlantDoc metrics, DINO features/caches, or classification training used.
- Environment: torch 2.9.0, transformers 4.57.1; missing sentencepiece 0.2.2 installed only in `/private/tmp/pathology_siglip_deps`; downloaded model cache in `/private/tmp/pathology_siglip_hf_cache`. For this environment, rerun with `PYTHONPATH=/private/tmp/pathology_siglip_deps python3 scripts/build_pathology_text_prototypes.py --cache-dir /private/tmp/pathology_siglip_hf_cache`.

### 2026-10-19 — DINOv2 CLS → frozen pathology prototype classifier
- Frozen cached DINOv2 CLS input `[8735, 768]`; frozen SigLIP pathology prototypes `[6, 768]`. Trainable `Linear(768 → 768, bias=False)` (589824 parameters), L2-normalized projection, cosine logits with fixed scale 10.0 and CrossEntropyLoss. Fixed pathology-derived text prototypes were used as the classifier output geometry; no morphology-learning or semantic-grounding claim.
- Reused existing metadata row order, labels and splits (PV train 5692 / validation 1221 / test 1219; PlantDoc external test 603); no new splits, feature extraction, image reads or cache changes. PV-only training and validation Macro-F1 selection; PlantDoc evaluation only after restoring each seed’s selected checkpoint. No tuning against PlantDoc.
- Optimization reused from `docs/experiment_results/dinov2_raw/probe_config.json` and `notebooks/dinov2_raw_baseline.ipynb`: AdamW, lr=1e-3, weight_decay=1e-4, batch_size=256, max_epochs=50, patience=5, seeds [42,0,1], strict improvement for selection; original CLS input used without added normalization. CPU execution (one thread), rather than the earlier Colab runtime; hardware is a comparability limitation. Best states held in memory; no checkpoint files.
- Sanity checks passed: feature/prototype dimensions, prototype norms ≈1, exact prototype/metadata label mapping, NaN/Inf absence, split/dataset separation; first batch `[256,768]` → `[256,768]`, normalized norms ≈1, logits `[256,6]`, finite nonzero projection gradients; prototype buffer unchanged after training.

| Seed | Best epoch | PV F1 / BA / accuracy | PlantDoc F1 / BA / accuracy | ΔF1 | Semantic − CLS PD F1 |
|---|---|---|---|---|---|
| 42 | 8 | 0.97648 / 0.97313 / 0.97703 | 0.27390 / 0.33337 / 0.36484 | 0.70258 | -0.03819 |
| 0 | 20 | 0.98821 / 0.98840 / 0.98852 | 0.22646 / 0.29827 / 0.32670 | 0.76175 | -0.07084 |
| 1 | 19 | 0.98124 / 0.97891 / 0.98277 | 0.23120 / 0.29798 / 0.32504 | 0.75004 | -0.03888 |

Mean ± sample std (ddof=1):
- pv_test_macro_f1: 0.98198 ± 0.00590.
- pv_test_balanced_accuracy: 0.98015 ± 0.00771.
- pv_test_accuracy: 0.98277 ± 0.00574.
- plantdoc_macro_f1: 0.24385 ± 0.02613.
- plantdoc_balanced_accuracy: 0.30987 ± 0.02035.
- plantdoc_accuracy: 0.33886 ± 0.02252.
- delta_macro_f1: 0.73812 ± 0.03133.
- semantic_minus_cls_plantdoc_macro_f1: -0.04930 ± 0.01865.

PlantDoc per-class recall (mean ± sample std):
- Tomato___Bacterial_spot: 0.01835 ± 0.00917.
- Tomato___Early_blight: 0.45455 ± 0.02273.
- Tomato___Late_blight: 0.92192 ± 0.01040.
- Tomato___Leaf_Mold: 0.11355 ± 0.06345.
- Tomato___Septoria_leaf_spot: 0.32000 ± 0.05207.
- Tomato___Tomato_mosaic_virus: 0.03086 ± 0.01069.

- Ordinary CLS comparison source: `docs/experiment_results/dinov2_raw/seed_results.csv` (`representation=cls`), read rather than hard-coded. CLS PV Macro-F1 0.97885 ± 0.00187; PlantDoc Macro-F1 0.29315 ± 0.02131. The semantic classifier had lower PlantDoc Macro-F1 in all three seeds; this is descriptive, with no statistical significance or causal claim.
- Results: `docs/experiment_results/pathology_semantic_prototype/seed_results.csv` and `summary.json`; the latter includes per-seed validation histories, input SHA-256 identities and configuration. No runtime errors; no commit or push.

#### Final scientific interpretation (2026-10-19)

The semantic prototype classifier retained high PV source performance (Macro-F1 0.98198 ± 0.00590), but PlantDoc Macro-F1 (0.24385 ± 0.02613) remained below the ordinary CLS baseline (0.29315 ± 0.02131). All three paired seeds gave worse PlantDoc F1 for the semantic model (differences −0.03819, −0.07084, −0.03888). In this tested configuration, class-level fixed pathology prototypes with an unrestricted learned projection did not provide improved field robustness. This does not imply that pathology knowledge is useless, and does not establish that other ways of using pathology concepts will succeed. Fixed pathology-derived text prototypes were used as the classifier output geometry; no semantic grounding or learned morphology is established. This is a descriptive result, without statistical significance or causal claims. Original results, prompts, scale=10.0, architecture and PV-only selection remain unchanged; finalization involved consistency checks only, without rerunning or optimizing the classifier.

### 2026-10-19 — Source-grounded concept-level morphology bank

- Following the lack of improved field robustness in the class-level experiment, the next stage shifts to reusable concept-level morphology representations. No new classifier or distillation training has been performed; improvement is not presumed.
- `data/pathology_morphology_concepts.txt` is the sole source of concept descriptions: 14 short English descriptions of image-observable morphology derived only from `data/pathology_morphology_prompts.txt`. No disease names, diagnostic claims, new pathology information, web research, microscopic details or image data were used. Original disease texts were preserved.
- `scripts/build_pathology_morphology_concepts.py` contains the fixed, manually source-grounded 3-state class mapping. `present` means explicitly supported morphology; `possible` preserves conditional wording; `not_supported` means not established by the text, not visual absence. Surface growth, water-soaked appearance, bacterial surrounding yellowing, curling, narrowing and deformation remain conditional. Exact supporting source sentences and their zero-based indices are saved for each mapped pair. Mapping is source annotation, not an image-level label or training target.
- Frozen `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; `eval()`, inference mode, official `get_text_features`, one description per embedding and L2 normalization. CPU float32, deterministic algorithms, one thread, seed 0, fixed-length padding, no truncation. Existing local model cache used offline.
- Artifact: `artifacts/pathology_text/pathology_morphology_concepts_siglip.pt`; concept embeddings `[14, 768]`. Unit-norm checks passed (maximum deviation about 2.98e-7); no NaN/Inf. The 14×14 cosine matrix is diagnostic only; concept definitions and mapping were fixed before encoding and were not changed based on cosine values. Source SHA-256 hashes, class order, source evidence and model revision are included in the artifact.
- No PlantDoc images, metrics or tuning informed the concept bank. Existing semantic result summaries were read only to finalize that previous experiment. No DINO cache access or change was needed for concept construction.
- Reproduce in this environment: `HF_HUB_OFFLINE=1 PYTHONPATH=/private/tmp/pathology_siglip_deps python3 -B scripts/build_pathology_morphology_concepts.py --cache-dir /private/tmp/pathology_siglip_hf_cache`. `sentencepiece` and the model cache remain in temporary directories as previously recorded. Tensor artifacts remain excluded by the existing gitignore; source txt files, scripts and lightweight result summaries are reviewable for a future commit. No staging, commit or push performed.

- PV description pilot: {"model": "gpt-4.1-mini", "model_version": ["gpt-4.1-mini-2025-04-14"], "prompt_sha256": "df089ab118865ef94828717b6c4fda34bb258437ffa1a69f09ba39adc81366b7", "completed_count": 6, "validation_pass_count": 6, "leakage_count": 0, "failure_count": 0}; fixed label-blind file prompt; 6 PV-train images (1/class), seed 42; original-resolution input, no disease labels in requests, no embedding, no training, no PlantDoc. Descriptions require manual review.

- PV description pilot: {"model": "gpt-4.1-mini", "model_version": ["gpt-4.1-mini-2025-04-14"], "prompt_sha256": "df089ab118865ef94828717b6c4fda34bb258437ffa1a69f09ba39adc81366b7", "completed_count": 30, "validation_pass_count": 30, "leakage_count": 0, "failure_count": 0}; fixed label-blind file prompt; 30 PV-train images (5/class), seed 42; original-resolution input, no disease labels in requests, no embedding, no training, no PlantDoc. Descriptions require manual review.

### 2026-10-19 — PV → GPT description → frozen SigLIP semantic pilot (finalized)

- Motivation: inspect whether label-blind visual descriptions contain class-related semantic structure before scaling annotation. Pipeline: PV-train image → GPT description → frozen SigLIP text embedding → descriptive diagnostics.
- Frozen prompt: `data/pv_vlm_description_prompt.txt`, SHA-256 `df089ab118865ef94828717b6c4fda34bb258437ffa1a69f09ba39adc81366b7`. Only the unchanged prompt, neutral ID and memory-encoded original-resolution image were supplied as model content; no disease label/name, class path or filename was included. API configuration/metadata remained separate. Maximum output validation: 50 words; descriptions were not rewritten. Lexical validation is a screening check, not proof of description correctness.
- Sample: existing PlantVillage train split only, seed 42, 6 classes × 5 images = 30, all original inputs 256×256. The initial six image identities/descriptions were retained; 6 descriptions reused and 24 newly inferred. GPT model `gpt-4.1-mini`, observed version `gpt-4.1-mini-2025-04-14`; 30/30 completed and passed validation, 0 detected disease-name leakage, 0 word-limit violations, 0 failures. No PlantDoc data or results were used in this experiment.
- Encoder: frozen text-only `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; eval/inference mode, deterministic CPU float32, each description separately encoded without added class text or truncation and L2-normalized. Embeddings `[30,768]`, no NaN/Inf. Pairwise cosine over unique unordered pairs: same-class (60 pairs) 0.9141676158 ± 0.0355630136; different-class (375 pairs) 0.9004736320 ± 0.0351854822 (sample std, ddof=1). These dependent pairs are descriptive summaries, not independent statistical replicates.
- Class prototypes: arithmetic mean of five normalized embeddings per class, followed by L2 normalization; shape `[6,768]`. Prototype cosine similarities were high: Bacterial spot–Septoria 0.98752, Leaf Mold–Tomato mosaic virus 0.98807, Late blight–Tomato mosaic virus 0.94091, indicating limited class separation in this natural-description representation.
- Leave-one-out diagnostic: each query was excluded from its own class prototype (other 4 embeddings); other class prototypes used 5 embeddings each. Prediction was maximum cosine. Accuracy 0.30000 (9/30), Macro-F1 0.29209, balanced accuracy 0.30000. Per-class recall in frozen class order (Bacterial spot, Early blight, Late blight, Leaf Mold, Septoria, Tomato mosaic virus): [0.40, 0.40, 0.40, 0.20, 0.00, 0.40]. Confusion matrix (rows=true, columns=predicted, same order): [[2,0,0,1,2,0], [1,2,1,0,0,1], [0,2,2,1,0,0], [1,0,0,1,0,3], [3,0,1,1,0,0], [0,0,0,3,0,2]]. Query support counts and all cosine scores are retained in `embedding_summary.json`.
- Interpretation: this balanced pilot shows weak but observable class-related structure: same-class cosine is slightly higher on average, while class separation remains limited and overlapping. LOO accuracy exceeds the nominal six-class chance accuracy (1/6 ≈ 0.1667) descriptively; no statistical significance claim is made. These results do not establish a strong disease classifier, validated morphology grounding, or external-field robustness. The pilot is insufficient evidence to justify full 5,692-image GPT annotation solely for nearest-prototype classification. The representation may instead be considered as a candidate auxiliary semantic signal for future distillation/alignment experiments; its utility is not established. Full 5,692-image annotation has not been performed.
- Provenance: `scripts/run_pv_vlm_description_pilot.py`, `scripts/build_pv_vlm_description_embeddings.py`, `docs/experiment_results/pv_vlm_description_pilot/{descriptions.csv,summary.json,embedding_summary.json}` and `artifacts/pv_vlm_description/pv_vlm_description_embeddings_siglip.pt`. Generated tensor artifacts remain gitignored. `sentencepiece==0.2.2` is now declared for the SigLIP tokenizer; unrelated dependencies unchanged. Finalization used local consistency checks only: no new API calls, inference, embedding generation, training, tuning or PlantDoc access. No commit or push.

- Structured morphology v2 prompt-development pilot: same 30 PV-train images as v1; strict six-string JSON schema, combined 150-word validation limit, cautious "not clearly visible" wording; {"model": "gpt-4.1-mini", "model_version": ["gpt-4.1-mini-2025-04-14"], "prompt_sha256": "4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c"}; frozen SigLIP google/siglip-base-patch16-224; diagnostics {"same_class": {"count": 60, "mean": 0.9684615979592005, "sample_std": 0.0145442147628839}, "different_class": {"count": 375, "mean": 0.9609444832801819, "sample_std": 0.01610043613046728}, "gap": 0.0075171146790186105, "loo": {"accuracy": 0.23333333333333334, "macro_f1": 0.20341880341880345, "balanced_accuracy": 0.2333333333333333}, "comparison": {"same_class_mean": {"v1": 0.9141676157712937, "v2": 0.9684615979592005, "absolute_difference_v2_minus_v1": 0.05429398218790682}, "different_class_mean": {"v1": 0.9004736320177714, "v2": 0.9609444832801819, "absolute_difference_v2_minus_v1": 0.060470851262410474}, "cosine_gap": {"v1": 0.013693983753522265, "v2": 0.0075171146790186105, "absolute_difference_v2_minus_v1": -0.006176869074503655}, "accuracy": {"v1": 0.3, "v2": 0.23333333333333334, "absolute_difference_v2_minus_v1": -0.06666666666666665}, "macro_f1": {"v1": 0.2920875420875421, "v2": 0.20341880341880345, "absolute_difference_v2_minus_v1": -0.08866873866873867}, "balanced_accuracy": {"v1": 0.30000000000000004, "v2": 0.2333333333333333, "absolute_difference_v2_minus_v1": -0.06666666666666674}}}; V2 differs from V1 in both structured generation and field-wise embedding aggregation; therefore this is a pipeline-level development comparison, not an isolated prompt-only ablation.; no training, threshold tuning, significance or generalization claim; no PlantDoc; independent unseen source-side PV confirmation still required.

- V3-final discriminative structured morphology development: rationale from V2 text-overlap/retention error analysis; frozen six-string strict JSON schema, combined 180-word limit, discriminative_summary 35-word limit and cautious wording; same 30-image development set, no resampling; candidate = discriminative_summary only, frozen SigLIP with lossless chunking; {"model": "gpt-4.1-mini", "versions": ["gpt-4.1-mini-2025-04-14"], "metrics": {"accuracy": 0.23333333333333334, "macro_f1": 0.2324074074074074, "balanced_accuracy": 0.23333333333333336, "cosine_gap": 0.015007034301757871}}; no PlantDoc, no significance claim; prior 60-image confirmation not used; entirely new independent unseen PV-train confirmation required.

- V4 taxonomy-aware structured morphology development: fixed six-class morphology ontology in prompt only; ground-truth labels never dynamically supplied; frozen six-string strict JSON schema, combined 200-word limit, evidence_summary 45-word limit and cautious wording; same 30-image development set, no resampling; candidate = evidence_summary only, frozen SigLIP with lossless chunking; {"model": "gpt-4.1-mini", "versions": ["gpt-4.1-mini-2025-04-14"], "metrics": {"accuracy": 0.4, "macro_f1": 0.42003367003367004, "balanced_accuracy": 0.39999999999999997, "cosine_gap": 0.011147620797157254}}; no PlantDoc, no significance claim; prior 60-image confirmation not used; entirely new independent unseen PV-train confirmation required.

## Semantic Morphology Extraction, Canonical Representation, and Information-Loss Checkpoint

Checkpoint date: 2026-10-21. This consolidates the completed semantic-morphology work since `1c3585a`, including the earlier short V2–V4 entries above. It preserves the distinction between development, independent source confirmation, blocked confirmation, exploratory sensitivity analysis, and future method development. This documentation pass used existing text/results and static script inspection only; no API requests, SigLIP inference, visual feature extraction, model training, or new PlantDoc analysis were performed.

### A. Thesis objective and experimental discipline

Source domain: PlantVillage (PV). External field domain: PlantDoc (PD). The thesis studies transfer from controlled PV images to real field conditions, and whether morphology-oriented semantic information can help reduce the lab-to-field robustness gap relative to visual-only baselines. A motivation is to encourage reliance on visible disease morphology rather than possible source/background shortcuts; these diagnostics do not establish that such shortcuts caused earlier errors.

PlantDoc was previously used for EfficientNet, DINOv2, and other visual baseline evaluations. It was also used in the PV↔PD PCA/domain-shift diagnostic. Consequently, PlantDoc is not historically a completely unseen or untouched dataset. Earlier target-domain characterization and external baseline results remain part of the research history; this checkpoint does not erase that exposure.

PlantDoc was not used for VLM prompt selection, semantic representation selection, morphology ontology design, canonicalization design, teacher/fusion architecture selection, knowledge-distillation design, or hyperparameter tuning in the current semantic-morphology development loop.

Historical target-domain characterization and baseline evaluation were performed on PlantDoc, but the subsequent semantic-morphology and distillation method-development loop is source-only with respect to model selection.

No PlantDoc data were used for prompt development, semantic representation selection, ontology design, or source-side diagnostics documented in this checkpoint. This statement concerns the present development loop, not the historical baseline/PCA work summarized as motivation.

Going forward, PlantDoc metrics will not be consulted to choose an ontology, prompt, teacher/fusion architecture, distillation loss, or hyperparameters. Those decisions must use source-side development/validation only. The completed development/confirmation diagnostics are not evidence of reduced domain gap or improved field robustness.

Frozen candidate systems will later be evaluated on PlantDoc as an external target-domain benchmark, but this must not be described as a historically unseen test set.

### B. Semantic morphology motivation and intended method direction

RAW EfficientNet and frozen DINOv2 visual baselines performed strongly on PV but exhibited substantial performance drops on PD, as documented in the earlier baseline sections. This motivated investigation of a more interpretable morphology-information branch. The aim is not to use GPT as the final disease classifier, nor to replace visual representations with a sparse canonical vector.

The intended method direction is:

```text
PV image
→ DINOv2 visual features
+
VLM/GPT-derived morphology semantic information
→ multimodal/fused teacher representation
→ knowledge distillation
→ image-only student
→ frozen external PlantDoc evaluation
```

DINOv2 visual representation will be retained and used together with semantic text/morphology information. V1–V5, the cue audit, 28D diagnostic, and information-loss audit investigate what the teacher's semantic-information branch observes and preserves. They do not yet implement or validate a fused teacher or distilled student. Canonical morphology vectors are not designed as the standalone final classifier. Subsequent knowledge distillation is planned to transfer semantic/visual teacher knowledge into an image-only student; the fusion design, distillation loss, and student design remain future work.

### C. V1 — free-form morphology description

GPT-4.1-mini (observed version `gpt-4.1-mini-2025-04-14`) produced label-blind natural morphology descriptions. Disease labels, class paths, and filenames were not supplied as model content. The original development sample comprised 30 PV-train images, five per class. The downstream candidate was the entire free-form description encoded by frozen `google/siglip-base-patch16-224` (revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`).

Development LOO class-prototype accuracy was 9/30 = 0.30000; Macro-F1 0.29209; balanced accuracy 0.30000. Same-class cosine mean was 0.91417, different-class mean 0.90047, and cosine gap 0.01369. The descriptions carried some class-related semantic structure, but separation was weak and cross-class similarities were generally high. Generic natural description alone was insufficient in this diagnostic. No significance claim is made.

Provenance: `docs/experiment_results/pv_vlm_description_pilot/{descriptions.csv,summary.json,embedding_summary.json}`; existing V1 scripts and prompt were already covered by `1c3585a`.

### D. V2 — structured visible morphology and overall_summary

V2 generated six string fields: `color_pattern`, `lesions_spots`, `center_border_internal_pattern`, `distribution`, `surface_deformation`, and `overall_summary`. The ground-truth label remained hidden. The prompt requested visible morphology only, cautious wording such as “not clearly visible,” and no biological-absence inference. The combined output validation limit was 150 words. The candidate later selected on development was `overall_summary` alone.

For text exceeding SigLIP's 64-token context, `scripts/siglip_text_encoding.py` partitions all content tokens in token space, budgets special tokens per chunk, and discards no tokens. Each chunk embedding is L2-normalized; chunks receive an equal mean followed by final L2 normalization. Single-chunk results retain the equivalent existing normalized result without redundant normalization. This is lossless with respect to input tokens, not a claim that chunk pooling preserves every semantic relation.

| V2 development representation | Accuracy | Macro-F1 | Balanced accuracy | Cosine gap |
|---|---:|---:|---:|---:|
| overall_summary only | 0.56667 | 0.55469 | 0.56667 | 0.01945 |
| Equal pooling of all six fields | 0.23333 | 0.20342 | 0.23333 | 0.00752 |

Structured generation itself was not sufficient to explain the weaker all-field result. Equal pooling appears to introduce generic/repeated information and compress classes together, whereas the natural summary acted as useful semantic compression on development. This is a development-set observation and selection, not final evidence or an isolated causal ablation of prompt structure.

Provenance: `data/pv_vlm_description_prompt_structured.txt`, `scripts/run_pv_vlm_description_structured_pilot.py`, `docs/experiment_results/pv_vlm_description_structured_pilot/{descriptions.jsonl,summary.json,field_diagnostics.json}`. Summary-only development verification is also retained in `pv_vlm_semantic_confirmation/summary.json`.

### E. Field-level V2 diagnostic

Existing structured outputs were analyzed field by field without new API inference. The original 30-image set gave the following individual-field LOO results:

| Field | Accuracy | Macro-F1 |
|---|---:|---:|
| color_pattern | 0.36667 | 0.37398 |
| lesions_spots | 0.30000 | 0.28290 |
| center_border_internal_pattern | 0.23333 | 0.20723 |
| distribution | 0.23333 | 0.18571 |
| surface_deformation | 0.23333 | 0.21517 |
| overall_summary | 0.56667 | 0.55469 |

`overall_summary` was the strongest individual field; `color_pattern` also showed signal. Distribution and surface deformation were weak alone under this text embedding/prototype protocol. That does not show those information types are intrinsically unimportant: useful information may be present while its embedding or aggregation is ineffective. Indiscriminate pooling performed worse than natural summarization. These are small-sample descriptive findings, not statistical proof. Provenance: `pv_vlm_description_structured_pilot/field_diagnostics.json`.

### F. Independent 60-image V1 versus V2 source confirmation

A new PV-train sample contained 60 images, ten per class, with zero source-image overlap with the original development 30. V2's summary-only candidate had already been selected on development. No PD data were used in this confirmation.

| Representation | Accuracy | Macro-F1 | Balanced accuracy | Cosine gap |
|---|---:|---:|---:|---:|
| V1 free-form | 0.33333 | 0.32222 | 0.33333 | 0.009276 |
| V2 overall_summary | 0.35000 | 0.33830 | 0.35000 | 0.012643 |

Paired correctness: both correct 8; V1 only correct 12; V2 only correct 13; both wrong 27. The large V2 development advantage did not reproduce. V2's source-side advantage remained directionally positive but small; it was retained as an observation candidate rather than a solved representation. No significance claim is made. This set was subsequently inspected in error analysis and is no longer pristine for future prompt confirmation.

Provenance: `scripts/run_pv_vlm_semantic_confirmation.py`, `docs/experiment_results/pv_vlm_semantic_confirmation/{descriptions_v1.csv,descriptions_v2.jsonl,summary.json}`. The protocol embeds the 60-image identity manifest and original-development exclusions.

### G. V2 confirmation error analysis

Text-only analysis of the existing 60-image outputs found overlapping language in difficult class pairs. Bacterial spot (BS) and Septoria (SP) often shared dark-spot, yellowing, and pale-center wording; Septoria summaries did not explicitly express circular/round spots. Early blight (EB) and Late blight (LB) shared irregular brown/necrotic lesion language; concentric-ring evidence for EB and water-soaked wording for LB were frequently missing. Leaf Mold (LM) and mosaic virus (MV) shared yellow-green discoloration/curling language, while explicit visible surface-growth evidence for LM was frequently missing.

Detailed-field-to-summary affirmative retention was 23/25 for pale/gray centers, 21/21 for dark borders/margins, 1/6 for yellow-halo color specificity, and 6/7 for vein association. No affirmative detailed-field ring or surface-growth evidence was detected under that analysis's lexical rules, so affirmative retention rates for those concepts were undefined. Some discriminators were missing from the detailed observations themselves; summary compression alone cannot explain all confusion. Making summaries longer was therefore unlikely, by itself, to address the limitations. Observation quality, cue specificity, and qualifier retention remained relevant hypotheses.

The lexical analysis assesses text, not visual truth. Its own uncertainty/affirmative conventions differ from the later 14-cue audit and must not be silently treated as the same measurement. Provenance: `pv_vlm_semantic_confirmation/error_analysis.json`, including evidence, rules, representative cases, and limitations.

### H. V3 — discriminative structured summary

V3 attempted to retain only visibly distinctive morphology while avoiding generic observations. The candidate was `discriminative_summary`; the same original 30 development images were reused. Accuracy was 0.23333, Macro-F1 0.23241, balanced accuracy 0.23333, and cosine gap 0.01501.

Forcing discriminative selection did not improve the diagnostic. Descriptions also varied across prompt versions: for example, faint concentric-ring wording appeared in V3 for development images where V2 said no clear rings. This is textual instability, not image-verified evidence that either version is correct. Visually distinctive is not necessarily diagnostically discriminative. V3 was label-blind and lacked the six-class task ontology, so it had no explicit task-specific guide to which cues distinguish the classes.

Provenance: `data/pv_vlm_description_prompt_v3_discriminative.txt`, `scripts/run_pv_vlm_description_v3_discriminative.py`, `pv_vlm_description_v3_discriminative/{descriptions.jsonl,summary.json}`.

### I. V4 — taxonomy-aware morphology-only observation

V4 supplied the same six candidate disease categories and visible-morphology guide to every image. The image's true label remained hidden; the model was instructed not to diagnose or name diseases in its output. This was a fixed shared inspection ontology, not image-specific label conditioning. The candidate representation was `evidence_summary`.

Validation rejected disease/pathogen names while allowing generic morphology such as spots, mosaic-like patterns, and blotches. Meta-commentary such as “useful for disease differentiation” was rejected separately from name leakage. Raw responses were retained even when validation failed. Development accuracy was 0.40000, Macro-F1 0.42003, balanced accuracy 0.40000, and cosine gap 0.01115.

Taxonomy-aware guidance performed above V1/V3 but below V2 on development. It appeared potentially useful as observation guidance, while also risking checklist-like descriptions. No confirmed superiority follows from this development comparison.

Provenance: `data/pv_vlm_description_prompt_v4_taxonomy_aware.txt`, `scripts/run_pv_vlm_description_v4_taxonomy_aware.py`, `pv_vlm_description_v4_taxonomy_aware/{descriptions.jsonl,summary.json}`.

### J. V5 — hybrid V2 summary and taxonomy guidance

V5 aimed to preserve V2's broader natural `overall_summary` while using V4's taxonomy only for inspection. On the original development sample, accuracy was 0.30000, Macro-F1 0.30736, balanced accuracy 0.30000, and cosine gap 0.01531.

The combination did not produce additive benefit in this test. Checklist/negative-cue language may have diluted useful information, but this mechanism was not isolated experimentally. Taxonomy guidance should not simply be injected into every description stage on the assumption that it improves representation.

Provenance: `data/pv_vlm_description_prompt_v5_hybrid.txt`, `scripts/run_pv_vlm_description_v5_hybrid.py`, `pv_vlm_description_v5_hybrid/{descriptions.jsonl,summary.json}`.

### K. Frozen V2 versus V4 — new 120-image confirmation attempt

The frozen comparison selected 120 new PV-train images, 20 per class, seed 42, with neutral IDs `pv_confirm2_001`–`pv_confirm2_120`. Source identities had zero overlap with both the development 30 and previous confirmation 60. V2/V4 used paired identical image bytes. Prompts were frozen and prompt tuning on this set was prohibited. No PD data were used.

Primary status: `blocked_invalid_or_missing_paired_outputs`. V4 had 120/120 valid outputs; V2 had 115/120. The five V2 failures were solely the frozen combined 150-word validation rule: word counts 160, 151, 152, 168, and 157. Operational failure rate: 5/120 = 4.1667%. These were structurally parsed descriptions without other recorded validation errors; exceeding the word limit is an operational compliance limitation, not evidence that the descriptions contained no usable morphology. Their morphological correctness was not independently established.

The primary protocol required 120 valid paired outputs. Consequently, the primary confirmatory comparison was not completed; no successful confirmation or winner is recorded.

Provenance: `scripts/run_pv_vlm_v2_v4_confirmation2.py`, `pv_vlm_v2_v4_confirmation2/{sample_manifest.json,v2_descriptions.jsonl,v4_descriptions.jsonl,summary.json}`. Frozen prompt, validator, helper, and sample hashes remain in the saved protocol.

### L. Exploratory common-valid 115 sensitivity analysis

**EXPLORATORY_COMMON_VALID_115_NOT_CONFIRMATORY**

Only images valid under both frozen protocols were included. V2-induced exclusions may be non-random; the original confirmation decision rule was not applied. These are exploratory/sensitivity metrics only, with no winner or significance claim.

| Representation | Accuracy | Macro-F1 | Balanced accuracy | Cosine gap |
|---|---:|---:|---:|---:|
| V2 | 0.373913 | 0.361192 | 0.369444 | 0.013762 |
| V4 | 0.452174 | 0.447038 | 0.449366 | 0.010946 |

V2 same-class cosine: 0.869517 ± 0.064121; different-class: 0.855755 ± 0.064236. V4 same-class: 0.891983 ± 0.053843; different-class: 0.881037 ± 0.054232. Standard deviations are sample standard deviations. Pair summaries are descriptive and contain dependent pairs.

Paired correctness: both correct 26; V2 only 17; V4 only 26; both wrong 46.

| Class | Support | V2 recall | V4 recall |
|---|---:|---:|---:|
| BS | 19 | 0.2105 | 0.3158 |
| EB | 18 | 0.1667 | 0.2778 |
| LB | 19 | 0.3158 | 0.4737 |
| LM | 20 | 0.6000 | 0.5000 |
| SP | 20 | 0.4500 | 0.5500 |
| MV | 19 | 0.4737 | 0.5789 |

Confusion counts V2→V4: BS→SP 7→5; EB→LB 9→6; LB→EB 7→3; MV→LM 6→4; LM→MV worsened 2→5. V4 recall was higher in five of six classes, an encouraging exploratory pattern across several difficult pairs. Non-random compliance exclusions prevent confirmatory interpretation. Global cosine gap did not consistently track prototype classification quality and remains a descriptive diagnostic rather than the primary selection criterion.

Provenance: `pv_vlm_v2_v4_confirmation2/summary.json`, subtree `exploratory_common_valid_sensitivity`. The enclosing primary status remains blocked.

### M. Canonical morphology motivation

Natural text is rich but variable: similar observations can be phrased as “small dark lesions” or “tiny blackish spots.” Canonicalization maps observations into a standard visual vocabulary to improve interpretability and investigate whether generic text embedding discards relevant information. It must not invent observations absent from the text. This is investigation of the future teacher's semantic branch, not a standalone final-classifier proposal.

### N. Existing 14-cue ontology and states

The frozen cue order is:

1. small_dark_spots
2. circular_spots
3. dark_borders
4. lighter_gray_centers
5. surrounding_yellowing
6. concentric_ring_pattern
7. large_irregular_blotches
8. water_soaked_appearance
9. yellowish_patches
10. olive_brown_surface_growth
11. mosaic_mottled_green_pattern
12. leaf_curling
13. leaf_narrowing
14. leaf_deformation

`supported` means explicit positive visible evidence in existing V2 text; `uncertain` captures weak or partial textual support; `not_observed` means no positive textual support under the rules. **not_observed does not mean biological absence.** Hidden labels were used only after state extraction for aggregation. Existing assignments were not changed by the subsequent diagnostics.

### O. Original-development 14-cue coverage audit

Only existing original 30 V2 outputs were used, without new API inference. Deterministic, inspectable vocabulary/regex rules and evidence snippets produced 420 image×cue assignments.

| Cue | Supported | Uncertain | Not observed | S+U coverage |
|---|---:|---:|---:|---:|
| small_dark_spots | 6 | 6 | 18 | 40.0% |
| circular_spots | 0 | 0 | 30 | 0.0% |
| dark_borders | 10 | 0 | 20 | 33.3% |
| lighter_gray_centers | 8 | 2 | 20 | 33.3% |
| surrounding_yellowing | 2 | 16 | 12 | 60.0% |
| concentric_ring_pattern | 0 | 3 | 27 | 10.0% |
| large_irregular_blotches | 4 | 4 | 22 | 26.7% |
| water_soaked_appearance | 0 | 0 | 30 | 0.0% |
| yellowish_patches | 5 | 13 | 12 | 60.0% |
| olive_brown_surface_growth | 0 | 0 | 30 | 0.0% |
| mosaic_mottled_green_pattern | 7 | 1 | 22 | 26.7% |
| leaf_curling | 8 | 18 | 4 | 86.7% |
| leaf_narrowing | 8 | 1 | 21 | 30.0% |
| leaf_deformation | 9 | 8 | 13 | 56.7% |

Most frequently represented: curling, surrounding yellowing, yellowish patches, deformation, and small dark spots. No positive/uncertain text matches occurred for circular spots, water-soaked appearance, or olive-brown growth. Mostly-uncertain flags applied to surrounding yellowing, concentric rings, yellowish patches, and curling. Several pathology-oriented cues were rarely or never expressed in these descriptions; this does not establish pathology irrelevance or image-level absence. Canonicalization cannot recover missing source observations.

Rules are a first pass: general yellowing without explicit halo/patch geometry can be partial support, pale/light centers are accepted as lighter centers, and negation scope or bounded attribute matching can be ambiguous. Provenance: `scripts/audit_v2_morphology_cue_coverage.py`, `pv_vlm_morphology_cue_audit/coverage_audit.json`.

### P. Canonical 28D representation diagnostic

Each cue uses two unweighted binary channels in the fixed cue order: supported→[1,0], uncertain→[0,1], not_observed→[0,0]. There are 28 dimensions, no learned weights, training, or tuning. Cosine LOO class-prototype diagnostics use the arithmetic mean of four remaining own-class vectors and five vectors for each other class. Complete zero vectors were checked before cosine/prototype metrics; none existed.

Active supported channels per image: 2.23 ± 1.59; uncertain channels: 2.40 ± 1.61; min–max for both: 0–6. Three cues were constant zero across both channels: circular spots, water-soaked appearance, and olive-brown growth. Standard deviations use ddof=1.

Development accuracy was 0.4000 (12/30), Macro-F1 0.3771, and balanced accuracy 0.4000. Same-class cosine was 0.392626 ± 0.245173, different-class 0.270002 ± 0.225445, gap 0.122624. Class recalls in BS/EB/LB/LM/SP/MV order were [0.60, 0.80, 0.40, 0.00, 0.60, 0.00]. One exact maximum-score tie (`pv_desc_027`, LM/SP) was resolved by the documented sorted-class-order rule.

The vector preserved class-related source-side structure but did not outperform V2 summary→SigLIP (0.56667 accuracy, 0.55469 Macro-F1). LM and MV had zero recall in this particular diagnostic, suggesting the present ontology/encoding did not separate them adequately. This is not proof that their relevant morphology is intrinsically unrepresentable.

A larger cosine gap across different representation spaces is not evidence of superior representation quality. The sparse-vector and SigLIP geometries differ, so their gap magnitudes cannot establish relative superiority.

Provenance: `scripts/analyze_canonical_morphology_representation.py`, `pv_vlm_morphology_cue_audit/canonical_28d_diagnostic.json`, which retains feature order, per-image vectors/scores, confusion matrix, class profiles, and fixed development references.

### Q. V2→canonical information-loss audit

The audit used only V2 structured development descriptions, the cue coverage audit, and the canonical 28D diagnostic, all matched to the same original 30 images (six classes × five). Input hash chains, identities, labels, and state/vector consistency were checked. No new API/SigLIP inference, confirmation samples, or PD data were used, and no existing cue assignments changed.

Question: which visibly descriptive information in the six V2 fields is not adequately preserved by the current 14-cue representation? Transparent keyword/regex rules extract candidate features as `present`, `uncertain`, or `not_mentioned`. Extraction is label-blind; labels describe aggregates only. Generic prose is excluded. Surface texture beyond deformation was included as an additional family G alongside focus families A–F.

| Information family | Images with loss | Image×feature loss records |
|---|---:|---:|
| C — Distribution geometry | 27/30 | 53 |
| D — Spatial/location information | 25/30 | 50 |
| A — Lesion count/density | 24/30 | 26 |
| B — Lesion size | 17/30 | 33 |
| G — Additional surface texture | 17/30 | 24 |
| F — Color structure | 16/30 | 27 |
| E — Lesion organization | 8/30 | 8 |

Families overlap. Counts are image×feature records, not raw repeated phrase counts or independent information bits; related features can overlap within and across families.

| Lost feature | Present | Uncertain | Coverage |
|---|---:|---:|---:|
| scattered_distribution | 19 | 0 | 63.3% |
| uneven_distribution | 19 | 0 | 63.3% |
| central_associated | 14 | 1 | 50.0% |
| small_lesion_size | 14 | 0 | 46.7% |
| numerous_lesions | 13 | 0 | 43.3% |
| rough_surface_texture | 10 | 2 | 40.0% |
| upper_leaf_associated | 11 | 0 | 36.7% |
| dark_lesion_centers | 11 | 0 | 36.7% |
| margin_associated | 10 | 0 | 33.3% |
| multiple_lesions | 9 | 0 | 30.0% |
| mixed_lesion_sizes | 9 | 0 | 30.0% |
| medium_lesion_size | 7 | 0 | 23.3% |
| widespread_distribution | 7 | 0 | 23.3% |
| dark_brown_black_discoloration | 6 | 0 | 20.0% |
| raised_surface_texture | 2 | 4 | 20.0% |

The audit's `strong_candidate` review flags were: scattered_distribution, uneven_distribution, central_associated, upper_leaf_associated, margin_associated, numerous_lesions, multiple_lesions, medium_lesion_size, widespread_distribution, and rough_surface_texture. These are candidate ontology extensions only. They have not been added or evaluated as a new representation. Ranking is descriptive by coverage, redundancy/ambiguity risk, and class-distribution variation as a tie breaker; recommendations use fixed coverage/risk rules, never classification accuracy or label-optimized performance.

Descriptive example only (n=5 per class): dark_brown_black_discoloration occurred in 5/5 Early-blight texts, 1/5 Late-blight texts, and 0/5 in each other class. Frequency is not predictive validation; class variation is not causality or image-verified pathology truth.

Risks include partial redundancy between standalone size features and existing combined cues, regex negation scope, object scope, and association versus dominant location. Existing mottling content is excluded from the unpatterned-green-contrast proposal where detected. Presence/uncertainty in text is not a biological ground-truth annotation, and not_mentioned is not biological absence.

The initial ontology discards substantial geometry/distribution/count information. This is a plausible, untested explanation for its lower prototype performance than V2 summary→SigLIP; the audit is not a causal ablation. V2 contains spatial, organizational, and texture information beyond the initial pathology-focused cue bank.

Provenance: `scripts/audit_v2_canonical_information_loss.py`, `pv_vlm_morphology_cue_audit/information_loss_audit.json`, including per-image evidence/rejected matches, overall/per-class counts, family summaries, rules, and candidate recommendations.

### R. Current scientific interpretation and working hypothesis

The completed source-side diagnostics support the following limited synthesis:

1. VLM descriptions contain class-related morphology signal in PV text-based diagnostics; visual grounding accuracy is not established by these metrics alone.
2. Structured V2 natural summaries retained more useful prototype structure on development than the initial 14-cue vector, while their large development gain over V1 did not reproduce on independent confirmation.
3. The initial canonical ontology was pathology-cue-centric and discarded geometry, distribution, count, organization, and texture information that remained in V2 text.
4. Taxonomy-aware prompting showed encouraging exploratory behavior, but V4 superiority was not confirmed.
5. Forcing more discriminative or taxonomy-heavy text did not reliably improve representation.
6. Semantic-branch quality depends both on what the VLM observes and how observations are represented downstream. A stronger standalone semantic diagnostic does not establish a stronger fused teacher or distilled student.

Working hypothesis: a useful morphology semantic branch may need both pathology-specific lesion cues and image-grounded count, size, spatial concentration, organization, and texture. These should complement retained DINOv2 visual information in a multimodal teacher. This remains a source-side hypothesis; no PV→PD gap reduction has been demonstrated for this method.

The main thesis question is:

> Whether adding morphology-oriented semantic information to DINOv2 visual representations, and subsequently distilling that multimodal knowledge into an image-only student, improves lab-to-field robustness relative to visual-only baselines.

There is no positive answer yet. No statistical significance, causal morphology, confirmed V4 superiority, field robustness improvement, or domain-gap reduction is claimed here.

### S. Next planned research step and checkpoint provenance

Design an expanded morphology+geometry ontology for the semantic branch using the coverage and information-loss audits. Do not append every frequent feature: assess redundancy and extraction ambiguity, preserve interpretability, distinguish presence from uncertainty, and retain spatial/count/size information where justified. The next source-side diagnostic should test whether an expanded canonical representation retains more of V2's class-related structure. No expanded ontology has yet been implemented or evaluated.

Retain DINOv2 visual features, then investigate how semantic text/morphology information can form a fused/multimodal teacher. Teacher architecture, fusion, distillation loss, and hyperparameters must be selected using PV-side evidence only. Distillation into an image-only student and frozen external PD benchmarking are later steps. PD scores must not guide any of these method-development decisions, and the eventual benchmark must acknowledge prior historical PD exposure.

Provenance verification before this edit: 144 numeric/identity/hash checks passed. Supplied values agree with repository outputs at their stated rounded precision; no numerical discrepancy was found. Checks covered V1–V5 and individual V2 fields, previous-60 metrics/paired counts and retention, blocked-120 validity/failure word counts, exploratory-115 metrics/recalls/confusion trends, 14-cue counts, 28D metrics/sparsity, information-loss families/features, pairwise source-sample disjointness, frozen prompt/validator/helper hashes, and chained audit input hashes. Actual result files and static scripts were inspected; no experiment was rerun to obtain these results. Historical error-analysis source hashes are snapshots at the time of that analysis, including its earlier research-log version; they do not assert that this subsequently appended log is unchanged.

Existing result directories retain the detailed manifests, summaries, descriptions, error analysis, and audits referenced above. Future checkpoint inclusion should be limited to the four V2–V5 prompts, seven completed generation/encoding scripts, three morphology-analysis scripts, relevant source-side JSON/JSONL/CSV results in the seven semantic-morphology result directories, and this log. Generated `.pt` embeddings/model artifacts and any PD data/results must remain outside that checkpoint. This pass performs no staging, commit, or push.


## 2026-12-01 — Expanded Ontology v1: source-side development representation feasibility and ablations

Experiment identity: `pv_v2_expanded_morphology_geometry_ontology_v1`. This is an exploratory source-side, development-set representation feasibility / ablation study, not confirmation. The previous checkpoint above is preserved as the historical state before this experiment.

### Motivation and hypothesis

The initial 14-cue/28D canonical representation did not match V2 natural-text overall_summary→SigLIP on the original development sample (accuracy 0.4000 versus 0.5667). The information-loss audit found geometry/distribution information in 27/30 descriptions, spatial/location information in 25/30, count/density in 24/30, size in 17/30, additional texture in 17/30 and organization in 8/30. Those overlapping text inventories motivated this frozen expansion; they did not establish feature utility.

Hypothesis: **An expanded morphology+geometry ontology may preserve information already present in V2 descriptions that was discarded by the initial pathology-focused ontology.**

Only the canonical semantic ontology / representation changed. The original 30 V2 images, existing V2 generated text/GPT outputs, labels, source split and LOO prototype protocol remained fixed. No OpenAI/VLM inference, SigLIP inference, text regeneration, classifier training, threshold fitting, confirmation-set access or PlantDoc access occurred. This concerns the future teacher's semantic branch; canonical vectors are not intended to replace DINOv2 or become the final standalone classifier.

### Inputs, validation and reproducibility

The script opens only the existing development descriptions, coverage audit, canonical diagnostic, information-loss audit and stored V2 field diagnostics. All 30 original neutral IDs (`pv_desc_001`–`pv_desc_030`) match across the three audits and descriptions, labels agree, six classes each contain five images, and 30 source-image identities are unique. The coverage→V2, canonical→coverage and information-loss input hash chains match. No image file is opened. The V2 experiment ID and all completed/parse-valid/validation-pass flags and six text fields are checked. The existing V2 field result supplies the summary→SigLIP reference without opening embeddings or running an encoder.

Extraction receives only the six text fields. Labels enter only validation, aggregation and prototype diagnostics. The script reproduces all 420 historical 14-cue states with **zero disagreements**, and reproduces the old 28D metrics, confusion matrix, all predictions and all six prototype scores per image exactly. The 13 identically named old cues retain their assignments unchanged. Historical files are not rewritten.

Run: `python3 -B scripts/analyze_expanded_morphology_ontology_v1.py` (standard library only). The JSON records all five input SHA-256 hashes, the experiment script and three reused dependency script hashes, source identities, cue/channel order, rule version, exact regex rules, rejected/negated matches, states, vectors, predictions, all prototype scores, coverage, block sparsity, pair geometry, ablations, profiles and limitations. Rules and masks are defined before extraction/metrics and their serialized freeze hash is printed before execution. No post-result rule tuning was performed.

### Frozen ontology, encoding and extraction policy

The five families and exact 28-cue order are:

- **pathology_appearance (12)**: `small_dark_spots`, `circular_spots`, `dark_borders`, `lighter_gray_centers`, `surrounding_yellowing`, `concentric_ring_pattern`, `large_irregular_blotches`, `water_soaked_appearance`, `yellowish_patches`, `olive_brown_surface_growth`, `mosaic_mottled_green_pattern`, `dark_brown_black_discoloration`.

- **count_size (5)**: `multiple_lesions`, `numerous_lesions`, `small_lesion_size`, `medium_lesion_size`, `mixed_lesion_sizes`.

- **distribution_geometry (4)**: `scattered_distribution`, `clustered_distribution`, `localized_distribution`, `widespread_distribution`.

- **leaf_relative_location (2)**: `margin_associated`, `vein_associated`.

- **organization_texture_deformation (5)**: `coalescing_lesions`, `rough_surface_texture`, `leaf_curling`, `leaf_narrowing`, `other_leaf_deformation`.

Each cue has adjacent supported then uncertain binary channels: supported→[1,0], uncertain→[0,1], not_observed→[0,0]. Thus 28 cues produce exactly 56 dimensions, without weights, a 0.5 uncertainty scalar or learning. The JSON saves the complete channel order. `not_observed` means no positive textual support under the rules, **never biological absence**.

The unchanged historical engine preserves full/partial matches and conservative clause negation for the 13 shared cues. This explicitly retains an inherited semantic exception: partial composite evidence can be uncertain without an explicit hedge (e.g. yellowing without halo geometry). Changing those assignments would confound historical comparability. For expanded cues, explicit positive vocabulary is required, with faint/slight/possible/weak/unclear and related wording treated as uncertain; explicit negation wins. Aggregation is supported > uncertain > not_observed across fields; contradictory or rejected matches remain inspectable.

New rules reuse the information-loss inventory's vocabulary and clause splitting where appropriate, with frozen exclusions. Count requires explicit cardinality/qualitative count wording; a plain plural alone is insufficient. The same explicit high-count vocabulary independently supports both multiple_lesions and numerous_lesions by policy, rather than propagating one cue state into another. Small dark spots can legitimately support both the compound pathology cue and independent small size. Distribution states are not logical opposites. Margins require leaf context and lesion/color association, excluding image edges and deformation-only location; vein association must be explicit. Coalescence requires merging/coalescing plus lesion/spot/blotch context. Roughness is not inferred from wrinkling, lighting or raised texture. No feature encodes image top/center/bottom or image left/right, even though such words can remain in quoted source evidence.

`other_leaf_deformation` requires explicit wrinkling/puckering/shriveling/buckling/twisting. Generic deformation, irregular margins, curling and narrowing alone are excluded to prevent counting curling/narrowing twice. This intentionally differs from historical leaf_deformation: 13 images change from old supported/uncertain to new not_observed. The JSON lists every change separately from replay discrepancies. Consequently this comparison evaluates a revised ontology, **not a pure append-only addition of 14 independent cues**. Ablation E is also not identical to the historical 14-cue reference: it includes dark_brown_black_discoloration and the revised other-deformation cue.

Before experiment metrics, 12 targeted text fixtures checked explicit multiplicity/high count, negative roughness, slight/weak roughness, curling/narrowing exclusion, explicit wrinkling, lesion-context coalescence, rejection of merging color patches, image-edge rejection, leaf-edge support and lack of high-count inference from multiplicity.

Deferred candidates were deliberately excluded before metrics:

| Candidate | Reason |
|---|---|
| `uneven_distribution` | Too generic; overlaps several distribution states. |
| `large_lesion_size` | Redundant with compound large_irregular_blotches in v1. |
| `upper_leaf_associated` | Orientation/framing shortcut risk; ambiguous leaf-relative meaning. |
| `central_associated` | Leaf center versus lesion center and framing ambiguity. |
| `tip_associated` | Deferred to avoid uncertain tip/edge distinctions in this first expansion. |
| `interveinal_associated` | Deferred pending cleaner distinction from vein association and mottling. |
| `raised_surface_texture` | Lighting, relief and deformation ambiguity. |
| `single_large_contiguous_lesion` | Compound/redundant with size, blotch and organization concepts. |
| `patch_like_discoloration` | Generic and overlaps yellowish patches and discoloration. |

### Coverage and sparsity

Counts are text assignments, not independently verified image annotations. S=supported, U=uncertain, N=not_observed; each row sums to 30.

| Cue | S | U | N | S+U coverage |
|---|---:|---:|---:|---:|
| `small_dark_spots` | 6 | 6 | 18 | 40.0% |
| `circular_spots` | 0 | 0 | 30 | 0.0% |
| `dark_borders` | 10 | 0 | 20 | 33.3% |
| `lighter_gray_centers` | 8 | 2 | 20 | 33.3% |
| `surrounding_yellowing` | 2 | 16 | 12 | 60.0% |
| `concentric_ring_pattern` | 0 | 3 | 27 | 10.0% |
| `large_irregular_blotches` | 4 | 4 | 22 | 26.7% |
| `water_soaked_appearance` | 0 | 0 | 30 | 0.0% |
| `yellowish_patches` | 5 | 13 | 12 | 60.0% |
| `olive_brown_surface_growth` | 0 | 0 | 30 | 0.0% |
| `mosaic_mottled_green_pattern` | 7 | 1 | 22 | 26.7% |
| `dark_brown_black_discoloration` | 6 | 0 | 24 | 20.0% |
| `multiple_lesions` | 22 | 0 | 8 | 73.3% |
| `numerous_lesions` | 13 | 0 | 17 | 43.3% |
| `small_lesion_size` | 14 | 0 | 16 | 46.7% |
| `medium_lesion_size` | 7 | 0 | 23 | 23.3% |
| `mixed_lesion_sizes` | 9 | 0 | 21 | 30.0% |
| `scattered_distribution` | 19 | 0 | 11 | 63.3% |
| `clustered_distribution` | 1 | 0 | 29 | 3.3% |
| `localized_distribution` | 3 | 0 | 27 | 10.0% |
| `widespread_distribution` | 6 | 0 | 24 | 20.0% |
| `margin_associated` | 9 | 0 | 21 | 30.0% |
| `vein_associated` | 3 | 1 | 26 | 13.3% |
| `coalescing_lesions` | 4 | 0 | 26 | 13.3% |
| `rough_surface_texture` | 10 | 2 | 18 | 40.0% |
| `leaf_curling` | 8 | 18 | 4 | 86.7% |
| `leaf_narrowing` | 8 | 1 | 21 | 30.0% |
| `other_leaf_deformation` | 3 | 1 | 26 | 13.3% |

| Block | Mean S/image | Mean U/image | Mean total active | Total sample SD | Total min–max |
|---|---:|---:|---:|---:|---:|
| pathology_appearance | 1.6000 | 1.5000 | 3.1000 | 1.6263 | 0–7 |
| count_size | 2.1667 | 0.0000 | 2.1667 | 1.7036 | 0–5 |
| distribution_geometry | 0.9667 | 0.0000 | 0.9667 | 0.6149 | 0–2 |
| leaf_relative_location | 0.4000 | 0.0333 | 0.4333 | 0.5040 | 0–1 |
| organization_texture_deformation | 1.1000 | 0.7333 | 1.8333 | 1.0199 | 0–4 |
| all_28_cues | 6.2333 | 2.2667 | 8.5000 | 3.7852 | 2–14 |

All SDs use ddof=1; the JSON also saves S and U SD/min/max separately for each block. Overall supported activity is 6.2333 ± 3.2977 (1–13); uncertain activity is 2.2667 ± 1.4368 (0–6). Total activity is 8.5 ± 3.7852 (2–14), compared with 4.6333 active channels/image in the old encoding. Mean active-cue fraction is 30.36% and mean 56-channel occupancy is 15.18%; no image exceeds 50% active cues. This does not suggest near-saturation, but there is no validated excessive-density threshold and overlapping count/size cues can overweight related wording under equal channel weights.

Three cues remain constant zero: circular_spots, water_soaked_appearance, olive_brown_surface_growth; 20 individual channels are constant zero. No complete 56D image vector is zero. All five ablations also contain no zero query vectors, so all cosine diagnostics are defined. Highest semantic activity: pv_desc_009 and pv_desc_022, 14 channels each. Lowest: pv_desc_021, two channels. Zero coverage does not establish image-level absence or cue uselessness.

### Full diagnostic, fixed comparisons and pair geometry

The diagnostic excludes the query from its own class prototype (remaining four raw vectors averaged); other prototypes average five. Cosine is taken against arithmetic-mean prototypes. Exact maximum ties use the first class in sorted historical class order. Full 56D has no exact prediction ties. Matrices below use rows=true and columns=predicted in **BS, EB, LB, LM, SP, MV** order.

| Representation | Accuracy | Macro-F1 | Balanced accuracy |
|---|---:|---:|---:|
| Frozen old 14 cues / 28D | 0.400000 | 0.377104 | 0.400000 |
| Expanded 28 cues / 56D | 0.400000 | 0.373016 | 0.400000 |
| Existing V2 overall_summary→SigLIP | 0.566667 | 0.554690 | 0.566667 |

Full 56D gets 12/30 correct: unchanged accuracy/balanced accuracy versus old 28D, Macro-F1 lower by 0.004089. It remains five correct images below the natural-summary reference. These are descriptive comparisons on the same development sample, not confirmatory comparisons.

| Class | Old 28D recall | Expanded 56D recall |
|---|---:|---:|
| BS | 0.60 | 0.80 |
| EB | 0.80 | 0.80 |
| LB | 0.40 | 0.40 |
| LM | 0.00 | 0.00 |
| SP | 0.60 | 0.40 |
| MV | 0.00 | 0.00 |

BS→SP changes 1→0, while SP→BS changes 1→2 (combined pair confusion stays two). EB→LB stays 1→1; LB→EB changes 2→1 (combined three→two). LM→MV changes 4→3, while MV→LM changes 2→3 (combined remains six). LM and MV recall both remain zero despite their predictions redistributing; fewer errors in one direction does not imply better recall for either class.

Unique unordered pairs (no diagonal): same-class n=60, cosine 0.401897 ± 0.255872; different-class n=375, cosine 0.312335 ± 0.211725; gap 0.089562. Sample SD uses ddof=1. Pairs are dependent. The old 28D gap was 0.122624; a cross-space gap difference is not evidence for representation superiority or inferiority.

### Predefined family ablations

All ablations zero channels of the same frozen 56D vectors, preserving original dimensional order, encoding and LOO/tie rules. D keeps all deformation cues active. E retains only the 12 pathology cues and three deformation cues. No ontology, rule, weight or threshold was selected using these results.

| Variant | Accuracy | Macro-F1 | Balanced accuracy | Recalls BS/EB/LB/LM/SP/MV |
|---|---:|---:|---:|---|
| full | 0.400000 | 0.373016 | 0.400000 | 0.80/0.80/0.40/0.00/0.40/0.00 |
| A_remove_count_size | 0.300000 | 0.280828 | 0.300000 | 0.40/0.80/0.40/0.00/0.20/0.00 |
| B_remove_distribution | 0.433333 | 0.403439 | 0.433333 | 0.80/1.00/0.40/0.00/0.40/0.00 |
| C_remove_leaf_relative_location | 0.433333 | 0.407191 | 0.433333 | 0.80/0.80/0.40/0.00/0.40/0.20 |
| D_remove_organization_texture | 0.433333 | 0.415608 | 0.433333 | 0.80/0.80/0.40/0.00/0.40/0.20 |
| E_pathology_deformation_only | 0.466667 | 0.465559 | 0.466667 | 0.60/0.80/0.60/0.20/0.40/0.20 |

All full/ablation confusion matrices (BS/EB/LB/LM/SP/MV columns):

full:

```text
BS  4 1 0 0 0 0
EB  0 4 1 0 0 0
LB  1 1 2 1 0 0
LM  1 0 0 0 1 3
SP  2 0 0 0 2 1
MV  1 1 0 3 0 0
```

A_remove_count_size:

```text
BS  2 0 1 1 1 0
EB  0 4 1 0 0 0
LB  1 1 2 0 0 1
LM  1 0 0 0 1 3
SP  3 0 1 0 1 0
MV  1 1 0 3 0 0
```

B_remove_distribution:

```text
BS  4 0 1 0 0 0
EB  0 5 0 0 0 0
LB  1 1 2 1 0 0
LM  1 0 1 0 0 3
SP  2 0 0 0 2 1
MV  1 1 0 3 0 0
```

C_remove_leaf_relative_location:

```text
BS  4 0 1 0 0 0
EB  0 4 1 0 0 0
LB  1 1 2 1 0 0
LM  1 0 0 0 1 3
SP  2 0 0 0 2 1
MV  1 1 0 2 0 1
```

D_remove_organization_texture:

```text
BS  4 0 0 0 1 0
EB  0 4 1 0 0 0
LB  1 1 2 1 0 0
LM  1 0 0 0 2 2
SP  2 0 0 0 2 1
MV  1 0 0 3 0 1
```

E_pathology_deformation_only:

```text
BS  3 0 1 0 1 0
EB  0 4 1 0 0 0
LB  0 1 3 0 0 1
LM  1 0 0 1 0 3
SP  2 0 0 0 2 1
MV  2 0 0 2 0 1
```

Removing count/size reduces accuracy to 9/30; removing distribution, leaf location, or organization/texture separately gives 13/30; E gives 14/30. This non-monotonic pattern describes how these masks change prototype geometry on five images/class. It does not establish causal feature importance or justify selecting E as a validated replacement. E's two-correct-image gain over full includes the changed pathology/deformation definitions relative to old 28D. The result does not support a simple claim that adding more geometry consistently improves structure.

### Descriptive class profiles

The JSON retains the 56D per-class mean vector, top supported/uncertain frequencies and strongest expanded-only cues (S+U frequency). Top-five lists include all fifth-place ties; expanded-only excludes renamed other_leaf_deformation. Labels are used only after extraction. The following are examples, not pathology truth:

- BS: multiple and scattered each supported in 5/5; size/mixed-size cues in 4/5; yellowish patches uncertain in 5/5.
- EB: dark discoloration and multiple each supported in 5/5; scattered, margin association and roughness in 4/5; small-dark-spots uncertain in 3/5.
- LB: dark borders, lighter centers, multiple and curling each supported in 3/5; surrounding yellowing uncertain in 2/5. Expanded size-range/roughness coverage is 2/5 each.
- LM: mosaic, multiple and scattered each supported in 3/5; surrounding yellowing uncertain in 4/5; small size, vein association and roughness each represented in 2/5.
- SP: multiple/scattered each supported in 4/5; numerous/small size in 3/5; yellowish patches uncertain in 4/5.
- MV: mosaic supported in 3/5; several expanded count/size/scattered/vein/roughness cues represented in 2/5; curling uncertain in 4/5.

### Observation, hypothesis, limitations and next step

**Observation:** expansion captures additional explicit text information but does not improve full LOO accuracy/balanced accuracy over old 28D, slightly reduces Macro-F1 and still fails to recall LM/MV. Several related count/size dimensions activate together. The ablations change source-development geometry in mixed directions. Existing natural-text SigLIP remains descriptively stronger on this sample.

**Hypothesis:** ontology scope alone may not explain the natural-text/canonical gap. Richer language, relations lost by bag-of-cue states, overlapping dimensions, uncertainty encoding or text-observation errors could matter. These mechanisms are not isolated here. Failure of this frozen expansion does not establish that canonical morphology is inherently unsuitable.

**Limitations:** n=30 with five examples/class; repeated development reuse; no independent validation or significance claim; dependent pair geometry; bounded regex/object/negation/hedge scope; incomplete synonym coverage; conservative exclusions; inherited partial-evidence semantics; intentional narrowing of the old deformation definition; cue redundancy and equal channel weighting; descriptions not image-verified; no biological absence inferred from missing text. Family ablations are exploratory diagnostics, not causal tests. No field robustness, domain-gap reduction, fusion quality or distillation benefit is established.

**Consequence:** retain the natural-text SigLIP branch as an important semantic comparator. Further canonical-branch investigation is reasonable only with its limitations explicit and a separately frozen future protocol, rather than selecting cues/masks from these development scores. Eventually compare canonical and natural-text branches and their combination with DINOv2 using source-only method development; multimodal-teacher fusion, distillation into an image-only student and external PlantDoc evaluation remain future work. None is implemented here.

Provenance: `scripts/analyze_expanded_morphology_ontology_v1.py` and `docs/experiment_results/pv_vlm_expanded_ontology_v1/expanded_ontology_v1_diagnostic.json`. Only those two files are created and this log is appended. No staging, commit or push.


## 2026-12-01 — First DINOv2 + V2 SigLIP teacher baseline: mandatory coverage preflight

Experiment: `dino_v2_siglip_fusion_teacher_v1`. Status: **blocked_insufficient_v2_semantic_coverage**. No model was trained, no inference/encoding was run, and no API data were generated. This is a preflight result, not a completed fusion experiment or a negative result about semantic complementarity.

### Motivation and question

Standalone semantic diagnostics suggested useful class-related structure in V2 natural text, but those diagnostics are not the thesis endpoint. The actual hypothesis is complementarity with DINOv2 visual information.

> Does frozen V2 SigLIP morphology information improve a matched frozen-DINO visual classifier when fused in a simple multimodal teacher?

The intended change is fusion of V2 overall_summary semantics with DINOv2 CLS visual features. That change has not yet been executed because required semantic data are missing. The planned fixed controls are the established PV source-domain train/validation/test protocol, six-class taxonomy, frozen DINOv2 and SigLIP encoders, seeds `[42,0,1]`, and exclusion of PlantDoc from development. No prompt revision, canonical vector, architecture search, patch attention or distillation is introduced.

### Coverage and admissibility

The preflight reads only the three known V2 text collections: original development, previous 60-image confirmation and the V2-only output of confirmation2. It does not use their diagnostic performance for selection or read V3/V4/V5 descriptions. The original development has 30 valid summaries, the previous confirmation has 60, and confirmation2 has 115 valid plus five invalid summaries. All 210 unique source IDs belong to PV train and use the same frozen V2 prompt hash.

| Split | Established total | Valid V2 overall_summary | Valid coverage | Nonempty raw summaries | Missing valid summaries |
|---|---:|---:|---:|---:|---:|
| train | 5692 | 205 | 3.6015% | 210 | 5487 |
| validation | 1221 | 0 | 0% | 0 | 1221 |
| test | 1219 | 0 | 0% | 0 | 1219 |

Overall, 205/8132 images have admissible text (2.5209%). There are **7927 missing valid semantic records**: 7922 images without any existing V2 summary plus five existing failed records needing explicit resolution. Those five (`pv_confirm2_018`, `045`, `087`, `094`, `117`) parsed successfully but failed the frozen combined 150-word rule (`over_150_words`). They are not silently admitted, overwritten or treated as absent raw text. There is no validation/test semantic coverage, so neither semantic-only nor fusion training under the required full split is possible. No descriptions from unrelated images are reused and no vectors are fabricated.

### Alignment, overlap and feature provenance

PV-filtered manifest membership is exactly 5692/1221/1219, 8132 unique IDs, six classes. Source image IDs and content SHA-256 groups do not cross splits. All 8132 PV cache metadata IDs match the manifest exactly, with matching splits, canonical labels and numeric class indices. Every semantic source ID maps uniquely to a cached metadata row and matching label; the report preserves original row indices, including offsets in the shared cache. There are no duplicate source IDs across these semantic collections and no conflicting valid summaries.

The existing visual cache is `artifacts/dinov2_raw/cls_features.pt`, expected frozen DINOv2 ViT-B/14 CLS, 768D. It was not recomputed or loaded. The shared CSVs are filtered immediately to PV; no PlantDoc images, labels, feature values or metrics are inspected. Therefore alignment is **metadata-level only**: actual tensor dimensions, finite PV values, tensor-to-metadata content consistency and encoder provenance remain to be verified after coverage is complete. Existing notebook provenance indicates a shared cache; loading it is unnecessary at this failed gate.

The intended semantic encoder is frozen `google/siglip-base-patch16-224`, 768D, using only V2 overall_summary and `scripts/siglip_text_encoding.py`: `lossless_token_chunks_l2_each_equal_mean_final_l2_v1`. No text truncation, GPT regeneration or new SigLIP encoding occurs. Valid text availability is not a claim that all corresponding embeddings are already verified for this training experiment. The report stores V2 input hashes, manifest hash, filtered PV cache-metadata hash, prompt/helper hashes and experiment script hash.

### Planned baselines and protocol — not executed

- Visual-only: frozen DINO CLS 768 → Linear(768,6), with a matched training run unless the historical probe is proven directly comparable.
- Semantic-only: frozen V2 summary SigLIP 768 → Linear(768,6).
- Fused teacher: each 768D branch → Linear(768,256) → LayerNorm → GELU; concatenate into 512D → Linear(512,256) → GELU → Dropout → Linear(256,6). Both encoders remain frozen.

Architectures are specifications only, not instantiated/trained models. The focused script implements the coverage gate and deliberately does not contain an untested training path. Even if future coverage passes, it reports training-not-implemented rather than implying a completed run. Optimizer, learning rate, batch size, epochs, early stopping, weight decay, dropout value and initialization are not selected at this blocked gate. No training budget or historical baseline comparability is assumed.

Future matched runs use seeds `[42,0,1]`, select checkpoints solely on PV validation Macro-F1, and evaluate PV test after selection once per model/seed. Report Accuracy, Macro-F1, Balanced Accuracy, per-class recall and confusion matrices, plus mean ± sample SD (ddof=1). Required paired comparisons are fusion−visual and fusion−semantic, with fusion−visual recall deltas and both-correct / DINO-only / fusion-only / both-wrong counts. Three seeds do not establish significance.

### Results and interpretation

Per-seed visual-only, semantic-only and fused metrics, aggregates, per-class recall deltas and complementarity counts are **unavailable (null in summary.json)** because training did not start. Historical LOO diagnostics and old visual results are not substituted for these missing results. No claim can yet be made about source-domain fusion improvement, redundancy, misalignment, field robustness or domain-gap reduction. Existing texts have been used in semantic development, and their small train-only coverage cannot replace full held-out validation/test semantics.

### Next decision

First obtain a separately authorized/budgeted completion of V2 summaries for the 7922 uncovered images, and resolve the five failed records under an explicit unchanged validation protocol. Keep prompt/model and split membership fixed, preserve stable source IDs and hashes, then encode approved summaries with the existing lossless SigLIP helper. No generation is authorized or launched by this preflight. After exact text/vector/CLS alignment and full coverage checks pass, implement and run the matched three-seed teacher baseline. If fusion adds stable complementary source-side signal, the next main step is distillation into an image-only student; otherwise inspect semantic redundancy/alignment before considering architecture changes. PlantDoc remains excluded from this development task.

Provenance: `scripts/train_dino_v2_siglip_fusion_teacher.py` and `docs/experiment_results/dino_v2_siglip_fusion_teacher/summary.json`. Run with `python3 -B scripts/train_dino_v2_siglip_fusion_teacher.py`; Python standard library only at preflight. The earlier expanded-ontology files and prior log text remain unchanged. No staging, commit or push.


## 2026-12-01 — Frozen V2 full semantic coverage pipeline: dry-run production gate

Experiment identity: `pv_v2_full_semantic_coverage_v1`. Production generation has **NOT started**. Fusion training has **NOT started**. No new semantic embeddings or model checkpoints were created. This section records preparation and offline validation, not a performance experiment.

### Motivation and selected protocol

The first DINOv2 + V2 semantic teacher preflight was blocked by incomplete semantic coverage: valid V2 summaries existed for only 205/5692 train images and no validation/test images. The main research line requires a matched full-split source-domain fusion comparison before distillation. This preparation adds neither a fusion architecture nor another semantic variant.

The selected prompt remains `data/pv_vlm_description_prompt_structured.txt`, SHA-256 `4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c`. The selected downstream field is `overall_summary`. This choice follows the strongest existing development semantic representation and the small directional advantage over V1 in the independent 60-image PV source confirmation. No further prompt tuning or V3/V4/V5 comparison is performed.

The exact six-field schema remains color_pattern, lesions_spots, center_border_internal_pattern, distribution, surface_deformation, overall_summary. The implementation imports the existing `parse_and_validate` function unchanged and replays it against every historical raw response. All stored schema, word count, leakage, error and field outcomes reproduce exactly. The combined 150-word rule is unchanged; outputs are never truncated, manually repaired or silently admitted after validation failure. Validator and leakage-dependency script hashes are frozen in the production manifest.

### Recomputed coverage and queue

| Split | Total | Already valid | Generation required | Coverage |
|---|---:|---:|---:|---:|
| train | 5692 | 205 | 5487 | 3.6015% |
| validation | 1221 | 0 | 1221 | 0% |
| test | 1219 | 0 | 1219 | 0% |

The three V2-only source collections contain 210 unique existing records: original development 30/30 valid, previous source confirmation 60/60 valid, and confirmation2 V2 115/120 valid. The five invalid outputs fail **only** `over_150_words`; none is newly invalidated by a changed validator. Historical model aliases, observed snapshot versions, prompt hashes, source IDs and labels match. All 205 valid historical records are reused by provenance reference and excluded from the queue.

Queue size is **7927**: 7922 missing records and five previous validation failures. Queue ordering is fixed to train, validation, test, then lexical source_image_id within each split. Neutral IDs are sequential `pv_v2_prod_00001`–`pv_v2_prod_07927`. Each entry records source identity, split, hidden class, image path/content SHA-256, DINO metadata row index, previous status and generation reason. Labels, source paths and source IDs remain local metadata; API model content consists only of the frozen prompt, neutral ID and cleaned image bytes. Neutral IDs contain no disease information.

The established split has 8132 unique source IDs and six classes; no source identity or image-content SHA-256 group crosses splits. All 8132 PV image paths exist under the PV processed root. Every PV cache metadata ID, label, numeric class index and split agrees with the manifest. All historical semantic identities map uniquely. No source semantic duplicates or conflicting reuse were allowed. Shared CSVs are filtered immediately to PV before examining their labels/paths; no PlantDoc images, labels, tensors or metrics are used. Actual DINO tensors are not opened: these checks establish metadata alignment, not numerical tensor integrity.

### Model identity gate

Historical configured model: `gpt-4.1-mini`; historical observed version: `gpt-4.1-mini-2025-04-14`. Production requests pin **`gpt-4.1-mini-2025-04-14`** explicitly, retaining temperature=0, store=False and the same strict schema. `OPENAI_MODEL` may name only the historical alias or that exact snapshot; another value is rejected rather than substituted.

The official model page, checked on 2026-12-01, lists the historical snapshot and marks it deprecated: https://developers.openai.com/api/docs/models/gpt-4.1-mini . This is public documentation evidence, **not account-specific access confirmation**. Dry-run compatibility status is `publicly_documented_account_access_unverified`. No authenticated Models API lookup or inference call was made. The local Python environment also lacks the OpenAI SDK; installation from the existing requirements is a later execution prerequisite, not performed here.

Before any production response request, the execution path must retrieve the exact snapshot ID successfully. Every response must then report exactly the historical snapshot; a mismatch halts the job without fallback or retry. If snapshot access cannot be confirmed, large-scale generation must not begin. The dry run does not establish that this account can currently request the model.

### Frozen retry policy and resume design

Maximum total **production** attempts per unresolved image = **3**, excluding its historical development/confirmation attempt. The maximum theoretical production budget is **23781 API response attempts** (7927 × 3); it is an upper bound, not a forecast. Already valid outputs are skipped on every resume, including newly valid production outputs. Only a completed exact-snapshot response failing the unchanged V2 validator permits another attempt. Prompt, schema, model configuration and validator remain identical on retries. Transport errors, incomplete responses and snapshot mismatches stop execution without automatic retry; SDK network retries are disabled.

The script defaults to offline dry run; API client construction occurs only with explicit `--execute`. Manifest and summary writes use fsynced temporary files and atomic replacement. The manifest freezes input hashes, all reused-valid identities, queue, schema, retry rules and model identity; an incompatible rerun fails instead of overwriting it. An exclusive OS file lock on the script inode serializes dry runs and executions; the script must not be replaced while an execution is running.

The future journal target is `docs/experiment_results/pv_v2_full_semantic_coverage/attempts.jsonl`; **it does not exist after this dry run**. Execution would durably reserve each attempt before any request, persist raw response/model identity before validation, then append the exact validation outcome. Every journal append is flushed/fsynced, with parent-directory syncing. On restart, a persisted response can be validated locally without another API call; a completed valid result is skipped and the max-three counter survives restart.

Exactly-once remote delivery cannot be guaranteed across an interrupted network request. Therefore a reserved attempt with no durable response, a transport error, an incomplete response or a returned-model mismatch blocks automatic continuation and requires explicit reconciliation. A torn journal line, protocol mismatch or impossible event sequence also fails closed; no journal tail is silently discarded. This conservative policy prevents accidental duplicate API calls after restart at the cost of manual recovery for ambiguous outcomes. No such production attempts were created in this task.

### Offline verification and status

Twelve focused mocked-client tests passed: valid-result resume skip; identical retry payload; max-three cap across restarts; durable-raw-response recovery without resend; reservation-only interruption; transport failure; model mismatch; incomplete response; exact-snapshot access failure before journal creation; torn journal rejection; protocol/unreserved-event rejection; and model-content exclusion of labels/source metadata. These tests use temporary journals and fake image bytes and make no network calls. Run with `python3 -B -m unittest discover -s tests -p 'test_pv_v2_full_semantic_coverage.py' -v`.

Default dry run: `python3 -B scripts/run_pv_v2_full_semantic_coverage.py`. It prints split coverage, unresolved queue size, invalid count, theoretical attempts, prompt hash, requested/historical model, compatibility status and PV/DINO alignment checks. The two JSON reports contain no fabricated model outputs. No performance or complementarity conclusion is available; no field robustness or domain-gap improvement is claimed.

### Next step

Review the frozen manifest and retry policy, prepare the execution environment, and confirm exact historical snapshot access. If dry-run and account snapshot compatibility are clean, the next authorized task can execute the frozen V2 production coverage run. If the snapshot is unavailable, stop and report the incompatibility rather than switching models. After complete valid semantic coverage, the separate lossless SigLIP encoding and matched teacher training tasks can proceed; neither is implemented by this production preparation.

Files created in this task: `scripts/run_pv_v2_full_semantic_coverage.py`, `tests/test_pv_v2_full_semantic_coverage.py`, `docs/experiment_results/pv_v2_full_semantic_coverage/generation_manifest.json`, `docs/experiment_results/pv_v2_full_semantic_coverage/coverage_summary.json`. This log is appended. Existing ontology and teacher-preflight files remain unchanged. No staging, commit or push.


## 2026-12-01 — Single-record live production canary: operational gate blocked

Status: `PRODUCTION_CANARY_BLOCKED`. The first deterministic unresolved manifest entry is `pv_v2_prod_00001`, source `plantvillage_002c0a1bcf210ccae72de5bc218a9c3060e095d4c440ecacef3ac70fb1b53533`, PV train, hidden metadata label `Tomato___Bacterial_spot`. No favorable-image selection was performed. Requested snapshot remains `gpt-4.1-mini-2025-04-14`; the frozen prompt hash, schema, validator, max-three policy and queue were unchanged.

The active process has no nonempty OPENAI_API_KEY and its Python environment lacks the OpenAI SDK. Therefore no authenticated snapshot lookup or response request was possible; model access and returned-version identity remain unverified, rather than rejected or mismatched. Actual attempts used: zero. No reservation, response or validation journal was created. Schema validity, word count, validation outcome and overall_summary are unavailable. Actual live persistence and completed-record resume checks could not be performed and are not represented as passed; no simulated result substitutes for a live response.

The existing default offline dry run passed with unchanged coverage: train 205/5692, validation 0/1221, test 0/1219; total valid 205, unresolved 7927, attempts reserved zero. No ambiguous request exists. Existing fail-closed reservation replay logic remains unchanged, but its live behavior was not tested here. The canary can proceed only after credentials and the existing SDK dependency are available, using this same first unresolved record and a strict one-image execution bound. Technical readiness for the full production run is not established. No second image, full queue, PlantDoc, embeddings, fusion training or scientific assessment was undertaken. Only this short operational log entry was appended; the coverage summary was refreshed by the unchanged dry run. No staging, commit or push.


### 2026-12-01 — Single-record canary retry: credential gate still blocked

`PRODUCTION_CANARY_BLOCKED`. OpenAI SDK is now importable, but OPENAI_API_KEY remains absent from the active execution process. No project .env file or key assignment in checked shell startup files was found. The deterministic first unresolved record remains `pv_v2_prod_00001` (train); requested snapshot remains `gpt-4.1-mini-2025-04-14`. No API lookup or response request was issued, and attempts used remain zero. Returned model, schema/word-count validation and overall_summary are unavailable. No attempt journal exists, so actual response persistence and valid-record resume behavior remain unverified. The unchanged dry run passes: valid train 205/5692, validation 0/1221, test 0/1219; total valid 205 and unresolved 7927. Frozen scripts, prompt, schema, validator, retry policy, queue and persistence logic are unchanged. No second image, production run, PlantDoc access, staging, commit or push. This is an operational block, with no scientific conclusion.


### Execution-source provenance correction

The frozen manifest runner SHA-256 is historical protocol evidence, not the identity of the current runner after the operational record-limit change. Before a future live model lookup, execution durably writes a content-addressed provenance record containing the dynamically computed current runner SHA-256, historical runner and protocol identities, frozen prompt and validator hashes, model, execution limit, first selected record, and retry policy. Each new attempt reservation embeds and references that record; replay checks its hash. The historical manifest and protocol identity are unchanged. `--max-records` counts visited unresolved records, including an exhausted record, so a limited run may make no generation request and will not advance past that record. No API call was made for this correction; frozen V2 generation semantics, queue membership and ordering are unchanged. The current and historical runners are not claimed to be byte-equivalent.


### Replay provenance integrity tightening

Replay now requires a versioned current reservation with both provenance fields and verifies the embedded object, the content-addressed durable provenance file, its hash and equality before accepting it. Unversioned legacy reservations are accepted only by an explicit independently verified event-hash allowlist; it is currently empty because no historical production attempts were recorded. This prevents missing provenance from silently appearing legacy. Retries in one invocation share provenance; a retry after restart may record a new execution identity. No API call was made, and frozen V2 generation semantics were unchanged.


### Execution source snapshots

The frozen protocol identity remains the historical manifest protocol hash, and its runner hash remains the historical implementation identity. Each execution separately computes its current runner identity and durably preserves the exact source bytes in a SHA-256-addressed source snapshot before any model-access request. Current-version reservation replay fails closed when required provenance is absent, its durable JSON differs or fails its hash, or the referenced source snapshot is missing or fails its runner hash. Unversioned legacy reservations require explicit verification by event-hash allowlist; they are not inferred from missing fields. A restarted execution may record a new identity and snapshot. No API call was made; frozen V2 generation semantics were unchanged.


### Successful one-record live V2 canary

The user reported and the durable production journal replay confirms a successful live canary for `pv_v2_prod_00001`: one reserved attempt, completed response from `gpt-4.1-mini-2025-04-14`, validation passed, 118 total words, and no detected leakage. Train valid coverage increased from 205 to 206 and unresolved queue count decreased from 7927 to 7926; the one-record limit did not advance to a second record. Execution provenance and source snapshot are recorded and replay verification passed. This is an operational check, not a semantic quality or scientific performance result. Pillow is already declared as `Pillow==11.1.0` in requirements.txt; the active environment reports 13.0.0. Frozen generation decisions are unchanged.


### Live coverage reporting and runtime provenance

Coverage reporting now distinguishes a journal with live production events from a dry run and records when a completed response reported the exact requested snapshot; this historical observation does not assert current account access. New execution provenance records Python, OpenAI SDK and Pillow versions without changing frozen generation semantics. Historical provenance remains valid. Pillow remains pinned as `Pillow==11.1.0` in requirements.txt. The existing canary journal was replayed and the coverage summary refreshed offline; no API calls or new production attempts were made.


### Interrupted frozen V2 production — read-only reconciliation

The complete production journal replayed successfully, including reservation provenance and source-snapshot checks. Journal SHA-256: `5678d6edce98d895dc0906ed48805599642f0bd9ca0cc1c806f6aa6f6771595e`. Current valid coverage is train 699/5692 (205 historical + 494 production), validation 0/1221, test 0/1219; 7433 of 7927 queued records remain unresolved. There are 522 reservations, 521 completed responses, 494 passing validations, 27 validation failures (26 `over_150_words`, one `explicit_diagnosis_language`), 25 retry reservations, one transport error, zero incomplete responses and zero model mismatches. Every recorded response used `gpt-4.1-mini-2025-04-14`. No persisted response awaits validation.

Blocked `plantvillage_16ad05516fb96d1e45b94e6e64c245bb908bbb037339def3e333ab57a39d99d9` (`pv_v2_prod_00497`) has attempt 1 reserved then `APIConnectionError` with null HTTP status; no response or validation event and no server response ID are recorded. Its local request payload SHA-256 is `76bdd00414b7472e4b56212bc5f396d85ba730a5e6de76414d995b400788e94f`, not a server request identifier. The journal cannot establish whether the remote request completed; automatic resend remains prohibited.

Exhausted `plantvillage_10484a77d3637ea51f7912e7cd0285aac5238d3f26ba5c73601232a075a9f946` (`pv_v2_prod_00349`) had three completed exact-snapshot responses, all validation failures `over_150_words`, with 159, 152 and 155 words respectively. Exhausted `plantvillage_13e49cc98bd222f976198f14f74e356c747d721df13ea488dcbed4fa861ced6b` (`pv_v2_prod_00431`) likewise had three completed exact-snapshot responses, all `over_150_words`, with 157, 156 and 152 words. All observed retries complied with the frozen completed-response validation-failure policy and three-attempt cap.

Existing execution fails closed globally before processing another record when any blocked ID exists. Continuing other unresolved records would require a separately reviewed operational quarantine mechanism that keeps the blocked attempt and unresolved status intact, forbids its resend, preserves ordinary queue order and the existing retry cap, and reports quarantine and exhausted records explicitly. No such change was implemented. No API call, production rerun, staging, commit or push was made during this audit.


### Interrupted production checkpoint before quarantine implementation

Frozen V2 production remains incomplete: 205 historical valid records reused, 494 new production-valid records, train 699/5692, validation 0/1221, test 0/1219, 7433 unresolved queue records, 522 reservations, 521 completed responses, 27 validation failures, 25 retries and one transport error with unknown remote outcome. The exact observed model is `gpt-4.1-mini-2025-04-14`. Blocked `plantvillage_16ad05516fb96d1e45b94e6e64c245bb908bbb037339def3e333ab57a39d99d9` (`pv_v2_prod_00497`) has attempt 1 reserved followed by `APIConnectionError` with null HTTP status; no response or validation exists, so the remote outcome is unknown and no automatic resend occurred. Exhausted `plantvillage_10484a77d3637ea51f7912e7cd0285aac5238d3f26ba5c73601232a075a9f946` and `plantvillage_13e49cc98bd222f976198f14f74e356c747d721df13ea488dcbed4fa861ced6b` each reached three completed attempts, all failing the unchanged 150-word rule. This interruption is operational and does not change the scientific hypothesis. It implies no conclusion about semantic quality, fusion, robustness or PlantDoc.


### Explicit unknown-outcome quarantine

A durable `quarantine_unknown` journal event was appended for `pv_v2_prod_00497`, attempt 1, bound to its source and production IDs, frozen protocol SHA, original request SHA and reservation SHA. Replay accepts quarantine only for the matching unresolved connection/timeout error with null HTTP status, unknown remote outcome and explicit automatic-resend prohibition; later events for that attempt are rejected. The record remains unresolved and is skipped on production traversal. The two exhausted records remain unresolved at three attempts; newly unquarantined unknown outcomes and other fail-closed conditions still stop execution. Offline replay after the event found 7433 unresolved: 7430 ordinary, one quarantined, two exhausted, zero unquarantined blocked and zero pending validation; reservations remain 522. The next request-eligible production ID is `pv_v2_prod_00498` after traversing the earlier exhausted entries. No API call or production restart occurred; the frozen V2 generation protocol and scientific interpretation remain unchanged.


### Continuation provenance selection labels

Execution provenance preserves the historical `first_selected_production_id` and now separately identifies `first_visited_unresolved_production_id` and `first_request_eligible_production_id`; the latter examines the full queue independently of `max_records`. For the current interrupted continuation, offline replay identifies `pv_v2_prod_00349` as the first visited unresolved record (exhausted) and `pv_v2_prod_00498` as the first request-eligible record. Bounded `max_records` continues to count visited unresolved records, including exhausted and excluding quarantined records; a bounded run may stop before reaching that request candidate. This clarification is operational only; frozen V2 generation semantics and queue ordering are unchanged. No API call or production resume was made.


### Second interrupted production checkpoint — explicit server error

Read-only journal replay confirms 205 historical valid and 1458 new production-valid records: train 1663/5692, validation 0/1221, test 0/1219; 6469 unresolved, consisting of 6462 ordinary, one quarantined unknown, five exhausted and one blocked unclassified. There are 1530 reservations, 1528 response and validation events, two transport-error events, and one earlier unknown-outcome quarantine. All recorded returned models are `gpt-4.1-mini-2025-04-14`. The new blocked record is `plantvillage_445508ec16575f03e410d0e145f96e06c074abf810f6606584ab6df63d2daac8` (`pv_v2_prod_01465`): attempt 1 was reserved, then `InternalServerError` with HTTP 500 was recorded, with no response or validation event. This explicit server error is distinct from the earlier APIConnectionError with null HTTP status and unknown remote outcome. The frozen policy does not automatically retry either. Production remains incomplete; this operational interruption does not imply full coverage or a scientific conclusion.


### Explicit HTTP 500 terminal classification

A `terminal_nonretryable` event was appended for `plantvillage_445508ec16575f03e410d0e145f96e06c074abf810f6606584ab6df63d2daac8` (`pv_v2_prod_01465`), attempt 1, binding the reservation, request, protocol, `InternalServerError` and HTTP 500, and prohibiting automatic retry. This explicit server-error classification is distinct from the earlier null-status unknown-outcome quarantine; neither record is valid or automatically resent. Journal replay and the offline coverage report show 6469 unresolved: 6462 ordinary, one quarantined unknown, one terminal nonretryable, five exhausted, zero unclassified blocked and zero pending validation. Reservations remain 1530; the next request-eligible production ID is `pv_v2_prod_01466`. Frozen scientific generation semantics are unchanged and coverage is not complete. No API call or production resume occurred in this task.


### Manual shutdown interruption and open-reservation quarantine

After the user reported stopping production with Ctrl+C before shutdown, read-only replay found a sole open trailing reservation: `plantvillage_5dc0a9de3096e2e05954705f8e3b8de75f2737a07205188d4b6f56d5bcd75986` (`pv_v2_prod_01963`), attempt 1. The immediately preceding responses had validation events; no response is pending validation. No response, validation or transport-error event exists for this reservation, so its remote outcome is unknown. This was a user-reported operational client interruption, not an observed model failure.

A distinct durable `quarantine_manual_interruption` event binds the exact reservation, request and protocol with reason `manual_client_interruption_after_reservation`, unknown remote outcome and automatic resend prohibited; no transport error was fabricated. Replay verifies the open reservation and rejects later events for it. Coverage remains incomplete: train 2156/5692, validation 0/1221, test 0/1219; 5976 unresolved include 5964 ordinary, one connection-error quarantine, one manual-interruption quarantine, one terminal nonretryable, nine exhausted, zero unclassified blocked and zero pending validation. The next request-eligible record is `pv_v2_prod_01964`. No API call or production resume occurred during this work; frozen generation semantics remain unchanged.


### 2026-12-06 — Semantic coverage session handoff

Offline journal replay confirms 8096/8132 valid V2 records (205 historical, 7891 new): train 5670/5692, validation 1219/1221 and test 1207/1219. The remaining 36 are 33 exhausted, one connection-error unknown quarantine, one manual-interruption unknown quarantine and one terminal HTTP 500; ordinary unresolved, unclassified blocked and pending validation are zero. `first_request_eligible` is `None`: production is operationally complete under the frozen retry/error policy, but literal coverage is incomplete; no missing-at-random or performance conclusion is warranted. The earlier apparent selector inconsistency was an outdated 5976-unresolved checkpoint compared against a later journal, not a traversal defect. The next task is to verify and finalize the matched 8096-image dataset and exact exclusion accounting before SigLIP encoding. Full protocol, provenance and next-session instructions: `docs/session_handoffs/2026-12-06_semantic_coverage_checkpoint.md`. No API call, production execution, staging, commit or push occurred during this documentation checkpoint.

### 2026-12-07 — Frozen matched V2 cohort and SigLIP extraction preparation

Offline reconstruction re-created and compared the frozen generation manifest, checked checkpoint hashes, replayed the complete journal including reservation provenance and validation, and partitioned the exact 8,132 primary PV IDs. The durable artifacts are `docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl` (SHA-256 `58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d`), `excluded_records.jsonl` (SHA-256 `9449f9b7c487d76a765f0fa058ff377af76b446c6d17007c31f2d52b0edaa357`), and `summary.json`. Reproduction: `python3 -B scripts/materialize_matched_v2_dataset.py`. Included: 8,096 unique IDs (205 historical valid, 7,891 production valid), train 5,670, validation 1,219, test 1,207. Excluded: 36 unique IDs, disjoint from included; their union equals the frozen manifest. Categories: 33 exhausted (all three failures `over_150_words`), one connection-error unknown quarantine, one manual-interruption unknown quarantine, and one terminal HTTP 500. No ordinary unresolved, pending validation or unclassified blocked. Manifest and PV-filtered DINO metadata agree on ID, split, class and index. This is metadata alignment; actual visual tensor integrity remains unverified. No PlantDoc rows or features were used.

Exclusions by class in order bacterial spot / early blight / late blight / leaf mold / septoria / mosaic virus: train 4/6/11/0/1/0; validation 0/1/0/0/1/0; test 1/5/5/0/1/0. Do not assume missingness is random. The primary later comparison A DINO CLS-only, B SigLIP-only and C fusion must use exactly the same 8,096 IDs and fixed splits. As a sensitivity analysis, compare DINO-only metrics on all 1,219 PV test images versus the 1,207-image matched test subset. Interpret a fusion gain in light of head capacity differences; a more complex fusion head alone does not establish semantic complementarity, and appropriate capacity controls are needed.

Frozen semantic pilot encoder is `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, SiglipTextModel pooler output, CPU float32, deterministic algorithms, one thread. `scripts/siglip_text_encoding.py` SHA-256 `f0e19faac750db70f39555815f50f67b53903b9678ea330bb5753433d7f7856a` partitions all content tokens without truncation, normalizes each chunk, takes their equal mean and normalizes again (`lossless_token_chunks_l2_each_equal_mean_final_l2_v1`). `scripts/extract_matched_v2_siglip.py` prepares offline extraction with pinned revision, input hash, row IDs, text hashes, chunk details, checks and output hash; it has not been exercised with the model. No embedding or training run was made.

Environment: project `.venv` Python 3.13.2 cannot import torch, transformers, numpy or sentencepiece. System Python 3.13.2 imports torch 2.9.0, transformers 4.57.1, SiglipTextModel and numpy 2.2.4, but lacks sentencepiece; loading the local SigLIP tokenizer fails for that reason. The pinned model snapshot directory exists locally but complete offline model loading is unverified. No installation was performed. A reproducible project-environment repair to evaluate is `.venv/bin/python -m pip install -r requirements.txt` followed by `.venv/bin/python -m pip install transformers==4.57.1`; this installs the project's pinned dependencies and pilot's Transformers version. Verify imports, offline pinned checkpoint loading and a small extraction smoke test afterward before any full extraction. The requirements file does not pin Transformers, and the exact historical transitive environment is not fully locked. Full extraction is not ready until these checks pass; no full extraction is authorized by this checkpoint.

### 2026-12-07 — Full matched frozen SigLIP extraction

The repaired project `.venv` was used exclusively. Before extraction, the frozen generation manifest was reconstructed and compared, journal provenance and validations were replayed, and all 8,096 matched texts were checked against their historical records or validated production events. The included IDs and 36 excluded IDs uniquely partition the 8,132 frozen primary PV IDs, without overlap; split, class, class index and PV DINO metadata row alignment were verified. No PlantDoc rows or feature values were used.

Offline extraction used `google/siglip-base-patch16-224` revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, `SiglipTokenizer`, frozen `overall_summary`, and unchanged `lossless_token_chunks_l2_each_equal_mean_final_l2_v1`. CPU float32, deterministic algorithms, one thread, seed 0; Python 3.13.2, torch 2.9.0, numpy 2.2.4, transformers 4.57.1, sentencepiece 0.2.2, protobuf 6.33.6. Encoding elapsed approximately 422.33 seconds; this is operational information, not a scientific result.

The local artifact is `artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt` (SHA-256 `36729f33302de7267e3cf2cf7a2fc21df2ebc99d6c250f9eca6127d5fa59e2c2`); its sidecar is `artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt.json`. The independent verification summary is `docs/experiment_results/pv_v2_matched_semantic_dataset/siglip_extraction_summary.json`. There are 8,096 rows × 768, ordered lexicographically by source ID; 8,012 descriptions use one chunk and 84 use two (maximum two), with zero discarded content tokens. All values are finite; all vectors nonzero and unit norm within 1e-6 (norm min 0.9999996424, max 1.0000003576, mean 1.0, population std 8.8964e-8). Duplicate source IDs, output row indices and DINO metadata row indices are zero. A repeated fixed subset of rows 0, 1 and 2 was bitwise equal, including the two-chunk case. Artifact metadata matches the matched semantic records and PV-filtered DINO metadata exactly. This verifies metadata, not the DINO feature tensor's integrity or encoder provenance; those remain required before training. Missingness is not assumed random.

No semantic production, PlantDoc use, fusion training or other model training occurred. The later A/B/C comparison must use the exact matched IDs; retain the full-versus-matched PV test DINO-only sensitivity check and capacity-control interpretation from the prior entry.

### 2026-12-07 — Matched DINO CLS cache integrity and provenance audit

`PASS WITH CONCERNS`. Source-only verification is recorded in `docs/experiment_results/pv_v2_matched_semantic_dataset/dino_cls_verification_summary.json`, reproducible with `.venv/bin/python -B scripts/verify_dino_matched.py`. The historical notebook and `docs/experiment_results/dinov2_raw/probe_config.json` describe a frozen DINOv2 ViT-B/14 CLS representation, but the available notebook consumes the existing cache and does not contain its original extraction pipeline. The precise pretrained checkpoint or source, revision, preprocessing, image resolution, normalization, extraction runtime and a cryptographic row-to-image binding could not be established. The EfficientNet preprocessing elsewhere in this project is not evidence of DINO preprocessing. The current hashes identify the present files, not their historical origin.

`artifacts/dinov2_raw/cls_features.pt` SHA-256 `fa7ba3b58b147b115922681619759d5774dc135e0da7cc8d37dc546ab7c9865f`, shape `[8735,768]`, dtype float32; `artifacts/dinov2_raw/metadata.csv` SHA-256 `888d477a21585aac568cf5aed269d21ea3d1526b966e48ffd3700b9a593ff08a`, 8,735 rows. All 8,132 PV metadata IDs are unique and partition exactly into the 8,096 matched IDs and 36 excluded IDs. PV tensor values are finite and each PV row is nonzero; matched metadata agrees exactly with semantic IDs, splits, classes, class indices and unique DINO row indices. No target feature values were inspected; therefore finite/nonzero checks do not cover all rows of the shared tensor. There are eight pairs of identical PV feature rows; each pair shares the same frozen manifest image SHA-256 and the same split and class. These repeats are not duplicate metadata IDs or indices.

The exact visual input for both future A and C is `cls_features.pt` indexed by `dino_metadata_row_index` in `matched_records.jsonl` order, not GAP or multi-agent attention. The SHA-256 of that ordered index vector, serialized as unsigned 64-bit little-endian integers, is `755dcef50ec09cbaf4a54beb28301b81b66a15356acbaf721c0ee4c321905b08`. Exact DINO tensor-to-source-image correspondence and actual encoder implementation remain unproven. A/B/C training was not run; scientific interpretation and any decision to proceed are conditional on resolving or explicitly accepting the provenance limitations. No PlantDoc development or selection, semantic generation, or semantic-embedding change occurred.

### 2026-12-07 — Canonical PV-only frozen DINOv2 CLS cache

The historical cache's unresolved provenance is not carried forward as the new encoder specification. The canonical replacement is `facebook/dinov2-base`, revision `f9e44c814b77203eaa57a6bdbbd535f21ede1415`, frozen pretrained DINOv2 ViT-B/14 as distributed at `https://huggingface.co/facebook/dinov2-base/tree/f9e44c814b77203eaa57a6bdbbd535f21ede1415`; `model.safetensors` SHA-256 `d73036b56966966d07975d696bde331762f37297e2f095de8cea0040c3aa0841`. Config and processor hashes are in the result summary and checkpoint provenance file. This does not prove the historical cache used identical weights or preprocessing.

Frozen preprocessing: read each manifest image's bytes and verify SHA-256; Pillow RGB conversion, no EXIF transpose; resize shortest edge to 256 using bicubic interpolation, center crop 224 × 224, rescale by 1/255, normalize RGB with mean `[0.485, 0.456, 0.406]` and std `[0.229, 0.224, 0.225]`. The pinned Hugging Face `BitImageProcessor` is used with `use_fast=False`; exact configuration is preserved in metadata. The output is the last hidden state's CLS token, without added normalization. No augmentation, labels as model input, semantic change, training, or PlantDoc use.

`artifacts/dinov2_pv_canonical/pv_cls_features.pt` SHA-256 `0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8`; sidecar `artifacts/dinov2_pv_canonical/pv_cls_metadata.json`; verification `docs/experiment_results/dinov2_pv_canonical/summary.json`. Extraction code `scripts/extract_dino_pv_canonical.py` SHA-256 `dfab016cd1276829abf95cf3740c71ebd40d7c4d2472f0c3d4d1d9b14ad2892e`; verification `scripts/verify_dino_pv_canonical.py`. All 8,132 frozen PV images were processed, in lexical source-ID order, split train 5,692 / validation 1,221 / test 1,219. The float32 tensor is `[8132,768]`, all finite and nonzero, with unique IDs and row indices; image hashes, paths, splits, classes and indices are preserved. All 8,096 matched semantic IDs map one-to-one with matching metadata. In the recorded MPS runtime, deterministic algorithms were enabled, seed 0, batch 8, 4 CPU threads; the first batch repeated bitwise both during extraction and independently in a separate process. Exact cross-hardware bitwise equality is not guaranteed. Runtime approximately 596.6 seconds; operational information only.

As a descriptive PV-only diagnostic, the new features were matched by ID against the historical CLS cache: 0/8,132 rows were exactly equal; cosine similarity min 0.9987762, mean 0.9999146, median 0.9999242, max 0.9999775. These values do not validate historical provenance or establish scientific performance, and did not change the new cache. For the later source-only A/B/C experiment, select the new canonical tensor using its `matched_row_indices` in the semantic order; use identical 8,096 IDs for all arms and preserve the planned PV full-vs-matched test sensitivity check and capacity controls. No experiment was trained.

### 2026-12-07 — Matched source-only DINO / SigLIP / fusion comparison

`PASS WITH CONCERNS`: completed `pv_matched_abc_v1` on the frozen 8,096 IDs, split 5,670 train / 1,219 validation / 1,207 test, using identical IDs for all arms. Inputs: canonical DINO CLS SHA-256 `0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8`, frozen SigLIP summary SHA-256 `36729f33302de7267e3cf2cf7a2fc21df2ebc99d6c250f9eca6127d5fa59e2c2`, matched cohort SHA-256 `58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d`. A and B use `Linear(768,6)` (4,614 parameters each); C uses the specified two Linear/LayerNorm/GELU 256D branches and 512→256→6 fusion head with dropout 0.1 (527,622 parameters). Features remain frozen.

Before training, `docs/experiment_results/pv_matched_abc_v1/config.json` fixed the previously unspecified settings: existing DINO probe AdamW lr 0.001, weight decay 0.0001, batch 256, maximum 50 epochs, patience 5, strict PV validation macro-F1 improvement, earliest epoch on ties, and C dropout 0.1. All arms use seeds `[42,0,1]`, the same metrics and stopping/selection rules, CPU deterministic algorithms, one thread. Each selected model's PV test evaluation occurred only after selection. The full PV test sensitivity diagnostic for A uses the same selected checkpoints and predictions; it did not affect selection. No PlantDoc data or metrics, semantic regeneration or distillation was used.

Matched PV test macro-F1 by seeds 42/0/1: A `0.97919/0.97486/0.98523`; B `0.44236/0.43371/0.43100`; C `0.99768/0.99562/0.98905`. Mean ± sample SD: A macro-F1 `0.9798 ± 0.0052`, balanced accuracy `0.9775 ± 0.0061`, accuracy `0.9779 ± 0.0054`; B `0.4357 ± 0.0059`, `0.4418 ± 0.0040`, `0.5435 ± 0.0022`; C `0.9941 ± 0.0045`, `0.9929 ± 0.0053`, `0.9936 ± 0.0053`. Fusion exceeds visual-only in all three matched seed comparisons, by macro-F1 `0.01850/0.02076/0.00383`. B contains class-discriminative information but is uneven: average recall 0.108 for early blight and 0.077 for mosaic virus versus 0.747 for late blight. All three B runs reached the fixed 50-epoch budget (selected epochs 49/50/50), so they are not shown to have converged.

Mean fusion−visual recall changes: bacterial spot +0.0199, early blight +0.0483, late blight +0.0095, leaf mold +0.0070, septoria +0.0076, mosaic virus 0.0. These are descriptive; per-seed paired correctness and full per-class F1/recall are retained in `paired_analysis.json` and `paper_assets/per_class.csv`. DINO-only full PV test versus matched test macro-F1 respectively: seed 42 `0.97954/0.97919`, seed 0 `0.97530/0.97486`, seed 1 `0.98544/0.98523`; full-minus-matched mean `0.00033`. The exclusion effect on this diagnostic is small, but missingness is not assumed random.

This source-only evidence is consistent with useful semantic information and a robust direction across the three runs, but C has ~114 times the trainable head parameters plus different normalization and nonlinearities. Thus the comparison does not independently isolate semantic complementarity; appropriate capacity/modality controls and grounding checks are needed before stronger claims or distillation. Seeds reuse the same test set, and n=3 is not a significance test. No lab-to-field improvement is established. Predictions, metrics, histories, selected checkpoints, input hashes, configs, per-class and confusion outputs are under `docs/experiment_results/pv_matched_abc_v1/` and `artifacts/pv_matched_abc_v1/`; paper assets and caption/interpretation/limitation manifest are in `paper_assets/`. Nine saved checkpoint/prediction results were independently replayed and matched.

### 2026-12-07 — Matched PV nonlinear and shuffled-semantic controls

`PASS WITH CONCERNS`: ran only controls D/E/F on the unchanged matched 5,670/1,219/1,207 PV split and frozen feature hashes from `pv_matched_abc_v1`. Configuration and seed-specific permutations were fixed before training in `docs/experiment_results/pv_matched_controls_v1/config.json`; optimizer, learning rate, weight decay, batch size, maximum epochs, patience, metric, selection, deterministic CPU runtime and seeds `[42,0,1]` matched the primary protocol. D is the requested DINO-only nonlinear head and E its semantic-only counterpart, 264,710 parameters each; F is the exact C fusion architecture at 527,622 parameters. D/E therefore increase single-modality capacity but do not exactly match C/F's parameter count. F uses an independent deterministic splitwise cyclic derangement of a seed-shuffled ordering; mappings are recorded as source ID → semantic source ID, preserve each split's semantic multiset, never cross splits, and have no fixed points. Labels and visual features remain aligned. Nine saved checkpoints and prediction files were independently replayed; all permutation constraints passed. No PlantDoc or new semantic generation was used.

PV test macro-F1 by seeds 42/0/1: D `0.99243/0.98803/0.99029`, E `0.57635/0.54349/0.56918`, F `0.98595/0.99324/0.98931`; mean ± sample SD respectively `0.9903 ± 0.0022`, `0.5630 ± 0.0173`, `0.9895 ± 0.0036`. For comparison C is `0.99768/0.99562/0.98905`, mean `0.9941 ± 0.0045`; A is `0.9798 ± 0.0052`. C−D is `+0.00525/+0.00759/−0.00124`; C−F is `+0.01174/+0.00239/−0.00026`. The nonlinear DINO control closes much of the original C−A gap, demonstrating that increased visual-head expressiveness can account for part of it; the controls do not establish that capacity alone explains the entire difference. Correctly aligned fusion exceeds shuffled fusion in two seeds and is marginally lower in one. A single shuffle per seed and the common test images limit inference; no statistical significance is claimed.

Aligned fusion has higher bacterial-spot recall than both D and F in every seed (C−D `+0.00943/+0.01258/+0.00943`, C−F `+0.00314/+0.00314/+0.00629`). Early-blight recall exceeds D in all seeds but not F in seed 1; septoria recall is lower than D in seeds 0 and 1 and lower than F in seed 1. Mosaic-virus recall is tied. Full per-class recall/F1, confusion matrices, metrics, predictions, histories, checkpoints, and exact mappings are retained in the control result directory and `artifacts/pv_matched_controls_v1/`. Extended A–F table, seed table, control figures, captions and limitations are in `docs/experiment_results/pv_matched_abc_v1/paper_assets/` and generated by `scripts/build_pv_matched_control_assets.py`.

Interpretation: evidence is suggestive of an image-specific semantic contribution, especially for bacterial spot, but the small inconsistent aggregate C−F and C−D differences and imperfect D/C parameter match do not provide sufficiently stable isolation to conclude complementarity or proceed to distillation yet. This is a source-only decision, not a claim about field robustness. No arbitrary significance threshold is imposed; no new architectures or additional research branches were run.

### 2026-12-07 — Exact-architecture duplicated-DINO and zero-semantic controls

`PASS WITH CONCERNS`: H and G were run using the same `Fusion` class, independent branch parameters, 527,622 trainable parameters each, and the unchanged matched PV cohort, feature hashes, seeds `[42,0,1]`, optimizer, fixed training budget, early stopping and PV validation macro-F1 selection as C. H supplies identical frozen DINO CLS to each independent projection branch; G supplies DINO CLS and an all-zero 768D second input while retaining the trainable branch. G's semantic projection weights have no effect on its output for zero input despite being included in the trainable parameter count; this is a functional distinction from C/H/F. Config was saved before training in `docs/experiment_results/pv_matched_exact_controls_v1/config.json`. No PlantDoc, semantic changes or distillation were used.

Matched test macro-F1 for seeds 42/0/1: C `0.997685/0.995625/0.989052`, H `0.996232/0.995900/0.990543`, G `0.995644/0.996515/0.995066`, F `0.985946/0.993236/0.989312`. Mean ± sample SD: C `0.9941 ± 0.0045`, H `0.9942 ± 0.0032`, G `0.9957 ± 0.0007`, F `0.9895 ± 0.0036`. Seedwise C−H `+0.001453/−0.000275/−0.001491`; C−G `+0.002040/−0.000891/−0.006014`; C−F `+0.011739/+0.002389/−0.000260`. C does not consistently outperform H or G, and alignment versus shuffled F is positive in two seeds and marginally negative in one.

Class-level recall differences are in `verification.json`. Bacterial-spot recall C−H is `+0.003145/0/+0.009434`, C−G `0/0/+0.003145`, C−F `+0.003145/+0.003145/+0.006289`: consistently nonnegative but small and often tied against H/G. Early blight and septoria show mixed signs across controls/seeds; mosaic recall ties. No class consistently improves strictly over every control in every seed. These are descriptive results on the same PV test set, not significance tests.

Conclusion under the stated decision rule: exact-architecture controls do not support a stable aligned semantic gain beyond visual-only capacity. Do not claim established semantic complementarity or proceed to distillation on this evidence. This is not a field-robustness result. Six H/G selected checkpoints and predictions were independently replayed exactly; the earlier F permutations remain one fixed within-split assignment per seed. Full seed metrics, per-class recall/F1, confusion matrices, histories, predictions and checkpoint hashes are in `docs/experiment_results/pv_matched_exact_controls_v1/` and `artifacts/pv_matched_exact_controls_v1/`. Exact-capacity tables, paired-seed and per-class figures and caption/limitation metadata were generated from stored results by `scripts/build_pv_exact_control_assets.py` in `docs/experiment_results/pv_matched_abc_v1/paper_assets/`.

### 2026-12-07 — Frozen PlantDoc external evaluation preflight, semantic credential blocked

The user explicitly authorized final evaluation only, with no tuning, retraining or distillation. `docs/experiment_results/plantdoc_external_frozen_v1/cohort.jsonl` freezes the supported six-class PlantDoc evaluation cohort: 603 unique IDs, all image paths present and original bytes matching manifest SHA-256. Counts bacterial spot 109, early blight 88, late blight 111, leaf mold 91, septoria 150, mosaic virus 54. Cohort SHA-256 `edc62b79ba33714baeb4534c459f857b38352a2191200cea22eb50c2d700b4bc`. The evaluation-only frozen configuration and 18 selected source checkpoint hashes are in `frozen_config.json`, semantic generation manifest in `semantic_generation_manifest.json`, and pre-metrics comparison/shuffle plan in `evaluation_plan.json`. No classification metrics have been computed.

Frozen DINOv2 model and preprocessing were applied to all 603 hash-verified target images, yielding `artifacts/plantdoc_external_frozen_v1/dino_cls.pt`, SHA-256 `12dc720549a03a98cdf9cfd8cdda3db3b5a5a575b8874155ca3ef0109a91edf7`, float32 `[603,768]`; sidecar `dino_cls_metadata.json`. The saved processor config equals the canonical PV config exactly, all vectors are finite/nonzero, source IDs align, and the first GPU batch repeated bitwise. These are feature-integrity checks, not external classification or model selection. Original PlantDoc dimensions vary: semantic generation will use the unchanged `encode_image` helper's EXIF transpose/RGB/cleaned PNG at original oriented dimensions, without applying the PV-specific 256×256 assertion.

Semantic generation is blocked because `OPENAI_API_KEY` is absent from the active process. The journal is empty: 0 reservations, 0 valid, 603 unresolved **not attempted**, not 603 model failures; no snapshot-access check or semantic API request was made. `semantic_coverage_status.json` and `result_summary.json` record this. The pinned snapshot's current account access is unknown. `scripts/generate_plantdoc_semantics.py` has an offline fail-closed journal, frozen validation and retry checks; `scripts/finalize_plantdoc_semantics.py` and `scripts/evaluate_plantdoc_frozen.py` gate embeddings and target metrics on completed coverage. They have not been exercised against live API output or finalized target embeddings, and must not be represented as validated end-to-end. Missingness must not be assumed random. Request to user: securely make the API key available in `/private/tmp/plantdoc_openai.env` and do not paste it in chat; after receipt verify the file without exposing its contents, then run within the frozen policy. No stage, commit or push.

Historical exposure disclosure: PlantDoc was used in earlier visual baselines and domain-shift diagnostics; it is not historically untouched. It was not used for current VLM prompt, semantic representation, ontology, fusion architecture, hyperparameter or exact-capacity-control selection, or distillation design. No model or scientific conclusion may be adapted to the pending external metrics.

### PlantDoc credential-file follow-up

The user reported `/private/tmp/plantdoc_openai.env` ready, but a value-free check found its `OPENAI_API_KEY` assignment empty; no credential value was printed or logged. The user was asked to populate it securely. The semantic journal still has zero reservations and no target model-access or generation requests have been sent. Coverage remains 0 valid / 603 not attempted, and no target metrics or robustness claims exist. The pre-evaluation asset generator was smoke-tested on synthetic data only; no PlantDoc result assets were generated. The prepared actual generation, semantic encoding, evaluation and plotting path remains untested end-to-end with target outputs, so verify it when the credential is available.

### 2026-12-07 — Frozen PlantDoc external evaluation completed

`PASS WITH CONCERNS`. The exact snapshot `gpt-4.1-mini-2025-04-14` was confirmed accessible; label-blind V2 generation for the 603 frozen PlantDoc images used the unchanged prompt/validator, neutral IDs, cleaned image bytes and no class labels or paths in requests. Durable replay reports 642 reservations, 642 completed responses from the exact snapshot, and 642 validation events; no transport, incomplete or mismatch outcome. Of 603 images, 599 passed and four exhausted three permitted validations: two bacterial spot and two late blight. Eleven of the twelve exhausted attempts failed `over_150_words`; one failed `explicit_diagnosis_language`. Exact source IDs, attempts and errors are in `docs/experiment_results/plantdoc_external_frozen_v1/semantic_verification.json`. No repair or extra retry. Missingness is not assumed random.

The matched set of 599 used the pinned SigLIP revision, same lossless helper, and has `[599,768]` float32 unit-norm finite embeddings, SHA-256 `63a811553ec151d0766e88aace442467bfdd1edb45c9854b80e4eab6a1970180`; 586 texts had one chunk, 13 had two, none discarded tokens; first three repeated exactly. Journal SHA-256 `1d04891461ae74efc88d361571a2bba5ba520fe3fd521f953e14f3a6a3f29244`. The frozen DINO target cache was previously verified against the PV preprocessing. All 18 preselected A/B/C/H/G/F checkpoints were evaluated on the same 599 IDs without retraining or tuning, and A also on all 603 for sensitivity. F's fixed within-matched-set derangements are recorded and have no fixed points. All 18 saved prediction sets independently replayed exactly from their checkpoints; stored metrics and source-to-target gaps were independently recomputed.

Matched PV / matched PlantDoc macro-F1 mean ± sample SD / PV→PlantDoc gap mean ± sample SD: A `0.9798 ± 0.0052 / 0.2850 ± 0.0160 / 0.6947 ± 0.0212`; B `0.4357 ± 0.0059 / 0.2986 ± 0.0034 / 0.1371 ± 0.0026`; C `0.9941 ± 0.0045 / 0.2720 ± 0.0143 / 0.7222 ± 0.0187`; H `0.9942 ± 0.0032 / 0.2651 ± 0.0152 / 0.7291 ± 0.0183`; G `0.9957 ± 0.0007 / 0.2610 ± 0.0093 / 0.7347 ± 0.0099`; F `0.9895 ± 0.0036 / 0.2623 ± 0.0187 / 0.7272 ± 0.0175`. Seed 42/0/1 target macro-F1: A `0.28904/0.29867/0.26737`; B `0.30249/0.29706/0.29634`; C `0.26229/0.26525/0.28834`; H `0.25846/0.25444/0.28250`; G `0.25541/0.25585/0.27180`; F `0.24410/0.26127/0.28146`. C−A target `−0.02675/−0.03341/+0.02097`; C exceeds H/G/F in each target seed but C does not exceed A on average and its mean gap is larger, not smaller. F uses one deterministic shuffle per seed; there is no statistical-significance claim.

Mean C−A PlantDoc recall: bacterial spot +0.0031, early blight +0.1061, late blight +0.0183, leaf mold −0.0440, septoria −0.0711, mosaic virus −0.0247. Semantic-only B retains uneven target information: mean recall septoria 0.7000 and late blight 0.6239, early blight 0.0379 and mosaic virus 0.0741. Its smaller absolute gap reflects its much lower PV starting score and does not itself establish robustness. A full 603-image versus matched 599-image PlantDoc macro-F1 means `0.28536` vs `0.28502`, difference +0.00033; exclusion sensitivity does not materially change this interpretation, without assuming missingness random.

The prespecified primary criterion for improved lab-to-field robustness relative to A is **not met**. Target C > H/G/F in all three seeds is suggestive relative to those capacity/shuffle controls, but does not prove image-grounded causation, particularly with only one target shuffle per seed and no independent grounding audit; it also does not overcome C's lower mean target score and larger gap versus A. Do not recommend distillation on these results. No model, method, checkpoint or selection criterion was changed after inspecting target metrics; no distillation or further tuning was done. PlantDoc has historical exposure through prior visual baselines and domain-shift diagnostics and is not historically untouched; it was not used to select the current prompt, semantic representation, ontology, fusion architecture, hyperparameters, exact-capacity controls or distillation design.

Frozen cohort, exact configs, journal, semantic coverage/exclusions, DINO/SigLIP hashes, seed predictions, source/target gaps, confusion matrices and aggregates are in `docs/experiment_results/plantdoc_external_frozen_v1/`; tensors are in `artifacts/plantdoc_external_frozen_v1/`. Reproducible tables/PNG/SVG and asset manifest are in its `paper_assets/`. Final context and exact metrics are in `result_summary.json` and `evaluation_summary.json`. No stage, commit or push.

### 2026-12-07 — Final frozen evidence package and primary conclusion

The primary experimental phase is closed. The investigated aligned DINOv2 + image-specific morphology fusion did **not** improve overall PlantVillage→PlantDoc robustness against the original DINO-only baseline: matched PlantDoc macro-F1 A `0.2850 ± 0.0160`, B `0.2986 ± 0.0034`, C `0.2720 ± 0.0143`; corresponding paired PV→PlantDoc gaps A `0.6947 ± 0.0212`, B `0.1371 ± 0.0026`, C `0.7222 ± 0.0187`. B's smaller gap is not evidence of superior robustness because its PV starting performance is substantially lower. Semantic-only embeddings retain uneven class-discriminative field information. C exceeds exact-architecture H/G and shuffled F on PlantDoc in every seed, but not A on average; class effects are heterogeneous, with early-blight recall higher and septoria and leaf-mold recall lower than A. The three seeds reuse the same target set and cannot support a significance claim. Distillation is not scientifically justified by the current evidence because the multimodal teacher did not demonstrate improved overall field robustness versus DINO-only; none was started.

Final evidence package: `docs/experiment_results/final_thesis_evidence_v1/`, generated only from saved result artifacts by `scripts/build_final_thesis_package.py`. It includes eight tables, nine PNG/SVG figure pairs, `final_scientific_summary.md`, `final_study_summary.json`, and `asset_manifest.json`; every table and figure has source artifact hashes, generator, exact config hashes, caption draft, interpretation and limitation notes. The final PlantDoc result summary links to this package. No model, prompt, checkpoint, encoder, metric or cohort was changed; no new evaluation, training, tuning or distillation occurred in this packaging task.

PlantDoc has historical exposure through earlier visual baselines and domain-shift diagnostics, although it was not used to tune the current semantic/fusion pipeline. Further limitations: 36 PV and four PlantDoc semantic exclusions may not be random; validator success does not independently verify image grounding; target classes/distributions differ from PV; one shuffled target assignment per seed; and seed estimates share the same test images. Separately specified future work may investigate grounding, class-specific failure mechanisms and independent external validation without treating these ideas as tested here or using the current target results to retune this frozen method.

### 2026-12-08 — PV frozen morphology text-encoder benchmark

Using only the existing 8,096 matched PV V2 summaries and the unchanged semantic linear-probe protocol, five frozen 768D encoders were compared using seeds 42/0/1. The selection was durably locked from validation before test evaluation: GTE (`Alibaba-NLP/gte-base-en-v1.5`, `a829fd0e060bb84554da0dfd354d0de0f7712b7f`) achieved validation macro-F1 0.5133 ± 0.0117 vs BGE 0.4924 ± 0.0012, E5 0.4490 ± 0.0034, SigLIP 0.4478 ± 0.0023, and Sentence-T5 0.4074 ± 0.0036. Descriptive matched-test values were GTE 0.5332 ± 0.0157 and SigLIP 0.4357 ± 0.0059. No text was truncated: 84 SigLIP records required existing lossless chunking; all other inputs fit. GTE was first in each validation seed. The prior PV test had historical exposure, and 14 of 15 runs reached the fixed epoch limit. This source-domain representation result does not establish a field robustness gain and does not change the frozen primary thesis finding. No fusion, cross-attention, or distillation was trained. Full provenance, coverage, tables, predictions and limitations: `docs/experiment_results/pv_text_encoder_benchmark_v1/summary.md` and `validation_selection.json`.

### 2026-12-08 — Session closure and next-stage boundary

The user-provided 7 December closure was reconciled with current artifacts and the existing 8 December PV text-benchmark entry. Authoritative handoff: `docs/session_handoffs/2026-12-08_session_closure.md`. The frozen primary conclusion remains negative for overall field robustness; GTE's PV probe win motivates, but does not validate, a post-hoc token-level exploratory direction. No architecture is selected or implemented. The next task is a PV-only DINO/GTE token-shape, mask and extraction audit, without training or target-domain tuning. Existing target results were read only from saved summaries. Git ignores the key local feature tensors, so they require deliberate preservation outside normal Git tracking. No model, data, training, distillation, staging, commit or push was performed for this closure.

## 2026-12-09 — Canonical GTE morphology embeddings

The frozen GPT morphology descriptions were not regenerated. The previously selected GTE encoder is now the canonical text representation for the next exploratory cross-modal stage. Reused the benchmark artifact `artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt` (fresh SHA256 `3213f3486b7ec5e8398d5517259f83e797a2e32fb7abf8fc783b3cb376fb6448`), model `Alibaba-NLP/gte-base-en-v1.5` at `a829fd0e060bb84554da0dfd354d0de0f7712b7f`. The 8,096 source IDs and summary hashes match the frozen cohort in sorted order; split counts 5,670 / 1,219 / 1,207. The float32 tensor has shape `[8096, 768]`, finite entries and unit row norms. Class, class_index and split are obtained by joining source IDs to the hash-verified matched records. Benchmark pooling uses the first CLS token of the final hidden state followed by row-wise L2 normalization. Full audit: `docs/experiment_results/pv_text_encoder_benchmark_v1/canonical_gte_verification.md`. No GPT call, PlantDoc use, or training occurred; prior SigLIP artifacts and results remain historical baselines.

## 2026-12-09 — PV token cross-attention preflight (blocked)

Started the PV-only token interaction preparation. The pinned DINO and GTE weights, GTE implementation, and a sampled matched PV image are iCloud dataless placeholders; attempted reads did not complete, so encoder smoke inference, token extraction and training did not run. MPS was available in an approved outside-sandbox check. A preliminary 256-dimensional, two-head model and three passing architecture tests are recorded, but the implementation and actual token shapes remain unverified; no training config has been frozen and no V/M/S or test results exist. Make the files local before resuming. See `docs/experiment_results/pv_token_cross_attention_v1/summary.md`. No PlantDoc, GPT calls, text regeneration, distillation, training, staging, commits or pushes occurred.

### Resumed PV token interaction run

Local input restoration allowed preflight to pass: all 8,096 source-image hashes matched; observed DINO output `[1,257,768]` and mixed-length GTE output `[2,82,768]` with masks `[24,82]`; no truncation. Complete saved token arrays and their source-ID/text provenance passed `token_verification.json`, including comparison against the canonical pooled GTE artifact. The fixed config is `docs/experiment_results/pv_token_cross_attention_v1/frozen_config.json`; V/M/S training has started. No final results or test evaluation were available at this update. No PlantDoc, GPT calls, text regeneration, or distillation.

## 2026-12-10 — Completed PV token interaction experiment

The frozen DINO/GTE token experiment completed all V/M/S seeds and descriptive PV test evaluation. Validation macro-F1 mean ± sample SD: V `0.980736 ± 0.002923`, M `0.978526 ± 0.003887`, S `0.980198 ± 0.003671`. M−V paired deltas (42, 0, 1): `−0.002458, −0.000136, −0.004034`; M−S: `−0.002082, −0.000785, −0.002148`. Thus correct morphology pairing did not improve validation versus either control in this run. Descriptive test means: V `0.984860`, M `0.986961`, S `0.985769`, with inconsistent paired directions and prior test exposure. Swapping text in a fixed M checkpoint changed 0.74–0.98% of validation predictions, so text can affect outputs but this is not evidence of net benefit. DINO `[8096,257,768]`, GTE `[8096,82,768]`, mask `[8096,82]`; no truncation and no padding attention in audited checkpoints.

Integrity qualification: the initial validation lock recorded an empty-file digest for the nonempty shuffle mapping, and the original test runner stopped at its first hash guard. Before test predictions, an independent complete-read audit verified all nine selected checkpoint hashes, validation choices and predictions, and matched the saved permutation to both its pre-training hash and deterministic split-local derivation. The original lock was preserved and an integrity addendum recorded the correction; no selection changed. Details, histories, per-class findings, checkpoints, frozen config and limitations: `docs/experiment_results/pv_token_cross_attention_v1/summary.md`. No PlantDoc, GPT regeneration, distillation, staging, commit or push occurred.

## 2026-12-10 — PV aligned shared-latent teacher

Completed the fixed pooled DINO CLS/GTE shared-space experiment on the matched PlantVillage cohort; all 12 checkpoints were selected on validation, hash checked and locked before descriptive test evaluation. Validation macro-F1 mean ± sample SD: A2 `0.986480 ± 0.001562`, B2 `0.613883 ± 0.006898`, T joint `0.987462 ± 0.002281`, TS joint `0.981941 ± 0.006668`. T−A2 paired deltas for seeds 42/0/1: `+0.001270, +0.000147, +0.001531`; T−TS `+0.013678, +0.002502, +0.000385`. T's validation joint head exceeds its visual and semantic heads for all seeds. T matched-pair cosine averages `0.4732` versus `0.2079` for within-batch off-diagonal pairs, but this does not isolate instance alignment from class structure. PV test means A2/B2/T/TS `0.993159/0.592581/0.994469/0.987065` are descriptive because of historical exposure.

The T−A2 gain is small; TS also mismatches semantic-head labels, so T−TS is not a clean isolated test of image pairing. These results offer limited rationale for a future strictly frozen post-hoc exploratory field evaluation, not a robustness claim. Full architecture, losses, diagnostics, exact checkpoint hashes, class-level results and limitations: `docs/experiment_results/pv_shared_latent_teacher_v1/summary.md`. No PlantDoc, GPT calls, description regeneration, distillation, architecture search, staging, commit or push occurred.

## 2026-12-10 — Frozen PlantDoc shared-latent evaluation preflight (blocked)

Started the user-requested post-hoc exploratory frozen A2/T field evaluation. PV validation lock, config, model code, and all 12 checkpoint hashes matched. PlantDoc cohort/semantic journal and DINO tensor, plus the pinned GTE files, were iCloud dataless placeholders; reads did not complete. No PlantDoc GTE embeddings, field inference, metrics or gap estimates were produced. The evaluation plan and four passing preliminary helper tests are recorded in `docs/experiment_results/plantdoc_shared_latent_frozen_v1/`; restore the listed directories locally before continuing. The field set has historical exposure and was not used to train or select A2/T. No tuning, retraining, GPT call, text regeneration, distillation, staging, commit or push occurred.

## Resumed frozen PlantDoc shared-latent evaluation — completed

The restored files passed full preflight. On the same 599 valid-description PlantDoc images, A2 Macro-F1 mean ± sample SD was `0.264311 ± 0.005019`; T joint `0.326337 ± 0.020717`. Paired T−A2 field deltas (seeds 42/0/1) were `+0.076713, +0.038377, +0.070988`. Using the corresponding matched PV test results, mean PV→PD gaps were A2 `0.728848` and T `0.668132`; paired gap reductions were `+0.071345, +0.039732, +0.071073`. A2 full-603 sensitivity mean was `0.264671 ± 0.004987`. T exceeded A2 and reduced the gap in all three seeds, supporting the stated exploratory criterion. However, semantic-only B2 mean field F1 `0.381369` and T semantic-head mean `0.391976` exceed T joint `0.326337`; teacher descriptions are generated using the target image, and image-only distillation transfer is not guaranteed. Three seeds share the same field images.

The GTE field tensor SHA256 is `f0fb71ddcb21491a482a92faa8332bc036b5887cc8cb60f2d668addfe7432f75`; 599×768, fixed CLS/L2, maximum 79 tokens, no truncation. All checkpoint hashes, source joins, predictions, metrics and gap calculations passed the independent audit. Full details and historical-exposure caveats: `docs/experiment_results/plantdoc_shared_latent_frozen_v1/summary.md`. The earlier blocked-preflight entry is historical. PlantDoc is historically exposed, so this is post-hoc exploratory; it was not used to train or select A2/T. No tuning, retraining, GPT call, description regeneration, distillation, staging, commit or push occurred.

## PV visual foundation benchmark — blocked preflight / baseline only

The user authorized a PV-only six-candidate frozen visual benchmark, explicitly prohibiting PlantDoc use. The disk had only ~860 MiB free and none of DINOv2-L, DINOv3-L, or CLIP-L was cached. Official DINOv3-L is manually gated and no local HF token was found. No substitution or artifact deletion was made. A common normalized-feature linear-probe protocol was frozen at `docs/experiment_results/pv_visual_foundation_benchmark_v1/frozen_config.json`. DINOv2-B validation-only seed F1 scores 42/0/1: `0.919722, 0.920375, 0.920257`; mean ± sample SD `0.920118 ± 0.000348`; selected epochs `50,49,48`, creating a substantial convergence concern. No protocol changes were made based on results. The normalized PV matched baseline tensor SHA256 is `d37156aff012e076cb124561655ccdc6a9300c05b5850f06925dfa88347fa84a`. No winner was selected and PV test was not evaluated. Full status and requirements: `docs/experiment_results/pv_visual_foundation_benchmark_v1/summary.md`. No PlantDoc use, semantic change, GPT call, distillation, stage, commit or push occurred.

## Corrected PV visual foundation benchmark — preflight blocked

The user superseded the earlier linear-probe comparison with a common A2-style 256-dimensional mapper, 100-epoch maximum and patience 10, and explicitly excluded the old `0.920118` linear-probe result as a primary baseline. The corrected run stopped before extraction or training: `statvfs` reported 0.738 GiB available (required 20 GiB), no local DINOv2-L/DINOv3-L/CLIP-L cache was found, and authorized access to the manually gated official DINOv3-L could not be verified because no local HF token was present. No alternative was selected; large-model bytes/revisions remain unverified. The old artifacts remain intact and no PV test was evaluated. Details: `docs/experiment_results/pv_visual_foundation_benchmark_v1/corrected_preflight.md`. PlantDoc and the semantic branch were not used; no GPT calls, distillation, stage, commit or push occurred.


## 2026-12-10 — PV morphology V3 pilot pre-generation freeze (blocked)

User authorized a PV-only 300-image V3 pilot. Frozen cohort, prompt, schema, generation settings, 30-image class-balanced grounding sample, fixed probe split and protocol are recorded under `docs/experiment_results/pv_morphology_v3_pilot_v1/`. Cohort SHA256 `90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c`; prompt SHA256 `f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84`. Image bytes were verified against all 300 PV source hashes. Model snapshot `gpt-4.1-mini-2025-04-14`, temperature 0, store false, bounded retries; visibility excluded from primary semantic text. Grounding audit precedes evaluation.

No `OPENAI_API_KEY` is configured in this process: 0 requests attempted; 300 pending, 0 exclusions. No generation, grounding, V3 embeddings or classifier evaluation occurred. V2 remains unchanged. No PlantDoc used for selection or prompt; no distillation, staging, commit or push. Resume only after approved API credentials are made available without placing them in project files.

## Corrected PV visual benchmark — resumed preflight

User restored space and authenticated Hugging Face. Fresh preflight found 21.514 GiB free and authenticated metadata access to the exact DINOv3-L revision; the four requested pinned checkpoint revisions resolved. The corrected A2-style common-mapper config is `docs/experiment_results/pv_visual_foundation_benchmark_v2/frozen_config.json` (100 epochs, patience 10); the older linear-probe baseline is excluded. DINOv2-B matched raw CLS features were materialized with source verification; large checkpoint downloads are in progress. No corrected candidate training or test evaluation has yet occurred. Recheck at least 20 GiB free immediately before training because checkpoint downloads consume storage. No PlantDoc, semantic branch changes, GPT calls, distillation, staging, commits or pushes.

## Corrected PV visual benchmark — features ready, training blocked

The user restored space and HF authentication. Initial preflight reported 21.514 GiB free and verified access to the exact gated DINOv3-L revision. All three requested large model checkpoints were downloaded at their pinned revisions and weight hashes checked. All four matched PV feature tensors were extracted and independently verified: DINOv2-B `[8096,768]` SHA256 `5e6ae9e7e4e49586440a3fa42993ea257f78c4f2062d8157a34cdca7d761f8d4`; DINOv2-L `[8096,1024]` `bc11d9b6753bd705b3754581df235f36585b8aed083ed35bd14224f9e056e85f`; DINOv3-L `[8096,1024]` `9c9b17865ebd0f7ae92d770503e75b4c905a6331f02985abae5a2c1fa4bfe37e`; CLIP-L `[8096,768]` `dfa8ad8c9ec5187554a58d162efa89fe2b0eab29ddb6ce20d889482b39c98d9a`. DINOv3's fast-only processor required a recorded correction before any of its images were processed. Validation-only CKA L/L 0.7810, DINOv2-L/CLIP-L 0.4249, DINOv3-L/CLIP-L 0.4497 is diagnostic, not evidence of predictive complementarity.

The checkpoint downloads and model load reduced available disk to about 12.7 GiB; the user's 20 GiB pre-training requirement is no longer met. The runner refused to train below the threshold. No corrected training, selection or PV test evaluation occurred. Restore at least 20 GiB before resuming the fixed common-mapper 100/10 protocol. See `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md`. PlantDoc was not used, the semantic branch was unchanged, and no GPT calls, distillation, staging, commits or pushes occurred.

## 2026-12-11 — Durable scientific checkpoint (documentation only)

The complete scientific history, negative results, exact architecture/loss records, morphology information-gap audit, frozen V3 pilot status, current visual feature hashes, operational state, guardrails and staged continuation plan are consolidated in `docs/experiment_results/research_roadmap_checkpoint_2026-12-11.md`. That document preserves previous reports rather than replacing them. A new `docs/session_handoffs/CURRENT.md` is the current entry point; earlier blocked/in-progress sections in the 2026-12-08 handoff are historical where superseded.

At this checkpoint: available disk was 21.405 GiB, Hugging Face authentication was configured, and the four corrected visual-feature SHA256 values were recomputed and matched. The existing corrected visual benchmark has not trained or selected a winner and has not evaluated PV test. On a later authorized execution turn, recheck space (≥20 GiB), hashes, source IDs and local availability, then run `python3 scripts/run_pv_visual_foundation_v2.py` without re-extracting verified features. The frozen V3 pilot remains 0 attempted/0 generated/300 pending in its recorded pre-generation state; its prior blocker was lack of an API credential in that process. No training, GPT calls, PlantDoc evaluation, architecture changes, distillation, staging, commit or push occurred in this checkpoint task.

## 2026-12-11 — Corrected PV visual-foundation benchmark completed

After the user restored space, the pre-training check found 21.64 GiB available. All four previously extracted feature tensors, exact revisions, source IDs, image hashes, shapes and finite values matched; none were downloaded or extracted again. The frozen common A2-style mapper (100 epochs, patience 10; seeds 42/0/1) was trained for all six candidates on matched PV only. Validation mean ± sample SD macro-F1: DINOv2-B `0.987872 ± 0.001004`; DINOv2-L `0.991833 ± 0.000150`; DINOv3-L `0.991895 ± 0.000881`; CLIP-L `0.988213 ± 0.000867`; DINOv2-L+CLIP-L `0.991758 ± 0.000407`; three-backbone fusion `0.994618 ± 0.000319`. All runs stopped by patience before 100 epochs. The validation lock selected the 2,816D DINOv2-L+DINOv3-L+CLIP-L fusion; mean paired Δ versus DINOv2-B `+0.006746` and versus best single DINOv3-L `+0.002724`. The predeclared duplicate-feature capacity control trigger was ≥0.005 over the best single and was not met; increased input dimension/mapper capacity remains a confound, so predictive complementarity is not established. Descriptive PV test mean ± SD after locking: baseline `0.994737 ± 0.002441`, selected fusion `0.997353 ± 0.000017`; PV test has historical exposure.

The canonical feature tensor `artifacts/pv_visual_foundation_benchmark_v2/features/dinov2_l_dinov3_l_clip_l_canonical.pt` is `[8096,2816]`, SHA256 `e678b87b2f28ad2623a6a26f87bd6318cb7f31cc98cd114daac2ba19def01428`; it matches independent normalized-block reconstruction exactly. Validation-selection lock SHA256 `acfdffb5c424d643b8c39f225cb95506d3b759c5fe42d8672821d8567e502915`. Results, class metrics/confusions, CKA and caveats: `docs/experiment_results/pv_visual_foundation_benchmark_v2/summary.md` and `machine_summary.json`. The older normalized linear probe is historical, not a baseline. No PlantDoc use, semantic branch changes, GPT calls, distillation, stage, commit or push occurred.


### 2026-12-11 — PV visual representation audit and decision

Outcome **A**: retain the selected frozen DINOv2-L + DINOv3-L + CLIP-L representation and stop visual architecture expansion for now. On the matched 1,219 PV validation images, fusion made 5/5/6 errors for seeds 42/0/1, with five recurring images and six unique images overall. Against corrected DINOv2-B it fixed 9/10/10 errors and regressed on 2/1/3. Directed remaining errors include Early→Septoria, Early→Late, Early→Mosaic, Septoria→Bacterial, and Late→Early, plus one seed-1 Late→Bacterial. The small, repeatedly examined sample does not establish local, spatial, texture or background causation. Four error images were inspected qualitatively; details and limitations are recorded in the audit.

The old DINOv2-B CLS/GAP, single-query and multi-agent comparisons are closed to routine repetition. Kernel guidance was deferred; RAW/leaf isolation and foreground/background reliance were planned but no completed comparison was found in the reviewed records, so those questions remain unresolved. Old B-only patch/attention artifacts cannot directly diagnose the three-backbone global fusion. No claim of lesion localization, causal explanation, predictive complementarity from CKA, or field robustness follows. No matched capacity control was run in the frozen benchmark, and this remains a limitation. Historical PlantDoc aggregates were consulted only to reconstruct history; they did not drive the decision.

Next: perform the PV-only, source-ID-aligned visual/semantic disagreement and information-gap analysis using frozen predictions and descriptions, then decide whether the already-frozen V3 pilot is justified. No prompt change or text generation is authorized by this audit. See `docs/experiment_results/pv_visual_representation_audit_v1/` for the historical matrix, error audit, decision, input hashes, and machine-readable IDs. No training, GPT calls, semantic changes, distillation, PlantDoc evaluation, staging, commit, or push occurred.


### 2026-12-11 — PV visual–semantic information-gap audit

Decision **S2**: the unchanged, already-frozen 300-image PV-only morphology V3 pilot is justified as a grounded information-quality test, subject to separate authorization; it was not executed. The selected three-backbone and existing B2 V2/GTE predictions align to 1,219 validation IDs. For seeds 42/0/1, both-correct counts are 806/802/796; visual-correct/semantic-wrong 408/412/417; visual-wrong/semantic-correct 2/2/3; both-wrong 3/3/3. Seven rescue image-seed observations involve three distinct images; only six unique visual-error images exist. Near-ceiling PV cannot reliably establish complementarity, and absence of many rescues is not evidence semantics is useless.

Original V2 responses show potentially relevant count, size, location and center/border cues on individual errors, including structured wording omitted from some summaries; neither causal utility nor visual grounding was established. Exploratory lexical markers on the enriched pilot cohort are unvalidated, can be negated or unrelated, and do not measure morphology prevalence or true information loss. Count and size remain justified for testing; distribution, organization and boundary are weakly justified; mottling scale cannot be assessed from so few errors. No prompt changes, PlantDoc-based selection, GPT calls, training or distillation. The blinded grounding audit must precede frozen pilot comparisons. See `docs/experiment_results/pv_visual_semantic_information_gap_v1/`.


### 2026-12-14 — Frozen PV morphology V3 pilot preflight blocked

The frozen prompt SHA256 `f42b34b78bbee134e22f7aca9ada79bc1c7794a915c1e736645e09c264341f84`, cohort SHA256 `90e5ef91df562f588ee308a4b41322de3b11abd847f8225100fec69e0c08ef5c`, and schema SHA256 `94228b58665afec808b67755aa31dbd6866d98d3d9657e730b1072197734d8dc` match the frozen protocol. Verified 300 unique matched PV validation image IDs, 50 per class, exact source class/path mappings, and all 300 image SHA256 values; no PlantDoc rows. Model remains `gpt-4.1-mini-2025-04-14`, temperature 0, store false.

**Blocked before generation:** `OPENAI_API_KEY` was unavailable in the executing process. This task made zero attempts or GPT calls; 300 remain pending and no validity or exclusion outcomes exist. Grounding, V2–V3 coverage, probe and canonicalization comparisons were not performed. No V3-A/B/C decision or full-PV authorization is supported. Next: configure the required variable in the process environment and rerun preflight, then execute the unchanged frozen pilot; the independent blinded grounding audit must precede downstream evaluation. No PlantDoc use, model or prompt changes, teacher training, distillation, staging, commit or push.


### 2026-12-15 — Representation inventory and continuation checkpoint

Recomputed SHA256 for the existing PV DINOv2-B, DINOv2-L, DINOv3-L, CLIP-L, canonical three-backbone fusion and GTE tensors, plus historical PlantDoc GTE; all seven match frozen records. See `docs/experiment_results/project_checkpoint_2026-12-15/artifact_inventory.json` and its README for paths, model revisions, recorded shapes, scores, limitations, scientific history and continuation. These files are gitignored under `artifacts/`; a hash inventory is not a backup and no independent copy has been verified. Keep source IDs, metadata, checkpoints and locks with any eventual verified backup.

The selected three-backbone visual PV validation Macro-F1 was 0.994618 ± 0.000319; existing GTE semantic B2 validation was 0.613883 ± 0.006898. Their protocols differ; field results for the selected visual representation are unavailable. V3 generation remains blocked in the last recorded execution, with 0/300 attempted; independently blinded grounding remains required before comparisons. No generation, training, stage, commit, push or Git identity change in this checkpoint.
