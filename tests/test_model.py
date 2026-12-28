import numpy as np
import pandas as pd

from konya import model, ozellikler, tahmin_verisi


def ornek(gun=60):
    gunler = pd.date_range("2024-01-01", periods=gun)
    saatler = pd.DataFrame([(g, s) for g in gunler for s in range(24)], columns=["tarih", "saat"])
    saatler[["veri_yok", "dusuk_kayit", "saat_kaymasi"]] = False
    binis = saatler[["tarih", "saat"]].assign(hat=1, binis=saatler["saat"] * 10)
    takvim = pd.DataFrame({"tarih": gunler, "resmi_tatil": False, "arefe": False,
                           "yarim_gun": False, "ramazan": False, "bayram": "", "okul": "acik"})
    t = tahmin_verisi.tablo(binis, saatler, [1], str(gunler[0].date()), str(gunler[-1].date()))
    return t, takvim


def test_girdiler_son_alti_gunden_etkilenmez():
    t, takvim = ornek()
    bozuk = t.copy()
    bozuk.loc[bozuk["tarih"] > t["tarih"].max() - pd.Timedelta(days=7), "binis"] = 10**6
    # İşaretler sonradan hesaplandığı için girdilere hiç sızmamalı.
    bozuk[["dusuk_kayit", "saat_kaymasi"]] = True
    son = t["tarih"] == t["tarih"].max()
    pd.testing.assert_frame_equal(ozellikler.girdiler(t, takvim)[son],
                                  ozellikler.girdiler(bozuk, takvim)[son])


def test_gecikme_gununun_takvimi_eslesir():
    t, takvim = ornek()
    takvim.loc[takvim["tarih"] == "2024-02-01", "resmi_tatil"] = True
    X = ozellikler.girdiler(t, takvim)
    assert X.loc[t["tarih"] == "2024-02-08", "resmi_tatil_7"].eq(1).all()
    assert X.loc[t["tarih"] == "2024-02-08", "resmi_tatil"].eq(0).all()


def test_egitim_satirlari_sorunlulari_atar():
    t, _ = ornek(3)
    t.loc[0, "dusuk_kayit"] = True
    t.loc[1, "binis"] = np.nan
    assert model.egitim_satirlari(t, [2024]).sum() == len(t) - 2


def test_tahmin_negatif_olmaz():
    t, takvim = ornek()
    X = ozellikler.girdiler(t, takvim)
    m = model.egit(X, t["binis"], tur=5)
    assert (model.tahmin_et(m, X) >= 0).all()
