import pandas as pd
import pytest

from konya import temizle
from konya.indir import KOK


def yaz(yol, metin):
    yol.write_text(metin, encoding="utf-8-sig")
    return yol


@pytest.mark.parametrize("metin", [
    "hat_no;alt_hat_no;tarih;saat;binis_sayisi\n1;0;2024-03-05;7;12\n",
    "HAT_NO,ALT_HAT_NO,TARIH,SAAT,BİNİŞ SAYISI\n1,0,5.03.2024,7,12\n",
])
def test_iki_dosya_bicimi_ayni_sonucu_verir(tmp_path, metin):
    df = temizle.oku(yaz(tmp_path / "a.csv", metin))
    assert list(df.columns) == temizle.SUTUNLAR
    assert df.iloc[0].tolist() == [1, 0, pd.Timestamp("2024-03-05"), 7, 12]


def test_eksik_sutun_hata_verir(tmp_path):
    with pytest.raises(ValueError):
        temizle.oku(yaz(tmp_path / "a.csv", "hat_no;tarih;saat\n1;2024-01-01;7\n"))


def test_tramvay_numarasi_birlestirilir():
    df = pd.DataFrame({
        "hat_no": [10, 10, 10, 150, 5, 10],
        "alt_hat_no": [0, 2, 0, 0, 0, 2],
        "tarih": pd.to_datetime(["2021-08-11", "2019-01-01", "2021-08-12",
                                 "2022-01-01", "2022-01-01", "2021-10-01"]),
    })
    sonuc = temizle.hatlari_birlestir(df)
    assert sonuc["hat"].tolist() == [150, 151, 10, 150, 5, 151]
    assert sonuc["tur"].tolist() == ["tramvay", "tramvay", "otobus", "tramvay", "otobus", "tramvay"]
    assert sonuc["hat_no"].tolist() == df["hat_no"].tolist()


def test_dusuk_ve_eksik_gunler_isaretlenir():
    gunler = pd.date_range("2024-01-01", "2024-03-31")
    df = pd.DataFrame([(g, s, 100) for g in gunler for s in range(6, 24)],
                      columns=["tarih", "saat", "binis"])
    df.loc[df["tarih"] == "2024-02-14", "binis"] = 1           # bütün gün
    df.loc[(df["tarih"] == "2024-02-21") & (df["saat"] >= 18), "binis"] = 1  # akşam
    df = df[df["tarih"] != "2024-03-06"]                       # hiç kayıt yok

    t = temizle.saat_tablosu(df, gunler[0], gunler[-1]).set_index(["tarih", "saat"])

    assert len(t) == len(gunler) * 24
    assert t.loc["2024-02-14", "dusuk_kayit"].all()
    aksam = t.loc["2024-02-21", "dusuk_kayit"]
    assert aksam.loc[18:23].all() and not aksam.loc[6:17].any()
    assert t.loc["2024-03-06", "veri_yok"].all()
    assert not t.loc["2024-03-06", "dusuk_kayit"].any()
    assert not t.loc["2024-02-13", "dusuk_kayit"].any()


@pytest.mark.skipif(not (KOK / "data" / "raw" / "2025.csv").exists(),
                    reason="ham veri indirilmemiş")
def test_gercek_veride_toplamlar_korunur(tmp_path):
    binis, saatler = temizle.temizle(KOK / "data" / "raw", tmp_path)
    assert len(binis) == sum(k["satir"] for k in temizle.kaynaklari_oku())
    assert saatler["toplam"].sum() == binis["binis"].sum()
    assert saatler.loc[saatler["veri_yok"], "tarih"].nunique() == 2
