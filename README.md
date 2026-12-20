# DepremHazır İstanbul

COME 491/492 bitirme projesi — Grup 37, Doğuş Üniversitesi
Danışman: Elif Erçelik

İstanbul'da yaşayan hanelerin depreme hazırlanmasına yardım eden mobil uygulama:
mahalle risk haritası, haneye özel AFAD temelli hazırlık planı, toplanma alanı ve yürüyüş rotası.

## Teknik yığın

| Katman | Teknoloji |
|---|---|
| Mobil | React Native / Expo |
| Backend | Python / FastAPI |
| Veri | CSV / GeoJSON, açılışta belleğe okunur (PostgreSQL / PostGIS geçişi COME 492'de planlı) |
| Veri işleme | pandas, GeoPandas, OSMnx |
| Hane profili çıkarma | Açık kaynak LLM, Ollama (qwen2.5:3b) |
| Kişisel plan + soru-cevap | Gemini, AFAD kaynaklarıyla RAG |

## Klasörler

```
mobile/       Expo (React Native) uygulaması — bkz. mobile/README.md
backend/      FastAPI: ilçe, mahalle ve İBB senaryo uçları — bkz. backend/README.md
llm/          Hane profili çıkarma: şema, Ollama scripti, doğruluk testi
data/raw/     Ham veri (değiştirilmez): İBB 2020 deprem senaryosu, TÜİK 2025 mahalle nüfusu,
              KAYNAKLAR.md (link, tarih, lisans), VERI_KONTROL_RAPORU.md
data/manual/  Elle girilmiş yardımcı veri (resmi değil): yaklaşık ilçe/pilot mahalle koordinatları
data/scripts/ Veri işleme: merge_ibb_tuik.py (İBB+TÜİK birleştirme), risk_score.py (göreli risk puanı)
data/processed/ Scriptlerin çıktıları (backend bunları okur)
belgeler/     Yöntem belgeleri (risk_yontemi.md)
```

## Çalıştırma (demo kurulumu)

Uygulama üç parçadan oluşur: **backend** (FastAPI), **Ollama** (hane profili için yerel LLM) ve **mobil uygulama** (Expo Go).
Hepsi aynı bilgisayarda çalışır; telefon bu bilgisayara aynı ağ üzerinden bağlanır.

Gereken: Python 3.12, Node.js (LTS), [Ollama](https://ollama.com), telefonda Expo Go, Gemini API anahtarı ([Google AI Studio](https://aistudio.google.com)).

### 1. Ortam ve anahtar (bir kez)

Repo kökünde:

```bash
python3.12 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt -r rag/requirements.txt
cp .env.example .env
```

`.env` içinde `GEMINI_API_KEY` değerini doldurun ve modeli yazın:

```
GEMINI_MODEL=gemini-3.1-flash-lite
```

Model boş kalırsa daha yavaş bir varsayılan model kullanılır ve asistan zaman aşımına düşebilir.
`.env` Git'e girmez; anahtarı hiçbir dosyaya, mesaja veya commit'e yazmayın.

Ollama modeli (bir kez):

```bash
ollama pull qwen2.5:3b
```

### 2. Backend

Ollama uygulaması açıkken, repo kökünde:

```bash
source .venv/bin/activate
python -m uvicorn main:app --app-dir backend --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` telefonun bağlanabilmesi için gereklidir. Açılışta terminalde
`Veri yüklendi: ...` ve `Ollama hazır: qwen2.5:3b ...` satırları görünmelidir.
Belgeler ve deneme ekranı: http://localhost:8000/docs

### 3. Mobil uygulama

Bilgisayarın IP adresini bulun (Mac: `ipconfig getifaddr en0`). `mobile/.env` dosyasını
`mobile/.env.example`'dan kopyalayıp şunları yazın:

```
EXPO_PUBLIC_DATA_SOURCE=api
EXPO_PUBLIC_API_URL=http://<bilgisayarın-ip-adresi>:8000
```

```bash
cd mobile
npm install
npx expo start -c
```

Telefonda Expo Go ile QR kodu okutun. Telefon ve bilgisayar aynı ağda olmalıdır.
Telefonun tarayıcısında `http://<bilgisayarın-ip-adresi>:8000/` açılıyorsa bağlantı tamamdır.

### İnternet gereksinimi

| Özellik | İnternet |
|---|---|
| Risk puanı, toplanma alanları, yürüyüş rotası | Gerekmez (veri bilgisayarda) |
| Harita altlığı (sokaklar) | Gerekir |
| Hane profili çıkarma | Gerekmez (Ollama yerel) |
| Asistan, kişisel plan, risk açıklaması | Gerekir (Gemini) |

Gemini'ye ulaşılamazsa risk kartı açıklamasız gösterilir (en fazla 8 sn beklenir).

### Sunum günü için not

Okul ağında cihazlar birbirini göremeyebilir. Telefonun kişisel erişim noktasını (hotspot) açıp
bilgisayarı ona bağlayın; IP adresi değişeceği için `mobile/.env`'yi güncelleyip `npx expo start -c` ile yeniden başlatın.

### Testler

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests rag/tests -q
cd mobile && npm run typecheck && node --test tests/*.test.cjs
```

Ayrıntılar: [backend/README.md](backend/README.md) · [mobile/README.md](mobile/README.md)

## LLM testi (llm/)

Gereken: [Ollama](https://ollama.com) 0.5+, Python 3.10+

```bash
cd llm
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen2.5:3b

# Tek metin
python extract.py "Eşim, ben ve 2 çocuğumuzla Kadıköy'de oturuyoruz"

# Test seti
python evaluate.py data/test_set.example.jsonl
python evaluate.py data/test_set.jsonl --models qwen2.5:3b llama3.2:3b qwen2.5:1.5b

# İki yöntemi karşılaştır: prompt (sadece LLM) vs hybrid (LLM kişileri listeler, kod hesaplar; varsayılan)
python evaluate.py data/test_set.jsonl --modes prompt hybrid

# İki sonucu karşılaştır (öncesi / sonrası)
python compare_results.py results/ONCEKI.json results/SONRAKI.json
```

Test seti formatı için `llm/data/test_set.example.jsonl` dosyasına bakın:
her satırda `id`, `category`, `text` ve şemadaki tüm alanları içeren `expected` olmalı (bilinmeyen alan = `null`).
Gerçek test seti: `llm/data/test_set.jsonl` (Begüm'ün 40 sentetik hanesi).

Ana ölçütler: **dolu alan doğruluğu** (beklenen değeri olan alanlardan kaçı doğru) ve **uydurma oranı**
(beklenen değeri null olan alanlardan kaçına değer yazıldı). Alanların çoğu null olduğu için genel doğruluk tek başına yanıltıcıdır.

## Ekip

- Tuba Köten
- Fatma Işıl Belek
- Rabia Güler
- İrem Ceran
- Begüm Karakoç

## AI Asistan (#13)

[Backend kurulumu ve 30 soruluk değerlendirme](backend/README.md#asistan-13) · [Mobil bağlantı](mobile/README.md#asistan-13)

Asistan, dört AFAD parçasından yanıt üretir ve kullanılan belge ile sayfayı gösterir.
Gemini anahtarı yalnız sunucuda tutulur. Gerçek kişisel bilgileri soruya yazmayın.
