import pandas as pd
import pytest

from konya import takvim


@pytest.fixture(scope="module")
def t():
    return takvim.takvim_tablosu().set_index("tarih")


def test_her_gun_bir_kez(t):
    assert len(t) == 2557 and t.index.is_unique


def test_bayram_ve_ramazan_sureleri(t):
    for yil, g in t.groupby(t.index.year):
        assert (g["bayram"] == "ramazan").sum() == 3, yil
        assert (g["bayram"] == "kurban").sum() == 4, yil
        assert g["ramazan"].sum() in (29, 30), yil
        assert g["arefe"].sum() == 2, yil
    assert not (t["ramazan"] & (t["bayram"] == "ramazan")).any()


def test_ornek_gunler(t):
    assert t.loc["2024-04-09", ["arefe", "ramazan"]].all()
    assert t.loc["2024-04-10", "bayram"] == "ramazan"
    assert t.loc["2023-07-15", "resmi_tatil"]
    assert t.loc["2022-10-28", "yarim_gun"]
    assert t.loc["2023-02-13", "okul"] == "tatil"      # deprem sonrası gecikme
    assert t.loc["2023-02-20", "okul"] == "acik"
    assert t.loc["2020-10-06", "okul"] == "uzaktan"
    assert t.loc["2024-11-12", "okul"] == "tatil"      # ara tatil
    assert t.loc["2025-09-08", "okul"] == "acik"


def test_okul_donemleri_cakismaz_ve_kaynaklidir():
    o = pd.read_csv(takvim.OKUL_DONEMLERI, parse_dates=["baslangic", "bitis"])
    assert (o["baslangic"] <= o["bitis"]).all()
    assert (o["baslangic"].iloc[1:].to_numpy() > o["bitis"].iloc[:-1].to_numpy()).all()
    assert o["kaynak"].str.startswith("https://").all()
    assert pd.read_csv(takvim.DINI_GUNLER)["kaynak"].str.startswith("https://").all()
