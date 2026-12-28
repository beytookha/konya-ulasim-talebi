"""Basit tahminler: modelin geçmesi gereken çıta.

Kullanım:  python -m konya.kiyas [--yil 2024]

2025 test yılıdır ve model tamamlanana kadar kullanılmaz.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from konya import analiz, tahmin_verisi
from konya.indir import KOK
from konya.olcum import olc

HAFTALAR = [7, 14, 21, 28]


def tahminler(t: pd.DataFrame) -> pd.DataFrame:
    """Her satır için üç basit tahmin; tamamı en az 7 gün önceki veriden."""
    g = pd.concat([tahmin_verisi.gecikme(t, gun) for gun in HAFTALAR], axis=1)
    return pd.DataFrame({
        "geçen hafta aynı saat": g.iloc[:, 0],
        "son 4 haftanın ortalaması": g.mean(axis=1),
        "son 4 haftanın ortancası": g.median(axis=1),
    }, index=t.index)


def degerlendir(t: pd.DataFrame, yil: int) -> pd.DataFrame:
    """Yöntemleri aynı satırlarda, sorunlu saatlerle ve onlarsız ölçer."""
    p = tahminler(t)
    ortak = (t["tarih"].dt.year == yil) & t["binis"].notna() & p.notna().all(axis=1)
    kapsamlar = {"tüm saatler": ortak,
                 "sorunlu saatler hariç": ortak & ~t["dusuk_kayit"] & ~t["saat_kaymasi"]}
    satirlar = [{"kapsam": k, "yöntem": ad, "saat sayısı": int(m.sum()),
                 **olc(t.loc[m, "binis"], p.loc[m, ad])}
                for k, m in kapsamlar.items() for ad in p.columns]
    return pd.DataFrame(satirlar)


def main(argv: list[str] | None = None) -> int:
    a_ = argparse.ArgumentParser(description="Basit tahminleri ölçer.")
    a_.add_argument("--yil", type=int, default=2024, choices=[2023, 2024])
    a_.add_argument("--hedef", type=Path, default=KOK / "raporlar")
    a = a_.parse_args(argv)
    binis, saatler, _ = analiz.yukle()
    t = tahmin_verisi.tablo(binis, saatler, tahmin_verisi.hat_sec(binis))
    sonuc = degerlendir(t, a.yil)
    a.hedef.mkdir(parents=True, exist_ok=True)
    sonuc.round(2).to_csv(a.hedef / f"kiyas_{a.yil}.csv", index=False)
    print(sonuc.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
