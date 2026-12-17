# Kuş uçuşu vs yürüme mesafesi — toplanma alanları

`data/scripts/rota_olcumu.py` ile üretildi. Başlangıç: 39 pilot mahallenin merkezi (OSM poligonunun ağırlık merkezi). Her mahalle için kuş uçuşu en yakın 5 toplanma alanı. Yürüme: OSM yaya ağı (`data/processed/yuruyus_agi.graphml`), backend'deki `yuruyus.py` ile aynı kural.

**Karar kuralı (ölçümden önce yazıldı):** birinci alan en az 4 mahallede değişirse ve bu mahallelerde kuş uçuşu birincisine yürümek ortalama en az 100 m fazla ise liste yürüme mesafesine göre sıralanır.

## Özet

| Ölçüt | Değer |
|---|---|
| Kuş uçuşu birincisi ≠ yürüme birincisi | **7 / 39 mahalle** (%18) |
| Bu mahallelerde kuş uçuşu birincisi kaç m fazla yürütüyor | ortalama 131 m, en çok 422 m |
| Yürüme / kuş uçuşu (kapıdan kapıya, 195 çift) | ortalama **1.78×**, medyan 1.56× |
| Aynı oran, kuş uçuşu ≥ 100 m olan 190 çift | ortalama 1.67×, medyan 1.55× |
| Yalnızca ağ üzerindeki yol / kuş uçuşu (≥ 100 m) | ortalama 1.49×, medyan 1.39× |
| Gerçek yürüme birincisi kuş uçuşu ilk 5'in dışında | 0 mahalle |
| Rota bulunamayan çift | 0 / 195 |
| Kuş uçuşu birincisine rota yok | 0 mahalle |

**Karar: yürüme mesafesine göre sırala.**

## Birincisi değişen mahalleler

| Mahalle | Kuş uçuşu birincisi (kuş / yürüme) | Yürüme birincisi (kuş / yürüme) | Fazla yürüme |
|---|---|---|---|
| Dumlupınar (kadikoy) | Ahmet Sani Gezici Çok Programlı Anadolu Lisesi (299 / 940 m) | Tepe Camii Avlusu (445 / 518 m) | 422 m |
| Acıbadem (kadikoy) | Ahmet Süt Camii (371 / 846 m) | Mehtap Bülbül Parkı (382 / 658 m) | 188 m |
| Altayçeşme (maltepe) | Sanatçılar Parkı (135 / 321 m) | Altayçeşme İlkokulu (142 / 187 m) | 134 m |
| Koşuyolu (kadikoy) | Manolya Parkı (95 / 369 m) | Koşuyolu Parkı (97 / 256 m) | 113 m |
| Fenerbahçe (kadikoy) | Nurettin Teksan Orta Okulu (23 / 391 m) | Behice Yazgan Parkı (203 / 346 m) | 45 m |
| Feneryolu (kadikoy) | 26 Mart Parkı (268 / 439 m) | Mustafa Aykın İlkokulu (315 / 427 m) | 12 m |
| Girne (maltepe) | Mehmet Salih Bal Mesleki Ve Teknik Anadolu Lisesi (148 / 204 m) | Narlıpınar Parkı (160 / 203 m) | 1 m |

## En uç örnekler: yürüme / kuş uçuşu oranı en yüksek 8 çift (kuş uçuşu ≥ 100 m)

| Mahalle | Alan | Kuş uçuşu | Yürüme | Oran |
|---|---|---|---|---|
| Gülsuyu | 2 Temmuz Parkı (Esenkent) | 373 m | 1757 m | 4.71× |
| Suadiye | Suadiye Camii (Suadiye) | 211 m | 863 m | 4.09× |
| Zümrütevler | Üçyürek Parkı (Zümrütevler) | 450 m | 1631 m | 3.62× |
| Dumlupınar | Ahmet Sani Gezici Çok Programlı Anadolu Lisesi (Dumlupınar) | 299 m | 940 m | 3.14× |
| Yalı | Maltepe Hasan Polat Stadyumu (Yalı) | 135 m | 391 m | 2.90× |
| Fikirtepe | Tepe Camii Avlusu (Fikirtepe) | 294 m | 826 m | 2.81× |
| Hasanpaşa | Kadıköy İmam Hatip Orta Okulu (Hasanpaşa) | 239 m | 669 m | 2.80× |
| Fikirtepe | Kadıköy İmam Hatip Orta Okulu (Hasanpaşa) | 433 m | 1100 m | 2.54× |

## En yakın alana yürüme mesafesi en uzun 5 mahalle

| Mahalle | Yürüme birincisi | Yürüme | Kuş uçuşu |
|---|---|---|---|
| Büyükbakkalköy (maltepe) | Şehit Mustafa Kaymakçı Anadolu İmam Hatip Lisesi | 3113 m | 2015 m |
| Suadiye (kadikoy) | Suadiye Camii | 863 m | 211 m |
| Fikirtepe (kadikoy) | Tepe Camii Avlusu | 826 m | 294 m |
| Rasimpaşa (kadikoy) | Gazi Mustafa Kemal Paşa Ortaokulu | 825 m | 522 m |
| Gülsuyu (maltepe) | Gülsuyu Parkı | 795 m | 329 m |

## Notlar ve sınırlar

- Başlangıç noktası mahalle merkezidir, kullanıcının evi değil. Sonuç "mahalle içinde tipik bir nokta" için geçerlidir; kullanıcı konumuyla sıralamada fark başka noktalarda daha büyük ya da küçük olabilir.
- "Kapıdan kapıya" = başlangıçtan en yakın yaya düğümüne kuş uçuşu + ağ yolu + hedef düğümden alana kuş uçuşu. `/rota/yuru` bugün yalnızca ağ kısmını `yuruyusM` olarak döndürüyor.
- OSM yaya ağı: kaldırımı ayrı çizilmemiş sokaklar yol ekseni üzerinden sayılır; merdiven, geçit ve kapalı site içi yollar OSM'de eksikse rota uzun çıkar. Deprem sonrası yıkıntı/kapalı yol hesaba katılmaz.
- Mahalle başına ortalama başlangıç bağlantısı: 41 m.

Veri: toplanma alanları `data/processed/toplanma_alanlari.csv`; yaya ağı © OpenStreetMap katkıcıları (ODbL).
