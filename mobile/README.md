# DepremHazır İstanbul — Mobil (Expo)

Expo SDK 58 · Expo Router · TypeScript. Expo Go ile çalışır (ek native modül yok).

## Çalıştırma

```bash
cd mobile
npm install
npx expo start          # QR kodu Expo Go ile okutun (telefon ve bilgisayar aynı Wi-Fi'da)
```

Telefon bağlanamazsa: `npx expo start --tunnel`.
Expo Go uygulamasının SDK 58'i desteklediğinden emin olun (mağazadan güncelleyin).

## Klasör yapısı

```
src/
  app/                    # Expo Router — her dosya bir ekran
    _layout.tsx           # fontlar, durum sağlayıcı, kök Stack
    index.tsx             # duruma göre yönlendirme
    hosgeldin.tsx         # karşılama
    giris.tsx             # kayıt ol / giriş yap (?mod=kayit|giris)
    kurulum/              # ilk kurulum: konum (1/3) → hane (2/3) → hane-kontrol → ozet (3/3)
    (tabs)/               # ana-sayfa · hazirlik · harita · asistan · profil
  theme/                  # renkler, yazı tipleri, boşluklar — ekranlarda hex yazmayın
  components/             # ortak UI (Button, Card, TextField, RiskCard, ...)
  state/AppState.tsx      # oturum boyunca bellekte tutulan durum (demo)
  data/
    types.ts              # veri sözleşmesi (İBB CSV, toplanma alanları, hane şeması v2 ile hizalı)
    repositories.ts       # ekranların veri aldığı TEK yer: mock ↔ api
    mock/                 # sahte veri
    http.ts               # fetch + çevrimdışı önbellek
  lib/                    # plan/çanta mantığı, hane yardımcıları, utils
```

## Sahte veriden gerçek veriye geçiş

Ekranlar veri kaynağını bilmez; yalnızca `data/repositories.ts` içindeki `konumRepo`, `riskRepo`,
`toplanmaRepo`, `haneRepo`, `asistanRepo` nesnelerini çağırır.

1. `.env.example` → `.env` olarak kopyalayın.
2. `EXPO_PUBLIC_DATA_SOURCE=api` ve `EXPO_PUBLIC_API_URL=http://<bilgisayar-ip>:8000` yazın
   (telefonda `localhost` çalışmaz).
3. `npx expo start -c` ile yeniden başlatın.

FastAPI'nin sağlaması gereken uçlar (`repositories.ts` başında da yazıyor):

| Uç | Döner | Kaynak |
|---|---|---|
| `GET /ilceler` | `Ilce[]` | |
| `GET /ilceler/{ilceId}/mahalleler` | `Mahalle[]` | |
| `GET /mahalleler/{mahalleId}/risk` | `MahalleRisk` | İBB deprem senaryosu + TÜİK nüfus (UAVT ile) |
| `GET /mahalleler/{mahalleId}/toplanma-alanlari` | `ToplanmaAlani[]` | toplanma_alanlari.xlsx + OSM |
| `POST /hane/cikar` `{metin}` | `HouseholdProfile` | llm/extract.py (hibrit) |
| `POST /asistan/sor` `{soru, profil}` | `AsistanCevap` | Gemini + AFAD RAG |

JSON alan adları `src/data/types.ts` ile birebir aynı olmalı.

## Kontrol

```bash
npx tsc --noEmit
```

## Asistan 13

Yerel .env.local içinde EXPO_PUBLIC_DATA_SOURCE=api ve
EXPO_PUBLIC_API_URL=http://localhost:8000 kullanın. Fiziksel telefonda localhost
yerine bilgisayarın yerel ağ adresini, Android emülatöründe 10.0.2.2 kullanın.
Expo'yu yeniden başlatın. Demo için veri kaynağını mock yapın. Anahtar yalnız backend'dedir.
Kişisel veri içermeyen bir soru sorun. Kaynak adına dokunup belgeyi kontrol edin.
Ağ kapalıyken uyarı görünmeli, soru düzenlenebilmeli ve yeniden gönderilebilmelidir.
Mobil klasöründe `node --test tests/asistan.test.cjs` ve `npm run typecheck` çalıştırın.

## Hazırlık sekmesi (#14)

API modunda mahalle seçip hane bilgilerini onayladıktan sonra Hazırlık → Kişisel planımı oluştur
düğmesine dokunun. Plan telefonun belleğinde tutulur. Hane veya mahalle değişince yeniden oluşturun.
Sunucuya ulaşılamazsa yeniden deneyebilir, adım takibini ve çanta listesini kullanabilirsiniz.
Geliştirme ortamında yalnızca sentetik profil kullanın. Bağlantı testi için
`node --test tests/kisiselPlan.test.cjs` çalıştırın.
