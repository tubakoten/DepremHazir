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
| Veritabanı | PostgreSQL / PostGIS |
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
