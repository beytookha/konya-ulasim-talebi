"""Model girdileri. Her girdi, tahmin edilen günden en az 7 gün önce bilinir."""

import pandas as pd

from konya import tahmin_verisi

GECIKMELER = [7, 14, 21, 28]
OKUL_KODU = {"tatil": 0, "acik": 1, "uzaktan": 2}
TAKVIM_SUTUNLARI = ["resmi_tatil", "arefe", "yarim_gun", "ramazan", "bayram_kodu", "okul_kodu"]
BAYRAM_KODU = {"": 0, "ramazan": 1, "kurban": 2}


def takvim_girdileri(takvim: pd.DataFrame) -> pd.DataFrame:
    t = takvim.copy()
    t["bayram_kodu"] = t["bayram"].map(BAYRAM_KODU)
    t["okul_kodu"] = t["okul"].map(OKUL_KODU)
    return t.set_index("tarih")[TAKVIM_SUTUNLARI].astype("int8")


def girdiler(t: pd.DataFrame, takvim: pd.DataFrame) -> pd.DataFrame:
    """`tahmin_verisi.tablo()` çıktısı için girdi tablosu (aynı satır sırası)."""
    g = pd.DataFrame({f"gecikme_{gun}": tahmin_verisi.gecikme(t, gun) for gun in GECIKMELER},
                     index=t.index)
    degerler = g.to_numpy()
    X = g.copy()
    X["ortanca_4"] = g.median(axis=1)
    X["ortalama_4"] = g.mean(axis=1)
    X["yayilim_4"] = degerler.max(axis=1) - degerler.min(axis=1)
    X["hat"] = t["hat"].astype("int16")
    X["saat"] = t["saat"].astype("int8")
    X["haftanin_gunu"] = t["tarih"].dt.day_of_week.astype("int8")
    X["ay"] = t["tarih"].dt.month.astype("int8")

    # Takvim aylar öncesinden bilinir: hem tahmin günü hem gecikme günleri verilir.
    # Gecikme gününün takvimi, "geçen hafta bayramdı, o sayıya güvenme" demeyi sağlar.
    c = takvim_girdileri(takvim)
    for gun in [0, *GECIKMELER]:
        eslesen = c.reindex(t["tarih"] - pd.Timedelta(days=gun))
        ek = "" if gun == 0 else f"_{gun}"
        for s in TAKVIM_SUTUNLARI:
            X[s + ek] = eslesen[s].to_numpy()
    return X
