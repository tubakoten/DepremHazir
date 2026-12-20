# DepremHazır İstanbul — Backend (FastAPI)

İlk sürüm: veritabanı yok. `data/raw/` içindeki İBB ve TÜİK CSV'leri açılışta belleğe okunur
(PostGIS'e geçince `veri.py` değişecek, uçlar aynı kalacak). Hane profili çıkarma `llm/extract.py`'yi
(hibrit v4; v3 için DEPREMHAZIR_HANE_YONTEM=hybrid), AFAD kaynaklarında arama `rag/search.py`'yi olduğu gibi çağırır.

## Çalıştırma

Gereken: Python 3.10+

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- Belgeler ve deneme ekranı: http://localhost:8000/docs
- Açılışta terminalde şu satırlar görünmeli:
  `Veri yüklendi: 39 ilçe, 961 mahalle, 950 mahallede İBB senaryo verisi var.`
  `Risk puanı: 950 mahallede var (data/processed/mahalle_risk.csv).`
  `Ollama hazır: qwen2.5:3b belleğe yüklendi.` (Ollama kapalıysa uyarı yazar; diğer uçlar yine çalışır)

### Ollama (yalnızca hane profili ucu için)

```bash
ollama pull qwen2.5:3b      # bir kez
ollama serve                # Ollama uygulaması açıksa gerekmez
```

Backend açılışta modeli arka planda belleğe yükler (ilk istek 20 sn sınırına takılmasın).
Ayarlar (isteğe bağlı ortam değişkenleri): `DEPREMHAZIR_MODEL` (varsayılan `qwen2.5:3b`),
`DEPREMHAZIR_LLM_TIMEOUT` (varsayılan 20 sn), `OLLAMA_URL` (varsayılan `http://localhost:11434`).

### AFAD kaynaklarında arama (isteğe bağlı: Gemini)

`POST /kaynaklar/ara` her zaman çalışır. Varsayılan arama yöntemi Gemini embedding (ölçümle seçildi,
`rag/README.md`); bunun için bir kez, repo kökünde:

```bash
cp .env.example .env        # GEMINI_API_KEY'i doldur (Google AI Studio)
python rag/search.py --indeks   # AFAD parçalarının vektörleri, ~3-4 dk, bir kez
```

Anahtar ya da indeks yoksa veya internet kesikse arama kendiliğinden `bm25`'e düşer (cevapta `"yedek": true`);
açılışta terminal bunu söyler. Tamamen çevrimdışı çalışmak için: `RAG_BACKEND=bm25`.

`--host 0.0.0.0` telefonun bilgisayara bağlanabilmesi için gerekli. macOS "Python'un gelen
bağlantıları kabul etmesine izin verilsin mi?" diye sorarsa **İzin Ver** deyin.

## Testler

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Testler gerçek veriyi kontrol eder (ör. Kadıköy Acıbadem: geçici barınma 953, nüfus 28.143) ve
API alan adlarının `mobile/src/data/types.ts` ile **birebir aynı** olduğunu doğrular.
Hane testleri Ollama'yı çalıştırmaz (cevabı taklit eder) ama `extract.py`'nin gerçek hibrit kodundan geçer;
Ollama kapalı / zaman aşımı / bozuk çıktı durumlarını da dener. Kaynak arama testleri internete gitmez
(`conftest.py` testlerde `RAG_BACKEND=bm25` yapar; `.env`'deki anahtar etkilemez).
Birinde alan değiştirirseniz diğerini de değiştirin, yoksa test kırılır.

## Uçlar

| Uç | Döner | Not |
|---|---|---|
| `GET /` | sağlık + sayılar | |
| `GET /ilceler` | `Ilce[]` (39) | `pilot: true` → Kadıköy, Maltepe |
| `GET /ilceler/{ilceId}/mahalleler` | `Mahalle[]` | ör. `/ilceler/kadikoy/mahalleler` |
| `GET /ilceler/{ilceId}/mahalle-sinirlari` | `MahalleSiniri[]` | OSM poligonları + risk sınıfı (haritada boyama); pilot dışında `[]` |
| `GET /mahalleler/{mahalleId}` | `Mahalle` | ör. `kadikoy-acibadem` |
| `GET /mahalleler/{mahalleId}/risk` | `MahalleRisk` | eşleşmeyen 11 mahallede 404 + açıklama |
| `POST /hane/cikar` `{"metin": "..."}` | `HaneCikarimSonucu` | profil + `eksikAlanlar` + `uyarilar`; Ollama kapalı/yavaş → 503, bozuk çıktı → 502 |
| `POST /kaynaklar/ara` `{"soru": "...", "k": 4}` | `KaynakAramaSonucu` | AFAD parçaları (belge, sayfa, url, metin); `ekipNotu: true` olan AFAD metni değildir; `yedek: true` → bm25 ile arandı |

**Gizlilik:** Hane metni sağlık bilgisi içerebilir (KVKK özel nitelikli veri). Backend metni loglamaz,
diske yazmaz; yalnızca aynı bilgisayardaki Ollama'ya gönderir. Log'da sadece hata türü görünür.
Kaynak arama sorusu da loglanmaz ve POST gövdesinde gider (URL'ye / erişim kaydına girmez); ancak
varsayılan yöntemde Gemini API'ye (Google) gönderilir. Asistan ve plan buraya serbest hane metni ya da
sağlık ayrıntısı göndermemeli (`rag/README.md`, Gizlilik).

Kimlikler (`id`) Türkçe karakterleri sadeleştirilmiş adlardır: `kadikoy`, `kadikoy-acibadem`,
`maltepe-kucukyali-merkez`. Mobil sahte veriyle aynı kimlikleri kullanır.

## Veri kuralları

`data/raw/VERI_KONTROL_RAPORU.md` ile aynıdır:

- **Mahalle listesi ve adları TÜİK 2025'ten** gelir (961 mahalle, güncel idari adlar).
  İBB'deki eski etiket `ibbKaydi` alanında ayrıca döner (ör. `EYÜP / AKŞEMSETTİN`).
- **İBB 2020 senaryo değerleri yalnızca tam UAVT eşleşmesiyle** bağlanır (950 mahalle).
  Değerler ham hâliyle döner, değiştirilmez.
- UAVT'si farklı olup sadece adla eşleşen 8 kayıt (Beykoz, Silivri, Şile köyleri) **bağlanmaz**;
  rapor bunların hasar ataması için kullanılmamasını söylüyor. TÜİK'e yeni giren 3 mahalle
  (15 Temmuz, 5.Levent, Finanskent) İBB'de yok. Bu 11 mahallede risk ucu 404 döner.
- `riskPuani` (0–100) ve `riskSinifi` (1–5) `data/processed/mahalle_risk.csv`'den gelir; yöntem
  `belgeler/risk_yontemi.md`. Puan **görelidir** (İstanbul'daki 950 mahalle içinde). Dosya yoksa ikisi de null.
  Yeniden üretmek için (repo kökünden): `pip install -r data/scripts/requirements.txt`,
  `python data/scripts/merge_ibb_tuik.py`, `python data/scripts/risk_score.py`.
- `geciciBarinma` birimi **hane**dir (ilçe kitapçıklarıyla doğrulandı).
- Mahalle sınırları OpenStreetMap'ten (`data/processed/mahalle_sinirlari_pilot.geojson`, ODbL —
  `data/raw/KAYNAKLAR.md` §3). Pilot mahallelerin `merkez`i poligonun ağırlık merkezidir; diğer
  mahallelerde `merkez: null`. Haritada "© OpenStreetMap" atfı gösterilir.
- `data/manual/yaklasik_konumlar.json` artık yalnızca elle girilmiş **yaklaşık ilçe merkezlerini**
  içerir (haritayı ilçeye odaklamak için).

## Mobil uygulamayı bu backend'e bağlamak

1. Bilgisayarın yerel IP'sini bulun: `ipconfig getifaddr en0` (ör. `192.168.1.34`).
2. `mobile/.env` dosyası (`.env.example`'dan kopyalayın):
   ```
   EXPO_PUBLIC_DATA_SOURCE=api
   EXPO_PUBLIC_API_URL=http://192.168.1.34:8000
   ```
3. `cd mobile && npx expo start -c` (`-c` şart; `.env` değişince önbellek temizlenmeli).
4. Telefon ve bilgisayar aynı Wi-Fi'da olmalı. Telefonun tarayıcısında
   `http://192.168.1.34:8000/` açılıyorsa bağlantı tamamdır.

API modunda asistan, konum, risk, hane ve toplanma alanları sunucudan gelir.
Hane çıkarma hata verirse mobilde "Formla doldur" seçeneği çıkar (yapay zekâsız aynı form).

## Asistan 13

Proje kökünde Python 3.12 ortamıyla çalışın. Mevcut .env dosyanızı koruyun.
Yoksa .env.example dosyasını .env adıyla kopyalayın. GEMINI_API_KEY değerini
yalnız yerelde doldurun. GEMINI_MODEL için hesabınızda erişilebilir,
yapılandırılmış JSON destekli bir üretim modeli seçin. Önerilen: `GEMINI_MODEL=gemini-3.1-flash-lite`
(boş bırakılırsa kullanılan gemini-3.6-flash yavaş kalıp 504 hatasına yol açabiliyor).
Anahtarı mobil ayarlara veya Git'e eklemeyin.

```sh
python -m pip install -r backend/requirements-dev.txt -r rag/requirements.txt
python -m pytest backend/tests rag/tests -q
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Arama için RAG_BACKEND=bm25 yerel çalışır. Gemini ile cevap üretimi yine anahtar
ve internet ister. Varsayılan embedding araması için model erişimini kontrol edip
önceden `python rag/search.py --indeks` çalıştırın. İndeks yoksa BM25 devreye girer.
Fiziksel cihazda yalnız güvenilir yerel ağda sunucuyu 0.0.0.0 adresinde dinletin.

`POST /asistan/sor` örnek gövdesi `{"soru":"Deprem sırasında asansöre binebilir miyim?", "profil":null}`.
Soru 1–500 karakterdir. Profil varsa HouseholdProfile biçimindedir.
Yanıtta cevap, kaynaklar (id, baslik, kurum, sayfa, url), kaynaktaVar, demo ve
aramaYontemi bulunur. Yetersiz kanıt boş kaynak listesi ve sabit uyarı döndürür.
422 geçersiz girdi, 502 doğrulanamayan çıktı, 503 yapılandırma veya servis sorunu,
504 zaman aşımıdır.

Sunucu ham soruyu ve profili Google'a iletmez. Sabit sözlükten seçilen terimler
ve çanta sorularında genel bebek, çocuk veya evcil hayvan konuları kullanılır.
Sözlük, belirsizlik ifadelerini ve tanınan fiillerin soru, gereklilik ve
olumsuzluk eklerini korur. Tanınmayan ifadeler hâlâ anlam kaybına yol açabilir.
Kişisel bilgi girmeyin. Liste sorularında ilk üç parçadan biri yarım kalmışsa
ve bir sonraki AFAD parçası aynı PDF sayfasında metinsel olarak örtüşüyorsa
bu parça dördüncü sırayı alabilir. Arama motoru ve ortak indeks değişmez.
Ekip notunun yerine sıradaki AFAD parçası alınır. Model, her parçada numaralandırılmış bölümlerden seçim yapar.
Sunucu kimliği, belgeyi, sayfayı ve seçilen bölüm numaralarını denetler.
Alıntılar özgün AFAD metninden alınır. Geçersiz seçimler 502 döndürür. İlk çağrıda model kaynağın başlık ve koşullarını belirler. İkinci çağrı
kanıt desteğini denetler. Denetimde bir sorun listelenmesi veya destek
onayının verilmemesi durumunda kullanıcıya bilgi yokluğu uyarısı gösterilir. Aynı model iki aşamada
da yanılabilir. Bu kontroller insan değerlendirmesinin yerini tutmaz.

### Ölçüm

```sh
python llm/evaluate_asistan.py
python llm/evaluate_asistan.py --canli /tmp/asistan-olcum-13
python llm/evaluate_asistan.py --rapor /tmp/asistan-olcum-13
```

İlk komut yalnız seti kontrol eder. İkinci komut yeni bir dizin ister, API kotası
kullanır ve aynı servis fonksiyonunu profilsiz çağırır. Kural gereği yerelde
reddedilen sorular Gemini'ye gitmez. Model, kaynak özeti ve her yanıttaki arama
yöntemi kaydedilir. Kesilen koşu eksik bırakılır, hatayı giderip yeni dizinle
tekrarlayın. Sabit arama yöntemi kullanın. Beklenen yanıtlar modele gönderilmez.

[Ölçütlere](../belgeler/asistan_puanlama.md) göre 1–30 JSON yanıtlarını ve
orijinal çalışma kitabını iki kişiye ayrı ayrı verin. Her biri yalnız kendi boş
bir.json veya iki.json kopyasını doldursun. Etiketler Doğru, Kısmen doğru,
Yanlış, Uydurma. Her karara gerekçe ekleyin. İlk dosyaları koruyun. Uyuşmazlıkları
kaynak üzerinden inceleyin, gerekirse üçüncü kişi karar versin. nihai.json
içinde her kararın gerekçesini ve değişiklik nedenini belirtin. Son komut üç
tam dosya olmadan puan vermez. Sayısal ölçek ekip onayına tabidir.

### Bağımsız Excel formları

İlk iki JSON dosyası yerine aynı koşunun Degerlendirici-1.xlsx ve
Degerlendirici-2.xlsx dosyalarını kullanabilirsiniz. İki kişi ayrı kopyalarda
Kararlar sayfasının G ve H sütunlarına etiket ve gerekçe girer. Dosyaları
birbirleriyle paylaşmadan değerlendirme sorumlusuna teslim ederler.
Yanıt JSON dosyalarıyla aynı dizinde orijinal adlarıyla saklayın.

```sh
python llm/evaluate_asistan.py --karsilastir /tmp/asistan-olcum-13
python llm/evaluate_asistan.py --rapor /tmp/asistan-olcum-13 --excel
```

İlk komut iki form tamamlanana kadar yalnız ilerlemeyi ve eksik soru numaralarını
gösterir. Tamamlandığında ilk uyumu ve farklı etiketlerin gerekçelerini listeler.
İkinci komut ayrıca insan kararıyla doldurulmuş nihai.json gerektirir.
Araç Excel dosyalarını ve ilk kararları değiştirmez.

## Kişisel hazırlık planı (#14)

`POST /plan` için gövdede üç alan zorunludur.

- `profil` onaylı HouseholdProfile nesnesidir. Bilinmeyen alanları null bırakın.
- `uavtKodu` mahalle listesindeki metin biçimli koddur.
- `onaylandi` yalnızca kullanıcının onayından sonra true olmalıdır.

İstek onaysızsa 422, mahalle bilinmiyorsa 404, gerekli AFAD kanıtı eksikse 503 döner.
Risk eşleşmesi yoksa sınıf null kalır. 4 ve 5 sınıflarında ev içi güvenlik önce gösterilir.
Bu sıralama bir uygulama tercihidir. Bina güvenliği veya hasar tahmini üretmez.

Repo kökündeki Git dışı `.env` dosyasında `GEMINI_API_KEY` ve isteğe bağlı
`GEMINI_MODEL` (varsayılan gemini-3.1-flash-lite) kullanılır. Anahtarı mobil ortama eklemeyin.
Genel ihtiyaçların tamamı için yerel BM25 araması yapılır. Gemini aynı AFAD parçalarına
dayalı iki kısa ifadeden birini seçer. Profil, konum ve kullanıcı metni Gemini'ye gitmez.
Süreç belleğindeki ortak seçimler bütün haneler için tekrar kullanılır. Sunucu profil saklamaz.
Model metni veya kaynak üretmez. Seçim yoksa ilgili parçayla eşleşen ilk yerel ifade kullanılır.
Yanıttaki `yontem` alanı gemini, karma veya yerel olur. İlaç, doz veya tedavi önerilmez.
Gebelik ve ayrıntısı bilinmeyen ihtiyaçlar genel özel ihtiyaç hazırlığıyla sınırlıdır.
Kaynak sayfaları projedeki PDF'lerin fiziksel sayfalarıdır.

[Beş sentetik örnek](../belgeler/kisisel_plan_ornekleri.md) aynı genel seçimlerden üretilmiştir.
Otomatik kontroller için kökten `python -m pytest backend/tests/test_kisisel_plan.py` çalıştırın.
