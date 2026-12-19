# DepremHazır İstanbul · Hane profili çıkarımı (Issue #25, #28)
## İkinci ayrılmış set sonuçları

Model: qwen2.5:3b (Ollama, yerel). Set: `llm/data/heldout2_test_set.jsonl`, 20 hane, 92 dolu alan, 188 boş (null) alan. Ölçüm tarihi: 20 Aralık 2026.

| Yöntem | Geçerli JSON | Dolu alan doğruluğu | Uydurma oranı | Tam doğru profil | Ort. süre |
|---|---|---|---|---|---|
| prompt (yalnız LLM) | %100 | %48,9 (45/92) | %6,4 (12/188) | %10 | 2,94 sn |
| hybrid (v3) | %100 | %65,2 (60/92) | %5,3 (10/188) | %15 | 4,51 sn |
| **hybrid_v4** | **%100** | **%70,7 (65/92)** | **%4,8 (9/188)** | **%25** | 4,49 sn |

Hepsine null yazan bir modelin genel alan doğruluğu %67,1'dir. hybrid_v4'ün genel alan doğruluğu %87,1'dir.

## Ölçüm koşulları

- v4, `b44175b` commit'inde bu set hazırlanmadan önce donduruldu (`llm-v4` etiketi).
- Set Begüm tarafından ChatGPT yardımıyla yazıldı. Etiketler ölçümden önce bir kez kontrol edildi ve şemadaki kurallara (metinde yazmayan alan null, ara sıra kalan kişi kişi sayısına girmez, tanı uydurulmaz, hayvan maması özel beslenme değildir, zemin 0, bodrum -1) uygun bulundu.
- Sonuçlar görüldükten sonra etiketler ve `extract.py` değiştirilmeyecektir. Sonradan bulunan etiket sorunları bu belgeye not olarak eklenir.

## Değerlendirme

**v4'ün kod kuralları modelin görmediği metinlerde de işe yaradı.** v3'e göre değişen yalnızca evcil hayvan, kat ve özel beslenme kurallarıdır. LLM çağrısı aynı olduğu için süre de aynıdır.

| Alan | hybrid (v3) | hybrid_v4 |
|---|---|---|
| pets, dolu alan doğruluğu | %38,5 | %69,2 |
| special_diet, dolu alan doğruluğu | %75,0 | %100 |
| floor, uydurma oranı | %16,7 | %8,3 |

Z006, Z007 ve Z014 v4 ile hatasız hale geldi. Açık ve ayrıntılı yazılmış 8 hanenin 4'ü tam doğru çıktı (v3: 2).

**Fark yönü açık, büyüklüğü kesin değil.** v3'ten v4'e 92 dolu alanın 5'i daha doğru bulundu. Set küçük olduğu için 5,5 puanlık farkın kesin değeri bilinmemektedir.

## Sınırlılıklar

- **Yaşlı tespiti %50.** Model yaşları okuyup 65 yaş kuralını her zaman uygulayamıyor (Z002, Z011, Z012).
- **Kişi sayısı uydurma %100.** Kişi sayısının metinde belli olmadığı 5 hanenin (Z014–Z018) hepsinde model bir sayı yazdı. Uygulamada bu alan kullanıcıya onaylatılmalıdır.
- **Belirsiz anlatımlar.** "Galiba", "olabilir" içeren 4 hanede dolu alan doğruluğu %20'dir.
- **Kişi listeleme hataları.** Z005, Z008 ve Z019'da bebek, çocuk ve yaşlı alanlarının üçü birden yanlış. Hata LLM'in kişileri listelediği adımda.
- **Az örnekli alanlar.** sensory_impaired, has_occasional_members, pregnant ve power_or_treatment_dependent için dolu örnek 1'er tanedir. Bu alanların yüzdeleri yorumlanmamalıdır.

## Önceki ölçümlerle ilişki

| Set | Yöntem | Dolu alan doğruluğu | Uydurma |
|---|---|---|---|
| Geliştirme seti (40 hane) | hybrid (v3) | %79,4 | %2,5 |
| İlk ayrılmış set (20 hane) | prompt | %47,9 | %8,2 |
| İlk ayrılmış set (20 hane) | hybrid (v3) | %56,2 | %5,7 |
| İkinci ayrılmış set (20 hane) | hybrid_v4 | %70,7 | %4,8 |

Geliştirme seti modeli ayarlarken kullanıldığı için sonuçları iyimserdir. Ayrılmış setlerdeki sonuçlar uygulamadaki gerçek başarıya daha yakındır. İki ayrılmış set farklı haneler içerdiğinden aralarındaki fark yalnızca yönteme bağlanmamalıdır. Aynı set üzerindeki karşılaştırma (yukarıdaki ilk tablo) esas alınmalıdır.

Sonuç dosyaları: `llm/results/qwen2.5-3b_{prompt,hybrid,hybrid_v4}_202612200*.json`
