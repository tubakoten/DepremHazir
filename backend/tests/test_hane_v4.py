"""
Hibrit v4 kuralları (#25): llm/extract.py apply_v4_rules. Ollama gerekmez; LLM çıktısı yerine v3 profili verilir.
Metinler kurgudur.
"""

from hane import extract as X  # hane.py llm/ klasörünü yola ekler

BOS = {f: None for f in X.FIELDS}


def v4(metin, **alanlar):
    return X.apply_v4_rules({**BOS, **alanlar}, metin)[0]


# --- pets ---


def test_pets_hayvan_yok_cumlesi_bos_liste():
    assert v4("İki kişiyiz. Evcil hayvanımız yok.")["pets"] == []
    assert v4("Hayvan beslemiyoruz, 4. kattayız.")["pets"] == []


def test_pets_tur_adi_varsa_yok_denmez():
    # "kedimiz yok ama köpeğimiz var": genel "hayvan yok" cümlesi yok → model null bıraktıysa null kalır
    assert v4("Kedimiz yok ama köpeğimiz var.")["pets"] is None


def test_pets_tekrar_ve_metinde_olmayan_tur_atilir():
    assert v4("Muhabbet kuşumuz var.", pets=["bird", "bird"])["pets"] == ["bird"]
    assert v4("Kedimiz ve kuşumuz var.", pets=["cat", "dog"])["pets"] == ["cat"]
    assert v4("Üç kişiyiz, 2. kattayız.", pets=["cat"])["pets"] is None  # metinde hayvan yok


def test_pets_kus_kokuyle_baslayan_baska_kelime():
    assert X.pets_in_text(X.fold("Kusura bakmayın, kuşağımız kalabalık")) == set()
    assert X.pets_in_text(X.fold("Kuşumuz ve akvaryumda balıklarımız var")) == {"bird", "fish"}


# --- floor ---


def test_floor_metinde_kat_yoksa_silinir():
    assert v4("Eşim ve ben 2+1 bir evde yaşıyoruz.", floor=2)["floor"] is None


def test_floor_kat_ifadeleri_korunur():
    for metin, kat in [("5. kattayız", 5), ("yalnız yaşıyom 2. katdayım", 2), ("Zemin kattayız", 0),
                       ("Bodrum katında oturuyoruz", -1), ("binanın en üst katı", 6)]:
        assert v4(metin, floor=kat)["floor"] == kat, metin


def test_floor_kat_ile_baslayan_baska_kelime_sayilmaz():
    assert v4("Toplantıya katılıyorum, annemin katarakt ameliyatı var.", floor=1)["floor"] is None


# --- special_diet ---


def test_diet_gida_alerjisi_ve_acik_ifadeler_true():
    for metin in ["Kızım yumurtaya alerjik.", "Ev arkadaşımın fıstık alerjisi var.", "Eşim çölyak.",
                  "Oğlumun özel maması var.", "Annem laktozsuz besleniyor."]:
        assert v4(metin)["special_diet"] is True, metin


def test_diet_gida_disi_alerji_ve_olumsuz_sayilmaz():
    assert v4("Babamın polen alerjisi var.")["special_diet"] is None
    assert v4("Kimsenin gıda alerjisi yok.")["special_diet"] is None


def test_diet_hayvan_mamasi_kisi_diyeti_degil():
    assert v4("Yaşlı köpeğimiz var, özel maması var.")["special_diet"] is None


def test_diet_dayanaksiz_true_silinir_ama_false_yazilmaz():
    assert v4("6 aylık bebeğimiz var, mama ve bez lazım.", special_diet=True)["special_diet"] is None
    assert v4("Babamın polen alerjisi var.", special_diet=True)["special_diet"] is True  # dayanak var, dokunulmaz
    assert all(v4(m)["special_diet"] is not False for m in ["Diyet yok.", "Herkes her şeyi yer."])


def test_v4_yalnizca_uc_alani_degistirir():
    p = {**BOS, "household_size": 3, "has_child": True, "pregnant": True, "floor": 3}
    q = X.apply_v4_rules(p, "3 kişiyiz, eşim hamile, 3. kattayız. Evcil hayvanımız yok.")[0]
    assert {k for k in p if p[k] != q[k]} == {"pets"}
    assert X.apply_v4_rules(p, "x")[0] is not p  # girdiyi değiştirmez
