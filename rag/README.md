# rag/ — AFAD kaynaklarında arama (#15)

Asistan (#13) ve kişisel plan (#14) cevaplarını AFAD belgelerine dayandırmak için. Her sonuçta belge adı,
sayfa ve bağlantı var; cevapta "Kaynak: Afet ve Acil Durum Çantası Nasıl Hazırlanmalı?, s. 1" gösterilebilir.

```python
from rag.search import search
search("bebeğim var, çantaya ne eklemeliyim?", k=4)
# [{"id", "belge", "kurum", "dosya", "sayfa", "url", "metin", "skor"}, ...]  skora göre azalan
```

## Backend'den kullanım (#13 asistan, #14 kişisel plan)

- Backend içinden: `import kaynaklar` → `kaynaklar.ara(soru, k=4)` → `{"parcalar", "aramaYontemi", "yedek"}`
  (`backend/kaynaklar.py`, `rag/search.py`'yi sarar). Uç: `POST /kaynaklar/ara {"soru", "k"}`.
- Tipler: `KaynakParca`, `KaynakAramaSonucu` (`backend/modeller.py` = `mobile/src/data/types.ts`).
- Asistan için kurallar:
  - Cevap yalnızca dönen parçalara dayanmalı ve kaynak göstermeli: `belge, s. sayfa` (+ `url`).
  - "Kaynaklarda yok" kararını skor eşiği değil, cevabı üreten model vermeli (ölçümde skor tek başına ayıramadı).
  - `ekipNotu: true` parça AFAD metni değildir; "AFAD'a göre" diye sunulmaz.
  - Gemini'ye serbest hane metni ve sağlık ayrıntısı gönderilmez (aşağıda Gizlilik).

## Dosyalar

| dosya | ne |
|---|---|
| `build_chunks.py` | `data/afad/*.pdf` → `data/chunks.jsonl` (356 parça). Yalnızca PDF'ler değişince çalıştırılır. |
| `data/chunks.jsonl` | Parçalar: id, dosya, belge, kurum, url, sayfa (fiziksel PDF sayfası, kapak = 1), metin. Repoda. |
| `search.py` | `search(soru, k=4, backend=None, fallback=True)`. Arka uç: `RAG_BACKEND` ya da `DEFAULT_BACKEND` (gemini). Ulaşılamazsa bm25'e düşer. |
| `evaluate_retrieval.py` | Rabia'nın test seti (`data/asistan_test.xlsx`, #16) ile arama kalitesi ölçümü. |
| `results/` | Ölçüm sonuçları (soru bazında ilk 4). |
| `data/index/` | Embedding vektörleri, ilk kullanımda oluşur. Git'e girmez. |
| `tests/` | `python -m pytest rag/tests -q` |

## Çalıştırma (repo kökünden)

```bash
pip install -r rag/requirements.txt
cp .env.example .env                                               # GEMINI_API_KEY'i doldur
python rag/search.py --indeks                                       # Gemini parça vektörleri, bir kez (~3-4 dk)
python rag/search.py "toplanma alanımı nereden öğrenirim"           # her sonuçta hangi arka uç kullanıldı yazar
python rag/evaluate_retrieval.py --backends bm25
```

Parçaları yeniden üretmek için Poppler gerekir: `brew install poppler`, sonra `python rag/build_chunks.py --kontrol`.

## Arka uçlar ve seçim

| arka uç | nerede | not |
|---|---|---|
| `bm25` | kod içinde, modelsiz | aksansız eşleştirme ("cantasina" = "çantasına"), kelimenin ilk 5 harfi kök |
| `ollama:nomic-embed-text` | Ollama, yerel, 274 MB | İngilizce ağırlıklı model |
| `ollama:nomic-embed-text-v2-moe` | Ollama, yerel, 958 MB | çok dilli, 512 token sınırı (parçalar ~800 karakter, sığıyor) |
| `ollama:bge-m3` | Ollama, yerel, 1,2 GB | çok dilli |
| `gemini:gemini-embedding-001` | Google API | `GEMINI_API_KEY` gerekir; sorular Google'a gider |

Seçim kuralı ölçümden önce yazıldı (`evaluate_retrieval.py` başında): en yüksek belge@4, eşitse sayfa@4;
fark 25 soruda 1 ya da daha azsa yerel/ücretsiz olan tercih edilir.

Ölçüm (14 Aralık, Tuba'nın Mac'i, 25 "kaynakta var" sorusu; "ayrım" = "kaynakta yok" sorularının en
yüksek skorundan daha yüksek skor alan "var" sorusu sayısı):

| arka uç | belge@1 | belge@4 | sayfa@4 | MRR@10 | ayrım | indeks / sorgu |
|---|---|---|---|---|---|---|
| **bm25** | %64,0 | **%92,0 (23/25)** | %84,0 (21/25) | 0,759 | 6/25 | 0,03 sn / <0,01 sn |
| ollama:bge-m3 | %64,0 | **%92,0 (23/25)** | %88,0 (22/25) | 0,760 | 14/25 | 36 sn / 0,04 sn |
| ollama:nomic-embed-text-v2-moe | %48,0 | %76,0 (19/25) | %68,0 (17/25) | 0,615 | 8/25 | 20 sn / 0,04 sn |
| ollama:nomic-embed-text | %52,0 | %60,0 (15/25) | %48,0 (12/25) | 0,567 | 2/25 | 19 sn / 0,02 sn |
| **gemini:gemini-embedding-001** | %80,0 | **%100 (25/25)** | **%100 (25/25)** | 0,887 | 22/25 | 202 sn / 0,40 sn |

**Karar (kurala göre): `gemini:gemini-embedding-001`.** belge@4'te 25/25; en yakın rakipler (bm25, bge-m3) 23/25,
fark 2 soru > kuraldaki 1 soruluk gürültü sınırı. (Gemini ölçülmeden önce kural bm25'i seçiyordu.)

Gemini varsayılan olunca:
- **Yedek:** Anahtar yoksa, internet yoksa, indeks kurulmamışsa ya da Gemini hata/429 verirse arama beklemeden
  `bm25`'e düşer; sonuçların `arka_uc` alanı hangisinin kullanıldığını söyler (soru metni loglanmaz).
  Soru sırasında Gemini'ye tek deneme, 10 sn zaman aşımı. Ölçüm scripti yedeğe düşmez (`fallback=False`).
- **İndeks:** Kullanıcı isteğinde vektörleme yapılmaz; `python rag/search.py --indeks` ile önceden kurulur.
  Her ekip üyesi kendi anahtarıyla bir kez çalıştırır; `chunks.jsonl` değişince tekrar.
- **Gizlilik:** Arama sorusu Google'a gider. Asistan cevabı zaten Gemini'yle üreteceği için yeni bir açık değil.
  Ücretsiz katmanda girdiler insan incelemesine açık olabilir → serbest hane metni ve sağlık ayrıntısı gönderilmez;
  kişisel plan (#14) yalnızca yapılandırılmış alanlarla arar.

Bulgular:
- `nomic-embed-text` (İngilizce ağırlıklı) Türkçe sorularda BM25'in çok gerisinde.
- Gemini dışında: BM25 ve bge-m3 farklı soruları kaçırıyor: BM25 anlam eşleşmesinde (s.1 "kapıya mı koşayım" ↔ "çıkışlara koşmayın", s.11),
  bge-m3 aksansız/yazım hatalı soruda (s.2 "afet cantasina ne koyim") ve s.6'da. Birlikte 25/25 doğru belge.
  → Yerel (çevrimdışı) seçenek gerekirse: BM25 + bge-m3 hibrit. Bu 25 soruya bakılarak önerildiği için
  yeni, hiç kullanılmamış sorularla ölçülmeli.
- 25 soru küçük bir set ve Gemini burada tavanda; yeni sorularla (ayrılmış set) teyit edilmeli.
- "Kaynakta yok" eşiği: Gemini'de "yok" sorularının en yükseği 0,708, "var" sorularının 22/25'i bunun üstünde,
  ama en düşük "var" 0,640. Skor eşiği tek başına yetmez; karar cevabı üreten modelde (asistan #13).

## Veri notları

- **Bozuk Türkçe karakterler:** 2011 tarihli iki kitapçıkta (engelliler, eşya sabitleme) harfler tutarlı biçimde
  kaymış ("kiëinin" = kişinin). `TR_FIX` eşlemesi düzeltiyor; OCR gerekmedi. Kontrol: `--kontrol` "kalan bozuk karakter: yok".
- **Atlanan sayfa:** Engelliler kitapçığı s. 21 (kontrol listesi tablosu). Metin katmanı kurtarılamıyor
  (ı yerine "2", ş/ğ/İ düşmüş). Test setinde bu sayfaya dayanan soru yok. Yalnızca görsel olan sayfalar (kapak vb.) da atlanıyor.
- **Ekip notu:** `afad_guvenli_yasam_deprem_guncel.pdf` s. 9'da AFAD metni olmayan, sonradan eklenmiş bir satır var:
  "GÜNCELLEME (12.12.2026): Tüm acil durumlar için tek numara 112…". Ayrı parça olarak tutuluyor ve kaynağı
  "Ekip notu (12.12.2026)" diye gösteriliyor; asistan bunu AFAD'ın sözü gibi sunmamalı.
- **Temizlenenler:** tarayıcı başlığı/alt bilgisi (web'den yazdırılan iki sayfa), matbaa izleri ("…PM Page 4 C Composite"),
  görsel numaraları. Telefon numaraları korunuyor.
- **Telif:** `data/afad/KAYNAKLAR.md`'ye göre iki 2011 kitapçığının izinsiz çoğaltılması kısıtlı. `chunks.jsonl` bu metinleri
  içeriyor; PDF'lerle aynı durumda. Repo açık olursa ikisi de çıkarılmalı ya da izin alınmalı.
