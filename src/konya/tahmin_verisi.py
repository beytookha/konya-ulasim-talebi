"""Tahmin için hat x saat tablosu.

Seçilen hatların her günü ve saati bir satırdır; kaydı olmayan saat 0 biniştir.
Ağ genelinde hiç kayıt olmayan günlerde değer boş (NaN) bırakılır.
"""

import pandas as pd

HAT_SAYISI = 20
# Hatlar eğitim döneminin son yılına göre seçilir; sonraki yıllara bakmak sızıntı olurdu.
SECIM_YILI = 2023


def hat_sec(binis: pd.DataFrame, n: int = HAT_SAYISI, yil: int = SECIM_YILI) -> list[int]:
    """Verilen yılda en çok biniş alan `n` hat, yoğundan aza."""
    q = binis[binis["tarih"].dt.year == yil]
    return [int(h) for h in q.groupby("hat")["binis"].sum().nlargest(n).index]


def tablo(binis: pd.DataFrame, saatler: pd.DataFrame, hatlar: list[int],
          ilk: str = "2022-01-01", son: str = "2025-12-31") -> pd.DataFrame:
    """(hat, tarih, saat, binis) ve kalite işaretleri; boşluksuz."""
    s = saatler[saatler["tarih"].between(ilk, son)]
    zaman = s[["tarih", "saat", "veri_yok", "dusuk_kayit", "saat_kaymasi"]]
    tam = pd.DataFrame({"hat": hatlar}).merge(zaman, how="cross")
    toplam = (binis[binis["hat"].isin(hatlar)]
              .groupby(["hat", "tarih", "saat"], as_index=False)["binis"].sum())
    tam = tam.merge(toplam, on=["hat", "tarih", "saat"], how="left", validate="one_to_one")
    tam["binis"] = tam["binis"].fillna(0).where(~tam["veri_yok"])
    return tam.sort_values(["hat", "tarih", "saat"], ignore_index=True)


def gecikme(t: pd.DataFrame, gun: int) -> pd.Series:
    """Aynı hattın `gun` gün önceki aynı saatteki binişi.

    Tahmin bir hafta önceden yapıldığı için 7 günden kısa gecikme kabul edilmez.
    """
    if gun < 7:
        raise ValueError("7 günden kısa gecikme tahmin anında bilinmez")
    # tablo() her hat için boşluksuz ve sıralı olduğundan satır kaydırmak yeterli.
    return t.groupby("hat", sort=False)["binis"].shift(24 * gun)
