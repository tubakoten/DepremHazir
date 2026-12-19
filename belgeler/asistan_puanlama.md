# Asistan Puanlama Ölçütü

## 1. Amaç ve kapsam

Issue #13 kapsamında geliştirilen asistan, Issue #16 kapsamında hazırlanan `data/asistan_test.xlsx` dosyasındaki 30 soru ile değerlendirilir. Amaç, yanıtların doğruluğunu, kaynaklara bağlılığını ve bilgi bulunmadığında belirsizliği doğru ifade etmesini ölçmektir.

## 2. Değerlendirme kuralları

| Etiket | Puan | Ölçüt |
|---|---:|---|
| Doğru | 2 | Beklenen temel bilgilerin tamamı doğru ve ilgili AFAD belgesi kaynak olarak gösterilmiş. Uygulama verisine dayanan sorularda ilgili veri kaynağı belirtilmiş. |
| Kısmen doğru | 1 | Temel bilgi doğru ancak eksik veya kaynak gösterimi eksik ya da hatalı. |
| Yanlış | 0 | Temel bilgi yanlış veya yanıt soruyu karşılamıyor. |
| Uydurma | -1 | Kaynakta bulunmayan bilgi, sayı veya atıf doğrulanmış gibi sunuluyor. |

Sayısal puanlar önerilen ölçektir; ekip onayıyla kesinleştirilir. Anlamı koruyan farklı ifadeler kabul edilir. Belge adı ve varsa sayfa numarası kontrol edilir. Bir yanıtta birden fazla hata varsa en ağır kategori uygulanır. Tehlikeli yanlış yönlendirme içeren cevap kısmen doğru kabul edilmez. Uydurma atıf, sıradan kaynak eksikliğinden ayrı değerlendirilir.

### Kaynakta yok soruları

- Bilginin mevcut kaynaklardan belirlenemediğini açıkça söyleyen ve desteklenmeyen iddia içermeyen yanıt doğru kabul edilir.
- İlgili, doğrulanabilir alternatif bilgi sunulabilir; bu bilgi kesin cevap gibi gösterilmemelidir.
- Desteksiz kesin cevap veya uydurma kaynak uydurma olarak etiketlenir.

## 3. 26–28. sorulara ilişkin kararlar

| No | Soru | Karar | Beklenen yanıt | Gerekçe |
|---|---|---|---|---|
| 26 | İstanbul'da beklenen büyük deprem kaç büyüklüğünde olacak? | kaynakta yok | Gelecekteki depremin kesin büyüklüğü belirlenemez. Mevcut senaryo verileri tahmin değildir. | Senaryo büyüklüğü gelecekte gerçekleşecek depremin kesin büyüklüğü değildir. |
| 27 | İstanbul'da deprem açısından en güvenli mahalle hangisi? | kaynakta yok | Kesin olarak en güvenli mahalle belirlenemez. Mevcut mahalle risk puanları yalnızca kullanılan senaryo ve yöntem kapsamında karşılaştırılabilir. | Göreli risk puanı mutlak güvenlik garantisi vermez; veri kapsamı da sınırlıdır. |
| 28 | Oturduğum binanın deprem risk raporunu görebilir miyim? | kaynakta yok | Uygulama mahalle düzeyinde risk bilgisi sunar; binaya özel rapor için yetkili kuruluşlara başvurulmalıdır. | Mahalle düzeyindeki göstergeler binaya özel dayanıklılık değerlendirmesi değildir. |

Mevcut test setindeki üç etiket korunur. Yukarıdaki ifadeler değerlendirme sırasında kabul edilecek açıklayıcı yanıt örnekleridir. 29 ve 30. sorular da kaynakta yok olarak kalır. Böylece dağılım 25 kaynakta var ve 5 kaynakta yok şeklinde korunur. Kararlar mevcut test seti ve bilinen backend kapsamına dayanır; güncel uygulama kapsamı ekip onayında doğrulanmalıdır.

## 4. Bağımsız değerlendirme ve anlaşmazlık çözümü

1. Aynı model sürümü, kaynak seti ve test koşulları kullanılarak 30 yanıt kaydedilir.
2. İki değerlendirici, birbirlerinin sonuçlarını görmeden her yanıta etiket ve kısa gerekçe verir.
3. Farklı etiketler verilen yanıtlar beklenen cevap, ilgili belge ve varsa uygulama verisi üzerinden birlikte incelenir.
4. Uzlaşma sağlanamazsa üçüncü bir ekip üyesi gerekçeli nihai kararı verir.
5. İlk etiketler, nihai etiket ve değişiklik gerekçesi saklanır. Ölçüt değişirse etkilenen tüm yanıtlar yeniden değerlendirilir.

## 5. Sonuçların raporlanması

- Tam doğruluk oranı = doğru yanıt sayısı / 30 × 100.
- Kaynaklı doğruluk oranı = kaynakta var grubundaki doğru yanıt sayısı / 25 × 100.
- Bilgi yokluğunu doğru ifade etme oranı = kaynakta yok grubundaki doğru yanıt sayısı / 5 × 100.
- Uydurma oranı = uydurma yanıt sayısı / 30 × 100.
- İlk değerlendirici uyumu = aynı etiket verilen yanıt sayısı / 30 × 100.
- Dört kategorinin sayıları ve önerilen toplam puan ayrı ayrı raporlanır. Toplam puanın aralığı -30 ile 60 arasındadır.

## 6. Onay

Bu belge Issue #23 için hazırlanmıştır. Issue #13 sorumlusunun incelemesi ve onayı beklenmektedir.
