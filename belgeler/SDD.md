# DepremHazır İstanbul
## Sistem Tasarım Belgesi (Software Design Document — SDD)

**Doğuş Üniversitesi — Bilgisayar Mühendisliği, COME 491/492**

**Grup:** 37  
**Danışman:** Elif Erçelik  
**Ekip:** Tuba Köten, Fatma Işıl Belek, Rabia Güler, İrem Ceran, Begüm Karakoç  
**Belge sürümü:** 0.2 — Güncellenmiş, ekip incelemesine açık taslak  
**Tarih:** 20 Aralık 2026  
**İlgili görev:** Issue #27 — SDD

### Belgenin amacı ve kapsamı

DepremHazır İstanbul, İstanbul'da yaşayan hanelerin deprem öncesi hazırlıklarını planlamalarına yardımcı olan bir mobil uygulama prototipidir. Sistem mahalleye ilişkin göreli deprem senaryosu göstergelerini sunar, toplanma alanlarını ve mevcutsa yaya rotalarını gösterir, hane ihtiyaçlarını yapılandırılmış bir profile dönüştürür ve hazırlık adımlarını takip eder. API modunda AFAD kaynaklı soru-cevap, kaynaklı kişisel plan ve göreli risk açıklaması da sunulur; canlı hizmetler ilgili yapılandırma ve bağlantıya bağlıdır.

Bu belge Issue #27 kapsamındaki tasarımı, 20.12.2026 tarihinde paylaşılan `DepremHazir-main (1).zip` arşivinin Git revizyonu `d8947f0112cf82c9afff291913478cfc35e763df` ve kayıtlı proje ölçümlerine göre günceller. Önceki v0.1, 19.12.2026 tarihli incelemeyi yansıtır. Üniversitenin paylaşılan `Project Evaluation Rules.docx` belgesindeki Software Design ve Database Design beklentileri doğrultusunda geliştirme yaklaşımı, kullanım durumu, uygulama öncesi ve sonrası sınıf modelleri ile anahtarları gösteren mantıksal ERD eklenmiştir. SDD için ayrı zorunlu şablon/dil/tarih bilgisi belgelerde bulunmamıştır; 2021 tez yazım kılavuzu nihai rapor için İngilizce ister. Nihai RAD ve gerçek tarihsel uygulama öncesi UML dosyaları bu arşivde bulunmadığından kavramsal model ekip teyidine açıktır. Gerçek uygulama ekranları henüz paylaşılmamıştır.

Bu revizyonda kaynak kodu, CSV/JSONL sayımları ve sonuç raporları incelenmiştir; canlı Ollama/Gemini çağrısı, Expo cihaz testi, ağ dosyası üretimi veya tüm test paketlerinin yeni çalıştırması yapılmamıştır.

**Kapsam dışı:** Deprem zamanının veya kesin büyüklüğünün tahmini, tekil bina güvenliği teşhisi, afet sonrası güncel yol güvenliğinin doğrulanması, gerçek acil durum yönetimi, gerçek hesap doğrulama ve sunucuda kişisel profil saklama.

### Sürüm geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| 0.1 | 19.12.2026 | İlk tasarım, önceki arşiv ve kayıtlı ölçümler |
| 0.2 | 20.12.2026 | Güncel 14 API ucu, asistan/plan/risk açıklaması, heldout2, koordinatlar, UML ve anahtarlı ERD; doğrulanmamış işler ayrı listelendi |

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

Sistem istemci–sunucu mimarisini kullanır. Mobil istemci React Native/Expo ile geliştirilir; Python/FastAPI sunucusu ortak JSON sözleşmesi üzerinden coğrafi ve senaryo verilerini, yerel LLM çıkarımını, AFAD kaynak aramasını, kaynaklı asistan/plan yanıtlarını ve göreli risk açıklamasını sağlar. Veri hazırlama ve ölçüm işlemleri, kullanıcı isteği sırasında değil, çevrimdışı hazırlık aşamasında çalıştırılır.

Mobil ekranlar doğrudan veri dosyalarına veya HTTP uçlarına bağlı değildir. Repository katmanı sahte veri (mock) ile gerçek API arasında seçim yapar. Böylece backend bağımsız geliştirilebilir ve ekranların aynı tiplerle çalışması sağlanır. Bu, bir prototip geliştirme kolaylığıdır; sahte veri gerçek afet verisi olarak gösterilmez.

```mermaid
flowchart TB
    subgraph C["Mobil istemci — Expo / React Native"]
      U["Ekranlar ve kullanıcı etkileşimi"]
      S["AppState / yerel hazırlık planı"]
      R["Repository ve HTTP katmanı"]
      L[("AsyncStorage — profil ve GET önbelleği")]
      M["Mock veriler / demo asistan"]
      U <--> S
      U <--> R
      S <--> L
      R <--> M
      R <--> L
    end
    subgraph B["Python / FastAPI — mevcut prototip"]
      A["REST API / Pydantic"]
      V["veri.py — bellek içi veri erişimi"]
      Y["yuruyus.py — Dijkstra"]
      H["hane.py / extract.py — hibrit çıkarım"]
      K["kaynaklar.py / rag/search.py"]
      AS["asistan.py — kapsam ve kaynak kontrolü"]
      PL["kisisel_plan.py — katalog ve yerel eşleme"]
      RE["risk_explain.py — risk açıklaması"]
      A <--> V
      A <--> Y
      A <--> H
      A <--> K
      A <--> AS
      A <--> PL
      A <--> RE
      V --> Y
      V --> PL
      V --> RE
      AS --> K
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
    PL --> Q
    H <-->|"Yerel istek"| O["Ollama / Qwen2.5:3B"]
    K <-->|"Embedding sorgusu"| E["Gemini embedding"]
    K --> BM["BM25 — yerel yedek"]
    AS <-->|"Filtrelenmiş soru ve AFAD parçaları"| GEN["Gemini üretim"]
    PL <-->|"Ortak AFAD öneri seçenekleri"| GEN
    RE <-->|"Mahalle senaryo verisi / özet"| GEN
    F["İBB / TÜİK / belediye / OSM / AFAD hazırlık scriptleri"] --> P
    F --> G
    F --> Q
    V -.-> PG[("Hedef: PostgreSQL / PostGIS")]
```

*Şekil 1.1. Sistem bileşenleri ve veri akışı. Kesikli bağlantı hedef veri katmanını gösterir; PostgreSQL/PostGIS kurulmuş değildir. AI entegrasyonları kodda mevcut, hizmet erişimi yapılandırmaya bağlıdır.*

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
| Yanıt/plan üretimi | Gemini, AFAD RAG ve yerel katalog eşlemesi | Kaynak denetimli asistan; onaylı profile göre kaynaklı plan |
| Risk açıklaması | Gemini, önbellek ve hata durumunda null | Göreli senaryo puanı için sade açıklama; risk hesabını değiştirmez |

### 1.3. Çalışma ve dağıtım modeli

API sürümü 0.1.0'dır ve mobil prototip yerel ağ üzerinden sunucuya bağlanır. Uvicorn açılışında veri yüklenir, yürüme ağı mevcutsa hazırlanır, Ollama arka planda ısıtılır ve AFAD arama kullanılabilirliği kontrol edilir. Bir AI servisi çalışmadığında temel veri uçları hizmet vermeye devam edebilir. Risk açıklaması hata durumunda null dönebilir; ancak risk GET çağrısındaki üretim isteği, 60 saniyelik sunucu zaman aşımı ile 12 saniyelik mobil GET zaman aşımı arasında uyumsuzluk yaratabilir.

Mobilde `EXPO_PUBLIC_DATA_SOURCE=mock|api` ve `EXPO_PUBLIC_API_URL` yapılandırılır. Varsayılan mock'tur. API modunda konum, risk, toplanma, hane çıkarımı ve asistan gerçek uçları kullanır; `API_HAZIR.asistan=true` durumundadır. Onaylı profil ve UAVT kodu varsa Hazırlık sekmesinde `POST /plan` kullanıcı eylemiyle çağrılır. Mock modunda gerçek AI hizmeti kullanılmaz. GPS sorguları sadece ilgili kullanıcı eylemi sırasında yapılır.

Sunucu ve telefon aynı ağda çalıştırılır. Yerel geliştirme HTTP bağlantısı ve açık CORS, üretim ortamı için güvenli dağıtım sayılmaz. PostgreSQL/PostGIS geçişinin hedefi `veri.py` arkasında veri erişimini değiştirmek, mevcut API sözleşmesini korumaktır.

*İzlenebilirlik: [README](../README.md), [backend/README.md](../backend/README.md), [mobile/README.md](../mobile/README.md), `backend/main.py`, `mobile/src/data/repositories.ts`, `mobile/src/state/AppState.tsx`.*

### 1.4. Development Methodology — Geliştirme yaklaşımı

Depodaki issue bazlı ilerleme, mock/API ayrımı, bağımsız veri hazırlama scriptleri, sürümlenen hane çıkarım yöntemleri ve test dosyaları, **iteratif ve artımlı (incremental) prototipleme** yaklaşımıyla uyumludur. Bu yöntem, mobil arayüzün backend ve AI servislerinin tamamlanmasını beklemeden geliştirilebilmesini, veri kalitesinin ölçülmesini ve model yöntemlerinin bağımsız deneylerle karşılaştırılmasını sağlar. Resmî Scrum rolleri, sprint tarihleri veya toplantı tutanakları bu SDD incelemesinde doğrulanmadığından Scrum uygulandığı iddia edilmez.

1. Gereksinimlerin ve kapsamın belirlenmesi (RAD ve danışman geri bildirimi).
2. Veri kaynaklarının doğrulanması ve ilk sistem/API tasarımı.
3. Mock mobil prototip ile bağımsız backend ve alt sistem geliştirme.
4. Issue bazlı entegrasyon: veri/risk, alanlar/rota, hane çıkarımı, kaynak arama, asistan, kişisel plan ve risk açıklaması.
5. Ölçüm ve karşılaştırma: ayrılmış hane testleri, retrieval ölçümü, iki değerlendiricili asistan analizi ve örnek plan/risk kontrolleri.
6. Entegrasyon doğrulaması, ekip code review ve final belge revizyonu.

Bu sıranın mantıksal özeti güncel arşivden yeniden kurulmuştur; proje takvimindeki gerçek tarih ve sorumluluklar Gantt/issue/meeting kayıtları ile teyit edilmelidir.

## 2. Alt sistemlerin tasarımı

| Alt sistem | Girdi | İşlem ve çıktı | Kod / durum |
|---|---|---|---|
| Veri hazırlama | İBB 2020, TÜİK 2025, belediye listeleri, OSM, AFAD | Kaynakları koruyarak temizleme, eşleştirme, türetilmiş CSV/GeoJSON, PDF parçaları | `data/scripts/`, `rag/build_chunks.py`; mevcut |
| Göreli risk | UAVT ile eşleşen senaryo ve nüfus | Üç oranın yüzdelik sırası, eşit ağırlıklı puan ve sınıf | `risk_score.py`, `veri.py`, `RiskCard.tsx`; mevcut |
| Toplanma alanı | Belediye listesi, OSM alanları, poligon, manuel koordinat | Ad/tür/konum eşleştirme, kalite raporu, benzersiz koordinatlı alanlar | `geocode_toplanma.py`; mevcut; 19.12.2026 manuel koordinatlar işlendi |
| Rota | Mahalle merkezi/GPS, hedef, yaya ağı | Yakın adaylar, ağ mesafesi, rota çizgisi, dakika | `yuruyus.py`, `main.py`; GraphML varsa çalışır |
| Hane profili | Türkçe serbest metin veya manuel form | Yerel LLM ara çıktısı → kurallar → şema denetimi → kullanıcı onayı | `llm/extract.py`, `backend/hane.py`, hane ekranları; mevcut |
| Hazırlık planı | Onaylı profil, kontrol listesi, buluşma noktası | Sekiz görev, kişiselleşen çanta, ilerleme | `mobile/src/lib/plan.ts`; mevcut kural tabanlı |
| AFAD araması | Soru veya yapılandırılmış arama ifadesi | En ilgili parçalar ve belge/sayfa/URL, yedek bilgisi | `rag/search.py`, `backend/kaynaklar.py`; mevcut |
| Kaynaklı asistan | Soru, isteğe bağlı yapılandırılmış ihtiyaçlar, kaynak parçaları | Kapsam kontrolü, filtrelenmiş sorgu, kaynaklı yanıt | #13; `backend/asistan.py`, `llm/asistan_gemini.py`; API ve mobil bağlantı mevcut |
| AI destekli kişisel plan | Onaylı profil ve UAVT kodu | Dört kaynaklı bölüm; risk sınıfına göre sıralama; yerel alternatif | #14; `llm/kisisel_plan.py`, `KisiselPlanKartlari.tsx`; mevcut |
| AI risk açıklaması | Mahalle risk verisi ve ilçe ortalaması | Göreli senaryo açıklaması ve sınırlılık uyarısı | #24; `llm/risk_explain.py`, `RiskCard.tsx`; mevcut |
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

#14 ile kişisel plan API modunda uygulanmıştır. Kullanıcı onaylı profili ve UAVT kodu sunucuya gönderir. Sunucu AFAD parçalarına dayalı genel öneri kataloğunu değerlendirir, hane ihtiyaçlarıyla yerel olarak eşler; risk sınıfı yüksekse ev içi güvenlik bölümü önce gelir. Dört bölüm ve her madde için kaynak bilgisi gösterilir. Kaynaklı plan, sekiz görevin ve çanta işaretleme takibinin yerine geçmez; plan yüklenemezse yerel takip kullanılabilir.

*İzlenebilirlik: [veri kontrol raporu](../data/raw/VERI_KONTROL_RAPORU.md), [eşleşme raporu](../data/processed/eslesme_raporu.md), `mobile/src/lib/plan.ts`.*

### 2.3. UML Use Case Diagram

Aşağıdaki kullanım durumu modeli güncel mobil özellikler ve dış servis sınırları üzerinden hazırlanmıştır. Oval düğümler kullanım durumlarını, sistem kutusu DepremHazır İstanbul sınırını ve dış düğümler aktörleri gösterir. Kaynak sağlayıcılar çevrimdışı veri hazırlamada kullanılır; gerçek zamanlı afet yönetim sistemleri değildir.

```mermaid
flowchart LR
    User["«actor» Kullanıcı"]
    Device["«actor» Cihaz konum servisi"]
    Ollama["«actor» Ollama"]
    Gemini["«actor» Gemini"]
    subgraph SYS["DepremHazır İstanbul"]
      U1(["Demo oturum aç / kayıt"])
      U2(["İlçe ve mahalle seç"])
      U3(["Hane profilini oluştur / onayla"])
      U4(["Yerel LLM ile hane çıkar"])
      U5(["Hazırlık görevleri ve afet çantasını takip et"])
      U6(["Kaynaklı kişisel plan oluştur"])
      U7(["Mahalle riskini ve açıklamasını görüntüle"])
      U8(["Toplanma alanlarını görüntüle"])
      U9(["Anlık konumu kullan"])
      U10(["Yürüme rotası hesapla"])
      U11(["Buluşma alanı seç"])
      U12(["AFAD kaynaklı soru sor"])
      U13(["Çevrimdışı veriyi güncelle"])
      U14(["Profil düzenle / çıkış"])
      U4 -.->|"«extend»"| U3
      U9 -.->|"«extend»"| U8
      U10 -.->|"«include»"| U9
      U6 -.->|"onaylı profil önkoşulu"| U3
    end
    User --- U1
    User --- U2
    User --- U3
    User --- U5
    User --- U6
    User --- U7
    User --- U8
    User --- U10
    User --- U11
    User --- U12
    User --- U13
    User --- U14
    Device --- U9
    Ollama --- U4
    Gemini --- U6
    Gemini --- U7
    Gemini --- U12
```

*Şekil 2.1. UML kullanım durumu görünümü (Mermaid gösterimi). Hane çıkarımı isteğe bağlıdır; kişisel plan onaylı profil gerektirir, GPS ve rota yalnız desteklenen koşullarda kullanılabilir.*

### 2.4. UML Class Diagram — Before Implementation (kavramsal tasarım)

Bu model uygulama öncesi kavramları ve sorumlulukları ayrıştırır. Tarihsel olarak uygulamadan önce oluşturulmuş özgün diyagram bulunmadığından **RAD ile teyit edilmesi gereken geriye dönük kavramsal taslak** olarak sunulur; gerçek tarihli tasarım kaydı olduğu iddia edilmez. Veri tabanı ve gerçek kullanıcı hesabı uygulandığı varsayılmaz.

```mermaid
classDiagram
    class Resident {
      +selectNeighbourhood()
      +approveHousehold()
      +chooseMeetingArea()
    }
    class Household {
      +needsProfile
      +confirmNeeds()
    }
    class District {
      +name
    }
    class Neighbourhood {
      +name
      +uavtCode
    }
    class ScenarioAssessment {
      +relativeScore
      +riskClass
      +calculate()
    }
    class AssemblyArea {
      +name
      +coordinates
    }
    class WalkingRoute {
      +distance
      +estimatedDuration
    }
    class PreparationPlan {
      +generate()
      +trackProgress()
    }
    class PreparationTask {
      +title
      +completed
    }
    class KnowledgeDocument {
      +title
      +source
    }
    class PreparednessAssistant {
      +answerQuestion()
    }
    Resident "1" --> "0..1" Household : confirms
    Resident "1" --> "0..1" Neighbourhood : selects
    District "1" --> "0..*" Neighbourhood : contains
    Neighbourhood "1" --> "0..1" ScenarioAssessment : assessment
    Neighbourhood "1" --> "0..*" AssemblyArea : contains
    Resident --> AssemblyArea : selects meeting place
    WalkingRoute --> AssemblyArea : destination
    Household --> PreparationPlan : personalizes
    PreparationPlan "1" *-- "1..*" PreparationTask
    PreparednessAssistant --> KnowledgeDocument : uses
    PreparationPlan --> KnowledgeDocument : grounded in
    Resident --> PreparednessAssistant : asks
```

*Şekil 2.2. Uygulama öncesi için önerilen kavramsal sınıf modeli; sınıf adları tasarım soyutlamalarıdır, kodda birebir sınıflar oldukları ileri sürülmez.*

### 2.5. UML Class Diagram — After Implementation (kod temelli model)

Python/Pydantic sınıfları ile TypeScript tipleri ve arayüzleri aşağıda gösterilir. Mobil bileşen ve sunucu modülleri fonksiyon ağırlıklıdır; bunlar yanlışlıkla gerçek nesne yönelimli servis sınıfları gibi gösterilmemiş, «module»/«interface» olarak anotasyonlanmıştır. Ayrıntılı alan sözleşmeleri Bölüm 3 ve 4'tedir.

```mermaid
classDiagram
    class Veri {
      +ilceler: list~Ilce~
      +mahalleler: dict
      +riskler: dict
      +sinirlar: dict
      +toplanma: list~ToplanmaAlani~
    }
    class Ilce {
      +id: str
      +ad: str
      +pilot: bool
      +merkez: Coordinate
    }
    class Mahalle {
      +id: str
      +ilceId: str
      +uavtKodu: str
    }
    class MahalleRisk {
      +mahalleId: str
      +riskPuani: float
      +riskSinifi: int
      +aciklama: str
      +gostergeler: Gostergeler
    }
    class ToplanmaAlani {
      +id: str
      +mahalleId: str
      +konum: Coordinate
      +yuruyusM: int
    }
    class RotaSonucu {
      +alanId: str
      +yuruyusM: int
      +sureDk: int
      +cizgi: list~Coordinate~
    }
    class HouseholdProfile {
      +household_size: int
      +has_infant: bool
      +pets: list
      +floor: int
    }
    class HaneCikarimSonucu {
      +profil: HouseholdProfile
      +eksikAlanlar: list
      +uyarilar: list
    }
    class AsistanIstek {
      +soru: str
      +profil: HouseholdProfile
    }
    class AsistanCevap {
      +cevap: str
      +kaynaklar: list~AsistanKaynak~
      +kaynaktaVar: bool
    }
    class AsistanKaynak {
      +id: str
      +baslik: str
      +sayfa: int
      +url: str
    }
    class PlanProfili {
      +household_size: int
      +floor: int
    }
    class PlanIstek {
      +profil: PlanProfili
      +uavtKodu: str
      +onaylandi: bool
    }
    class PlanSonucu {
      +bolumler: list~PlanBolumu~
      +riskSinifi: int
      +yontem: str
    }
    class PlanBolumu {
      +baslik: str
      +maddeler: list~PlanMaddesi~
    }
    class PlanMaddesi {
      +metin: str
      +kaynakId: str
      +belge: str
      +sayfa: int
    }
    Veri o-- Ilce
    Veri o-- Mahalle
    Veri o-- MahalleRisk
    Veri o-- ToplanmaAlani
    Ilce "1" --> "0..*" Mahalle : ilceId
    Mahalle "1" --> "0..1" MahalleRisk : mahalleId
    Mahalle "1" --> "0..*" ToplanmaAlani : mahalleId
    RotaSonucu --> ToplanmaAlani : alanId
    HaneCikarimSonucu --> HouseholdProfile : profil
    AsistanIstek --> HouseholdProfile : optional
    AsistanCevap "1" *-- "0..*" AsistanKaynak
    HouseholdProfile <|-- PlanProfili
    PlanIstek --> PlanProfili
    PlanSonucu "1" *-- "4" PlanBolumu
    PlanBolumu "1" *-- "1..*" PlanMaddesi
```

*Şekil 2.3. Uygulama sonrası sunucu sınıf modeli; seçilmiş alanlar gösterilir. Null olabilen alanlar için Bölüm 3 ve 4 geçerlidir. Kaynak: `backend/modeller.py`, `backend/veri.py`.*

```mermaid
classDiagram
    class AsistanRepository {
      <<interface>>
      +sor(soru, profil) Promise~AsistanCevap~
    }
    class HaneRepository {
      <<interface>>
      +cikar(metin) Promise~HaneCikarimSonucu~
    }
    class AppState {
      <<module>>
      +useApp()
    }
    class HaneEkrani {
      <<component>>
      +cikar()
    }
    class AsistanEkrani {
      <<component>>
    }
    class RiskRepository {
      <<interface>>
      +mahalleRiski(mahalle) Promise~MahalleRisk~
    }
    class HaritaEkrani {
      <<component>>
    }
    class MahalleRisk {
      <<model>>
      +aciklama: str
      +riskPuani: float
    }
    class KisiselPlanKartlari {
      <<component>>
      +getir()
    }
    class RiskCard {
      <<component>>
    }
    class http {
      <<module>>
      +get(path)
      +post(path, body, timeoutMs)
      +getWithOfflineCache(path)
    }
    class backend_main {
      <<module>>
      +asistan_sor(istek)
      +kisisel_plan_uret(istek)
      +mahalle_riski(mahalleId)
      +hane_cikar(istek)
      +yuru_rotasi(istek)
    }
    class asistan {
      <<module>>
      +sor(istek)
      +kontrol(sonuc, parcalar, sorgu)
    }
    class kisisel_plan {
      <<module>>
      +olustur(profil, risk)
    }
    class hane {
      <<module>>
      +cikar(metin)
    }
    class risk_explain {
      <<module>>
      +risk_explain(risk, ilce_ortalamasi)
    }
    HaneEkrani ..> HaneRepository
    HaneEkrani ..> AppState : stores draft
    AsistanEkrani ..> AsistanRepository
    HaritaEkrani ..> RiskRepository
    RiskRepository ..> http : API implementation
    HaritaEkrani ..> RiskCard : renders risk
    AsistanRepository ..> http : API implementation
    HaneRepository ..> http : API implementation
    KisiselPlanKartlari ..> http : via planGetir
    http ..> backend_main : JSON REST
    backend_main ..> asistan
    backend_main ..> hane
    backend_main ..> kisisel_plan
    backend_main ..> risk_explain
    RiskRepository ..> MahalleRisk : returns
    RiskCard ..> MahalleRisk : reads
```

*Şekil 2.4. Uygulama sonrası mobil arayüzler ve modüler servis bağımlılıkları. RiskCard sunucuyu doğrudan çağırmaz; API/repository sonucu içindeki açıklamayı gösterir.*

## 3. Veri modeli ve API sözleşmesi

### 3.1. Mantıksal veri modeli

Mevcutta coğrafi veriler ve senaryo çıktıları dosyalardan belleğe alınır; aşağıdaki ilişkiler fiziksel PostgreSQL tabloları değildir. İstemci ve sunucu aynı JSON alan adlarını kullanır. `id` alanları Türkçe karakterleri sadeleştirilmiş sabit kimliklerdir; örneğin `kadikoy-acibadem`. İBB–TÜİK birleşiminde ad değil, tam UAVT kodu kullanılır.

```mermaid
erDiagram
    ILCE ||--o{ MAHALLE : contains
    MAHALLE ||--o| MAHALLE_RISK : has
    MAHALLE ||--o{ MAHALLE_SINIRI : defines
    MAHALLE ||--o{ TOPLANMA_ALANI : contains
    DEMO_DURUM ||--o| HOUSEHOLD_PROFILE : approves
    MAHALLE o|--o{ DEMO_DURUM : selected
    TOPLANMA_ALANI o|--o{ DEMO_DURUM : meeting
    DEMO_DURUM ||--o{ PLAN_ADIMI : tracks
    DEMO_DURUM ||--o{ CANTA_KALEMI : checks
    KAYNAK_BELGE ||--o{ KAYNAK_PARCA : contains
    ILCE {
      string id PK
      string ad
      boolean pilot
    }
    MAHALLE {
      string id PK
      string ilceId FK
      string uavtKodu UK
      string ad
    }
    MAHALLE_RISK {
      string mahalleId PK,FK
      string uavtKodu
      float riskPuani
      int riskSinifi
      int nufus
    }
    MAHALLE_SINIRI {
      string sinirId PK
      string mahalleId FK
      geometry halkalar
    }
    TOPLANMA_ALANI {
      string id PK
      string mahalleId FK
      string ilceId FK
      string ad
      float latitude
      float longitude
      int alanM2
    }
    DEMO_DURUM {
      string durumId PK
      string mahalleId FK
      string bulusmaAlanId FK
    }
    HOUSEHOLD_PROFILE {
      string durumId PK,FK
      int household_size
      boolean has_infant
      int floor
    }
    PLAN_ADIMI {
      string durumId PK,FK
      string adimId PK
      boolean tamam
    }
    CANTA_KALEMI {
      string durumId PK,FK
      string kalemId PK
      boolean isaretli
    }
    KAYNAK_BELGE {
      string belgeId PK
      string baslik
      string kurum
      string url
    }
    KAYNAK_PARCA {
      string id PK
      string belgeId FK
      int sayfa
      string metin
      boolean ekipNotu
    }
    ILCE ||--o{ TOPLANMA_ALANI : district
```

*Şekil 3.1. Mantıksal ilişkiler ve önerilen anahtarlar (PK: birincil anahtar, FK: yabancı anahtar, UK: benzersiz eşleştirme anahtarı).* Bu bir fiziksel PostgreSQL/PostGIS şeması veya migration değildir. Mevcut `id`, `ilceId`, `mahalleId`, UAVT ve parça kimlikleri kaynak sözleşmelerinden alınmıştır. `sinirId`, `durumId`, `belgeId` ve bileşik anahtarlar ilişkisel gösterim için önerilmiş tasarım anahtarlarıdır; şu an PostgreSQL tablosu olarak bulunmazlar. Demo durumu ve hazırlık kayıtları cihazda; AFAD parçaları sunucuda tutulur. İsteğe bağlı ilişkiler için null kabul edilir. `TOPLANMA_ALANI.ilceId` ile bağlı mahallenin ilçe kimliği birlikte doğrulanmalıdır. `MAHALLE.uavtKodu` tam eşleşme için benzersizdir, API sözleşmesinde null olabilmektedir. `KAYNAK_PARCA` altındaki ayrı ekip notu AFAD belgesi değildir; belge ilişkisi mantıksal katalogda ayrı kaynak olarak etiketlenir. RotaSonucu, AsistanCevap, PlanSonucu ve bunların alt öğeleri geçici API çıktılarıdır; bunlara kalıcı fiziksel FK/PK atandığı iddia edilmez.

| Varlık / sözleşme | Başlıca alanlar | Açıklama |
|---|---|---|
| `Coordinate` | latitude, longitude | WGS84 koordinatları |
| `Ilce` | id, ad, pilot, merkez | 39 ilçe; ilçe merkezi yaklaşık |
| `Mahalle` | id, ilceId, ad, uavtKodu, merkez | 961 mahalle; pilot dışında merkez null olabilir |
| `MahalleSiniri` | mahalleId, ad, riskSinifi, halkalar | İlk halka dış sınır, devamı delikler; pilot ile sınırlı |
| `MahalleRisk` | mahalleId, uavtKodu, riskPuani, riskSinifi, gostergeler, nufus, kaynaklar, ibbKaydi, uyari, demo, aciklama | İBB ham değerleri, TÜİK nüfusu, puan ve kaynak uyarısı |
| `ToplanmaAlani` | id, ad, adres, ilceId, mahalleId, mahalleAd, alanM2, alanM2Kaynagi, konum, konumKaynagi, mesafeM, yuruyusM, yuruyusDk, kaynak, demo | Bilinmeyen alan/m² veya mesafe null; kaynak bilgisi korunur |
| `RotaSonucu` | alanId, yuruyusM, sureDk, cizgi, kullaniciDugumM, kaynak | Yaya ağından hesaplanmış çizgi, mesafe ve tahmini süre |
| `HouseholdProfile` | 14 nullable alan (Bölüm 4.2) | İhtiyaç profili; teşhis, ad, adres, GPS içermez |
| `HaneCikarimSonucu` | profil, eksikAlanlar, uyarilar, sureSn, model | Yapılandırılmış ve kullanıcı tarafından kontrol edilecek çıktı |
| `KaynakParca` | id, belge, kurum, sayfa, url, metin, skor, ekipNotu | Belge parçası; fiziksel PDF sayfası ve kaynak ayrımı |
| `KaynakAramaSonucu` | parcalar, aramaYontemi, yedek | Arama sonucu ve fallback bilgisi |
| `AsistanIstek` | soru, profil (opsiyonel) | Ham soru sunucuda konu filtresinden geçer |
| `AsistanCevap` | cevap, kaynaklar, kaynaktaVar, demo, aramaYontemi | Gerçek API yanıtı; kaynak yoksa açık uyarı |
| `AsistanKaynak` | id, baslik, kurum, sayfa, url | AFAD atıf bilgisi |
| `PlanIstek` | profil, uavtKodu, onaylandi | Strict PlanProfili, kullanıcı onayı ve UAVT |
| `PlanSonucu` | bolumler, riskSinifi, yontem | Dört bölüm; gemini / karma / yerel |
| `PlanBolumu` / `PlanMaddesi` | baslik, maddeler / metin, kaynakId, belge, sayfa | Kaynaklı öneri maddeleri; en az bir madde/bölüm |

`Gostergeler` modeli İBB'nin 12 ham sayısal alanını taşır: dört bina hasar sınıfı, can kaybı, ağır yaralı, hastanede tedavi, hafif yaralı, üç boru hasarı göstergesi ve geçici barınma (hane). `IbbKaydi` eski ilçe/mahalle etiketi ile UAVT kodunu; `Kaynak` kurum/veri adı ve yılını taşır. Türetilen puan ve ham değerler birbirinden ayrı alanlardır.

### 3.2. REST API uçları

FastAPI'den otomatik üretilen OpenAPI/Swagger dokümantasyonu: `http://localhost:8000/docs`. Aşağıdaki tablo `backend/main.py` ve `backend/modeller.py` içindeki mevcut 14 uygulama ucuna dayanır.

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
| POST `/asistan/sor` | soru (1–500 karakter), profil (opsiyonel) | `AsistanCevap`; kaynak ve sayfa bilgisi |
| POST `/plan` | profil, uavtKodu, onaylandi | `PlanSonucu`; onay yoksa 422, mahalle yoksa 404, kaynak hatasında 503 |
| GET `/mahalleler/{mahalleId}/risk/aciklama` | mahalleId | `{"aciklama": string|null}`; risk kaydı yoksa 404 |

Coğrafi POST uçlarında enlem −90…90, boylam −180…180 aralığında doğrulanır. Toplanma GET ucu isteğe bağlı `lat` ve `lon` kabul eder; bunlar birlikte bulunmalıdır. Ancak gerçek kullanıcı GPS konumu URL ve erişim loguna girmesin diye mobilde POST ucu tercih edilir.

**AI entegrasyonları:** Asistan, kişisel plan ve risk açıklaması sunucuda uygulanmıştır. `GET /mahalleler/{mahalleId}/risk` ayrıca `aciklama` alanını doldurur. Açıklama üretilemezse null döner; sayısal risk hesabı değişmez. Asistan ve kişisel plan POST çağrıları genel GET önbelleğinde tutulmaz.

### 3.3. Hata ve önbellek sözleşmesi

| Durum | Sunucu / istemci davranışı |
|---|---|
| Geçersiz parametre veya pilot dışı rota | HTTP 422, kullanıcıya açıklama |
| İlçe, mahalle, risk, hedef veya rota bulunamadı | HTTP 404; mantıklı olmayan değer üretilmez |
| LLM geçersiz JSON/şema | HTTP 502; manuel hane formu |
| Ollama/yaya ağı/kaynak servisi kullanılamıyor | İlgili uçta 503 veya tasarlanmış geri dönüş |
| Ağ kesintisi | GET için zaman damgalı yerel kayda dönüş; kayıt yoksa açıklayıcı hata |
| Gemini araması erişilemez | BM25 ile arama; cevapta `yedek: true` ve yöntem adı |

Mobil HTTP katmanı normal istekler için 12 saniye, hane çıkarımı için 25 saniye, asistan için 65 saniye, kişisel plan için 16 saniye zaman aşımı kullanır. Risk açıklaması sunucuda 60 saniyeye kadar bekleyebilir; asenkron ayrıştırma veya daha kısa sunucu sınırı önerilir. HTTP hata durumu dönen GET'ler eski veriyle gizlenmez; ağ hatalarında önbellek kontrol edilir. POST istekleri genel HTTP önbelleğine yazılmaz. Testler Pydantic ve TypeScript alan adlarının uyumunu kontrol edecek biçimde tasarlanmıştır.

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

*Şekil 4.1. Mevcut hane çıkarma ve kullanıcı onayı akışı.*

Ollama varsayılan modeli `qwen2.5:3b`'dir. İstek `/api/chat` üzerinden temperature=0, 4096 bağlam ve 512 çıktı token sınırıyla yapılır; isteklerde model 10 dakika, başlangıç ısıtmasında 30 dakika bellekte tutulmak üzere ayarlanır. Bu ayarlar tekrarlanabilirliği destekler; aynı çıktının her çalışma ortamında garanti edildiği anlamına gelmez. Backend zaman aşımı varsayılan 20 saniyedir. Başlangıçta arka plan ısıtma ilk istek gecikmesini azaltmayı hedefler. Model yanıt vermezse form seçeneği çalışmaya devam eder.

Deneysel `hybrid_v4` yöntemi aynı LLM ara çıktısına evcil hayvan, kat ve özel beslenme için ek metin kanıtı kuralları uygular; `DEPREMHAZIR_HANE_YONTEM=hybrid_v4` ile seçilebilir. 20.12.2026 ikinci ayrılmış set raporunda v4 daha iyi sonuç vermiştir; buna rağmen bu arşivde `backend/hane.py` varsayılanı hâlâ `hybrid` (v3) olduğundan v4 üretimde varsayılan kabul edilmez.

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
| İkinci ayrılmış set (`heldout2_test_set.jsonl`, #28) | 20 | 92 | 188 | V4 bağımsız doğrulaması; Begüm tarafından AI yardımıyla hazırlanmış sentetik örnekler |

**Geliştirme seti sonuç tablosu (40 hane)**

| Yöntem | Dolu doğruluk | Uydurma | Tam doğru | Geçerli | Ortalama süre |
|---|---:|---:|---:|---:|---:|
| Prompt (Qwen2.5:3B) | — | — | — | — | — |
| Hibrit v3 (Qwen2.5:3B) | %79,4 | %2,5 | — | — | — |
| Hibrit v4 (Qwen2.5:3B) | — | — | — | — | — |

40 hanelik setin v3 dolu doğruluk ve uydurma oranı `belgeler/hane_profili_sonuclari.md` özet raporundan alınmıştır. Özgün ölçüm JSON'ları arşivde yoktur; diğer değerler doğrulanamadığı için tire ile gösterilir (sıfır değildir). Geliştirme seti yöntemi ayarlamada kullanıldığı için bağımsız test değildir.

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

`replay_eval.py` kayıtlı `llm_output` değerleriyle v3 ve v4 post-processing aşamasını yeniden ölçebilir. Önce kayıtlı v3 tahminlerinin güncel kodla aynı olduğunu kontrol eder. Replay, yeni bir model çağrısı veya yeni bağımsız örneklem değildir; süreler özgün çalıştırmadan alınır. Yeni bağımsız set için 20.12.2026 tarihli kayıtlı sonuç raporu aşağıdadır.

**İkinci ayrılmış set (20 hane, 92 dolu ve 188 null alan)**

| Yöntem | Geçerli JSON | Dolu alan doğruluğu | Uydurma oranı | Tam doğru profil | Ort. süre |
|---|---:|---:|---:|---:|---:|
| Prompt | %100 | %48,9 (45/92) | %6,4 (12/188) | %10 | 2,94 sn |
| Hybrid v3 | %100 | %65,2 (60/92) | %5,3 (10/188) | %15 | 4,51 sn |
| **Hybrid v4** | **%100** | **%70,7 (65/92)** | **%4,8 (9/188)** | **%25** | 4,49 sn |

- v4, aynı sette v3'ten 5 dolu alan daha fazla doğru çıkarmıştır (+5,5 yüzde puan); uydurma 10'dan 9'a düşmüştür. Tam doğru profil 3/20'den 5/20'ye çıkmıştır.
- Genel alan doğruluğu v4 için %87,1; tüm alanlara null veren baz yöntem için %67,1'dir.
- Rapor, v4 kodunun set yazılmadan önce `b44175b` revizyonunda dondurulduğunu bildirir. 20 hanelik sentetik set küçük olduğundan farkın büyüklüğü belirsizdir; farklı ayrılmış setler arasında doğrudan nedensel kıyas yapılamaz.
- Yaşlı ihtiyacı tespiti %50; kişi sayısı bilinmeyen 5 örneğin 5'inde sayı uydurulmuştur. Belirsiz anlatımlarda doğruluk düşüktür; az örnekli alanlar için genellenebilir başarı çıkarımı yapılamaz. Kullanıcı onayı zorunlu tasarım öğesi olarak kalır.

Kaynak: `belgeler/hane_profili_sonuclari.md`. Yeni ham ölçüm JSON'ları arşivde yer almadığından sayıların özgün çalıştırma bazında bağımsız yeniden hesabı bu revizyonda yapılmamıştır. Test seti alan sayımları JSONL dosyalarından doğrulanmıştır.

### 4.5. AFAD kaynak araması (RAG)

RAG (Retrieval-Augmented Generation), yanıt üretiminden önce ilgili kaynak metinlerini getirmeyi amaçlar. Mevcut #15 bileşeni retrieval aşamasını sağlar; #13 asistan bunu kaynak denetimli üretimde kullanır. Altı AFAD kaynak dosyası işlenmiş, 356 parça (355 belge parçası ve bir ayrı ekip notu) oluşturulmuştur.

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

### 4.7. Kaynaklı asistan (#13) ve değerlendirme (#23)

`POST /asistan/sor` mobil API modunda etkindir. Kullanıcının sorusu sunucuda izinli genel konu terimlerine dönüştürülür; profil verisi yalnız yerel seçilmiş ek ihtiyaç terimleri için kullanılır. AFAD dışı kapsam (bireysel bina risk raporu, deprem zaman tahmini vb.) yerel kontrol ile reddedilir. Arama varsayılan dört parçayı getirir; ekip notu veya ek ihtiyaç olduğunda kaynak seçimi uyarlanabilir. Gemini'ye ham kullanıcı sorusu veya bütün profil değil, filtrelenmiş sorgu, sınırlı ihtiyaç terimleri ve AFAD parçaları gönderilir. Kaynağın kimliği, belge adı, sayfası, seçilen bölümler ve destek kontrolü denetlenir. Kaynak yetersizse `kaynaktaVar=false` ve açıklama döner. Kaynak linki ve sayfa, gerçek API modunda arayüzde gösterilir.

```mermaid
sequenceDiagram
    actor U as Kullanıcı
    participant M as Mobil asistan
    participant A as FastAPI / asistan.py
    participant R as AFAD retrieval
    participant G as Gemini
    U->>M: Soru sor
    M->>A: POST /asistan/sor
    A->>A: Konu ve gizlilik filtresi
    alt Kapsam dışı veya yetersiz
      A-->>M: kaynaktaVar=false
    else Uygun kapsam
      A->>R: Filtrelenmiş sorgu
      R-->>A: AFAD parçaları
      A->>G: Sorgu ve AFAD parçaları
      G-->>A: Yanıt ve atıflar
      A->>A: Kaynak/kanıt ve destek kontrolü
      A-->>M: Yanıt veya kaynak yetersizliği
    end
    M-->>U: Yanıt ve kaynaklar
```

*Şekil 4.2. Kaynaklı asistanın API modundaki etkileşim akışı.*

**30 soruluk nihai insan değerlendirmesi**

| Ölçüt | Hesap | Sonuç |
|---|---|---:|
| Tam doğruluk | 27/30 | %90 |
| Kısmen doğru | 3/30 | %10 |
| Kaynaklı doğruluk | 22/25 | %88 |
| Bilgi yokluğunu doğru ifade etme | 5/5 | %100 |
| Yanlış | 0/30 | %0 |
| Uydurma | 0/30 | %0 |
| İlk değerlendirici uyumu | 28/30 | %93,33 |
| Nihai puan | 27×2 + 3×1 | 57/60 |

Değerlendirmede doğru=2, kısmen doğru=1, yanlış=0, uydurma=−1 kullanılmıştır. İki değerlendiricinin 3. ve 17. sorulardaki ilk kararları farklıdır; nihai 3. soru kısmen doğru, 17. soru doğru kabul edilmiştir. 6. ve 25. sorular da kısmen doğrudur. Nihai sonuç, `belgeler/asistan_sonuclari.md` dosyasındaki ortak karara dayanır. Dördüncü canlı koşuda `gemini-3.1-flash-lite` kullanılmış, profil verilmemiş, 26–30. sorulara yerel kapsam kontrolü yanıt vermiştir. Sonraki konu filtresi/mobil kaynak gösterimi değişikliklerine ilişkin yeni 30 soruluk ölçüm yapılmamıştır; sonuç güncel her koşulu kapsayan bir garanti değildir.

### 4.8. Kaynaklı kişisel plan (#14)

Onaylı `PlanProfili`, UAVT kodu ve `onaylandi=true` ile `POST /plan` çağrılır. Sunucu mahalle göreli sınıfını kendi veri modelinden bulur. `llm/kisisel_plan.py` AFAD parçalarına dayalı ortak öneri adaylarını değerlendirir; Gemini'ye ortak kaynak metni ve aday ifadeler gönderilir, hane profili veya mahalle kodu gönderilmez. Seçilen katalog maddeleri hane ihtiyaçları ve göreli risk sınıfı ile **sunucuda** eşleştirilir. Gemini yoksa yerel seçim kullanılabilir; yöntem `gemini`, `karma` veya `yerel` alanında döner. Dört bölüm: afet çantası, ev içi güvenlik, aile iletişimi, kişiye özel ihtiyaçlar. Sınıf 4/5 veya 5/5 ise ev içi güvenlik öne alınabilir.

Beş sentetik profil için plan örnekleri kayıtlıdır: yalnız yaşayan, bebekli, çocuk ve evcil hayvanlı, yaşlı/ilaç ihtiyacı olan ve diğer özel ihtiyaçları olan haneler. Belgeler/sayfa bilgileri madde düzeyindedir. Raporda beş seçilmiş öneri ilgili PDF ve sayfalarla karşılaştırılarak uygun bulunmuştur; bu kontrol diğer maddeleri kapsamaz. Bunlar örnek çıktı incelemesidir; nicel başarı oranı veya klinik/afet güvenliği doğrulaması değildir. Kullanıcı hazırlık takibine kaynaklı plan olmadan da devam edebilir.

### 4.9. Göreli risk açıklaması (#24)

`llm/risk_explain.py` mahalle risk kaydı ve ilçe ortalamasını Gemini'ye göndererek sade Türkçe açıklama üretir; sayısal puanın hesabı bağımsızdır. Modelden sayı uydurmaması ve güvenlik/tahmin iddiası vermemesi istenir; kod sayı içeren veya boş çıktıyı reddeder ve senaryo/tahmin sınırı uyarısını ekler. Sonuçlar önbelleklenir; hizmet başarısızlığında açıklama null olabilir. Risk kartı bu değeri yalnız varsa gösterir.

19.12.2026 tarihli `belgeler/risk_aciklama_ornekleri.md` beş göreli risk sınıfından beş mahalleyi incelemiştir: karşılaştırma yönü ve uyarı 5/5, soğuk önbellekle bekleme 0,8–1,1 saniye. Raporda tavsiyelerin 5/5 aynı olduğu ve baskın risk göstergesinin açıklanmadığı belirtilmiştir. Bu, beş örnekli elle kontrol kaydıdır; otomatik güvenlik garantisi veya tüm mahalleler için doğruluk testi değildir. Sunucunun 60 saniye zaman aşımı ile mobil 12 saniye GET sınırı ayrıca test edilmelidir.

*İzlenebilirlik: `llm/household_profile.schema.json`, `llm/llm_output.schema.json`, `llm/extract.py`, `llm/evaluate.py`, `llm/replay_eval.py`, `llm/results/`, `backend/asistan.py`, `llm/asistan_gemini.py`, `llm/kisisel_plan.py`, `llm/risk_explain.py`, [rag/README.md](../rag/README.md), `rag/results/`, [asistan puanlama ölçütü](asistan_puanlama.md), [hane sonuçları](hane_profili_sonuclari.md), [asistan sonuçları](asistan_sonuclari.md), [kişisel plan örnekleri](kisisel_plan_ornekleri.md), [risk açıklaması örnekleri](risk_aciklama_ornekleri.md).*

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

**19.12.2026 tarihli güncel işlenmiş koordinat raporu:**

| İlçe | Ham kayıt | Belediye | OSM | Elle | Koordinatsız | m² bilgisi | Tekrar |
|---|---:|---:|---:|---:|---:|---:|---:|
| Maltepe | 198 | 49 | 64 | 69 | 16 | 198 | 3 |
| Kadıköy | 154 | 0 | 81 | 54 | 19 | 74 | 2 |
| Toplam | 352 | 49 | 145 | 123 | 35 | 272 | 5 |

Önceki raporda 194/352 (%55,11) ham kayıt koordinatlıydı. Güncel işlenmiş CSV'de 123 manuel koordinat eklenmiş ve **317/352 (%90,06)** ham kayıt koordinatlı hale gelmiştir. Beş tekrar işaretlenmiştir: 347 benzersiz kayıt; 312 koordinatlı ve tekrarsız kayıt. Bu sayılar `data/processed/toplanma_alanlari.csv` satırlarından doğrulanmıştır. Üç alan kendi mahallesinin dışında görünmektedir; kullanıcı notları koordinatları doğru kabul etmiş olsa da mahalle uyuşmazlığı sürmektedir. 35 koordinatsız kayıt ve alan/mahalle uyuşmazlıkları kullanıcıya erişim garantisi olarak sunulmamalıdır.

| Ölçüt | 13.12.2026 | 19.12.2026 |
|---|---:|---:|
| Ham koordinatlı | 194 | 317 |
| Ham koordinatsız | 158 | 35 |
| Benzersiz kayıt | 350 | 347 |
| Koordinat kapsamı (ham) | %55,11 | %90,06 |

Eski rota ölçümü yeni koordinatlar ile tekrarlanmamıştır; 317 koordinatlı kaydın tamamının yürüyüş ağına bağlanabildiği sonucu çıkarılamaz.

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

Karar kuralı sağlandığı için yürüme sıralaması tercih edilmiştir. Bu ölçüm mahalle merkezlerinden yapılmıştır; tüm GPS konumları için ilk beş adayın yeterliliğini ispatlamaz. Manuel alanlar 19.12.2026 tarihinde işlenmiştir; buna rağmen güncel arşivdeki rota raporu yine önceki 195 çift ölçümünü içerir. Yeni koordinatlarla ölçüm tekrarlanmalıdır. Önceki rapordaki rota ucu açıklamasının tersine, mevcut `yuruyus.py` kapıdan kapıya tanımını hem liste hem rota için kullanmaktadır.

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
| AFAD arama sorusu | Doğrudan kaynak arama ucunda varsayılan embedding servisine gönderilebilir; BM25 yereldir | Ham kişisel bilgi girilmemeli; genel arama ucu için veri filtresi ayrıca denetlenmeli |
| Asistan sorusu ve profil | Sunucuya POST ile; dış servise filtrelenmiş konu/izinli ihtiyaç terimleri ve AFAD parçaları | Ham soru ve profil dış servise gönderilmemek üzere tasarlanmıştır; filtrenin yeterliliği test edilmelidir |
| Kişisel plan profili/UAVT | Sunucuya POST ile; profil ve risk eşlemesi yerel; dış servise ortak AFAD öneri seçenekleri | Kullanıcı onayı gerekir; gerçek hassas bilgi kullanılmamalı |
| Risk açıklaması | Senaryo risk kaydı ve ilçe ortalaması harici üretim servisine iletilir | Bireysel hane/gerçek GPS gönderilmez; sonuç sayısal riskten ayrı tutulur |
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
       AI["AI Asistan — mock / API"]
       U["Profil"]
    end
    J <--> P
    J <--> M
    J <--> AI
    J <--> U
    U -->|Konum / hane duzenle| E
    U -->|Cikis ve verileri sil| C
```

*Şekil 8.1. Mevcut gezinmenin sadeleştirilmiş akışı. İlk kurulum kısmi tamamlandığında konum varsa hane adımından devam edilir; beş sekme karşılıklı erişilebilirdir.*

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
| Hazırlık | `(tabs)/hazirlik.tsx` | Sekiz görev, afet çantası ve API modunda onaylı hane için kaynaklı plan |
| Harita | `(tabs)/harita.tsx` | Göreli risk ve açıklama, mahalle sınırları, alanlar, GPS/rota ve buluşma seçimi |
| AI Asistan | `(tabs)/asistan.tsx` | Mock veya API soru-cevap, öneri soruları, belge/sayfa ve kaynak bağlantısı |
| Profil | `(tabs)/profil.tsx` | Konum/hane düzenleme, buluşma, çevrimdışı kayıt, çıkış |

Ekranlar tema üzerinden ortak renkleri, boşlukları, fontları ve bileşenleri kullanır. Mevcut tema açık arka plan (#F3F5F2), lacivert (#1F3349), yeşil-mavi ana renk (#3A7F78), DM Sans tipografisi ve 4 birimli boşluk ızgarası kullanır. Risk sınıfları yeşilden kırmızıya renklendirilir, sınıf etiketleri metinle de belirtilir. Tasarımın görsel ayrıntısı nihai Figma/uygulama sürümüne göre güncellenecektir.

### 8.3. Ekran görüntüleri — gerçek uygulama görüntüleri bekleniyor

Aşağıdaki liste gerçek uygulama ekranlarının yerleştirilmesi için ayrılmıştır. Bu taslakta mockup, Figma görüntüsü veya yapay olarak üretilmiş ekran görüntüsü kullanılmamıştır. Nihai ekranın hangi veri modunda (mock/API) olduğu, görüntü tarihi ve altyazısı belirtilmelidir. Kurgu bilgiler kullanılmalı; gerçek hane metni, hassas sağlık bilgisi ve gerçek kullanıcı GPS'i görüntülenmemelidir.

| Şekil | Ekran / görüntü içeriği | Durum |
|---|---|---|
| 8.2 | Karşılama | Eklenecek |
| 8.3 | Demo kayıt ve giriş | Eklenecek |
| 8.4 | İlçe ve mahalle seçimi | Eklenecek |
| 8.5 | Hane serbest metin girişi | Eklenecek |
| 8.6 | Hane kontrolü / manuel form | Eklenecek |
| 8.7 | İlk kurulum özeti | Eklenecek |
| 8.8 | Ana Sayfa ve hazırlık ilerlemesi | Eklenecek |
| 8.9 | Hazırlık görevleri ve kaynaklı kişisel plan (API modu) | Eklenecek |
| 8.10 | Kişiselleştirilmiş afet çantası | Eklenecek |
| 8.11 | Mahalle risk kartı, açıklama ve harita | Eklenecek |
| 8.12 | Toplanma alanları ve buluşma seçimi | Eklenecek |
| 8.13 | Yaya rotası (GraphML ile API modu) | Eklenecek |
| 8.14 | AI Asistan (API modu; kaynak ve sayfa) | Eklenecek |
| 8.15 | Profil ve çevrimdışı kullanım | Eklenecek |

*İzlenebilirlik: `mobile/src/app/`, `mobile/src/components/`, `mobile/src/theme/`, `mobile/src/state/AppState.tsx`.*

## 9. Doğrulama, mevcut durum ve açık işler

### 9.1. Tekrarlanabilirlik ve test stratejisi

Kaynak arşivindeki kayıtlı sonuçlar ve güncel özet raporları belgeye aktarılmış, API uçları ve veri seti/koordinat sayımları statik olarak kontrol edilmiştir. Yeni Ollama/Gemini ölçümü, Expo cihaz testi veya tüm test paketlerinin çalıştırılması bu revizyonda yapılmamıştır. Test komutları aşağıdaki doğrulama planının parçasıdır; çalıştırılmış test sonucu olarak değerlendirilmemelidir.

| Test alanı | Kontrol ve komut |
|---|---|
| Veri eşleşmesi | `python data/scripts/merge_ibb_tuik.py` → 950/8/3; ham değer korunumu |
| Risk | `python data/scripts/risk_score.py --ornek Kadıköy Acıbadem` → puan ve sınıf; duyarlılık raporu |
| Toplanma eşleştirmesi | `python -m pytest -q data/scripts/tests` → tür/kademe, ad benzerliği, koordinat düzeltme, belirsizlik |
| Yaya ağ ölçümü | Yerelde GraphML üretimi sonrası `python data/scripts/rota_olcumu.py` |
| Hane modeli | `cd llm`, `python evaluate.py data/heldout_test_set.jsonl --modes prompt hybrid`; `python evaluate.py data/heldout2_test_set.jsonl --modes prompt hybrid hybrid_v4` → ikinci ayrılmış set tekrar ölçümü |
| AFAD retrieval | `python -m pytest rag/tests -q`; `python rag/evaluate_retrieval.py --backends bm25`; uygun ortamda Gemini/yerel embedding ölçümleri |
| API | `python -m pytest backend/tests -q` → Pydantic/TS alan uyumu, veri, hata durumları, taklit LLM/BM25; asistan, kişisel plan, risk açıklaması ve rota |
| Asistan | `python llm/evaluate_asistan.py --canli /tmp/asistan-olcum-13` → aynı 30 soruda bağımsız yeniden değerlendirme |
| Mobil AI sözleşmesi | `cd mobile`, `node --test tests/*.test.cjs` → yanıt/doğrulama, bağlantı ve kişisel plan |
| Mobil | `cd mobile`, `npx tsc --noEmit`; Expo Go ile kurulum, sekme, API, hata, offline ve izin akışları |

### 9.2. Uygulama durum özeti

| İşlev | 20.12.2026 durumu | Doğrulama / açık iş |
|---|---|---|
| İlçe/mahalle, İBB–TÜİK birleşimi | Mevcut | 950 tam UAVT eşleşmesi |
| Göreli risk puanı | Mevcut | v1 yöntemi ve kaydedilmiş duyarlılık |
| Pilot toplanma alanları | Güncellenmiş | 317/352 koordinatlı, 312 tekrarsız koordinatlı; 35 koordinatsız ve 3 mahalle uyuşmazlığı |
| Yürüme sıralaması / rota | Kod mevcut, GraphML gerekli | Ağ dosyası arşivde yok; yeni koordinatlarla rota ölçümü tekrarlanmalı |
| Hibrit hane çıkarımı | v3 varsayılan; v4 kodu ve ikinci ayrılmış set sonucu mevcut | %70,7 dolu doğruluk / %4,8 uydurma raporu; ham heldout2 JSON'ları arşivde yok |
| Kural tabanlı hazırlık listesi | Mevcut | Ekran ve ihtiyaç kapsama kontrolü |
| AFAD kaynak araması | Mevcut | 356 parça ve beş yöntem ölçümü |
| Kaynaklı canlı asistan (#13) | Kod ve mobil entegrasyon mevcut | Nihai insan değerlendirmesi 27/30 doğru, 57/60; son değişiklikler yeniden ölçülmeli |
| AI destekli kişisel plan (#14) | Kod ve mobil entegrasyon mevcut | 5 sentetik örnek; kapsamlı nicel kalite değerlendirmesi yok |
| AI risk açıklaması (#24) | Kod ve mobil entegrasyon mevcut | 5 örnek kontrol; zaman aşımı uyumu ve tavsiye çeşitliliği kontrolü |
| Çevrimdışı hazırlık | Mevcut prototip | Cihaz testi, kısmi indirme/temizleme |
| PostgreSQL/PostGIS | Hedef | Veri erişimi hâlâ CSV/GeoJSON; mantıksal ERD fiziksel veritabanı değildir |
| UML modelleri | Bu revizyonda eklendi | Tarihsel önceki model RAD/ekip ile teyit edilmeli |
| Ekran görüntüleri | Bekliyor | 14 gerçek ekran veya birleşik ekran görünümü |
| Code review | Ayrı inceleme yapıldığı bildirildi | Arşivde özgün GitHub review kayıtları/düzeltme doğrulaması yok; nihai rapor için gerçek kayıtlar teyit edilmeli |

### 9.3. Issue #27 tamamlanma kontrolü

- [x] Sistem mimarisi, alt sistemler, veri modeli/API, AI, risk, toplanma alanları, gizlilik ve ekran akışı güncellendi.
- [x] Üniversitenin istediği geliştirme yaklaşımı, UML Use Case, kavramsal ve güncel Class modelleri, PK/FK içeren mantıksal ERD eklendi.
- [x] 20.12.2026 tarihli hane, asistan, kişisel plan ve risk açıklaması raporları işlendi; ham sonuçların yokluğu belirtildi.
- [x] Güncel koordinat sayımları işlenmiş CSV ile karşılaştırıldı; 14 API ucu doğrulandı.
- [ ] 40 hane ve heldout2 için özgün ölçüm JSON'ları teyit edilecek (arşivde özet rapor var).
- [ ] Gerçek uygulama görüntüleri Bölüm 8.3'e yerleştirilecek; API/mock modu belirtilerek sentetik veri kullanılacak.
- [ ] Yeni koordinatlarla GraphML ve rota ölçümü, güncel test paketleri ve gerçek cihaz akışları doğrulanacak.
- [ ] RAD ile tutarlılık, uygulama öncesi tasarımın tarihsel doğruluğu, ekip okuması ve varsa code review düzeltmeleri teyit edilecek.
- [ ] Öğretim elemanından ayrı SDD teslim formatı/dili/tarihi teyit edilecek; final rapor İngilizce yazım kurallarına göre hazırlanacak.
- [ ] Nihai belge teslim edilecek.

SDD v0.2, güncel arşivde doğrulanabilen tasarım ve sonuçları içerir. Gerçek ekranlar, yeniden ölçümler, ekip ve RAD teyidi tamamlanmadan Issue #27 tamamen kapatılmış olarak gösterilmemelidir.

### 9.4. Gereksinim–tasarım izlenebilirliği (RAD ile eşleştirilecek)

Bu tablo işlevsel kapsamı kod ve doğrulama ile eşler; resmi RAD gereksinim kimlikleri henüz paylaşılmadığı için kimlik uydurulmamıştır.

| İşlevsel gereksinim | Tasarım / kod | Kayıtlı doğrulama veya bekleyen kanıt |
|---|---|---|
| Konum/mahalle seçimi ve göreli risk | Bölüm 3, 5; `veri.py`, `RiskCard.tsx` | 950 eşleşme, kaydedilmiş yöntem/duyarlılık |
| Toplanma alanı ve yaya rotası | Bölüm 6; `geocode_toplanma.py`, `yuruyus.py` | 317 koordinatlı; yeni rota ölçümü bekliyor |
| Hane çıkarımı ve onay | Bölüm 4.1–4.4; `hane.py`, `extract.py` | İki ayrılmış set; v4 özet raporu |
| Hazırlık takibi ve kişisel plan | Bölüm 2.2, 4.8; `plan.ts`, `kisisel_plan.py` | Beş sentetik plan; cihaz testi bekliyor |
| AFAD kaynaklı soru-cevap | Bölüm 4.5–4.7; `rag/search.py`, `asistan.py` | 25 pozitif retrieval, 30 yanıt değerlendirmesi |
| Risk açıklaması | Bölüm 4.9; `risk_explain.py` | Beş örnek manuel kontrol |
| Çevrimdışı erişim ve gizlilik | Bölüm 7; `AppState.tsx`, `http.ts` | Kod mevcut; silme, veri filtresi ve gerçek cihaz testi bekliyor |

## 10. Kaynaklar

### Proje içi birincil kaynaklar

Aşağıdaki yollar depo köküne göredir. SDD, depoda `belgeler/` altında konumlandırıldığında mevcut göreli Markdown bağlantıları karşılık gelen dosyalara gider. Belgeler proje verileri ve kayıtlı deneylerin izlenebilirliğini sağlar.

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
| `belgeler/hane_profili_sonuclari.md`, `llm/data/heldout2_test_set.jsonl` | V4 ve ikinci bağımsız set özet sonuçları |
| `belgeler/asistan_sonuclari.md`, `backend/asistan.py`, `llm/evaluate_asistan.py` | 30 soruluk ortak değerlendirme, asistan entegrasyonu |
| `belgeler/kisisel_plan_ornekleri.md`, `llm/kisisel_plan.py` | Beş sentetik kişisel plan çıktısı ve algoritma |
| `belgeler/risk_aciklama_ornekleri.md`, `llm/risk_explain.py` | Beş risk açıklaması ve sınırlılıklar |
| `backend/tests/`, `mobile/tests/`, `rag/tests/`, `data/scripts/tests/` | Güncel test kaynakları; tekrar çalıştırma bekliyor |
| Issue #27, #28 ve raporlardaki ilgili issue numaraları | SDD beklentisi ve proje görev izlenebilirliği |
| Üniversite: `Project Evaluation Rules.docx`, `requirement_analysis_template.pdf`, `sample-thesis-template.docx`, `Thesis writing rules updated 2021.docx` | Geliştirme süreci, UML/ERD, RAD ve nihai rapor yazım beklentileri |

### Dış veri kaynakları (proje kaynak kayıtlarından)

- İstanbul Büyükşehir Belediyesi, [Deprem Senaryosu Analiz Sonuçları](https://data.ibb.gov.tr/dataset/deprem-senaryosu-analiz-sonuclari), 2020; yerel indirme kaydı 29.11.2026.
- Türkiye İstatistik Kurumu, [MEDAS — Belediye, köy ve mahalle nüfusları](https://biruni.tuik.gov.tr/medas/?kn=95&locale=tr), İstanbul, 2025; yerel indirme kaydı 29.11.2026.
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0; mahalle sınırları ve alan kayıtları, 12–13.12.2026.
- Kadıköy ve Maltepe belediye toplanma alanı listeleri; özgün bağlantı/tarih ayrıntıları `data/raw/toplanma_alanlari.xlsx` ve `data/raw/KAYNAKLAR.md`.
- AFAD eğitim ve hazırlık belgeleri; belge bazlı bağlantılar ve tarih `data/afad/KAYNAKLAR.md` (12.12.2026).
- Risk bileşik gösterge yöntemi için OECD/JRC, İBB–KOERI ve ilgili akademik referanslar `belgeler/risk_yontemi.md` kaynakça bölümünde bulunur.

Dış kaynakların erişim koşulları ve güncelliği bu SDD hazırlığı sırasında yeniden doğrulanmamıştır. Belgede kaynak kayıtları ve proje ölçümleri esas alınır.
