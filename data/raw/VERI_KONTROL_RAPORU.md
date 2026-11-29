# VERİ KONTROL RAPORU

## Kapsam ve yöntem

İki kaynak CSV salt okunur incelendi; kaynak dosyaların değerleri değiştirilmedi. TÜİK dışa aktarımında ilk beş açıklama/üst bilgi satırı ayrılarak 961 kayıt işlendi. Kod karşılaştırması UAVT üzerinden yapıldı. İlçe/mahalle metin karşılaştırmasında yalnızca büyük-küçük harf, Türkçe harflerin aksanları ve boşluk/noktalama farklılıkları normalize edildi; ham etiketler korundu. Aynı ilçe+mahalle adına sahip tekil kayıtlar, kodlar farklı olduğunda ayrıca olası ad eşleşmesi olarak raporlandı; UAVT eşleşmesi sayılmadı.

## Özet bulgular

|Kontrol|İBB 2020|TÜİK 2025|Sonuç|
|---|---|---|---|
|Mahalle/kayıt satırı|959|961|TÜİK’te net 2 fazla kayıt|
|Boş/eksik zorunlu alan|0|0|Tespit edilmedi|
|Tekrarlanan UAVT kodu|0|0|Tespit edilmedi|
|Geçersiz/negatif sayısal değer|0|0|Tespit edilmedi|
|Tam UAVT kodu eşleşmesi|950|—|950 kayıt|
|UAVT farklı, tekil ilçe+mahalle adı eşleşmesi|8|—|8 kayıt; idari sınır eşitliği kanıtı değildir|
|Eşleşmeyen kaynak satırı|1|3|İBB 1; TÜİK 3 (adı aşağıda)|
|Aynı UAVT, ilçe/mahalle etiketi farklı|41|—|41 kayıt; ad farkları aşağıda|

İBB’de 959, TÜİK’te 961 kayıt olmasının açıklaması: 8 eski İBB UAVT kodu TÜİK’te aynı ilçe/mahalle adıyla yeni UAVT kodu altında bulunur (bu kayıtlar eşleşmeyen İBB satırı sayılmaz, fakat tam kod eşleşmesi de değildir); İBB’de ayrı satırı bulunmayan 3 TÜİK mahallesi vardır; ayrıca İBB’deki eski Ümraniye Saray kaydı TÜİK’te aynı mahalle adıyla yoktur. Bu nedenle net sayı farkı 2’dir (961−959); fark yalnızca üç yeni mahalleden kaynaklanıyor gibi yorumlanmamalıdır.

## UAVT kodu farklı, ad üzerinden tekil eşleşen 8 kayıt

|İlçe|Mahalle|İBB UAVT|TÜİK UAVT|
|---|---|---|---|
|BEYKOZ|POYRAZKÖY|16634|191719|
|SİLİVRİ|BÜYÜK KILIÇLI|16775|191849|
|SİLİVRİ|BÜYÜK SİNEKLİ|16771|191843|
|SİLİVRİ|FENER|16765|191839|
|SİLİVRİ|KÜÇÜK SİNEKLİ|16779|191857|
|ŞİLE|BOZGOCA|16785|191865|
|ŞİLE|GÖKMAŞLI|16807|191907|
|ŞİLE|TEKE|16816|191925|

Bu ad eşleşmeleri yalnızca isim/ilçe karşılaştırmasıdır. Sınırların aynı kaldığı gösterilmedi; nüfus/hasar dağıtımı veya resmî kod eşleşmesi olarak kullanılmamalıdır.

## Eşleşmeyen kayıtlar

### İBB’de olup TÜİK 2025’te eşleşmeyen 1 kayıt

|İlçe|Mahalle|İBB UAVT|Not|
|---|---|---|---|
|ÜMRANİYE|SARAY|98701|TÜİK 2025’te aynı UAVT veya aynı ilçe+mahalle adına sahip satır yok; nüfus değeri eklenmedi.|

### TÜİK’te olup İBB 2020 senaryo dosyasında eşleşmeyen 3 kayıt

|İlçe|Mahalle|TÜİK UAVT|Not|
|---|---|---|---|
|Esenler|15 Temmuz|317396|İBB 2020 dosyasında bu UAVT veya aynı ilçe+mahalle adına sahip satır yok; senaryo değeri türetilmedi.|
|Eyüpsultan|5.Levent|116251|İBB 2020 dosyasında bu UAVT veya aynı ilçe+mahalle adına sahip satır yok; senaryo değeri türetilmedi.|
|Ümraniye|Finanskent|199721|İBB 2020 dosyasında bu UAVT veya aynı ilçe+mahalle adına sahip satır yok; senaryo değeri türetilmedi.|

## Aynı UAVT kodunda farklı ilçe/mahalle etiketi bulunan kayıtlar

Aşağıdaki 41 satır UAVT koduyla aynı kayda bağlanır, ancak kaynaklardaki ilçe ve/veya mahalle yazımı normalize edildikten sonra da farklıdır. Kod eşitliği korunarak adlar kendiliğinden düzeltilmemiştir; değişiklik/alternatif ad olarak araştırma gerektirir.

|UAVT|İBB ilçe|İBB mahalle|TÜİK ilçe|TÜİK mahalle|
|---|---|---|---|---|
|40169|BAĞCILAR|EVREN|Bağcılar|15 Temmuz|
|40204|BAYRAMPAŞA|ORTAMAHALLE|Bayrampaşa|Orta|
|40259|BEYKOZ|ÇİFTLİK|Beykoz|Çavuşbaşı Çiftlik|
|40354|ESENLER|HAVAALANI|Esenler|Atışalanı|
|40358|EYÜP|AKŞEMSETTİN|Eyüpsultan|Akşemsettin|
|40359|EYÜP|ALİBEYKÖY|Eyüpsultan|Alibeyköy|
|40360|EYÜP|ÇIRÇIR|Eyüpsultan|Çırçır|
|40361|EYÜP|DEFTERDAR|Eyüpsultan|Defterdar|
|40362|EYÜP|DÜĞMECİLER|Eyüpsultan|Düğmeciler|
|40363|EYÜP|EMNİYETTEPE|Eyüpsultan|Emniyettepe|
|40364|EYÜP|ESENTEPE|Eyüpsultan|Esentepe|
|40365|EYÜP|MERKEZ|Eyüpsultan|Merkez|
|40366|EYÜP|GÜZELTEPE|Eyüpsultan|Güzeltepe|
|40367|EYÜP|İSLAMBEY|Eyüpsultan|İslambey|
|40368|EYÜP|KARADOLAP|Eyüpsultan|Karadolap|
|40369|EYÜP|MİMAR SİNAN|Eyüpsultan|Mimar Sinan|
|40370|EYÜP|MİTHATPAŞA|Eyüpsultan|Mithatpaşa|
|40371|EYÜP|NİŞANCI|Eyüpsultan|Nişancı|
|40372|EYÜP|RAMİ CUMA|Eyüpsultan|Rami Cuma|
|40373|EYÜP|RAMİ YENİ|Eyüpsultan|Rami Yeni|
|40374|EYÜP|SAKARYA|Eyüpsultan|Sakarya|
|40375|EYÜP|SİLAHTARAĞA|Eyüpsultan|Silahtarağa|
|40376|EYÜP|TOPÇULAR|Eyüpsultan|Topçular|
|40378|EYÜP|YEŞİLPINAR|Eyüpsultan|Yeşilpınar|
|40379|EYÜP|GÖKTÜRK MERKEZ|Eyüpsultan|Göktürk Merkez|
|40855|ESENYURT|BAĞLARÇEŞME|Esenyurt|Merkez|
|40887|BÜYÜKÇEKMECE|MİMAR SİNAN MERKEZ|Büyükçekmece|Mimarsinan|
|40930|SİLİVRİ|BALABAN|Silivri|Çanta Balaban|
|40931|SİLİVRİ|SANCAKTEPE|Silivri|Çanta Sancaktepe|
|40933|SİLİVRİ|FEVZİPAŞA|Silivri|Değirmenköy Fevzipaşa|
|40934|SİLİVRİ|İSMETPAŞA|Silivri|Değirmenköy İsmetpaşa|
|40936|SİLİVRİ|KAVAKLI|Silivri|Kavaklı İstiklal|
|40937|SİLİVRİ|HÜRRİYET|Silivri|Kavaklı Hürriyet|
|191727|BEYKOZ|CUMHURİYET|Beykoz|Cumhuriyetköy|
|191741|EYÜP|AĞAÇLI|Eyüpsultan|Ağaçlı|
|191743|EYÜP|AKPINAR|Eyüpsultan|Akpınar|
|191745|EYÜP|ÇİFTALAN|Eyüpsultan|Çiftalan|
|191747|EYÜP|IŞIKLAR|Eyüpsultan|Işıklar|
|191749|EYÜP|İHSANİYE|Eyüpsultan|İhsaniye|
|191751|EYÜP|ODAYERİ|Eyüpsultan|Odayeri|
|191753|EYÜP|PİRİNÇÇİ|Eyüpsultan|Pirinççi|

## Orijinallik, eksiklik ve tekrar kontrolü

- İBB kaynak CSV’sinde başlık haricinde 959 satır; TÜİK kaynak dışa aktarımında 5 üst bilgi satırı, 961 veri satırı ve sonda bir boş satır bulundu. Temiz TÜİK dosyasında sadece 961 kayıt bulunur.
- Her iki kaynakta UAVT kodu tekildir; zorunlu alanlar doludur. İBB’nin sayım/senaryo alanlarında geçersiz veya negatif değer tespit edilmedi. TÜİK nüfus değerlerinin tümü tam sayıdır; temiz CSV’ye tam sayı olarak yazıldı.
- İBB ham dosyası ile TÜİK özgün MEDAS dosyası yeni ZIP’e aynen kopyalandı; temiz TÜİK tablosu ayrı dosyada oluşturuldu. Kaynak dosyaların içeriği üzerine yazılmadı.
- Dönemler farklıdır: senaryo 2020, nüfus 2025. Eşleşme, 2020 senaryo sonucunun 2025 idari mahalle sınırlarına yeniden dağıtıldığı anlamına gelmez.
- Eşleşmeyen satırlara nüfus veya senaryo tahmini eklenmedi.

