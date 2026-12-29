import pandas as pd
import pytest

from konya import hata


def ornek():
    g = pd.to_datetime(["2025-01-01", "2025-01-02"])
    return pd.DataFrame({"hat": [1, 1, 1, 1], "tarih": [g[0], g[0], g[1], g[1]],
                         "saat": [7, 8, 7, 8], "binis": [10, 30, 0, 0],
                         "model": [12, 30, 5, 3], "kural": [10, 20, 5, 5]})


def test_kirilim_paylari_ve_wape():
    q = ornek()
    k = hata.kirilim(q, q["saat"])
    assert k["hata payı %"].sum() == pytest.approx(100)
    assert k.loc[7, "model WAPE %"] == pytest.approx(70)
    assert hata.wape(q) == pytest.approx(25)


def test_calismayan_gun_ayrilir():
    assert hata.calisiyor(ornek()).tolist() == [True, True, False, False]


def test_yeni_hatlar():
    binis = pd.DataFrame({"hat": [1, 1, 2], "binis": [5, 5, 7],
                          "tarih": pd.to_datetime(["2024-01-01", "2025-09-01", "2025-08-16"])})
    assert hata.yeni_hatlar(binis, "2025-07-01", "2025-12-31").index.tolist() == [2]
