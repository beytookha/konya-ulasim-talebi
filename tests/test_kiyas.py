import pandas as pd
import pytest

from konya import kiyas, tahmin_verisi
from konya.olcum import olc


def ornek(gun=40):
    gunler = pd.date_range("2024-01-01", periods=gun)
    saatler = pd.DataFrame([(g, s) for g in gunler for s in range(24)], columns=["tarih", "saat"])
    saatler[["veri_yok", "dusuk_kayit", "saat_kaymasi"]] = False
    binis = saatler[["tarih", "saat"]].assign(hat=1, binis=range(len(saatler)))
    return binis, saatler


def test_tablo_bosluklari_sifirla_doldurur():
    binis, saatler = ornek(3)
    saatler.loc[saatler["tarih"] == "2024-01-03", "veri_yok"] = True
    binis = binis[~((binis["tarih"] == "2024-01-02") & (binis["saat"] == 5))]
    binis = binis[binis["tarih"] != "2024-01-03"]
    t = tahmin_verisi.tablo(binis, saatler, [1], "2024-01-01", "2024-01-03")
    assert len(t) == 72
    assert t.loc[24 + 5, "binis"] == 0
    assert t.loc[48:, "binis"].isna().all()


def test_hat_secimi_yalniz_secim_yilina_bakar():
    binis = pd.DataFrame({"tarih": pd.to_datetime(["2023-05-01", "2023-05-01", "2025-05-01"]),
                          "hat": [1, 2, 3], "binis": [5, 9, 1000]})
    assert tahmin_verisi.hat_sec(binis, n=2) == [2, 1]


def test_son_alti_gun_tahmini_degistirmez():
    binis, saatler = ornek()
    t = tahmin_verisi.tablo(binis, saatler, [1], "2024-01-01", "2024-02-09")
    bozuk = t.copy()
    bozuk.loc[bozuk["tarih"] > "2024-02-02", "binis"] = 10**6
    son_gun = t["tarih"] == "2024-02-09"
    pd.testing.assert_frame_equal(kiyas.tahminler(t)[son_gun], kiyas.tahminler(bozuk)[son_gun])


def test_gecen_hafta_dogru_satiri_alir():
    binis, saatler = ornek(10)
    t = tahmin_verisi.tablo(binis, saatler, [1], "2024-01-01", "2024-01-10")
    assert tahmin_verisi.gecikme(t, 7).iloc[7 * 24 + 3] == t["binis"].iloc[3]
    with pytest.raises(ValueError):
        tahmin_verisi.gecikme(t, 1)


def test_takvimli_kural_okul_durumuna_bakar_ve_tatilde_pazari_alir():
    binis, saatler = ornek(70)
    t = tahmin_verisi.tablo(binis, saatler, [1], "2024-01-01", "2024-03-10")
    takvim = pd.DataFrame({"tarih": pd.date_range("2024-01-01", "2024-03-10"),
                           "okul": "acik", "ramazan": False, "resmi_tatil": False})
    hedef, ara_tatil = pd.Timestamp("2024-03-06"), pd.Timestamp("2024-02-28")
    takvim.loc[takvim["tarih"] == ara_tatil, "okul"] = "tatil"
    satir = (t["tarih"] == hedef) & (t["saat"] == 0)
    deger = t[t["saat"] == 0].set_index("tarih")["binis"]

    beklenen = deger[[hedef - pd.Timedelta(weeks=k) for k in (2, 3, 4, 5)]].median()
    assert kiyas.takvimli_kural(t, takvim)[satir].iloc[0] == beklenen

    takvim.loc[takvim["tarih"] == hedef, "resmi_tatil"] = True
    assert kiyas.takvimli_kural(t, takvim)[satir].iloc[0] == deger["2024-02-25"]


def test_olculer():
    s = olc(pd.Series([10, 0, 30]), pd.Series([8, 2, 36]))
    assert s["WAPE %"] == pytest.approx(25)
    assert s["MAE"] == pytest.approx(10 / 3)
    assert s["MAPE %"] == pytest.approx(20)
