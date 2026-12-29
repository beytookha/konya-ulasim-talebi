"""Panelin okuduğu küçük özet tabloları üretir.

Kullanım:  python -m konya.panel_verisi

Tablolar `data/panel/` altında repoda durur; panel ham veri olmadan açılır.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from konya import analiz, hata
from konya.indir import KOK

PANEL = KOK / "data" / "panel"
SON_YIL = 2025
GRUPLAR = ["En yoğun", "Orta", "En az"]
SINIRLAR = (20, 100)  # 1-20 en yoğun, 21-100 orta, kalanı en az


def hat_ozeti(binis: pd.DataFrame, yil: int = SON_YIL) -> pd.DataFrame:
    """Yıl içinde kaydı olan hatlar: toplam biniş sırası, grup ve çalışma dönemi."""
    q = binis[binis["tarih"].dt.year == yil]
    o = q.groupby("hat").agg(binis=("binis", "sum"), ilk=("tarih", "min"), son=("tarih", "max"),
                             gun=("tarih", "nunique"), tur=("tur", "first"))
    o = o.sort_values("binis", ascending=False).reset_index()
    o["sira"] = range(1, len(o) + 1)
    o["grup"] = pd.cut(o["sira"], [0, *SINIRLAR, len(binis["hat"].unique()) + len(o)],
                       labels=GRUPLAR).astype(str)
    o["gunluk"] = o["binis"] / o["gun"]
    return o.astype({"tur": str})


def gun_tipi(tarih: pd.Series) -> pd.Series:
    g = tarih.dt.day_of_week
    return pd.Series("Hafta içi", index=tarih.index).mask(g == 5, "Cumartesi").mask(g == 6, "Pazar")


def saatlik_profil(binis: pd.DataFrame, saatler: pd.DataFrame, takvim: pd.DataFrame,
                   hatlar: list[int]) -> pd.DataFrame:
    """Hat, yıl, gün tipi ve saat için ortalama biniş.

    Ortalama, hattın o gün çalıştığı günler üzerinden alınır. Resmî tatiller ve
    herhangi bir saati sorunlu olan günler dışarıdadır.
    """
    st = analiz.saat_takvimi(saatler, takvim)
    g = st.groupby("tarih").agg(iyi=("guvenilir", "all"), tatil=("resmi_tatil", "first"))
    q = binis[binis["tarih"].isin(g.index[g["iyi"] & ~g["tatil"]]) & binis["hat"].isin(hatlar)]
    q = q.assign(yil=q["tarih"].dt.year, gun_tipi=gun_tipi(q["tarih"]))
    gun = q.groupby(["hat", "yil", "gun_tipi"])["tarih"].nunique().rename("gun")
    toplam = q.groupby(["hat", "yil", "gun_tipi", "saat"])["binis"].sum()
    p = toplam.reset_index().join(gun, on=["hat", "yil", "gun_tipi"])
    p["ortalama"] = (p["binis"] / p["gun"]).round(1).astype("float32")
    return p[["hat", "yil", "gun_tipi", "saat", "ortalama"]]


def uret(hedef: Path = PANEL) -> None:
    binis, saatler, takvim = analiz.yukle()
    hatlar = hat_ozeti(binis)
    liste = hatlar["hat"].tolist()
    secili = binis[binis["hat"].isin(liste)]
    tablolar = {
        "hatlar": hatlar,
        "profil": saatlik_profil(binis, saatler, takvim, liste),
        "yillik": (secili.groupby(["hat", secili["tarih"].dt.year.rename("yil")])["binis"]
                   .sum().reset_index()),
        "gunluk": (secili[secili["tarih"].dt.year == SON_YIL]
                   .groupby(["hat", "tarih"], as_index=False)["binis"].sum()),
        "ag_aylik": (analiz.aylik_gunluk_ortalama(analiz.saat_takvimi(saatler, takvim))
                     .rename("gunluk_ortalama").rename_axis("ay").reset_index()),
        "tahmin": hata.tahmin_tablosu(SON_YIL).astype({"model": "float32", "kural": "float32"}),
    }
    hedef.mkdir(parents=True, exist_ok=True)
    for ad, t in tablolar.items():
        t.to_parquet(hedef / f"{ad}.parquet", index=False, compression="zstd")
        print(f"{ad}: {len(t):,} satır")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Panel özet tablolarını üretir.")
    p.add_argument("--hedef", type=Path, default=PANEL)
    uret(p.parse_args(argv).hedef)
    return 0


if __name__ == "__main__":
    sys.exit(main())
