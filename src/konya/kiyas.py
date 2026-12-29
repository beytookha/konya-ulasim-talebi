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
    """Her satır için üç takvimsiz tahmin; tamamı en az 7 gün önceki veriden."""
    g = pd.concat([tahmin_verisi.gecikme(t, gun) for gun in HAFTALAR], axis=1)
    return pd.DataFrame({
        "geçen hafta aynı saat": g.iloc[:, 0],
        "son 4 haftanın ortalaması": g.mean(axis=1),
        "son 4 haftanın ortancası": g.median(axis=1),
    }, index=t.index)


def takvimli_kural(t: pd.DataFrame, takvim: pd.DataFrame) -> pd.Series:
    """Takvimi de kullanan basit kural; modelin kıyaslanacağı güçlü çıta.

    Son 8 haftanın aynı gününden, okul ve Ramazan durumu tutan ve tatil olmayan en
    yeni 4'ünün ortancası. Resmî tatilde ise en az 7 gün önceki en yakın pazar.
    """
    c = takvim.set_index("tarih")[["okul", "ramazan", "resmi_tatil"]]
    hedef = c.reindex(t["tarih"])
    adaylar = []
    for hafta in range(1, 9):
        o = c.reindex(t["tarih"] - pd.Timedelta(weeks=hafta))
        uygun = ((o["okul"].to_numpy() == hedef["okul"].to_numpy())
                 & (o["ramazan"].to_numpy() == hedef["ramazan"].to_numpy())
                 & (o["resmi_tatil"].to_numpy() == False))  # noqa: E712 (boş değer uygun sayılmaz)
        adaylar.append(tahmin_verisi.gecikme(t, 7 * hafta).where(uygun))
    g = pd.concat(adaylar, axis=1)
    ilk_dort = g.where(g.notna().cumsum(axis=1) <= 4)
    kural = ilk_dort.median(axis=1).fillna(tahminler(t)["son 4 haftanın ortancası"])

    pazara = (t["tarih"].dt.day_of_week - 6) % 7 + 7
    pazar = pd.Series(float("nan"), index=t.index)
    for ek in (0, 7, 14):
        for gun in range(7, 14):
            secim = (pazara == gun) & pazar.isna()
            tarih = t["tarih"] - pd.Timedelta(days=gun + ek)
            uygun = c["resmi_tatil"].reindex(tarih).to_numpy() == False  # noqa: E712
            pazar[secim & uygun] = tahmin_verisi.gecikme(t, gun + ek)[secim & uygun]
    tatil = hedef["resmi_tatil"].to_numpy() == True  # noqa: E712
    return kural.mask(tatil & pazar.notna().to_numpy(), pazar)


def degerlendir(t: pd.DataFrame, takvim: pd.DataFrame, yil: int) -> pd.DataFrame:
    """Yöntemleri aynı satırlarda, sorunlu saatlerle ve onlarsız ölçer."""
    p = tahminler(t)
    p["takvimli kural"] = takvimli_kural(t, takvim)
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
    binis, saatler, takvim = analiz.yukle()
    # Takvimli kural 8 hafta geriye baktığı için tablo 2021 sonundan başlar.
    t = tahmin_verisi.tablo(binis, saatler, tahmin_verisi.hat_sec(binis), ilk="2021-11-01")
    sonuc = degerlendir(t, takvim, a.yil)
    a.hedef.mkdir(parents=True, exist_ok=True)
    sonuc.round(2).to_csv(a.hedef / f"kiyas_{a.yil}.csv", index=False)
    print(sonuc.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
