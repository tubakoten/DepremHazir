# KAYNAKLAR

İndirme tarihi: **29.11.2026** (Europe/Istanbul). Bu teslimdeki iki kaynak kopyası önceki teslimden aynen kopyalanmıştır; ham dosyaların içeriği değiştirilmemiştir. İBB CSV’si önceki hazırlık aşamasında karakter kodlaması korunarak dönüştürülmüş UTF-8 BOM kopyasıdır (ayrıntı aşağıda).

## 1. İBB 2020 mahalle bazlı deprem senaryosu

- **Veri setinin tam adı:** Deprem Senaryosu Analiz Sonuçları
- **Kurum:** İstanbul Büyükşehir Belediyesi (İBB), İBB Açık Veri Portalı
- **Kaynak sayfası:** [Deprem Senaryosu Analiz Sonuçları](https://data.ibb.gov.tr/dataset/deprem-senaryosu-analiz-sonuclari)
- **Doğrudan indirme:** [Kaynak CSV indirme bağlantısı](https://data.ibb.gov.tr/dataset/c13514d9-86b1-4b83-a9b9-1a15cb5f254c/resource/9c3ac492-de4b-4245-b418-7ad3df67a193/download/deprem-senaryosu-analiz-sonuclar.csv)
- **İndirme tarihi:** 29.11.2026
- **Veri dönemi:** 2020 mahalle/köy bazlı deprem senaryosu analiz sonuçları. Senaryo kaydıdır; deprem tahmini değildir.
- **Format:** CSV; yerel dosyada alan ayıracı noktalı virgül (`;`).
- **Karakter kodlaması:** Kaynak indirme ISO-8859-9 olarak kaydedilmişti; Türkçe karakterler korunarak UTF-8 BOM’a dönüştürülmüş yerel kopya ZIP’te tutulmaktadır. Satır/sütun değerlerini değiştirme amacıyla dönüştürülmemiştir.
- **Lisans ve yeniden kullanım:** İBB Açık Veri Portalı lisans sayfası [İBB Açık Veri Lisansı](https://data.ibb.gov.tr/license) bağlantısını verir. Yeniden kullanırken portalda yayımlanan lisans koşulları ve kaynak atfı uygulanmalıdır.
- **Dosya:** `deprem_senaryosu_ibb.csv`

## 2. TÜİK MEDAS İstanbul mahalle nüfusları

- **Veri setinin tam adı:** Belediye, köy ve mahalle nüfusları — İstanbul, 2025
- **Kurum:** Türkiye İstatistik Kurumu (TÜİK), Merkezi Dağıtım Sistemi (MEDAS)
- **Kaynak/sorgu sayfası:** [TÜİK MEDAS](https://biruni.tuik.gov.tr/medas/?kn=95&locale=tr) — “Belediye, köy ve mahalle nüfusları” göstergesi; 2025 dönemi; Mahalle düzeyi; İstanbul ili; tüm ilçeler.
- **Doğrudan indirme:** MEDAS dışa aktarımı sorgu seçimlerine bağlıdır; bu sorgu için sabit dosya indirme URL’si verilmemiştir. Yukarıdaki sorgu sayfasından CSV dışa aktarımı yapılır.
- **İndirme tarihi:** 29.11.2026
- **Veri dönemi:** 2025 ADNKS mahalle nüfusu.
- **Format:** Özgün MEDAS CSV dışa aktarımı; alan ayıracı dikey çizgi (`|`). Temiz kopya CSV; alan ayıracı noktalı virgül (`;`).
- **Karakter kodlaması:** Özgün dışa aktarım UTF-8 BOM olarak saklanmıştır. Temiz dosya da Türkçe Excel uyumluluğu için UTF-8 BOM’dur.
- **Lisans ve yeniden kullanım:** MEDAS dışa aktarım ekranında veri seti için açık bir lisans belirtilmemiştir. Bu nedenle açık lisans varsayılmamıştır; TÜİK’e kaynak atfı yapılmalı ve açık lisans/yeniden dağıtım koşulları gerektiğinde TÜİK’ten teyit edilmelidir.
- **Dosyalar:** `tuik_istanbul_mahalle_nufus_2025.csv` (özgün dışa aktarım); `tuik_istanbul_mahalle_nufus_temiz.csv` (düzenlenmiş, veri satırları).

## 3. OpenStreetMap mahalle sınırları

- **Veri setinin tam adı:** Kadıköy ve Maltepe mahalle sınırları
- **Kurum:** OpenStreetMap (OSM), OpenStreetMap contributors
- **Kaynak sayfası:** [OpenStreetMap](https://www.openstreetmap.org/)
- **İndirme aracı:** [Overpass Turbo](https://overpass-turbo.eu/)
- **İndirme tarihi:** 12.12.2026
- **Veri kapsamı:** İstanbul ili, Kadıköy ve Maltepe ilçelerindeki mahalle sınırları.
- **Format:** GeoJSON.
- **Karakter kodlaması:** UTF-8.
- **Veri elde etme yöntemi:** İBB Açık Veri Portalı'nda uygun mahalle sınırları verisi bulunamadığından OpenStreetMap kullanılmıştır. Overpass Turbo üzerinden `boundary=administrative` ve `admin_level=8` filtreleri ile mahalle sınırları indirilmiştir.
- **Veri işleme:** Mahalle sınırı oluşturmayan bağımsız nokta kayıtları işlenmiş dosyaya alınmamıştır. Poligonlar `mahalle_birlesik.csv` dosyasındaki mahalle adlarıyla eşleştirilerek `uavt`, `ilce` ve `mahalle` alanları eklenmiştir. Poligonların sınır koordinatları korunmuştur.
- **Veri doğrulama:** İşlenmiş dosya [GeoJSON.io](https://geojson.io/) üzerinden açılarak mahalle sınırlarının coğrafi konumları görsel olarak kontrol edilmiştir.
- **Lisans ve yeniden kullanım:** Open Data Commons Open Database License ([ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)). Yeniden kullanımda [OpenStreetMap lisans koşulları](https://www.openstreetmap.org/copyright) uygulanmalı ve © OpenStreetMap contributors kaynak atfı yapılmalıdır.
- **Dosyalar:** `mahalle_sinirlari.geojson` (ham veri); `mahalle_sinirlari_pilot.geojson` (işlenmiş veri).

## 4. Toplanma alanları ve OpenStreetMap park/okul alanları

- **Ham liste:** `toplanma_alanlari.xlsx` (Maltepe 198, Kadıköy 154 kayıt). Kaynaklar, tarihler ve sınırlamalar dosyadaki
  "Kaynaklar ve Notlar" sayfasındadır (Maltepe Belediyesi PDF'leri 2017/2019 ve tarihsiz; Kadıköy 2022 adresli liste,
  2021 referans listesi). Dosya değiştirilmez.
- **Koordinat tamamlama:** `data/scripts/geocode_toplanma.py` (issue #5). Koordinatı olmayan alanlar, kendi mahallesinin
  (çevresi 250 m dahil) içindeki aynı türde ve benzer adlı OSM alanıyla eşleştirilir; emin olunmayan eşleşme kabul edilmez.
- **OSM ham cevapları:** `osm_toplanma_kadikoy.json`, `osm_toplanma_maltepe.json` — Overpass API, adı olan park, bahçe,
  oyun alanı, spor alanı, okul, üniversite, cami, pazar yeri ve meydanlar. İndirme tarihi dosya içinde (`_indirme_tarihi`).
- **Lisans:** OSM verisi ODbL 1.0; © OpenStreetMap contributors atfı yapılmalıdır (bkz. §3).
- **Çıktılar:** `data/processed/toplanma_alanlari.csv`, `toplanma_eslesmeyen.csv`, `toplanma_raporu.md`. Her kaydın
  koordinat kaynağı `konum_kaynagi` sütununda: `belediye` / `osm` / `elle`. Elle bulunan koordinatlar
  `data/manual/toplanma_elle.csv` dosyasına yazılır.

## Temiz dosya dönüşümü

Özgün MEDAS dışa aktarımının ilk beş açıklama/üst bilgi satırı temiz CSV’ye alınmamıştır; özgün dosyada aynen korunur. Kayıt satırlarındaki yıl alanı sadece ilk kayıtta yazılı olduğundan boş devam satırlarına 2025 değeri aktarılmıştır. Konum etiketinden il, ilçe, mahalle ve UAVT kodu ayrılmış; `Mah.` son eki çıkarılmış; nüfus `1713.0` gibi metinlerden tam sayı olarak yazılmıştır. Temiz dosyanın sütunları `Yıl;İl;İlçe;Mahalle;UAVT Kodu;Nüfus` şeklindedir. Hiçbir nüfus veya UAVT değeri tahmin edilmemiştir.
