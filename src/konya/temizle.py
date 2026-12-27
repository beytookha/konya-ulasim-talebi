"""Yedi yıllık ham dosyayı tek tabloya çevirir ve sorunlu saatleri işaretler.

Kullanım:  python -m konya.temizle [--ham data/raw] [--hedef data/processed]

Hiçbir ham satır silinmez veya değiştirilmez; sorunlar ayrı sütunlarla işaretlenir.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from konya.indir import KOK, kaynaklari_oku

SUTUNLAR = ["hat_no", "alt_hat_no", "tarih", "saat", "binis"]

# Tramvay 11 Ağustos 2021'de 10 numaradan 150-153'e geçmiş görünüyor. O günden
# sonraki "10" otobüs sayılır; tek istisna alt hat 2 (Adliye tramvayı), 151
# yükselirken Kasım 2021 başına kadar eski numarayla kayıt almaya devam ediyor.
TRAMVAY_GECIS = pd.Timestamp("2021-08-11")
TRAMVAY_HATLARI = [150, 151, 152, 153]
# Eski 10'un alt hatlarının bugünkü karşılığı (listede olmayanlar 150'ye gider).
ESKI_ALT_HAT = {2: 151, 3: 152}  # Adliye, bisiklet tramvayı

ILK_GUN, SON_GUN = pd.Timestamp("2019-01-01"), pd.Timestamp("2025-12-31")
PANDEMI = (pd.Timestamp("2020-03-16"), pd.Timestamp("2021-06-30"))

# Veride saat dağılımının kaydığı görülen günler (sebep doğrulanmadı;
# yaz/kış saati tarihlerine denk geliyor).
SAAT_KAYMASI = pd.to_datetime(
    ["2020-10-25", "2021-03-28", "2021-10-31", "2022-03-27", "2022-10-30",
     "2022-10-31", "2023-03-26", "2023-10-30", "2024-03-31"]
)

# Ağ toplamı, aynı haftanın gününün ±4 haftalık ortancasının bu oranının altındaysa
# kayıt güvenilir bir talep göstergesi sayılmaz (ör. ücretsiz bayram günleri).
DUSUK_ORAN = 0.15


def oku(yol: Path) -> pd.DataFrame:
    """Bir yıllık ham dosyayı ortak sütun adları ve türleriyle okur."""
    with yol.open(encoding="utf-8-sig") as f:
        baslik = f.readline()
        ilk = f.readline()
    ayrac = ";" if ";" in baslik else ","
    if len(baslik.split(ayrac)) != len(SUTUNLAR):
        raise ValueError(f"{yol.name}: beklenmeyen sütunlar: {baslik.strip()}")

    df = pd.read_csv(yol, sep=ayrac, encoding="utf-8-sig", header=0, names=SUTUNLAR)
    bicim = "%d.%m.%Y" if "." in ilk.split(ayrac)[2] else "%Y-%m-%d"
    # Biçime uymayan tarih sessizce boş kalmasın, hata versin.
    df["tarih"] = pd.to_datetime(df["tarih"], format=bicim)
    if df.isna().any().any():
        raise ValueError(f"{yol.name}: boş hücre var")
    return df.astype({"hat_no": "int16", "alt_hat_no": "int16", "saat": "int8", "binis": "int32"})


def hatlari_birlestir(df: pd.DataFrame) -> pd.DataFrame:
    """Numara değişikliğini gideren `hat` ve `tur` sütunlarını ekler."""
    df = df.copy()
    eski_tramvay = (df["hat_no"] == 10) & (
        (df["tarih"] <= TRAMVAY_GECIS) | (df["alt_hat_no"] == 2))
    df["hat"] = df["hat_no"]
    yeni = df.loc[eski_tramvay, "alt_hat_no"].map(ESKI_ALT_HAT).fillna(150)
    df.loc[eski_tramvay, "hat"] = yeni.astype("int16")
    tramvay = eski_tramvay | df["hat_no"].isin(TRAMVAY_HATLARI)
    df["tur"] = pd.Categorical(tramvay.map({True: "tramvay", False: "otobus"}))
    return df


def saat_tablosu(df: pd.DataFrame, ilk: pd.Timestamp = ILK_GUN,
                 son: pd.Timestamp = SON_GUN) -> pd.DataFrame:
    """Her tarih-saat için ağ toplamı ve kalite işaretleri."""
    gunler = pd.date_range(ilk, son)
    saatlik = (df.groupby(["tarih", "saat"])["binis"].sum()
               .unstack(fill_value=0)
               .reindex(index=gunler, columns=range(24), fill_value=0))
    gunluk = saatlik.sum(axis=1)

    def oran(seri):
        komsular = [seri.shift(7 * k) for k in (-4, -3, -2, -1, 1, 2, 3, 4)]
        return seri / pd.concat(komsular, axis=1).median(axis=1)

    veri_yok = gunluk == 0
    dusuk_gun = (oran(gunluk) < DUSUK_ORAN) & ~veri_yok
    # Yalnızca akşamı ücretsiz günler (ör. 15 Temmuz) için akşam saatlerine ayrıca
    # bakılır. Sabahları uygulanmaz: bayram sabahlarındaki düşüklük gerçek talep olabilir.
    dusuk_saat = pd.DataFrame({s: oran(saatlik[s]) < DUSUK_ORAN for s in range(18, 24)})
    dusuk_saat = dusuk_saat.reindex(columns=range(24), fill_value=False)

    tablo = saatlik.stack().rename("toplam").rename_axis(["tarih", "saat"]).reset_index()
    t = tablo["tarih"]
    tablo["veri_yok"] = t.map(veri_yok)
    tablo["dusuk_kayit"] = (t.map(dusuk_gun) | dusuk_saat.stack().to_numpy()) & ~tablo["veri_yok"]
    tablo["saat_kaymasi"] = t.isin(SAAT_KAYMASI)
    tablo["pandemi"] = t.between(*PANDEMI)
    return tablo


def temizle(ham: Path, hedef: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    parcalar = []
    for kayit in kaynaklari_oku():
        yol = ham / kayit["dosya"]
        if not yol.exists():
            raise FileNotFoundError(f"{yol} yok. Önce: python -m konya.indir")
        df = oku(yol)
        if not (df["tarih"].dt.year == kayit["yil"]).all():
            raise ValueError(f"{yol.name}: yıl dışı tarih var")
        parcalar.append(df)

    binis = pd.concat(parcalar, ignore_index=True)
    if binis.duplicated(["tarih", "saat", "hat_no", "alt_hat_no"]).any():
        raise ValueError("tekrar eden kayıt var")
    binis = hatlari_birlestir(binis)
    saatler = saat_tablosu(binis)

    hedef.mkdir(parents=True, exist_ok=True)
    binis.to_parquet(hedef / "binis.parquet", index=False)
    saatler.to_parquet(hedef / "saatler.parquet", index=False)
    return binis, saatler


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Ham veriyi temizler.")
    p.add_argument("--ham", type=Path, default=KOK / "data" / "raw")
    p.add_argument("--hedef", type=Path, default=KOK / "data" / "processed")
    a = p.parse_args(argv)
    binis, saatler = temizle(a.ham, a.hedef)
    print(f"{len(binis):,} satır, {binis['binis'].sum():,} biniş -> {a.hedef}")
    for ad in ["veri_yok", "dusuk_kayit", "saat_kaymasi", "pandemi"]:
        print(f"{ad}: {saatler.loc[saatler[ad], 'tarih'].nunique()} gün")
    return 0


if __name__ == "__main__":
    sys.exit(main())
