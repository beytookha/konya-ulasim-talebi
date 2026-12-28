"""Tahmin hata ölçüleri."""

import pandas as pd


def olc(gercek: pd.Series, tahmin: pd.Series) -> dict[str, float]:
    """WAPE (%), MAE (biniş) ve MAPE (%).

    MAPE yalnızca gerçek değerin 0'dan büyük olduğu saatlerde tanımlıdır.
    """
    if gercek.isna().any() or tahmin.isna().any():
        raise ValueError("boş değerli satır ölçülemez")
    hata = (gercek - tahmin).abs()
    pozitif = gercek > 0
    return {"WAPE %": 100 * hata.sum() / gercek.sum(),
            "MAE": hata.mean(),
            "MAPE %": 100 * (hata[pozitif] / gercek[pozitif]).mean()}
