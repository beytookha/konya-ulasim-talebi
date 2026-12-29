import pandas as pd
import pytest

from konya import panel_verisi
from konya.indir import KOK


def test_hatlar_sirayla_uc_gruba_ayrilir():
    binis = pd.DataFrame({"tarih": pd.Timestamp("2025-03-03"), "hat": range(130),
                          "binis": range(130, 0, -1), "tur": "otobus"})
    o = panel_verisi.hat_ozeti(binis)
    assert o["grup"].value_counts().to_dict() == {"En yoğun": 20, "Orta": 80, "En az": 30}
    assert o.loc[o["hat"] == 0, "sira"].item() == 1


def test_profil_hattin_calistigi_gunlere_bolunur():
    gunler = pd.to_datetime(["2025-03-03", "2025-03-04"])
    binis = pd.DataFrame({"tarih": [gunler[0], gunler[1], gunler[1]], "hat": 1,
                          "saat": [7, 7, 8], "binis": [10, 30, 4]})
    saatler = pd.DataFrame({"tarih": gunler, "saat": 7, "veri_yok": False,
                            "dusuk_kayit": False, "saat_kaymasi": False})
    takvim = pd.DataFrame({"tarih": gunler, "resmi_tatil": False})
    p = panel_verisi.saatlik_profil(binis, saatler, takvim, [1]).set_index("saat")["ortalama"]
    assert p.loc[7] == 20 and p.loc[8] == 2


def test_panel_hatasiz_acilir():
    AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
    at = AppTest.from_file(str(KOK / "app" / "panel.py"), default_timeout=60).run()
    assert not at.exception
    assert len(at.tabs) == 4
    # Biten bir hat seçildiğinde de panel çalışmalı.
    hatlar = pd.read_parquet(panel_verisi.PANEL / "hatlar.parquet")
    at.selectbox(key="hat_yogun").set_value(14).run()
    assert not at.exception
    assert any("kayıtları" in i.value for i in at.info)
    at.selectbox(key="hat_az").set_value(int(hatlar["hat"].iloc[-1])).run()
    assert not at.exception
