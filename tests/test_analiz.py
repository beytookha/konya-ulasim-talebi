import pandas as pd

from konya import analiz


def ornek():
    gunler = pd.to_datetime(["2024-03-04", "2024-03-05"])
    binis = pd.DataFrame({"tarih": [gunler[0], gunler[1], gunler[0]],
                          "saat": [8, 8, 9], "hat": [1, 1, 2], "binis": [10, 30, 4]})
    saatler = pd.DataFrame({"tarih": gunler.repeat(2), "saat": [8, 9] * 2,
                            "toplam": [10, 4, 30, 0], "veri_yok": False,
                            "dusuk_kayit": [False, False, False, True],
                            "saat_kaymasi": False, "pandemi": False})
    takvim = pd.DataFrame({"tarih": gunler, "haftanin_gunu": [0, 1],
                           "resmi_tatil": False, "yarim_gun": False})
    return binis, saatler, takvim


def test_kayitsiz_saat_sifir_sayilir():
    binis, _, takvim = ornek()
    s = analiz.saatlik_ortalama(binis, takvim["tarih"])
    assert s.loc[8] == 20 and s.loc[9] == 2 and s.loc[0] == 0 and len(s) == 24


def test_sorunlu_gun_tipik_sayilmaz():
    _, saatler, takvim = ornek()
    assert analiz.tipik_gunler(takvim, saatler).tolist() == [pd.Timestamp("2024-03-04")]


def test_hat_saat_matrisi_yogundan_aza():
    binis, _, takvim = ornek()
    m = analiz.hat_saat_matrisi(binis, takvim["tarih"], n=2)
    assert m.index.tolist() == [1, 2] and m.loc[1, 8] == 20 and m.shape == (2, 24)
