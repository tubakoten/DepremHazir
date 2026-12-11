# Mahalle göreli deprem risk puanı — yöntem (v1)

Issue #2'nin teslimi. Hesabı yapan kod: `data/scripts/risk_score.py` (issue #6).
Çıktılar: `data/processed/mahalle_risk.csv`, `data/processed/risk_duyarlilik.md`.

## Özet

Her mahalle için 0–100 arası bir **göreli** puan ve 1–5 arası bir sınıf hesaplıyoruz.

- **Veri:** İBB'nin 2020 mahalle bazlı deprem senaryosu (Mw 7,5, gece) ve TÜİK 2025 mahalle nüfusu.
- **Göstergeler (3):** can güvenliği, barınma ihtiyacı, yapı hasarı şiddeti. Hepsi mahalle büyüklüğünden bağımsız oranlar.
- **Normalizasyon:** yüzdelik sıra (0–1).
- **Ağırlık:** eşit (her biri 1/3). **Birleştirme:** ağırlıklı ortalama × 100.
- **Sınıflama:** eşit sayılı beş dilim; her sınıfta 190 mahalle.
- **Duyarlılık:** Ağırlıklar veya normalizasyon değişince mahallelerin %79–90'ı aynı sınıfta kalıyor, neredeyse tamamı en fazla bir sınıf kayıyor.

Puanın cevapladığı soru şu: *"İBB'nin 2020 senaryosunda bu mahalle, İstanbul'daki diğer mahallelere göre ne kadar ağır etkileniyor?"*
Bu bir deprem tahmini değildir ve tek bir bina hakkında bilgi vermez.

---

## Veri hakkında doğrulanan iki bilgi

**1. Senaryo gece senaryosudur.** İBB–KOERI 2019 projesi Mw 7,5 deterministik senaryo için gece ve gündüz ayrı kayıp tahmini veriyor. Gece tahmini yaklaşık 14.150 can kaybı ve 8.100 ağır yaralı, gündüz tahmini yaklaşık 12.400 can kaybı ve 7.450 ağır yaralıdır [1].
Bizim CSV'nin toplamları 14.145 can kaybı ve 8.090 ağır yaralı. Yani veri **gece** senaryosudur. Projede gece nüfusu için nüfus sayımı verisi kullanılmış [1], dolayısıyla can kaybını **ikamet nüfusuna** bölmek tutarlıdır.

**2. `gecici_barinma` sütununun birimi hanedir.** İlçe kitapçıkları barınma ihtiyacını hane olarak veriyor ve kişiye çevirirken hane başına 3 kişi varsayıyor [4][5]. CSV'deki ilçe toplamları kitapçıklarla örtüşüyor (Avcılar: CSV 34.941, kitapçık 34.935 hane).
> Not: CSV'nin İstanbul toplamı (835.918 hane), proje raporundaki ~640 bin hane değerinden yüksek. Farkın nedeni bulunamadı. Göreli sıralamayı etkilemez, ama mutlak sayılar raporda yazılırken dikkat edilmeli.

---

## Soru 1 — Hangi göstergeleri kullanalım? Neden?

Uygulamanın kullanıcısı bir hane. Ona en anlamlı üç soru şunlar: *Can güvenliği ne durumda? Evimi terk etmek zorunda kalır mıyım? Bölgedeki binalar ne kadar ağır hasar görüyor?* Bu yüzden her soruya bir gösterge seçtik:

| Gösterge | Formül | Neden |
|---|---|---|
| **Can güvenliği** | (can kaybı + ağır yaralı) / nüfus × 1000 | Afet planlamasının birinci önceliği. Ağır yaralı da eklendi, çünkü can kaybı birçok mahallede 0 (950'nin 330'unda) ve tek başına ayırt edici değil. |
| **Barınma ihtiyacı** | geçici barınma ihtiyacı olan hane / nüfus × 1000 | Yerinden edilme olasılığı. Hane için en somut sonuçlardan biri ve uygulamanın toplanma alanı / buluşma noktası adımıyla doğrudan ilgili. |
| **Yapı hasarı şiddeti** | (çok ağır + ağır hasarlı bina) / hasarlı bina toplamı | Ağır ve çok ağır hasarlı binalar onarılamaz, yeniden yapılmaları gerekir [1]. Bina stoku ile zeminin ortak etkisini gösterir. |

**Kullanılmayanlar ve nedenleri**
- **Orta ve hafif hasar, hastanede tedavi, hafif yaralı:** Seçilen göstergelerle aynı yönde ve büyük ölçüde onlardan türeyen bilgiler. Eklemek aynı şeyi iki kez saymak olur.
- **Boru hasarları:** Sayılar çok küçük (çoğu mahallede 0–2). Mahalleleri ayırt etmiyor.
- **Ağır hasarlı bina / nüfus:** Denendi ve **reddedildi**. Tarihî yarımadadaki ticari mahallelerde çok az kişi yaşıyor ama çok bina var. Örneğin Fatih Sarıdemir'de 11 kişiye karşı 21 ağır hasarlı bina var; oran 1000 kişide 3.272'ye çıkıyor ve anlamsızlaşıyor. Toplam bina sayısı veride olmadığı için bunun yerine hasarlı binalar içindeki ağır hasar **payı** kullanıldı; bu pay nüfustan bağımsız.

Üç göstergenin Spearman korelasyonu 0,64–0,79. Aynı yönü gösteriyorlar ama birbirinin kopyası değiller; bileşik gösterge kurmak için istenen durum bu [2].

## Soru 2 — Ham sayı mı, oran mı?

**Oran.** Ham sayı mahallenin büyüklüğünü ölçer, riskini değil. 40 bin kişilik bir mahallede can kaybı sayısı doğal olarak 4 bin kişilik bir mahalleden yüksek çıkar. Ama orada yaşayan *bir kişi* için risk daha yüksek olmayabilir. JRC rehberi de karşılaştırma yapılırken göstergelerin nüfus gibi bir büyüklük ölçüsüyle ölçeklenmesini öneriyor [3].

Sınırlılık: Payda TÜİK **2025** nüfusu, senaryo ise **2019–2020** verisine dayanıyor. 2020'den sonra hızla büyüyen mahallelerde oranlar biraz düşük çıkabilir. İBB'nin kendi nüfus verisi açık veri setinde yok.

Küçük nüfus: Nüfusu 1000'in altında olan 136 mahallede (çoğu köy ve tarihî yarımada) oranlar küçük sayılara dayanıyor. Bu mahalleler `dusuk_nufus` ile işaretleniyor ve uygulama kullanıcıya ayrı bir uyarı gösteriyor.

## Soru 3 — Göstergeleri aynı ölçeğe nasıl getirelim?

**Yüzdelik sıra** kullanıyoruz: her mahallenin her göstergede İstanbul'daki 950 mahalle içindeki sırası, 0–1 arasına çevriliyor. OECD/JRC el kitabı sıralamayı da bir normalizasyon yöntemi olarak sayıyor [2].

Min-max yerine sıralamayı seçmemizin nedeni uç değerler. Örneğin barınma göstergesinde medyan 39, en yüksek değer ise 449. Min-max'te bu birkaç uç değer ölçeği belirler ve mahallelerin çoğu 0'a yakın bir yere sıkışır. Sıralama uç değerlerden etkilenmez.
Bedeli şu: iki mahalle arasındaki farkın *büyüklüğü* kaybolur, sadece sırası kalır. "Göreli risk" sorusu için bu kabul edilebilir.

Aynı değere sahip mahallelere (örneğin can kaybı 0 olan 330 mahalle) ortalama sıra verilir.
Min-max seçeneği duyarlılık analizinde denendi: mahallelerin %79'u aynı sınıfta kaldı, %99'u en fazla bir sınıf kaydı.

## Soru 4 — Ağırlıklar ne olsun? Neden?

**Eşit: her göstergeye 1/3.**

- Göstergelerin göreli önemi konusunda yerleşik bir uzlaşı veya bizim için geçerli bir uzman paneli yok. OECD/JRC el kitabı eşit ağırlığı yaygın yöntemlerden biri olarak sayıyor ve ağırlık şemasının hedef kitleye açıklanabilir olmasını öneriyor [2][3]. Cutter vd.'nin sosyal kırılganlık indeksi de (SoVI) bileşenleri ağırlıklandırmadan toplayan, toplamsal bir model kullanır [6].
- Örneğin "can kaybı %40" gibi ağırlıkları biz uydursaydık, puan bizim bilinçsiz tercihlerimizi yansıtırdı. Bunu savunmak eşit ağırlıktan zordur.
- **Ağırlıkların sonucu ne kadar değiştirdiği ölçüldü** (`risk_duyarlilik.md`). Herhangi bir göstergenin ağırlığı 0,50'ye çıkarılınca mahallelerin %85–90'ı aynı sınıfta kalıyor, %100'ü en fazla bir sınıf kayıyor. Yapı hasarı tamamen çıkarılınca %81'i aynı sınıfta kalıyor. Yani sonuç ağırlık seçimine aşırı duyarlı değil.

## Soru 5 — 5 sınıfa nasıl bölelim?

**Eşit sayılı dilimler (quantile, beşte bir):** Her sınıfta 190 mahalle var.

| Yöntem | Artı | Eksi |
|---|---|---|
| **Eşit sayılı dilim** (seçilen) | Anlatması kolay ("İstanbul mahallelerinin en çok etkilenen beşte biri"). Haritada her renk eşit sayıda mahallede kullanılır. Puan sıralamadan geldiği için yöntemle tutarlı. | Sınırdaki iki mahalle çok yakın puanla farklı sınıfa düşebilir. Uç değerler gizlenir. |
| Eşit aralık | Puan farkları korunur. | Uç değerler yüzünden mahallelerin çoğu bir iki sınıfa yığılır. |
| Doğal kırılma (Jenks) | Veri içindeki kümelere uyar. | Her veriye özgü eşikler üretir; açıklaması ve tekrar üretmesi zor. |

Brewer ve Pickle (2002), oran haritaları üzerinde yaptıkları deneyde haritayı doğru okuma görevlerinde quantile ile "minimum sınır hatası" yöntemlerinin en iyi, Jenks ile eşit aralığın belirgin şekilde daha kötü sonuç verdiğini buldu [7].

Sınıflar: 1 Çok düşük · 2 Düşük · 3 Orta · 4 Yüksek · 5 Çok yüksek.
"Çok düşük" de **görelidir**: bu mahallede de senaryoda hasar ve kayıp var, sadece İstanbul'un geri kalanına göre daha az.

## Soru 6 — "Bu bir tahmin değil" uyarısını kullanıcıya nasıl verelim?

Uygulamadaki risk kartı (`mobile/src/components/RiskCard.tsx`) şunları gösteriyor:
- **"Göreli risk" ifadesi** ve sınıfın anlamını anlatan bir cümle: *"İstanbul'daki mahalleler … 5 eşit gruba ayrıldı; Acıbadem 3. grupta (1 en az, 5 en çok etkilenen)."* Böylece kullanıcı "Orta"yı mutlak bir güvenlik ölçüsü sanmaz.
- **Uyarı metni (backend `uyari` alanı):** *"Bu sayılar İBB'nin 2020 deprem senaryosu (Mw 7,5, gece) sonuçlarıdır; bir tahmin veya kesin hasar beklentisi değildir. Binanızın durumu için uzman incelemesi gerekir."* Nüfusu 1000'in altındaki mahallelerde buna küçük sayılarla ilgili bir cümle eklenir.
- **Kaynak satırı:** İBB 2020, TÜİK 2025 ve bu yöntem belgesi.
- **Ham göstergeler** (hasarlı bina, barınma ihtiyacı olan hane, nüfus) sınıfın altında görünür. Kullanıcı sınıfın neye dayandığını görebilir.
- Bina tespiti için resmî yol kullanıcıya önerilmeli (İBB bina tespit başvurusu). Bu, plan ekranında bir adım olarak eklenecek.

Raporda kullanılacak bağlam: SoVI de göreli bir puandır; iki yerin puanları birbirinin katı olarak yorumlanamaz [6]. Bizim puan için de aynısı geçerli: 80 puanlı bir mahalle, 40 puanlı bir mahallenin "iki katı riskli" değildir.

---

## Örnek hesap — Kadıköy / Acıbadem (UAVT 40509)

Ham veri: nüfus 28.143 · çok ağır 9, ağır 20, orta 113, hafif 367 hasarlı bina · can kaybı 12, ağır yaralı 6 · geçici barınma 953 hane.

| Gösterge | Hesap | Değer | 950 içinde sıra | Yüzdelik |
|---|---|---|---|---|
| Can güvenliği | (12 + 6) / 28.143 × 1000 | 0,6396 | 592 | 592 / 950 = 0,6232 |
| Barınma | 953 / 28.143 × 1000 | 33,8628 | 423 | 423 / 950 = 0,4453 |
| Yapı hasarı | (9 + 20) / (9 + 20 + 113 + 367) | 0,0570 | 409 | 409 / 950 = 0,4305 |

Puan = 100 × (0,6232 + 0,4453 + 0,4305) / 3 = 100 × 0,4997 = **49,96**

3\. sınıfın puan aralığı 39,82–57,00 → **Sınıf 3 (Orta)**.

Kontrol: `python data/scripts/risk_score.py --ornek Kadıköy Acıbadem` aynı sonucu (49,96, sınıf 3) yazdırır. Backend testi de (`test_kadikoy_acibadem_gercek_ibb_sayilari`) bu değeri kontrol eder.

## Pilot ilçeler — göz kontrolü

| İlçe | Sınıf dağılımı (1→5) | En yüksek | En düşük |
|---|---|---|---|
| Kadıköy (21) | 0 · 8 · 4 · 9 · 0 | Zühtüpaşa 74,5 · Dumlupınar 73,4 · Eğitim 72,3 | Kozyatağı 27,1 · 19 Mayıs 29,1 |
| Maltepe (18) | 2 · 3 · 5 · 7 · 1 | Yalı 82,9 · Gülensu 74,0 · Esenkent 73,9 | Büyükbakkalköy 22,5 · Fındıklı 23,0 |

Tam liste: `python data/scripts/risk_score.py`. Issue #6'nın "göz kontrolü" kriteri için ekipten en az bir kişinin bu listeye bakıp beklenmedik bir sonuç olup olmadığını yazması gerekir.

## Bilinen sınırlılıklar

1. **Göreli puan:** İstanbul içindeki sırayı verir, mutlak riski vermez.
2. **Tek senaryo:** Mw 7,5 gece senaryosu. İBB'nin olasılıksal analizleri ve 15 simülasyon senaryosu [1] açık veri setinde yok.
3. **Dönem farkı:** Paydadaki nüfus 2025, senaryo 2019–2020.
4. **Toplam bina sayısı yok:** Hasarsız bina sayısı veride olmadığı için yapı hasarı "hasarlı binalar içindeki ağır hasar payı" olarak ölçüldü. Bu, hasar görme olasılığını değil şiddetini gösterir.
5. **Eşleşmeyen 11 mahalle:** UAVT ile eşleşmeyen 11 mahalleye puan verilmedi (`data/processed/eslesme_raporu.md`).
6. **Sosyal kırılganlık yok:** Yaş ve gelir gibi göstergeler yöntemde yok. Hane düzeyindeki ihtiyaçlar ayrıca hane profilinden (yaşlı, bebek, hareket desteği…) kişisel plana giriyor.

## Kaynaklar

1. İBB & Boğaziçi Üniversitesi KOERI (2019/2020). *Earthquake Loss Estimation for Istanbul Project* (İstanbul İli Olası Deprem Kayıp Tahminlerinin Güncellenmesi Projesi). https://depremzemin.ibb.istanbul/en/wp-content/uploads/2022/08/Earthquake-Loss-Estimation-for-Istanbul-Project.pdf
2. Nardo, M., Saisana, M., Saltelli, A., Tarantola, S., Hoffmann, A., Giovannini, E. (2008). *Handbook on Constructing Composite Indicators: Methodology and User Guide.* OECD / JRC. https://publications.jrc.ec.europa.eu/repository/handle/JRC47008
3. European Commission JRC, Competence Centre on Composite Indicators and Scoreboards. *10-step pocket guide to composite indicators and scoreboards.* https://knowledge4policy.ec.europa.eu/sites/default/files/10-step-pocket-guide-to-composite-indicators-and-scoreboards.pdf
4. İBB Deprem ve Zemin İnceleme Müdürlüğü. *Possible Earthquake Loss Estimates — District Booklets* (İlçe Olası Deprem Kayıp Tahmini Kitapçıkları). https://depremzemin.ibb.istanbul/en/possible-earthquake-loss-estimates-district-booklets
5. Milliyet (07.07.2020). İBB ilçe kitapçığı haberi: Avcılar 34.935 hane, hane başına 3 kişi kabulü. https://milliyet.com.tr/galeri/son-dakika-korkutan-tablo-iste-en-riskli-9-ilce-6253272/5
6. Cutter, S. L., Boruff, B. J., Shirley, W. L. (2003). Social Vulnerability to Environmental Hazards. *Social Science Quarterly*, 84(2), 242–261. https://doi.org/10.1111/1540-6237.8402002
7. Brewer, C. A., Pickle, L. (2002). Evaluation of Methods for Classifying Epidemiological Data on Choropleth Maps in Series. *Annals of the Association of American Geographers*, 92(4). https://doi.org/10.1111/1467-8306.00310
