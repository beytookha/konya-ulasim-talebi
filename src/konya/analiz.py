"""Keşif analizinde kullanılan özetler.

Ortalamalarda pay, seçilen gün ve saatlerin biniş toplamı; payda ise seçilen gün
sayısıdır. Böylece bir hattın hiç satırı olmayan saati 0 olarak sayılır.
"""

from pathlib import Path

import pandas as pd

from konya.indir import KOK

ISLENMIS = KOK / "data" / "processed"


def yukle(klasor: Path = ISLENMIS) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(binis, saatler, takvim) tablolarını okur."""
    return tuple(pd.read_parquet(klasor / f"{ad}.parquet")
                 for ad in ("binis", "saatler", "takvim"))


def saat_takvimi(saatler: pd.DataFrame, takvim: pd.DataFrame) -> pd.DataFrame:
    """Saat tablosuna takvim sütunlarını ve `guvenilir` işaretini ekler."""
    t = saatler.merge(takvim, on="tarih", how="left", validate="many_to_one")
    t["guvenilir"] = ~(t["veri_yok"] | t["dusuk_kayit"] | t["saat_kaymasi"])
    return t


def tipik_gunler(takvim: pd.DataFrame, saatler: pd.DataFrame) -> pd.Series:
    """Karşılaştırmaya uygun hafta içi günleri.

    Tatil, bayram, yarım gün, pandemi ve herhangi bir saati sorunlu olan günler dışarıda.
    """
    g = saat_takvimi(saatler, takvim).groupby("tarih").agg(
        guvenilir=("guvenilir", "all"), pandemi=("pandemi", "first"))
    g = g.join(takvim.set_index("tarih"))
    secim = (g["guvenilir"] & ~g["pandemi"] & (g["haftanin_gunu"] < 5)
             & ~g["resmi_tatil"] & ~g["yarim_gun"])
    return pd.Series(g.index[secim], name="tarih")


def saatlik_ortalama(binis: pd.DataFrame, gunler: pd.Series) -> pd.Series:
    """Verilen günlerde, günün her saati için ortalama biniş."""
    if len(gunler) == 0:
        raise ValueError("gün seçimi boş")
    secili = binis[binis["tarih"].isin(gunler)]
    return (secili.groupby("saat")["binis"].sum() / len(gunler)).reindex(range(24), fill_value=0)


def gun_saat_matrisi(st: pd.DataFrame) -> pd.DataFrame:
    """Haftanın günü x saat ortalama ağ binişi (yalnızca güvenilir saatler)."""
    q = st[st["guvenilir"] & ~st["resmi_tatil"]]
    return q.pivot_table(index="haftanin_gunu", columns="saat", values="toplam", aggfunc="mean")


def hat_saat_matrisi(binis: pd.DataFrame, gunler: pd.Series, n: int = 20) -> pd.DataFrame:
    """Seçilen günlerde en yoğun `n` hattın saatlik ortalaması (yoğundan aza)."""
    secili = binis[binis["tarih"].isin(gunler)]
    tablo = secili.pivot_table(index="hat", columns="saat", values="binis",
                               aggfunc="sum", fill_value=0) / len(gunler)
    return tablo.loc[tablo.sum(axis=1).nlargest(n).index].reindex(columns=range(24), fill_value=0)


def aylik_gunluk_ortalama(st: pd.DataFrame) -> pd.Series:
    """Her ay için günlük ortalama biniş; sorunlu saati olan günler dışarıda."""
    g = st.groupby("tarih").agg(n=("toplam", "sum"), iyi=("guvenilir", "all"))
    return g.loc[g["iyi"], "n"].resample("MS").mean()
