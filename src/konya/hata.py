"""Hata analizi: model nerede ve neden yanılıyor?

Buradaki hiçbir şey modeli veya test skorunu değiştirmez; yalnızca açıklar.
"""

import pandas as pd

from konya import kiyas, model


def tahmin_tablosu(yil: int = 2025) -> pd.DataFrame:
    """Güvenilir saatler için gerçek değer, model ve takvimli kural tahmini.

    Model `konya.model` ile aynı ayarlarla yeniden eğitilir (2022-2023).
    """
    t, X, takvim = model.hazirla()
    m = model.egitim_satirlari(t, [2022, 2023])
    mdl = model.egit(X[m], t.loc[m, "binis"])
    sonuc = t[["hat", "tarih", "saat", "binis"]].assign(
        model=model.tahmin_et(mdl, X), kural=kiyas.takvimli_kural(t, takvim))
    secim = (t["tarih"].dt.year == yil) & t["binis"].notna() & ~t["dusuk_kayit"] & ~t["saat_kaymasi"]
    return sonuc[secim]


def wape(q: pd.DataFrame, tahmin: str = "model") -> float:
    return float(100 * (q["binis"] - q[tahmin]).abs().sum() / q["binis"].sum())


def kirilim(q: pd.DataFrame, anahtar) -> pd.DataFrame:
    """Gruplara göre WAPE ve grubun toplam model hatasındaki payı (%)."""
    hata = (q["binis"] - q["model"]).abs()
    g = pd.DataFrame({"hata": hata, "binis": q["binis"],
                      "kural_hata": (q["binis"] - q["kural"]).abs()}).groupby(anahtar).sum()
    return pd.DataFrame({"model WAPE %": 100 * g["hata"] / g["binis"],
                         "takvimli kural WAPE %": 100 * g["kural_hata"] / g["binis"],
                         "hata payı %": 100 * g["hata"] / hata.sum()})


def calisiyor(q: pd.DataFrame) -> pd.Series:
    """Hattın o gün en az bir biniş kaydı var mı (satır bazında)."""
    return q.groupby(["hat", "tarih"])["binis"].transform("sum") > 0


def yeni_hatlar(binis: pd.DataFrame, baslangic: str, bitis: str) -> pd.DataFrame:
    """İlk kaydı verilen aralıkta olan hatlar ve toplam binişleri."""
    g = binis.groupby("hat").agg(ilk=("tarih", "min"), binis=("binis", "sum"))
    return g[g["ilk"].between(baslangic, bitis)].sort_values("binis", ascending=False)
