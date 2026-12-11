# İBB–TÜİK eşleşme raporu

`python data/scripts/merge_ibb_tuik.py` ile üretildi. Kurallar: `data/raw/VERI_KONTROL_RAPORU.md`.

| Durum | Kayıt |
|---|---|
| TÜİK 2025 mahalle | 961 |
| İBB 2020 mahalle | 959 |
| Tam UAVT eşleşmesi (`uavt`) | 950 |
| Sadece ad eşleşmesi (`ad`) — riskte kullanılmaz | 8 |
| TÜİK'te var, İBB'de yok (`yok`) | 3 |
| İBB'de var, TÜİK'te yok | 1 |

## Ad eşleşmesi (UAVT farklı)

| İlçe | Mahalle | TÜİK UAVT | İBB UAVT |
|---|---|---|---|
| Beykoz | Poyrazköy | 191719 | 16634 |
| Silivri | Büyük Kılıçlı | 191849 | 16775 |
| Silivri | Büyük Sinekli | 191843 | 16771 |
| Silivri | Fener | 191839 | 16765 |
| Silivri | Küçük Sinekli | 191857 | 16779 |
| Şile | Bozgoca | 191865 | 16785 |
| Şile | Gökmaşlı | 191907 | 16807 |
| Şile | Teke | 191925 | 16816 |

## İBB'de karşılığı olmayan TÜİK mahalleleri

- Esenler / 15 Temmuz (317396)
- Eyüpsultan / 5.Levent (116251)
- Ümraniye / Finanskent (199721)

## TÜİK'te karşılığı olmayan İBB kayıtları

- ÜMRANİYE / SARAY (98701)

## Pilot ilçeler

- Kadıköy: 21 mahalle, 21 tanesi UAVT ile eşleşti
- Maltepe: 18 mahalle, 18 tanesi UAVT ile eşleşti
