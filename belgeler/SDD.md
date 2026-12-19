# DepremHazır İstanbul
## Sistem Tasarım Belgesi (Software Design Document — SDD)

**Doğuş Üniversitesi — Bilgisayar Mühendisliği, COME 491/492**

**Grup:** 37  
**Danışman:** Elif Erçelik  
**Ekip:** Tuba Köten, Fatma Işıl Belek, Rabia Güler, İrem Ceran, Begüm Karakoç  
**Belge sürümü:** 0.1 — Ekip incelemesine açık taslak  
**Tarih:** 19 Aralık 2026  
**İlgili görev:** Issue #27 — SDD

### Belgenin amacı ve kapsamı

DepremHazır İstanbul, İstanbul'da yaşayan hanelerin deprem öncesi hazırlıklarını planlamalarına yardımcı olan bir mobil uygulama prototipidir. Sistem mahalleye ilişkin göreli deprem senaryosu göstergelerini sunar, toplanma alanlarını ve mevcutsa yaya rotalarını gösterir, hane ihtiyaçlarını yapılandırılmış bir profile dönüştürür ve hazırlık adımlarını takip eder. AFAD belgelerinden kaynaklı soru-cevap ve kişisel plan üretimi hedeflenen ek işlevlerdir.

Bu belge Issue #27'de önerilen sekiz bölümü kapsar. Mevcut uygulama ile hedeflenen tasarım ayrı değerlendirilmiştir. İnceleme, 19.12.2026 tarihinde paylaşılan depo arşivine (Git arşiv revizyonu `406470f0c6a10d0abd896bde602b7e751e322f35`), proje belgelerine, kod parçalarına ve kaydedilmiş ölçümlere dayanır. RAD'ın nihai sürümü, öğretim elemanının istediği belge şablonu ve teslim tarihi henüz teyit edilmemiştir. Uygulamanın görsel tasarımı tamamlanınca gerçek ekran görüntüleri Bölüm 8'e eklenecektir.

**Kapsam dışı:** Deprem zamanının veya kesin büyüklüğünün tahmini, tekil bina güvenliği teşhisi, afet sonrası güncel yol güvenliğinin doğrulanması, gerçek acil durum yönetimi, gerçek hesap doğrulama ve sunucuda kişisel profil saklama.

### İçindekiler

1. Sistem mimarisi
2. Alt sistemlerin tasarımı
3. Veri modeli ve API sözleşmesi
4. Yapay zekâ tasarımı ve değerlendirme
5. Göreli risk puanı yöntemi
6. Toplanma alanları ve yürüme rotaları
7. Güvenlik, gizlilik ve hata yönetimi
8. Kullanıcı arayüzü ve ekran akışı
9. Doğrulama, mevcut durum ve açık işler
10. Kaynaklar

---

## 1. Sistem mimarisi

### 1.1. Mimari yaklaşım

Sistem istemci–sunucu mimarisini kullanır. Mobil istemci React Native/Expo ile geliştirilir; Python/FastAPI sunucusu ortak JSON sözleşmesi üzerinden coğrafi ve senaryo verilerini, yerel LLM çıkarımını ve AFAD kaynak aramasını sağlar. Veri hazırlama ve ölçüm işlemleri, kullanıcı isteği sırasında değil, çevrimdışı hazırlık aşamasında çalıştırılır.

Mobil ekranlar doğrudan veri dosyalarına veya HTTP uçlarına bağlı değildir. Repository katmanı sahte veri (mock) ile gerçek API arasında seçim yapar. Böylece backend bağımsız geliştirilebilir ve ekranların aynı tiplerle çalışması sağlanır. Bu, bir prototip geliştirme kolaylığıdır; sahte veri gerçek afet verisi olarak gösterilmez.

```mermaid
flowchart TB
    subgraph C["Mobil istemci — Expo / React Native"]
      U["Ekranlar ve kullanıcı etkileşimi"]
      S["AppState / hazırlık planı"]
      R["Repository katmanı"]
      L[("AsyncStorage<br/>yerel profil ve GET önbelleği")]
      M["Mock veriler / demo asistan"]
      U <--> S
      U <--> R
      S <--> L
      R <--> M
      R <--> L
    end
    subgraph B["Python / FastAPI — mevcut prototip"]
      A["REST API / Pydantic"]
      V["veri.py<br/>bellek içi veri erişimi"]
      Y["yuruyus.py<br/>OSM yaya ağı / Dijkstra"]
      H["hane.py → llm/extract.py<br/>hibrit çıkarım"]
      K["kaynaklar.py → rag/search.py<br/>kaynak arama"]
      A <--> V
      A <--> Y
      A <--> H
      A <--> K
      V --> Y
    end
    R <-->|"HTTP / JSON (API modu)"| A
    subgraph D["Hazırlanan veri"]
      P[("CSV / GeoJSON")]
      G[("GraphML — yerelde üretilir")]
      Q[("AFAD chunks.jsonl ve indeks")]
    end
    V --> P
    Y --> G
    K --> Q
    H <-->|"Yerel istek"| O["Ollama / qwen2.5:3b"]
    K <-->|"Embedding — yalnızca sorgu"| E["Gemini embedding"]
    K --> BM["BM25 — yerel yedek"]
    F["İBB / TÜİK / belediye / OSM / AFAD<br/>hazırlık scriptleri"] --> P
    F --> G
    F --> Q
    V -.-> PG[("Hedef: PostgreSQL / PostGIS")]
    A -.-> GEN["Hedef: kaynaklı Gemini yanıtı / plan"]
    K -.-> GEN
```

*Şekil 1. Sistem bileşenleri ve veri akışı. Kesikli oklar gelecekteki tasarımı gösterir; bunlar mevcut çalışan entegrasyonlar değildir.*

### 1.2. Teknoloji ve bileşen seçimi

| Katman | Mevcut teknoloji | Tasarım gerekçesi |
|---|---|---|
| Mobil | React Native, Expo SDK 58, TypeScript, Expo Router | iOS/Android ortak kod, dosya tabanlı gezinme, Expo Go ile prototipleme |
| Görsel/UI | DM Sans, ortak bileşenler, react-native-maps, react-native-svg | Tutarlı tema ve harita/poligon gösterimi |
| Mobil durum | React Context, AsyncStorage | Demo oturum, onaylanmış profil ve hazırlık ilerlemesi cihazda; veri önbelleği |
| Sunucu | Python 3.10+, FastAPI, Pydantic | Tipli REST uçları, OpenAPI ve Swagger UI (`/docs`) |
| Veri katmanı | Açılışta okunan CSV/GeoJSON, yerel GraphML | İlk sürümde bağımsız veritabanı gerektirmeyen dosya temelli erişim |
| Hedef veri katmanı | PostgreSQL / PostGIS | İleride coğrafi sorgular ve kalıcı veri modeli; henüz kurulmuş değil |
| Veri hazırlama | pandas, Shapely, GeoPandas, OSMnx, openpyxl | UAVT eşleşmesi, poligon işleme, alan eşleştirme ve yaya ağı |
| Hane çıkarımı | Ollama, Qwen2.5:3B, JSON Schema | Türkçe serbest metni yerel modelle işleyip deterministik kurallarla denetleme |
| AFAD arama | Gemini embedding-001; BM25 yedek | Ölçülmüş arama başarısı ve yerel geri dönüş yolu |
| Yanıt/plan üretimi | Hedef: Gemini ve AFAD RAG | Kaynaklı cevaplar; üretim ucu henüz entegre değil |

### 1.3. Çalışma ve dağıtım modeli

API sürümü 0.1.0'dır ve mobil prototip yerel ağ üzerinden sunucuya bağlanır. Uvicorn açılışında veri yüklenir, yürüme ağı mevcutsa hazırlanır, Ollama arka planda ısıtılır ve AFAD arama kullanılabilirliği kontrol edilir. Bir AI servisi çalışmadığında temel veri uçları hizmet vermeye devam edebilir.

Mobilde `EXPO_PUBLIC_DATA_SOURCE=mock|api` ve `EXPO_PUBLIC_API_URL` yapılandırılır. Varsayılan mock'tur. API modunda konum, risk, toplanma ve hane çıkarımı gerçek uçları kullanır; asistanın `API_HAZIR.asistan` değeri false olduğu için mock kalır. GPS sorguları sadece ilgili kullanıcı eylemi sırasında yapılır.

Sunucu ve telefon aynı ağda çalıştırılır. Yerel geliştirme HTTP bağlantısı ve açık CORS, üretim ortamı için güvenli dağıtım sayılmaz. PostgreSQL/PostGIS geçişinin hedefi `veri.py` arkasında veri erişimini değiştirmek, mevcut API sözleşmesini korumaktır.

*İzlenebilirlik: [README](../README.md), [backend/README.md](../backend/README.md), [mobile/README.md](../mobile/README.md), `backend/main.py`, `mobile/src/data/repositories.ts`, `mobile/src/state/AppState.tsx`.*

## 2. Alt sistemlerin tasarımı

| Alt sistem | Girdi | İşlem ve çıktı | Kod / durum |
|---|---|---|---|
| Veri hazırlama | İBB 2020, TÜİK 2025, belediye listeleri, OSM, AFAD | Kaynakları koruyarak temizleme, eşleştirme, türetilmiş CSV/GeoJSON, PDF parçaları | `data/scripts/`, `rag/build_chunks.py`; mevcut |
| Göreli risk | UAVT ile eşleşen senaryo ve nüfus | Üç oranın yüzdelik sırası, eşit ağırlıklı puan ve sınıf | `risk_score.py`, `veri.py`, `RiskCard.tsx`; mevcut |
| Toplanma alanı | Belediye listesi, OSM alanları, poligon, manuel koordinat | Ad/tür/konum eşleştirme, kalite raporu, benzersiz koordinatlı alanlar | `geocode_toplanma.py`; mevcut, güncelleme bekliyor |
| Rota | Mahalle merkezi/GPS, hedef, yaya ağı | Yakın adaylar, ağ mesafesi, rota çizgisi, dakika | `yuruyus.py`, `main.py`; GraphML varsa çalışır |
| Hane profili | Türkçe serbest metin veya manuel form | Yerel LLM ara çıktısı → kurallar → şema denetimi → kullanıcı onayı | `llm/extract.py`, `backend/hane.py`, hane ekranları; mevcut |
| Hazırlık planı | Onaylı profil, kontrol listesi, buluşma noktası | Sekiz görev, kişiselleşen çanta, ilerleme | `mobile/src/lib/plan.ts`; mevcut kural tabanlı |
| AFAD araması | Soru veya yapılandırılmış arama ifadesi | En ilgili parçalar ve belge/sayfa/URL, yedek bilgisi | `rag/search.py`, `backend/kaynaklar.py`; mevcut |
| Kaynaklı asistan ve AI planı | Soru, izinli yapılandırılmış ihtiyaçlar, kaynak parçaları | Kaynakla sınırlı cevap ve öneriler | #13 ve #14; üretim entegrasyonu hedef, mevcut asistan mock |
| Yerel durum / çevrimdışı erişim | Demo hesap, konum, profil, işaretler, GET verisi | AsyncStorage kaydı, yeniden yükleme, önbellekten erişim | `AppState.tsx`, `http.ts`; mevcut |

### 2.1. Veri işleme hattı

`data/raw/` özgün kaynakları ve kaynak notlarını tutar. İBB CSV'sinin karakter kodlaması UTF-8 BOM'a dönüştürülmüş, TÜİK ham dışa aktarımından ayrı temiz tablo üretilmiştir. Değer tahmini yapılmaz. Ham satırlarda UAVT tekilliği, zorunlu alanlar ve sayısal değerler kontrol edilmiştir.

1. `merge_ibb_tuik.py`: TÜİK güncel mahalle listesi ile İBB senaryosunu birleştirir. Öncelik tam UAVT eşleşmesidir. Ad eşleşmesi denetim amacıyla tutulur, risk hesabına girmez.
2. `risk_score.py`: Tam eşleşen kayıtları işler; risk puanı CSV'si ve duyarlılık raporu üretir.
3. `geocode_toplanma.py`: Belediye listesi ile OSM adaylarını eşleştirip koordinat ve alan kaynaklarını işaretler; eksik ve tekrarlı kayıtları raporlar.
4. `yuruyus_agi.py`: Pilot ilçelerin OSM yaya ağını önceden indirir ve GraphML üretir.
5. `rag/build_chunks.py`: AFAD PDF'lerini sayfa numarası korunacak şekilde parçalara ayırır; embedding indeksi ayrı aşamada üretilir.

| Veri kontrolü | Kayıt sayısı |
|---|---:|
| İBB 2020 mahalle/köy senaryo satırı | 959 |
| TÜİK 2025 mahalle satırı | 961 |
| Tam UAVT eşleşmesi | 950 (%98,86) |
| Yalnızca ad eşleşmesi; riskte kullanılmaz | 8 |
| TÜİK'te var, İBB'de yok | 3 |
| İBB'de var, TÜİK'te yok | 1 |
| Aynı UAVT, farklı kaynak etiketi | 41 |
| Pilot mahalleler | Kadıköy 21, Maltepe 18; 39/39 tam eşleşme |

İBB ve TÜİK farklı yılları temsil eder. Tam kod eşleşmesi, 2020 sonuçlarının güncel sınır ve nüfusa göre yeniden modellenmiş olduğu anlamına gelmez. Eşleşmeyen 11 güncel mahallede risk değeri üretilmez.

### 2.2. Hazırlık planı ve ilerleme

Mevcut mobil plan, yapay zekâ tarafından serbestçe üretilmez. `plan.ts` sekiz sabit adımı kullanır: hane profili, afet çantası, buluşma noktası, aile iletişim planı, eşya sabitleme, vanalar, belgeler ve tatbikat. İlk üç adım ilgili uygulama durumuna göre, diğer beş adım kullanıcı işaretine göre tamamlanır.

Çanta listesi sekiz temel kalemden oluşur. Profilde açıkça belirtilen bebek, çocuk, ilaç, cihaz/tedavi, özel beslenme, hareket desteği/yaşlılık ve evcil hayvan ihtiyaçlarına göre en fazla yedi ek kalem oluşturulur. Belirsiz ihtiyaçlar kullanıcıya sorulur; yok varsayılmaz. İlerleme = yuvarla(100 × tamamlanan adım / 8). Bu sayı hazırlık görevlerinin durumunu gösterir, güvenlik puanı veya afet dayanıklılığı ölçümü değildir.

Gelecekte #14 kişisel planı AFAD RAG ile genişletecektir. Kaynaklı AI önerileri doğrulama ve gizlilik kurallarına tabidir; mevcut kontrol listesinin yerini aldığı iddia edilmez.

*İzlenebilirlik: [veri kontrol raporu](../data/raw/VERI_KONTROL_RAPORU.md), [eşleşme raporu](../data/processed/eslesme_raporu.md), `mobile/src/lib/plan.ts`.*

## 3. Veri modeli ve API sözleşmesi

### 3.1. Mantıksal veri modeli

Mevcutta coğrafi veriler ve senaryo çıktıları dosyalardan belleğe alınır; aşağıdaki ilişkiler fiziksel PostgreSQL tabloları değildir. İstemci ve sunucu aynı JSON alan adlarını kullanır. `id` alanları Türkçe karakterleri sadeleştirilmiş sabit kimliklerdir; örneğin `kadikoy-acibadem`. İBB–TÜİK birleşiminde ad değil, tam UAVT kodu kullanılır.

```mermaid
erDiagram
    ILCE ||--o{ MAHALLE : "icerir"
    MAHALLE ||--o| MAHALLE_RISK : "UAVT ile eslesir"
    MAHALLE ||--o{ MAHALLE_SINIRI : "poligonlari"
    MAHALLE ||--o{ TOPLANMA_ALANI : "alanin mahallesi"
    DEMO_DURUM ||--o| HOUSEHOLD_PROFILE : "onaylar"
    DEMO_DURUM ||--o| MAHALLE : "secer"
    DEMO_DURUM ||--o| TOPLANMA_ALANI : "bulusma"
    DEMO_DURUM ||--o{ PLAN_ADIMI : "izler"
    DEMO_DURUM ||--o{ CANTA_KALEMI : "isaretler"
    AFAD_BELGE ||--o{ KAYNAK_PARCA : "sayfa parcalari"
```

*Şekil 2. Mantıksal ilişkiler. Demo durum ve hazırlık kayıtları cihazda tutulur; RAG parçaları sunucu verisidir.*

| Varlık / sözleşme | Başlıca alanlar | Açıklama |
|---|---|---|
| `Coordinate` | latitude, longitude | WGS84 koordinatları |
| `Ilce` | id, ad, pilot, merkez | 39 ilçe; ilçe merkezi yaklaşık |
| `Mahalle` | id, ilceId, ad, uavtKodu, merkez | 961 mahalle; pilot dışında merkez null olabilir |
| `MahalleSiniri` | mahalleId, ad, riskSinifi, halkalar | İlk halka dış sınır, devamı delikler; pilot ile sınırlı |
| `MahalleRisk` | mahalleId, uavtKodu, riskPuani, riskSinifi, gostergeler, nufus, kaynaklar, ibbKaydi, uyari, demo | İBB ham değerleri, TÜİK nüfusu, puan ve kaynak uyarısı |
| `ToplanmaAlani` | id, ad, adres, ilceId, mahalleId, mahalleAd, alanM2, alanM2Kaynagi, konum, konumKaynagi, mesafeM, yuruyusM, yuruyusDk, kaynak, demo | Bilinmeyen alan/m² veya mesafe null; kaynak bilgisi korunur |
| `RotaSonucu` | alanId, yuruyusM, sureDk, cizgi, kullaniciDugumM, kaynak | Yaya ağından hesaplanmış çizgi, mesafe ve tahmini süre |
| `HouseholdProfile` | 14 nullable alan (Bölüm 4.2) | İhtiyaç profili; teşhis, ad, adres, GPS içermez |
| `HaneCikarimSonucu` | profil, eksikAlanlar, uyarilar, sureSn, model | Yapılandırılmış ve kullanıcı tarafından kontrol edilecek çıktı |
| `KaynakParca` | id, belge, kurum, sayfa, url, metin, skor, ekipNotu | Belge parçası; fiziksel PDF sayfası ve kaynak ayrımı |
| `KaynakAramaSonucu` | parcalar, aramaYontemi, yedek | Arama sonucu ve fallback bilgisi |

`Gostergeler` modeli İBB'nin 12 ham sayısal alanını taşır: dört bina hasar sınıfı, can kaybı, ağır yaralı, hastanede tedavi, hafif yaralı, üç boru hasarı göstergesi ve geçici barınma (hane). `IbbKaydi` eski ilçe/mahalle etiketi ile UAVT kodunu; `Kaynak` kurum/veri adı ve yılını taşır. Türetilen puan ve ham değerler birbirinden ayrı alanlardır.

### 3.2. REST API uçları

FastAPI'den otomatik üretilen OpenAPI/Swagger dokümantasyonu: `http://localhost:8000/docs`. Aşağıdaki tablo `backend/main.py` ve `backend/modeller.py` içindeki mevcut 11 uygulama ucuna dayanır.

| Yöntem ve yol | İstek | Başarılı yanıt / davranış |
|---|---|---|
| GET `/` | — | `Saglik`: durum, ilçe/mahalle/risk kaydı sayıları |
| GET `/ilceler` | — | `Ilce[]` |
| GET `/ilceler/{ilceId}/mahalleler` | ilceId | `Mahalle[]` |
| GET `/ilceler/{ilceId}/mahalle-sinirlari` | ilceId | `MahalleSiniri[]`; pilot dışında boş |
| GET `/mahalleler/{mahalleId}` | mahalleId | `Mahalle` |
| GET `/mahalleler/{mahalleId}/risk` | mahalleId | `MahalleRisk`; 11 eşleşmeyen mahallede 404 |
| GET `/mahalleler/{mahalleId}/toplanma-alanlari` | mahalleId; limit (1–20, varsayılan 3) | `ToplanmaAlani[]`; mahalle merkeziyle sıralama |
| POST `/toplanma-alanlari/yakin` | latitude, longitude, limit | `ToplanmaAlani[]`; pilot dışında boş |
| POST `/rota/yuru` | latitude, longitude, alanId | `RotaSonucu` |
| POST `/hane/cikar` | metin (5–1000 karakter) | `HaneCikarimSonucu` |
| POST `/kaynaklar/ara` | soru (3–500 karakter), k (1–10; 4) | `KaynakAramaSonucu` |

Coğrafi POST uçlarında enlem −90…90, boylam −180…180 aralığında doğrulanır. Toplanma GET ucu isteğe bağlı `lat` ve `lon` kabul eder; bunlar birlikte bulunmalıdır. Ancak gerçek kullanıcı GPS konumu URL ve erişim loguna girmesin diye mobilde POST ucu tercih edilir.

**Hedef entegrasyon:** `POST /asistan/sor` (soru, izinli profil bilgisi) → `AsistanCevap`. Mobil sözleşmesinde tanımlıdır, API uygulaması yazılmamıştır. Kişisel plan için ayrı üretim ucu ve tam kaynak gösterimi de gelecekteki tasarım kapsamındadır. Mevcut `AsistanCevap` yalnızca cevap, kurum/başlık kaynakları ve demo bayrağını tanımlar; belge sayfası ve URL'nin eklenmesi gerekecektir.

### 3.3. Hata ve önbellek sözleşmesi

| Durum | Sunucu / istemci davranışı |
|---|---|
| Geçersiz parametre veya pilot dışı rota | HTTP 422, kullanıcıya açıklama |
| İlçe, mahalle, risk, hedef veya rota bulunamadı | HTTP 404; mantıklı olmayan değer üretilmez |
| LLM geçersiz JSON/şema | HTTP 502; manuel hane formu |
| Ollama/yaya ağı/kaynak servisi kullanılamıyor | İlgili uçta 503 veya tasarlanmış geri dönüş |
| Ağ kesintisi | GET için zaman damgalı yerel kayda dönüş; kayıt yoksa açıklayıcı hata |
| Gemini araması erişilemez | BM25 ile arama; cevapta `yedek: true` ve yöntem adı |

Mobil HTTP katmanı normal istekler için 12 saniye, hane çıkarımı için 25 saniye zaman aşımı kullanır. HTTP hata durumu dönen GET'ler eski veriyle gizlenmez; ağ hatalarında önbellek kontrol edilir. POST istekleri genel HTTP önbelleğine yazılmaz. Testler Pydantic ve TypeScript alan adlarının uyumunu kontrol edecek biçimde tasarlanmıştır.

*İzlenebilirlik: `backend/main.py`, `backend/modeller.py`, `backend/tests/test_api.py`, `mobile/src/data/types.ts`, `mobile/src/data/http.ts`.*

## 4. Yapay zekâ tasarımı ve değerlendirme

### 4.1. Hane profili çıkarımında hibrit yaklaşım

İhtiyaçlara ilişkin serbest Türkçe anlatımın doğrudan LLM ile 14 alanlı bir profile çevrilmesi, bilinmeyen alanlara değer uydurma ve kişi sayısını yanlış hesaplama riski taşır. Bu nedenle mevcut varsayılan `hybrid` (v3) yöntemi görevleri ayırır:

- LLM, aile üyelerini, yaş veya yaşam düzeni gibi metinde geçen kanıtları ve ihtiyaçları ara JSON şemasında listeler.
- Deterministik kod, kişi kayıtlarını metindeki destekle karşılaştırır; konuşan kişinin dahil edilmesini, sürekli/ara sıra/başka evde kalma ayrımını ve yaş gruplarını işler.
- Kod nihai alanları türetir. Belirsizlikte null korunur; açık yokluk false olur.
- JSON Schema doğrulaması, eksik alanlar ve tutarlılık uyarıları üretilir.
- Son karar kullanıcıdadır. Profil taslak olarak kontrol ekranına gider; onaylanınca uygulama durumuna alınır.

```mermaid
flowchart TD
    A["Kurgu hane anlatimi (5–1000 karakter)"] --> B["POST /hane/cikar"]
    B --> C["Yerel Ollama / Qwen2.5:3B<br/>ara JSON: kisiler ve ihtiyaclar"]
    C --> D["Metin kaniti / uye temizleme"]
    D --> E["Hibrit kurallar: sayi, yas, ikamet, ihtiyac"]
    E --> F["14 nullable alanli profil"]
    F --> G{"JSON Schema gecerli mi?"}
    G -->|Evet| H["Eksik alanlar ve tutarlilik uyarilari"]
    H --> I["Kullanici kontrolu ve duzeltme"]
    G -->|Hayir| J["Hata: manuel form / tekrar dene"]
    J --> I
    I --> K["Onayli profil / yerel durum"]
    K --> L["Kural tabanli plan ve afet cantasi"]
```

*Şekil 3. Mevcut hane çıkarma ve kullanıcı onayı akışı.*

Ollama varsayılan modeli `qwen2.5:3b`'dir. İstek `/api/chat` üzerinden temperature=0, 4096 bağlam ve 512 çıktı token sınırıyla yapılır; isteklerde model 10 dakika, başlangıç ısıtmasında 30 dakika bellekte tutulmak üzere ayarlanır. Bu ayarlar tekrarlanabilirliği destekler; aynı çıktının her çalışma ortamında garanti edildiği anlamına gelmez. Backend zaman aşımı varsayılan 20 saniyedir. Başlangıçta arka plan ısıtma ilk istek gecikmesini azaltmayı hedefler. Model yanıt vermezse form seçeneği çalışmaya devam eder.

Deneysel `hybrid_v4` yöntemi aynı LLM ara çıktısına evcil hayvan, kat ve özel beslenme için ek metin kanıtı kuralları uygular; `DEPREMHAZIR_HANE_YONTEMI=hybrid_v4` ile denenebilir. Yeni bağımsız setle doğrulanmadan v3'ün yerini almamıştır.

### 4.2. “Tanı değil ihtiyaç” şeması

| Alan | Tip (null dahil) | Anlam / kısıt |
|---|---|---|
| household_size | integer | Sürekli yaşayan kişi sayısı; en az 1 |
| has_infant | boolean | Bebek, 0–2 yaş |
| has_child | boolean | Çocuk, 3–17 yaş |
| has_elderly | boolean | Yaşlı, 65+ |
| has_occasional_members | boolean | Ara sıra evde kalan kişi |
| pregnant | boolean | Hamile birey |
| mobility_impaired | boolean | Hareket desteği gereksinimi |
| sensory_impaired | boolean | İşitme/görme desteği gereksinimi |
| other_special_needs | boolean | Diğer açıkça belirtilen gereksinim |
| takes_medication | boolean | Düzenli veya ara sıra ilaç ihtiyacı |
| power_or_treatment_dependent | boolean | Cihaz/tedavi bağımlılığı |
| special_diet | boolean | Özel beslenme veya gıda alerjisi ihtiyacı |
| pets | array | cat, dog, bird, fish, other |
| floor | integer | −3…60; zemin 0 |

Bütün anahtarlar şemada zorunludur; değerlerin null olması geçerli bir belirsizlik durumudur. Sürekli kişi sayısına ara sıra kalanlar dahil edilmez; yaş ve ihtiyaç alanları sürekli ve ara sıra kalanları kapsar. Sağlık tanısı çıkarılmaz. `null` bilinmiyor, `false` açık yokluk, `true` mevcut anlamındadır; `pets: []` açıkça hayvan yokken, `pets: null` bilgi yokken kullanılır. Özellikle yanlış false, kullanıcının ihtiyacının sorgulanmamasına yol açabileceği için önemli bir hatadır.

Kontrol ekranı bilinmeyen ve bulunan bilgileri kullanıcıya gösterir. Mevcut arayüzde kat ve kişi sayısı gruplu seçeneklerle tutulabildiğinden kesin değerin korunması ve null seçeneklerinin tüm alanlarda sunulması geliştirme gerektirir. Şema ile UI ayrımı sonraki tasarım revizyonunda gözden geçirilmelidir.

### 4.3. Yerel modelin seçilmesi ve veri sınırı

Hane anlatımında sağlıkla ilişkili bilgiler bulunabileceği için çıkarım Google/Gemini gibi dış üretim servisine gönderilmez. Aynı bilgisayardaki Ollama kullanılır ve backend hane metnini diske yazmamak, içeriği loglamamak üzere tasarlanmıştır. Mobilde yalnızca kurgu veri kullanma uyarısı vardır. Bu önlemler gerçek kişisel veriye ilişkin yasal uygunluğun bağımsız olarak teyit edildiği anlamına gelmez.

### 4.4. Hane çıkarımının ölçülmesi

`evaluate.py` aynı beklenen profiller karşısında yöntemleri değerlendirir. Başlıca ölçütler:

- **Dolu alan doğruluğu:** beklenen değeri null olmayan alanların doğru tahmin oranı.
- **Uydurma oranı:** beklenen değeri null olan alanların dolu tahmin oranı (düşük daha iyi). Değerlendiricide geçersiz çıktılar da hataya sayılabilir.
- **Genel alan doğruluğu:** 14 alan üzerinden tüm doğru değerler, null alanlar dahil.
- **Tam doğru profil:** 14 alanın hepsi doğru olan hane oranı.
- **Geçerli çıktı:** JSON/şema kontrolünden geçen çıktı oranı.
- **Gecikme:** model çıkarımının ortalama ve azami süresi.

| Veri seti | Hane | Dolu alan | Null alan | Kullanım |
|---|---:|---:|---:|---|
| Geliştirme (`test_set.jsonl`) | 40 | 165 | 395 | Yöntem geliştirme, kural/prompt değişiklikleri |
| Ayrılmış (`heldout_test_set.jsonl`) | 20 | 121 | 159 | Prompt ve hibrit v3 karşılaştırması |
| Yeni ayrılmış set (#28, taslak PR #29) | 20 | — | — | Bağımsız doğrulama hedefi; AI yardımlı sentetik örnekler, ekip onayı ve ölçüm bekliyor |

**Geliştirme seti sonuç tablosu (40 hane)**

| Yöntem | Dolu doğruluk | Uydurma | Tam doğru | Geçerli | Ortalama süre |
|---|---:|---:|---:|---:|---:|
| Prompt (Qwen2.5:3B) | — | — | — | — | — |
| Hibrit v3 (Qwen2.5:3B) | — | — | — | — | — |
| Hibrit v4 (Qwen2.5:3B) | — | — | — | — | — |

Bu veri seti arşivde mevcuttur; ancak 40 hanelik ölçüm JSON'ları paylaşılmış arşivde yer almamaktadır. Tire, ölçümün bu belge için doğrulanamadığı anlamına gelir; sıfır değildir. Ekipteki özgün sonuçlar eklenmeli veya aynı model/koşullarla ölçüm yeniden alınmalıdır.

**Ayrılmış set sonuç tablosu (20 hane, 12.12.2026)**

| Ölçüt | Prompt | Hibrit v3 | Değişim |
|---|---:|---:|---:|
| Dolu alan doğruluğu | %47,93 | %56,20 | +8,27 yüzde puan |
| Uydurma oranı | %8,18 | %5,66 | −2,52 yüzde puan |
| Genel alan doğruluğu | %72,86 | %77,86 | +5,00 yüzde puan |
| Tam doğru profil | %0 | %15 | +15 yüzde puan |
| JSON geçerliliği | %100 | %100 | 0 yüzde puan |
| Ortalama süre | 3,04 sn | 4,24 sn | +1,20 sn |
| Azami süre | 3,19 sn | 4,94 sn | +1,75 sn |

Hibrit v3, aynı 20 hanede daha yüksek dolu alan doğruluğu ve daha düşük uydurma sağlamıştır; gecikmesi artmıştır. Tam doğru olan yalnızca 3/20 profil olduğundan kullanıcı onayı gereklidir. Genel doğruluk, örneğin tüm alanları null tahmin eden baz yöntemde bile %56,79 olabileceğinden tek başına yeterli değildir. 20 kayıt sınırlı bir örneklemdir; bu sonuç üretim doğruluğu garantisi değildir.

`replay_eval.py` kayıtlı `llm_output` değerleriyle v3 ve v4 post-processing aşamasını yeniden ölçebilir. Önce kayıtlı v3 tahminlerinin güncel kodla aynı olduğunu kontrol eder. Replay, yeni bir model çağrısı veya yeni bağımsız örneklem değildir; süreler özgün çalıştırmadan alınır. V4 için yeni ayrılmış set sonucu henüz doğrulanmadığından tabloda sayı verilmemiştir.

### 4.5. AFAD kaynak araması (RAG)

RAG (Retrieval-Augmented Generation), yanıt üretiminden önce ilgili kaynak metinlerini getirmeyi amaçlar. Mevcut #15 bileşeni yalnızca retrieval aşamasını sağlar. Altı AFAD kaynak dosyası işlenmiş, 356 parça (355 belge parçası ve bir ayrı ekip notu) oluşturulmuştur.

| AFAD kaynağı | Yerel dosya |
|---|---|
| Afet ve Acil Durum Çantası Nasıl Hazırlanmalı? | afad_afet_cantasi.pdf |
| AFAD Uyarıyor: Deprem İçin Önlemlerinizi Alın | afad_deprem_onlemleri.pdf |
| Engelliler İçin Depremde İlk 72 Saat | afad_engelliler_ilk_72_saat.pdf |
| Depreme Karşı Yapısal Olmayan Risklerin Azaltılması | afad_esya_sabitleme.pdf |
| Güvenli Yaşam 1 Eğitimi (proje için seçili sayfalar) | afad_guvenli_yasam_deprem_guncel.pdf |
| Afet ve Acil Durum Toplanma Alanları | afad_toplanma_alanlari.pdf |

Poppler `pdftotext` kullanılarak metin çıkarılır, eski PDF'lerdeki tutarlı Türkçe karakter bozukluğu düzeltilir ve matbaa/tarayıcı artıkları temizlenir. Parçalar 800 karakter hedefi ve 150 karakter örtüşme ile, sayfa sınırı aşılmadan oluşturulur. Engelliler kitapçığının kurtarılamayan 21. sayfası hariç tutulur. Fiziksel PDF sayfası ve kaynak URL'si korunur. Seçilmiş sayfalardan oluşan Güvenli Yaşam PDF'sinin yerel sayfa numarası özgün PDF ile aynı olmayabilir; kaynak sunumunda bu ayrım teyit edilmelidir. 12.12.2026 tarihli ekip notu ayrı parça olarak tutulur, AFAD'a atfedilmez.

Varsayılan arama, `gemini:gemini-embedding-001` ile önceden üretilmiş 768 boyutlu vektör indeksini ve normalize edilmiş sorgu vektörünü nokta çarpımıyla karşılaştırır. Anahtar, indeks, ağ veya hizmet yoksa yerel BM25'e düşer. BM25 Türkçe aksanları normalize eder ve sözcüklerin ilk beş harfini kullanır (k1=1,5; b=0,75). Kullanıcı isteğinde belge vektörleri yeniden üretilmez. Gemini sorgusunda tek deneme ve 10 saniye zaman aşımı uygulanır.

### 4.6. Retrieval sonuçları ve yöntem kararı

14.12.2026 tarihli 30 soruluk testte 25 soru kaynakta var, 5 soru kaynakta yoktur. Belge@1 ilk sırada, belge@4 ilk dört sonuçta beklenen belgenin olup olmadığını; sayfa@4 doğru belgenin doğru sayfasını; MRR@10 ise ilk 10'daki doğru belge sırasının tersinin ortalamasını ölçer.

| Arka uç | Belge@1 | Belge@4 | Sayfa@4 | MRR@10 | Sorgu ort. |
|---|---:|---:|---:|---:|---:|
| BM25 | %64 | %92 (23/25) | %84 (21/25) | 0,759 | <0,01 sn |
| Ollama bge-m3 | %64 | %92 (23/25) | %88 (22/25) | 0,760 | 0,040 sn |
| Ollama nomic-embed-text-v2-moe | %48 | %76 (19/25) | %68 (17/25) | 0,615 | 0,037 sn |
| Ollama nomic-embed-text | %52 | %60 (15/25) | %48 (12/25) | 0,567 | 0,018 sn |
| Gemini embedding-001 | %80 | %100 (25/25) | %100 (25/25) | 0,887 | 0,399 sn |

Ölçümden önce belirlenen seçim kuralı belge@4'ü, eşitlikte sayfa@4'ü esas alır; en fazla bir soru farkta yerel/ücretsiz yöntemi tercih eder. Gemini'nin farkı iki soru olduğundan varsayılan seçilmiştir. 25 pozitif soru küçük bir settir; %100 retrieval, asistanın %100 doğru cevap verdiği anlamına gelmez. Kaynakta yok soruları için skor aralıkları pozitiflerle örtüştüğünden tek benzerlik eşiği seçilmemiştir.

### 4.7. Asistan ve kişisel planın hedef tasarımı

1. Kullanıcı soru sorar veya onaylı yapılandırılmış ihtiyaçlardan genel arama ifadesi oluşturulur.
2. Backend `kaynaklar.ara(soru, k=4)` ile belge parçalarını getirir.
3. Gelecekteki Gemini yanıt üretim katmanı yalnızca izinli, kişisel ayrıntıdan arındırılmış sorgu ile bu parçaları kullanır.
4. Yanıt, destekleyici belge adı, PDF sayfası ve URL ile verilir; kaynak yetersizse bu açıkça belirtilir. Ekip notları ayrı etiketlenir.
5. Kullanıcıya güvenilirlik sınırı gösterilir; kaynak dışı kesin iddia veya bina güvenliği değerlendirmesi üretilmez.

Mevcut asistan ekranı dört anahtar kelime grubuna göre hazır demo yanıtı verir. `/asistan/sor` henüz aktif değildir ve demo atıfları başlık/kurum düzeyindedir. Canlı AI cevabı ve kişisel planın kalite ölçümü tamamlanmamıştır.

Issue #23'te önerilen asistan değerlendirmesinde 30 soruya doğru=2, kısmen doğru=1, yanlış=0, uydurma=−1 puanı verilir. İki bağımsız değerlendirici ve gerektiğinde üçüncü kararı planlanmıştır. Toplam puan aralığı −30…60'tır; kaynakta yok sorusunda doğru belirsizlik ifadesi aranır. Ölçütün ekip onayı ve gerçek asistan cevaplarıyla uygulanması beklenir.

*İzlenebilirlik: `llm/household_profile.schema.json`, `llm/llm_output.schema.json`, `llm/extract.py`, `llm/evaluate.py`, `llm/replay_eval.py`, `llm/results/`, [rag/README.md](../rag/README.md), `rag/results/`, [asistan puanlama ölçütü](asistan_puanlama.md).*

## 5. Göreli deprem risk puanı yöntemi

### 5.1. Veri ve hesaplama

Yöntem v1, İBB 2020 Mw 7,5 gece senaryosunda mahallelerin birbiriyle göreli karşılaştırılmasını hedefler. Tam UAVT eşleşmesi olan 950 mahalle kullanılır. TÜİK 2025 nüfusu N, hasarlı bina sınıfları ve barınma ihtiyacı girdidir.

| Gösterge | Hesap | Birim / yorum |
|---|---|---|
| Can güvenliği | (can kaybı + ağır yaralı) / N × 1000 | 1000 nüfus başına senaryo göstergesi |
| Barınma ihtiyacı | geçici barınma ihtiyacı olan hane / N × 1000 | 1000 nüfus başına hane; kişi değildir |
| Yapı hasarı şiddeti | (çok ağır + ağır hasarlı bina) / (çok ağır + ağır + orta + hafif hasarlı bina) | Hasarlı binalar içindeki ağır hasar payı; toplam bina stoku değil |

Hasarlı bina toplamı sıfır ise üçüncü gösterge 0 olarak alınır. Her gösterge için yüzdelik sıra, eşit değerlerde ortalama sıra ile 0–1 aralığına taşınır. Puan = 100 × (p_can + p_barınma + p_hasarı) / 3. Ağırlıklar uzman paneli olmadan keyfî farklılaştırılmadığı için eşittir. Yüzdelik sıra uç değerlerin ölçeği bozmasını azaltır, ancak farkın mutlak büyüklüğünü korumaz.

Puan iki ondalığa yuvarlanır ve sıralı puanlar beş eşit sayılı dilime ayrılır (190 mahalle/sınıf). Kod sıralama eşitliklerinde ilk sıra yöntemini kullanır; sınırda eşit veya çok yakın puanlar farklı sınıflara düşebilir.

| Sınıf | Etiket | Yorum |
|---:|---|---|
| 1 | Çok düşük | Göreli olarak en az etkilenen beşte bir |
| 2 | Düşük | İkinci dilim |
| 3 | Orta | Üçüncü dilim |
| 4 | Yüksek | Dördüncü dilim |
| 5 | Çok yüksek | Göreli olarak en fazla etkilenen beşte bir |

### 5.2. Örnek: Kadıköy / Acıbadem

Nüfus 28.143; senaryo verisindeki can güvenliği bileşeni 18; geçici barınma 953 hane; ağır/çok ağır hasarlı bina 29, toplam hasarlı bina 509.

| Gösterge | Hesaplanan oran | Yüzdelik |
|---|---:|---:|
| Can güvenliği | 0,6396 | 0,6232 |
| Barınma | 33,8628 | 0,4453 |
| Yapı hasarı | 0,0570 | 0,4305 |

Puan ≈ 49,96; sınıf 3 (Orta). Kaynak: yöntem belgesi ve işlenmiş CSV. Bu, mahalledeki tek bir binanın güvenli ya da güvensiz olduğunu söylemez.

### 5.3. Duyarlılık analizi

| Ana yönteme alternatif | Aynı sınıf | En fazla 1 sınıf fark | Pilot ilçelerde aynı |
|---|---:|---:|---:|
| Can güvenliği ağırlıklı (0,50 / 0,25 / 0,25) | %85 | %100 | %79 |
| Barınma ağırlıklı (0,25 / 0,50 / 0,25) | %89 | %100 | %87 |
| Yapı hasarı ağırlıklı (0,25 / 0,25 / 0,50) | %90 | %100 | %90 |
| Eşit ağırlık, min-max | %79 | %99 | %85 |
| Yapı hasarı olmadan (0,50 / 0,50 / 0) | %81 | %100 | %92 |

Ana yönteme göre değişen seçeneklerde mahallelerin %79–90'ı aynı sınıfta kalmıştır. Spearman ilişkileri can güvenliği/barınma 0,64, can güvenliği/yapı hasarı 0,75, barınma/yapı hasarı 0,79'dur. Bu, göstergelerin ilişkili fakat birbirinin aynısı olmadığını gösterir. Ağırlık/normalizasyon duyarlılığının değerlendirilmesi, bağımsız gerçek afet doğrulamasının yerini tutmaz.

### 5.4. Risk sunumundaki sınırlar

Risk kartı göreli sınıf, puan, ham göstergeler ve kaynak yıllarını gösterir; demo sayıları etiketler. Puan dosyası bulunmazsa puan ve sınıf null olabilir, ancak ham veriler gösterilebilir. Nüfusu 1000'den düşük 136 mahalle için yöntem düşük nüfus uyarısı tanımlar. Veri dönemi farkı, tek senaryo, toplam bina stokunun bulunmaması, 11 mahallede tam eşleşme eksikliği ve sosyal kırılganlık göstergelerinin kullanılmaması temel sınırlılıklardır. 80 puan, 40 puanın iki katı mutlak risk değildir; hiçbir sınıf güvenlik garantisi vermez.

*İzlenebilirlik: [risk yöntemi](risk_yontemi.md), [duyarlılık raporu](../data/processed/risk_duyarlilik.md), `data/scripts/risk_score.py`, `data/processed/mahalle_risk.csv`, `mobile/src/components/RiskCard.tsx`.*

## 6. Toplanma alanları ve yürüme rotaları

### 6.1. Veri kapsamı ve koordinat eksikliği

Belediye listesi Kadıköy ve Maltepe pilot ilçelerindeki alanları içerir. Maltepe listesindeki koordinatlar kısmi, Kadıköy listesi ağırlıklı olarak adres/ad içeriklidir. OSM mahalle poligonları ve adlandırılmış alanlar eksikleri tamamlamak için kullanılır. Kaynaklar canlı afet sonrası durum sağlayıcısı değildir.

**13.12.2026 tarihli işlenmiş koordinat raporu:**

| İlçe | Ham kayıt | Belediye koordinatı | OSM koordinatı | Koordinatsız | m² bilgisi |
|---|---:|---:|---:|---:|---:|
| Maltepe | 198 | 49 | 64 | 85 | 198 |
| Kadıköy | 154 | 0 | 81 | 73 | 74 |
| Toplam | 352 | 49 | 145 | 158 | 272 |

İki tekrar işaretlendiğinden 350 benzersiz alan kaydı vardır. 194/352 kayıt (%55,11) koordinatlıdır; işlenmiş dosyanın koordinatlı benzersiz kayıt sayısı da 194'tür. Üç alan kendi mahallesinin dışında görünür ve denetim gerektirir. 158 koordinatsız kaydın 150'sinde ad benzerliği düşük, 7'sinde uygun adlandırılmış OSM alanı yok, birinde eşleşme belirsizdir.

Arşivdeki `data/manual/toplanma_elle.csv` ayrıca 161 manuel kontrol satırı içerir; 123'ünde koordinat çifti bulunmaktadır ve bunlar mevcut işlenmiş CSV'de koordinatsız kayıtlardır. Bu manuel listenin tamamının işlenmiş çıktı ve rota ölçümüne uygulandığı doğrulanmamıştır. 123 geçerli yeni koordinatın tümü kabul edilirse teorik olarak 317/352 (%90,06) koordinatlı kayıt elde edilebilir; bu bir **öngörü**, güncel ölçüm sonucu değildir. Script yeniden çalıştırılmalı, tekrar ve mahalle kontrolleri yapılmalı, rapor güncellenmelidir.

### 6.2. OSM eşleştirme kuralları

- Belediye kaynak adı ve mahalle kodu korunur; Türkçe karakter, boşluk, noktalama ve yaygın kısaltmalar karşılaştırma için normalize edilir.
- OSM adayları ilgili mahalle poligonu ve 250 m tampon çevresinden seçilir; yalnızca sınıra değen, temsil noktası kapsam dışındaki alanlar kabul edilmez.
- Park/okul/cami gibi alan türleri ve okul kademeleri karşılaştırılır. Farklı tür/uyumsuz kademe reddedilir.
- Ad benzerliği `SequenceMatcher` ile hesaplanır; otomatik kabul eşiği 0,85'tir. Benzer adayların farklı adlarda ve birbirine çok yakın skorlarda olması durumunda (0,05 fark kuralı) tahmin yapılmaz.
- OSM poligonundan temsil noktası ve uygun olduğunda yaklaşık m² oluşturulur. Cami binası poligonunun m²'si açık avlu kapasitesi olarak kullanılmaz.
- Mevcut belediye koordinatları OSM tarafından ezilmez; manuel düzeltmeler ayrı dosyadan uygulanır. Belediye listesinde iki bozuk enlem önceki listeyle doğrulanarak düzeltilmiştir.
- Benzer ad, mahalle/tür, ortak OSM kimliği veya çok yakın konum gibi kurallarla tekrarlar işaretlenir. Tekrar kontrolü olası yanlış gruplamayı önlemek için incelenmelidir.
- Kaynak türü (`belediye`, `osm`, `elle`) ayrı sütunlarda taşınır. Belirsiz koordinat veya m² null bırakılır. API koordinatlı ve tekrarsız kayıtları listeler.

OSM verisi ODbL lisanslıdır; haritada OpenStreetMap katkıcılarına atıf gösterilir. Belediye listelerinin güncelliği ve bir alanın olay anındaki erişilebilirliği için uygulama verisi tek başına yeterli değildir.

### 6.3. Yaya ağı ve sıralama

OSMnx ile Kadıköy/Maltepe mahalle poligonlarının birleşimi, UTM 35N projeksiyonunda 1000 m tamponla genişletilir. Yürüme ağı `network_type="walk"` ile indirilir, WGS84 koordinatlarına dayalı GraphML olarak yerelde kaydedilir. Kullanıcı isteğinde Overpass çağrılmaz.

Backend, mahalle merkezinden veya kullanıcının anlık konumundan Haversine kuş uçuşu mesafesi hesaplar. İlk en az beş aday (limit daha büyükse limit kadar) için yaya ağı varsa Dijkstra ile yol mesafesini bulur. Ağ bağlantısı bulunamayan adaylar sona alınır; yaya ağı yoksa kuş uçuşu sırası ve null yürüme değerleri döner. GPS sorgusu pilot alan poligonları içinde ve 5 km kuş uçuşu mesafe sınırıyla çalışır. Varsayılan çıktı üç alandır.

Başlangıç ve hedef en yakın ağ düğümüne bağlanır. Bağlantı mesafesi 500 m'yi aşarsa rota üretilmez; liste hesaplamasında ağ üzerindeki Dijkstra araması 8 km ile sınırlandırılır. Kapıdan kapıya mesafe = başlangıç bağlantısı + ağ yolu + hedef bağlantısı. Süre tahmini, 75 m/dk (yaklaşık 4,5 km/sa) ile yukarı yuvarlanır. Bu tahmin kişisel hareket kabiliyetini veya afet sonrası koşulları temsil etmez.

### 6.4. Sıralama kararı için ölçüm

39 pilot mahalle merkezi ve her biri için en yakın beş kuş uçuşu aday üzerinde 195 çift ölçülmüştür. Önceden belirlenen karar kuralı, birinci alan en az dört mahallede değişiyor ve bu mahallelerde ortalama fazladan yürüyüş en az 100 m oluyorsa yürüme mesafesine göre sıralamaktır.

| Ölçüt | Kayıtlı sonuç |
|---|---:|
| Kuş uçuşu birincisi ile yürüme birincisi farklı | 7/39 (%18) |
| Farklı mahallelerde ortalama fazla yürüyüş | 131 m |
| En büyük fark | 422 m |
| Yürüme / kuş uçuşu oranı (195 çift) | ortalama 1,78× |
| Rota bulunamayan çift | 0/195 |
| Ölçülen karşılaştırmada yürüme birincisinin ilk 5 dışında olduğu mahalle | 0 |

Karar kuralı sağlandığı için yürüme sıralaması tercih edilmiştir. Bu ölçüm mahalle merkezlerinden yapılmıştır; tüm GPS konumları için ilk beş adayın yeterliliğini ispatlamaz. Yeni manuel alanlar işlendikten sonra ölçüm tekrarlanmalıdır. Önceki rapordaki rota ucu açıklamasının tersine, mevcut `yuruyus.py` kapıdan kapıya tanımını hem liste hem rota için kullanmaktadır.

Yaya ağı arşivde bulunmadığında oluşturulması gerekir. Rota, normal koşullardaki OSM ağından hesaplanır; hasar, kapalı geçit, enkaz, erişilebilirlik ve olay sonrası güvenliği doğrulamaz.

*İzlenebilirlik: [toplanma raporu](../data/processed/toplanma_raporu.md), [rota ölçümü](../data/processed/rota_olcumu.md), `data/scripts/geocode_toplanma.py`, `data/scripts/yuruyus_agi.py`, `data/scripts/rota_olcumu.py`, `backend/yuruyus.py`.*

## 7. Güvenlik, gizlilik ve hata yönetimi

### 7.1. Veri minimizasyonu ve saklama

| Veri | Mevcut işleme/saklama davranışı | Koruma ve sınır |
|---|---|---|
| Demo ad/e-posta | Cihazda AsyncStorage; sadece @example.com kurgu hesap | Gerçek kimlik doğrulama yok; demo şifre saklanmaz |
| Serbest hane anlatımı | API modunda yerel backend → Ollama; uygulama tasarımı ham metni kalıcı saklamaz | Hata türü loglanır, metin loglanmaması hedeflenir; gerçek sağlık/adres verisi girilmemeli |
| Onaylı hane profili | Cihazda `dh-durum:v1`; taslak hariç | Yapılandırılmış ihtiyaç; bu sürümde ek şifreleme uygulanmamış |
| Mahalle ve hazırlık seçimleri | Cihazda; GET veri erişimi ve önbellek | Mahalle yolları dolaylı konum bilgisi içerir |
| Anlık GPS | Kullanıcı izin verince; ekran belleği; POST gövdesi | GPS koordinatı genel önbelleğe yazılmaz; seçilen alan ve mesafe türevleri kalıcı duruma girebilir |
| AFAD arama sorusu | Varsayılan Gemini'ye gönderilir; BM25 yereldir | Ham hane anlatımı veya sağlık ayrıntıları gönderilmemeli; serbest soru kişisel bilgi içerebilir |
| Sunucu bilgileri | GET önbelleği `dh-cache:` altında zaman damgası ile | Son başarılı kayıt; canlılık garantisi yok |

Demo kayıt ekranı gerçek hesap yaratmaz. Giriş için kurgu e-posta ve demo şifre doğrulaması kullanılır. Asenkron durum yüklemesi tamamlanmadan ekran yönlendirmesi yapılmaz. Oturum kapatma cihazdaki kullanıcı verisini ve sunucu önbelleğini silmek üzere tasarlanmıştır. Asenkron saklama/silme yarışları veya hata koşullarında silmenin doğrulanması üretime geçmeden test edilmelidir.

Konum izni açılışta değil, kullanıcı konumuna göre aramayı seçtiğinde istenir. En fazla 60 saniye eski ve 100 m doğruluk koşulunu sağlayan son konum kullanılabilir; yoksa güncel konum (Balanced) istenir ve 15 saniye sonra zaman aşımı gösterilir. Kullanıcı mahalleye göre aramaya dönerse geç gelen konum sonucu kabul edilmez.

### 7.2. Çevrimdışı kullanılabilirlik

Konum, risk, mahalle poligonları ve toplanma alanı GET yanıtları zaman damgalı yerel önbellekte saklanır. Kurulum sonrası ve mahalle değişiminde ön hazırlık, profil sekmesinde elle güncelleme yapılabilir. Hane profili, buluşma seçimi ve kontrol listeleri cihazdan geri yüklenir. İnternet kesintisinde kaydı olan ekran verileri açılabilir; yeni canlı veri, GPS tabanlı sunucu sorgusu, yaya rota hesaplama, uzaktaki AI ve harita taban döşemelerinin çevrimdışı çalışması garanti edilmez.

Kullanıcıya önbellek/tarih bilgisi gösterilmesi tasarlanmıştır. Mevcut önbellek sinyali yalnızca GET davranışına dayanır; tam ağ durumu ölçümü değildir. Ön hazırlık kodu HTTP durum hatalarını veri yok kabul edebildiğinden, kısmi indirme durumunu daha açık göstermek gerekmektedir.

### 7.3. Güvenlik ve sürüm öncesi gereksinimler

| Risk / eksik | Mevcut önlem | Yayından önce önerilen iş |
|---|---|---|
| Sağlıkla ilişkili verinin paylaşılması | Yerel LLM ve demo veri uyarısı; ham metni saklamama tasarımı | Veri akışı ve log denetimi, açık rıza/aydınlatma ve hukuki değerlendirme; dış sorgularda kişisel veri filtresi |
| Yetkisiz API erişimi | Yerel geliştirme ortamı | HTTPS, kimlik/yetki kontrolü, izinli CORS, istek sınırlaması |
| Gizli anahtar sızıntısı | `.env.example`; Gemini anahtarı backend ayarı | Anahtarları istemciye koymama, secret yönetimi ve log taraması |
| Yerel veri sızıntısı | Taslak ve GPS'i saklamama, çıkışta silme | Hassas veri için platform korumalı depolama veya minimizasyon, silme testi |
| Yanlış LLM çıkarımı | Şema, metin kuralları, kullanıcı kontrolü, form | Bağımsız test seti ve kritik yanlış false analizi |
| Kaynak dışı asistan iddiası | Retrieval metadata ve ekip notu ayrımı | Yanıt üretiminde kaynak denetimi, dış girdiye karşı filtreleme ve güvenli belirsizlik mekanizması |
| Yanıltıcı afet bilgisi | Demo etiketi, göreli senaryo uyarısı, kaynaklar, pilot sınırı | Veri tarihi ve değişiklik denetimi; resmi kaynaklara yönlendirme, saha erişim garantisi vermeme |
| Telif/lisans | Kaynak dosyalarında kurum/URL/lisans notu, OSM atfı | 2011 AFAD kitapçıkları ve türetilmiş chunks için yeniden dağıtım iznini kontrol et; TÜİK koşullarını teyit et |

Bu prototipte CORS tüm kökenlere açıktır; yerel HTTP ve demo oturum gerçek üretim güvenliği değildir. KVKK uyumu, veri güvenliği ve kaynak lisansları için bu belge teknik tasarım önerilerini sunar; hukuki uygunluk onayı vermez.

*İzlenebilirlik: `backend/hane.py`, `backend/kaynaklar.py`, `backend/main.py`, `mobile/src/lib/konum.ts` (konum hook'u), `mobile/src/state/AppState.tsx`, `mobile/src/data/http.ts`, [AFAD kaynak notları](../data/afad/KAYNAKLAR.md), [ham veri kaynakları](../data/raw/KAYNAKLAR.md).*

## 8. Kullanıcı arayüzü ve ekran akışı

### 8.1. Gezinme yapısı

Mobil uygulamanın Expo Router dosya tabanlı gezinmesi iki aşamaya ayrılır: demo oturum/ilk kurulum ve beş ana sekme. Kayıtlı durum açılışta okunur. Oturum varsa kurulumun tamamlanma durumuna göre yönlendirme yapılır.

```mermaid
flowchart TD
    A["Acilis / yerel durum yukleme"] --> B{"Demo oturum var mi?"}
    B -->|Hayir| C["Hosgeldin"]
    C --> D["Demo kayit / giris"]
    D --> E["1. Konum: ilce ve mahalle"]
    B -->|Evet| F{"Kurulum tamam mi?"}
    F -->|Hayir| E
    E --> G["2. Hane: metin / manuel form"]
    G -->|Cikarim veya form| H["Hane kontrol ve onay"]
    G -->|Atla| I["3. Ozet"]
    H --> I
    I --> J["Ana sayfa"]
    F -->|Evet| J
    subgraph T["Bes ana sekme"]
       J
       P["Hazirlik"]
       M["Harita"]
       AI["AI Asistan — demo"]
       U["Profil"]
    end
    J <--> P
    J <--> M
    J <--> AI
    J <--> U
    U -->|Konum / hane duzenle| E
    U -->|Cikis ve verileri sil| C
```

*Şekil 4. Mevcut gezinmenin sadeleştirilmiş akışı. İlk kurulum kısmi tamamlandığında konum varsa hane adımından devam edilir; beş sekme karşılıklı erişilebilirdir.*

### 8.2. Ekranların sorumlulukları

| Ekran | İlgili dosya | Temel işlev |
|---|---|---|
| Karşılama | `hosgeldin.tsx` | Demo açıklaması, kayıt/giriş geçişi |
| Giriş/Kayıt | `giris.tsx` | Kurgu kullanıcı doğrulaması, sekmeli form |
| Kurulum 1/3: Konum | `kurulum/konum.tsx` | İlçe/mahalle seçimi; açık adres istemez |
| Kurulum 2/3: Hane | `kurulum/hane.tsx` | Metin girişi, çıkarım, manuel/atla seçenekleri |
| Hane kontrolü | `kurulum/hane-kontrol.tsx` | Bulunan/eksik alanların kontrolü, kullanıcı onayı |
| Kurulum 3/3: Özet | `kurulum/ozet.tsx` | Konum/hane özeti, planı başlatma |
| Ana Sayfa | `(tabs)/ana-sayfa.tsx` | Hazırlık durumu, sıradaki adım, mahalle bilgisi |
| Hazırlık | `(tabs)/hazirlik.tsx` | Sekiz görev ve afet çantası işaretleme |
| Harita | `(tabs)/harita.tsx` | Göreli risk, mahalle sınırları, alanlar, GPS/rota ve buluşma seçimi |
| AI Asistan | `(tabs)/asistan.tsx` | Demo soru-cevap, örnek sorular, kaynak etiketi |
| Profil | `(tabs)/profil.tsx` | Konum/hane düzenleme, buluşma, çevrimdışı kayıt, çıkış |

Ekranlar tema üzerinden ortak renkleri, boşlukları, fontları ve bileşenleri kullanır. Mevcut tema açık arka plan (#F3F5F2), lacivert (#1F3349), yeşil-mavi ana renk (#3A7F78), DM Sans tipografisi ve 4 birimli boşluk ızgarası kullanır. Risk sınıfları yeşilden kırmızıya renklendirilir, sınıf etiketleri metinle de belirtilir. Tasarımın görsel ayrıntısı nihai Figma/uygulama sürümüne göre güncellenecektir.

### 8.3. Ekran görüntüleri — nihai tasarım sonrası eklenecek

Aşağıdaki liste gerçek uygulama ekranlarının yerleştirilmesi için ayrılmıştır. Bu taslakta mockup, Figma görüntüsü veya yapay olarak üretilmiş ekran görüntüsü kullanılmamıştır. Nihai ekranın hangi veri modunda (mock/API) olduğu, görüntü tarihi ve altyazısı belirtilmelidir. Kurgu bilgiler kullanılmalı; gerçek hane metni, hassas sağlık bilgisi ve gerçek kullanıcı GPS'i görüntülenmemelidir.

| Şekil | Ekran / görüntü içeriği | Durum |
|---|---|---|
| 5 | Karşılama | Eklenecek |
| 6 | Demo kayıt ve giriş | Eklenecek |
| 7 | İlçe ve mahalle seçimi | Eklenecek |
| 8 | Hane serbest metin girişi | Eklenecek |
| 9 | Hane kontrolü / manuel form | Eklenecek |
| 10 | İlk kurulum özeti | Eklenecek |
| 11 | Ana Sayfa ve hazırlık ilerlemesi | Eklenecek |
| 12 | Hazırlık görevleri | Eklenecek |
| 13 | Kişiselleştirilmiş afet çantası | Eklenecek |
| 14 | Mahalle risk kartı ve harita | Eklenecek |
| 15 | Toplanma alanları ve buluşma seçimi | Eklenecek |
| 16 | Yaya rotası (GraphML ile API modu) | Eklenecek |
| 17 | AI Asistan (güncel durumda demo) | Eklenecek |
| 18 | Profil ve çevrimdışı kullanım | Eklenecek |

*İzlenebilirlik: `mobile/src/app/`, `mobile/src/components/`, `mobile/src/theme/`, `mobile/src/state/AppState.tsx`.*

## 9. Doğrulama, mevcut durum ve açık işler

### 9.1. Tekrarlanabilirlik ve test stratejisi

Kaynak arşivindeki kayıtlı sonuç dosyaları bu belgeye aktarılmıştır. Yeni bir Ollama/Gemini ölçümü, Expo cihaz testi veya tüm test paketlerinin çalıştırılması bu belge hazırlığında yapılmamıştır.

| Test alanı | Kontrol ve komut |
|---|---|
| Veri eşleşmesi | `python data/scripts/merge_ibb_tuik.py` → 950/8/3; ham değer korunumu |
| Risk | `python data/scripts/risk_score.py --ornek Kadıköy Acıbadem` → puan ve sınıf; duyarlılık raporu |
| Toplanma eşleştirmesi | `python -m pytest -q data/scripts/tests` → tür/kademe, ad benzerliği, koordinat düzeltme, belirsizlik |
| Yaya ağ ölçümü | Yerelde GraphML üretimi sonrası `python data/scripts/rota_olcumu.py` |
| Hane modeli | `cd llm`, `python evaluate.py data/heldout_test_set.jsonl --modes prompt hybrid`; yeni ayrılmış set v4 değerlendirmesi |
| AFAD retrieval | `python -m pytest rag/tests -q`; `python rag/evaluate_retrieval.py --backends bm25`; uygun ortamda Gemini/yerel embedding ölçümleri |
| API | `cd backend`, `python -m pytest -q` → Pydantic/TS alan uyumu, gerçek veri, hata durumları, taklit LLM ve BM25 |
| Mobil | `cd mobile`, `npx tsc --noEmit`; Expo Go ile kurulum, sekme, API, hata, offline ve izin akışları |

### 9.2. Uygulama durum özeti

| İşlev | 19.12.2026 durumu | Doğrulama / açık iş |
|---|---|---|
| İlçe/mahalle, İBB–TÜİK birleşimi | Mevcut | 950 tam UAVT eşleşmesi |
| Göreli risk puanı | Mevcut | v1 yöntemi ve kaydedilmiş duyarlılık |
| Pilot toplanma alanları | Mevcut, kısmi koordinat | Manuel koordinatları işle, kalite raporunu güncelle |
| Yürüme sıralaması / rota | Kod mevcut, ağ dosyasına bağlı | GraphML üretimi; yeni veriyle rota ölçümü |
| Hibrit hane çıkarımı | v3 varsayılan | Ayrılmış 20 hanede ölçüm kayıtlı; v4 bağımsız test bekliyor |
| Kural tabanlı kişisel hazırlık listesi | Mevcut | Ekran ve ihtiyaç kapsama kontrolü |
| AFAD kaynak araması | Mevcut | Beş yöntem ölçülmüş; ek test seti gerekli |
| Kaynaklı canlı asistan | Hedef (#13) | Backend üretim ucu, kaynaklı yanıt ve puanlama |
| AI destekli kişisel plan | Hedef (#14) | RAG entegrasyonu ve güvenli yapılandırılmış girdi |
| Çevrimdışı hazırlık | Mevcut prototip | Kısmi indirme, önbellek tarihi, silme ve cihaz testleri |
| PostgreSQL/PostGIS | Hedef | Veri erişim katmanı geçişi; şema/migration tasarımı |
| Ekran görüntüleri | Bekliyor | Görsel tasarım tamamlanınca gerçek ekranlar |

### 9.3. Issue #27 tamamlanma kontrolü

- [x] Sistem mimarisi, alt sistemler, veri modeli/API, AI, risk, toplanma alanları, gizlilik ve ekran akışı taslağı yazıldı.
- [x] Mevcut ve hedeflenen özellikler ayrı gösterildi; kayıtlı ölçümler ve kaynaklar belirtildi.
- [ ] Öğretim elemanından belge formatı, dili ve teslim tarihi teyit edilecek.
- [ ] Geliştirme setinin özgün ölçüm sonuçları tamamlanacak; yeni v4/heldout2 sonuçları doğrulandıktan sonra eklenecek.
- [ ] Tasarım tamamlandığında Bölüm 8'e gerçek ekran görüntüleri eklenecek.
- [ ] Ekip, RAD ve güncel kod ile taslağı karşılaştırıp okuyacak; düzeltmeler yapılacak.
- [ ] Nihai belge teslim edilecek.

Bu taslak Issue #27'nin “taslak yazıldı” kısmına karşılık gelir; ekip okuması, öğretim elemanı teyidi ve teslim gerçekleşmeden görev tamamlandı sayılmamalıdır.

## 10. Kaynaklar

### Proje içi birincil kaynaklar

Aşağıdaki yollar depo köküne göredir. Belgeler proje verileri ve kayıtlı deneylerin izlenebilirliğini sağlar.

| Kaynak | Kullanım |
|---|---|
| `README.md`, `backend/README.md`, `mobile/README.md` | Proje kapsamı, mimari, çalıştırma |
| `backend/main.py`, `modeller.py`, `veri.py`, `hane.py`, `kaynaklar.py`, `yuruyus.py` (backend/) | API ve sunucu davranışı |
| `mobile/src/data/types.ts`, `repositories.ts`, `http.ts`, `mobile/src/state/AppState.tsx` | Mobil sözleşme, veri/önbellek |
| `data/raw/KAYNAKLAR.md`, `data/raw/VERI_KONTROL_RAPORU.md` | İBB/TÜİK/OSM/belediye veri kaynağı ve kontrol |
| `data/processed/eslesme_raporu.md`, `mahalle_birlesik.csv`, `mahalle_risk.csv` | Eşleşme ve risk verisi |
| `belgeler/risk_yontemi.md`, `data/processed/risk_duyarlilik.md` | Risk hesabı, kaynakça, duyarlılık |
| `data/processed/toplanma_raporu.md`, `toplanma_alanlari.csv`, `rota_olcumu.md`, `data/manual/toplanma_elle.csv` | Koordinat ve rota kayıtları |
| `llm/household_profile.schema.json`, `llm/llm_output.schema.json`, `llm/extract.py`, `evaluate.py`, `replay_eval.py` (llm/) | Hane çıkarımı ve test |
| `llm/results/qwen2.5-3b_prompt_20261212_150315.json`; `qwen2.5-3b_hybrid_20261212_150448.json` | 20 hanelik ayrılmış set ölçümleri |
| `rag/README.md`, `rag/build_chunks.py`, `rag/search.py`, `rag/evaluate_retrieval.py`, `rag/results/` | RAG tasarımı ve 14.12.2026 retrieval deneyleri |
| `data/afad/KAYNAKLAR.md`, `data/asistan_test.xlsx`, `belgeler/asistan_puanlama.md` | AFAD kaynak, asistan seti, önerilen rubrik |
| Issue #27 ve #28/#29 çalışma notları | SDD beklentisi; yeni ayrılmış set geliştirme durumu |

### Dış veri kaynakları (proje kaynak kayıtlarından)

- İstanbul Büyükşehir Belediyesi, [Deprem Senaryosu Analiz Sonuçları](https://data.ibb.gov.tr/dataset/deprem-senaryosu-analiz-sonuclari), 2020; yerel indirme kaydı 29.11.2026.
- Türkiye İstatistik Kurumu, [MEDAS — Belediye, köy ve mahalle nüfusları](https://biruni.tuik.gov.tr/medas/?kn=95&locale=tr), İstanbul, 2025; yerel indirme kaydı 29.11.2026.
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0; mahalle sınırları ve alan kayıtları, 12–13.12.2026.
- Kadıköy ve Maltepe belediye toplanma alanı listeleri; özgün bağlantı/tarih ayrıntıları `data/raw/toplanma_alanlari.xlsx` ve `data/raw/KAYNAKLAR.md`.
- AFAD eğitim ve hazırlık belgeleri; belge bazlı bağlantılar ve tarih `data/afad/KAYNAKLAR.md` (12.12.2026).
- Risk bileşik gösterge yöntemi için OECD/JRC, İBB–KOERI ve ilgili akademik referanslar `belgeler/risk_yontemi.md` kaynakça bölümünde bulunur.

Dış kaynakların erişim koşulları ve güncelliği bu SDD hazırlığı sırasında yeniden doğrulanmamıştır. Belgede kaynak kayıtları ve proje ölçümleri esas alınır.
