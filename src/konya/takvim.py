"""2019-2025 için günlük takvim bilgisi: resmî tatil, bayram, Ramazan, okul dönemi.

Kullanım:  python -m konya.takvim [--hedef data/processed]

Bu bilgiler neredeyse her zaman aylar öncesinden bilinir ve tahmin modeline girdi
olarak verilebilir. Bilinen istisna: Şubat 2023'te deprem sonrası okulların açılışı
son anda ertelendi.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from konya.indir import KOK

DINI_GUNLER = KOK / "data" / "dini_gunler.csv"
OKUL_DONEMLERI = KOK / "data" / "okul_donemleri.csv"

# 2429 sayılı Kanun'daki sabit tarihli tatiller (ay, gün).
SABIT_TATILLER = [(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)]
YARIM_GUN_28_EKIM = (10, 28)


def takvim_tablosu(ilk: str = "2019-01-01", son: str = "2025-12-31") -> pd.DataFrame:
    """Her gün için bir satır döndürür."""
    gunler = pd.date_range(ilk, son)
    t = pd.DataFrame({"tarih": gunler, "haftanin_gunu": gunler.day_of_week})
    ay_gun = pd.Series(list(zip(gunler.month, gunler.day)))
    t["resmi_tatil"] = ay_gun.isin(SABIT_TATILLER)
    t["bayram"] = ""
    t["arefe"] = False
    t["ramazan"] = False
    t["yarim_gun"] = ay_gun == YARIM_GUN_28_EKIM

    dini = pd.read_csv(DINI_GUNLER, parse_dates=[1, 2, 3, 4, 5])
    for r in dini.itertuples():
        for ad, bas, bit in [("ramazan", r.ramazan_bayrami_ilk, r.ramazan_bayrami_son),
                             ("kurban", r.kurban_bayrami_ilk, r.kurban_bayrami_son)]:
            t.loc[t["tarih"].between(bas, bit), "bayram"] = ad
            t.loc[t["tarih"] == bas - pd.Timedelta(days=1), ["arefe", "yarim_gun"]] = True
        bitis = r.ramazan_bayrami_ilk - pd.Timedelta(days=1)
        t.loc[t["tarih"].between(r.ramazan_baslangic, bitis), "ramazan"] = True
    t.loc[t["bayram"] != "", "resmi_tatil"] = True

    # Listedeki dönemlerin dışında kalan her gün okul tatilidir.
    t["okul"] = "tatil"
    okul = pd.read_csv(OKUL_DONEMLERI, parse_dates=["baslangic", "bitis"])
    for r in okul.itertuples():
        t.loc[t["tarih"].between(r.baslangic, r.bitis), "okul"] = r.durum
    return t


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Günlük takvim tablosunu üretir.")
    p.add_argument("--hedef", type=Path, default=KOK / "data" / "processed")
    a = p.parse_args(argv)
    t = takvim_tablosu()
    a.hedef.mkdir(parents=True, exist_ok=True)
    t.to_parquet(a.hedef / "takvim.parquet", index=False)
    print(f"{len(t)} gün -> {a.hedef / 'takvim.parquet'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
