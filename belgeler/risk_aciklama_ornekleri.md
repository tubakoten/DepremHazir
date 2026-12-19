# Risk açıklaması örnekleri (issue #24)

Oluşturma: 19.12.2026 23:46 · Model: GEMINI_MODEL (.env) · Her risk sınıfından bir mahalle (1 en düşük, 5 en yüksek).
Otomatik kontroller scriptin; son madde elle işaretlenir.

### Büyükbakkalköy (Maltepe) — göreli risk Çok düşük (1/5), puan 22.47

İlçe ortalaması (kodun hesapladığı): 52.1 · Risk kartının bekleme süresi: 1.1 sn

> Büyükbakkalköy mahallesinin göreli risk puanı, bağlı bulunduğu Maltepe ilçesinin genel ortalamasının altında yer almaktadır. Bu değerlendirme, İstanbul genelindeki mahallelerin birbirine göre kıyaslanmasıyla oluşturulan risk sınıflandırmasına dayanmaktadır. Olası bir depreme karşı hazırlıklı olmak için evinizdeki ağır eşyaları duvarlara sabitleyerek güvenli alanlar oluşturabilirsiniz. Bu bilgi İBB 2020 deprem senaryosuna (gece) dayanır, deprem tahmini değildir.

- [x] açıklama geldi
- [x] uyarıdaki yıl dışında rakam yok
- [x] uyarı cümlesi var
- [x] Elle kontrol: kartta olmayan bir bilgi yok, korkutucu ya da "binanız güvenli" gibi bir ifade yok

### Kozyatağı (Kadıköy) — göreli risk Düşük (2/5), puan 27.09

İlçe ortalaması (kodun hesapladığı): 51.2 · Risk kartının bekleme süresi: 0.9 sn

> Kozyatağı mahallesinin göreli risk durumu, İstanbul genelindeki mahalleler arasında yapılan karşılaştırmalı analizle belirlenmiştir. Mahallenin hesaplanan risk puanı, bağlı bulunduğu Kadıköy ilçesinin genel ortalamasının altında kalmaktadır. Olası bir depreme karşı hazırlıklı olmak için evinizdeki ağır eşyaları mutlaka duvarlara sabitleyin. Bu bilgi İBB 2020 deprem senaryosuna (gece) dayanır, deprem tahmini değildir.

- [x] açıklama geldi
- [x] uyarıdaki yıl dışında rakam yok
- [x] uyarı cümlesi var
- [x] Elle kontrol: kartta olmayan bir bilgi yok, korkutucu ya da "binanız güvenli" gibi bir ifade yok

### Acıbadem (Kadıköy) — göreli risk Orta (3/5), puan 49.96

İlçe ortalaması (kodun hesapladığı): 51.2 · Risk kartının bekleme süresi: 0.9 sn

> Acıbadem mahallesinin göreli risk puanı, bağlı bulunduğu Kadıköy ilçesinin genel ortalamasının biraz altında kalmaktadır. Bu değerlendirme, İstanbul genelindeki mahallelerin birbirine oranla sahip olduğu risk seviyeleri temel alınarak hesaplanmıştır. Olası bir deprem anında güvenliğinizi artırmak için evinizdeki ağır eşyaları mutlaka duvarlara sabitleyin. Bu bilgi İBB 2020 deprem senaryosuna (gece) dayanır, deprem tahmini değildir.

- [x] açıklama geldi
- [x] uyarıdaki yıl dışında rakam yok
- [x] uyarı cümlesi var
- [x] Elle kontrol: kartta olmayan bir bilgi yok, korkutucu ya da "binanız güvenli" gibi bir ifade yok

### Zühtüpaşa (Kadıköy) — göreli risk Yüksek (4/5), puan 74.46

İlçe ortalaması (kodun hesapladığı): 51.2 · Risk kartının bekleme süresi: 0.9 sn

> Zühtüpaşa mahallesinin göreli risk puanı, bağlı bulunduğu Kadıköy ilçesinin genel ortalamasının üzerinde yer almaktadır. Bu değerlendirme, İstanbul genelindeki tüm mahallelerin verileri karşılaştırılarak oluşturulan bir risk analizine dayanmaktadır. Olası bir depreme karşı hazırlıklı olmak için evinizdeki ağır eşyaları mutlaka duvarlara sabitleyin. Bu bilgi İBB 2020 deprem senaryosuna (gece) dayanır, deprem tahmini değildir.

- [x] açıklama geldi
- [x] uyarıdaki yıl dışında rakam yok
- [x] uyarı cümlesi var
- [x] Elle kontrol: kartta olmayan bir bilgi yok, korkutucu ya da "binanız güvenli" gibi bir ifade yok

### Yalı (Maltepe) — göreli risk Çok yüksek (5/5), puan 82.88

İlçe ortalaması (kodun hesapladığı): 52.1 · Risk kartının bekleme süresi: 0.8 sn

> Yalı Mahallesi'nin göreli risk puanı, bağlı bulunduğu Maltepe ilçesinin genel ortalamasının üzerinde hesaplanmıştır. Bu değerlendirme, İstanbul genelindeki mahallelerin birbirine oranla karşılaştırılması yöntemiyle belirlenmiştir. Olası bir depreme karşı hazırlıklı olmak için evinizdeki ağır eşyaları duvarlara sabitleyerek güvenli hale getirebilirsiniz. Bu bilgi İBB 2020 deprem senaryosuna (gece) dayanır, deprem tahmini değildir.

- [x] açıklama geldi
- [x] uyarıdaki yıl dışında rakam yok
- [x] uyarı cümlesi var
- [x] Elle kontrol: kartta olmayan bir bilgi yok, korkutucu ya da "binanız güvenli" gibi bir ifade yok

## Değerlendirme (elle, 19.12.2026)

- **Doğruluk:** 5 açıklamanın 5'inde ilçe ortalamasıyla karşılaştırma doğru yönde (altında/üstünde). Acıbadem'de fark küçük (49,96 / 51,2) ve açıklama bunu "biraz altında" diye doğru ifade ediyor.
- **Güvenlik:** Sayı uydurma, korkutucu ifade, "binanız güvenli" gibi bir iddia veya deprem tahmini yok. Uyarı cümlesi 5/5.
- **Bekleme:** Risk kartı 0,8–1,1 sn bekledi (backend yeni başlatılmış, önbellek boş). Kabul edilebilir; Gemini yavaşlarsa diye timeout'un 60 sn'den düşürülmesi yine önerilir.
- **Zayıf yan 1: Öneri hep aynı.** 5 mahallenin 5'inde de öneri "ağır eşyaları duvarlara sabitleyin". Çok düşük (1/5) ile çok yüksek (5/5) mahalle aynı tavsiyeyi alıyor. Yüksek sınıflarda bina incelemesi (ör. İBB bina tespit başvurusu) gibi daha uygun bir öneri beklenir.
- **Zayıf yan 2: Riskin nedeni söylenmiyor.** Açıklamalar yalnızca "ortalamanın altında/üstünde" diyor; riski hangi göstergenin (can güvenliği, barınma ihtiyacı, yapı hasarı şiddeti) yükselttiği söylenmiyor. Bu bilgi veride var (`g_can_guvenligi`, `g_barinma`, `g_yapi_hasari`).
- **Öneri (sonraki sürüm):** Prompt'a en yüksek göstergenin adı ve sınıfa göre seçilmiş öneri listesi verilmeli; model listeden birini seçsin. Böylece öneri hem çeşitlenir hem de kaynaklı kalır.
