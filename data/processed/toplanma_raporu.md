# Toplanma alanları — koordinat raporu

`python data/scripts/geocode_toplanma.py` ile üretildi (2026-12-13).
OSM verisi indirme tarihi: Maltepe 2026-12-13, Kadıköy 2026-12-13. © OpenStreetMap katkıcıları, ODbL.

| İlçe | Kayıt | Belediye | OSM | Elle | Koordinatsız | m² var | Mahalle dışında | Tekrar (işaretli) |
|---|---|---|---|---|---|---|---|---|
| Maltepe | 198 | 49 | 64 | 0 | 85 | 198 | 3 | 2 |
| Kadıköy | 154 | 0 | 81 | 0 | 73 | 74 | 0 | 0 |

**Benzersiz alan (tekrarlar tek sayılınca): 350** / 352 kayıt

## Kendi mahallesinin dışına düşen koordinatlar (kontrol edilmeli)

- MAL-040 Asım Kara Gülsuyu Spor Tesisi (Gülsuyu) — belediye: komşu mahallede (Esenkent)
- MAL-046 Kamuran Kumkuoğlu Parkı (Yalı) — belediye: komşu mahallede (Cevizli)
- MAL-100 İMAMI RABBANİ CAMİ BAHÇESİ (Başıbüyük) — osm: komşu mahallede (Zümrütevler)

## Yapılan düzeltmeler

- MAL-002 Bomaç Sokak Parkı: hatalı enlem 40936054 → 40.936054 ('Maltepe önceki' sayfasından, boylam aynı)
- MAL-004 Güvercinlik Parkı: hatalı enlem 40934603 → 40.934603 ('Maltepe önceki' sayfasından, boylam aynı)
- MAL-044 Kemal Sunal Parkı: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- MAL-045 Şehit Anneleri Vakfı Parkı: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- MAL-174 Adile Naşit Parkı: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- MAL-175 Fikret Otyam Sanat Evi: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- MAL-176 KADİR REZAN HAS İLKOKULU: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- MAL-177 KÜÇÜKYALIMUHTARLIKYEŞİLALAN: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- MAL-178 MUHSİNE ZEYNEP ORTAOKULU: mahalle adı 'Küçükyalı' → 'Küçükyalı Merkez'
- KAD-044 GÖZTEPE 60. YIL PARKI: mahalle adı 'CADDEPOSTAN' → 'Caddebostan'
- KAD-045 ŞEHİT ORHUN GÖKTAY İLKOKULU: mahalle adı 'CADDEPOSTAN' → 'Caddebostan'
- KAD-046 50. YIL TARHAN ANADOLU LİSESİ: mahalle adı 'CADDEPOSTAN' → 'Caddebostan'
- KAD-047 TARIM İL MÜDÜRLÜĞÜ: mahalle adı 'CADDEPOSTAN' → 'Caddebostan'
- KAD-139 23 NİSAN PARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-140 DEFNE PARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-141 DOĞA PARK: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-142 DOSTLUK PARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-143 ERGUVAN PARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-144 ESİN IŞIK PARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-145 MENGÜ SOKAK P ARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'
- KAD-146 MİLLİ HAKİMİYET PARKI: mahalle adı 'SAHRAYICEDİD' → 'Sahrayıcedit'

## Koordinatsız kalma nedenleri

- ad benzerliği düşük: 150
- mahallede adı olan OSM alanı yok: 7
- belirsiz: 1

Elle doldurmak için: `data/manual/toplanma_elle.csv` (kayit_id;enlem;boylam;not). Script her çalıştığında bu dosyayı uygular.
