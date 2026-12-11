# Risk puanı duyarlılık analizi (v1)

`python data/scripts/risk_score.py` ile üretildi. Ana yöntem: eşit ağırlık + yüzdelik sıra + beşte bir dilim.
Her satır, ana yöntemle karşılaştırıldığında mahallelerin sınıfının ne kadar değiştiğini gösterir.

| Seçenek | Aynı sınıf | En çok 1 sınıf fark | Pilot ilçelerde aynı sınıf |
|---|---|---|---|
| Can güvenliği ağırlıklı (0,50 / 0,25 / 0,25) | %85 | %100 | %79 |
| Barınma ağırlıklı (0,25 / 0,50 / 0,25) | %89 | %100 | %87 |
| Yapı hasarı ağırlıklı (0,25 / 0,25 / 0,50) | %90 | %100 | %90 |
| Eşit ağırlık, min-max normalizasyon | %79 | %99 | %85 |
| Yapı hasarı olmadan (0,5 / 0,5 / 0) | %81 | %100 | %92 |

## Göstergeler arası Spearman korelasyonu

| | can_guvenligi | barinma | yapi_hasari |
|---|---|---|---|
| can_guvenligi | 1.00 | 0.64 | 0.75 |
| barinma | 0.64 | 1.00 | 0.79 |
| yapi_hasari | 0.75 | 0.79 | 1.00 |
