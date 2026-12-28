"""LightGBM tahmin modeli.

Kullanım:
    python -m konya.model           # 2022-2023 ile eğit, 2024 ile ölç (ayar)
    python -m konya.model --test    # son değerlendirme: 2025
"""

import argparse
import sys
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from konya import analiz, kiyas, ozellikler, tahmin_verisi
from konya.indir import KOK
from konya.olcum import olc

# 2024 üzerinde seçildi; 2025'e bakılarak değiştirilmez.
AYARLAR = dict(objective="regression_l1", learning_rate=0.05, num_leaves=127,
               min_data_in_leaf=100, feature_fraction=0.8, seed=42, deterministic=True,
               force_row_wise=True, verbosity=-1)
TUR_SAYISI = 1750
KATEGORIK = ["hat"]
TABAN = "ortanca_4"


def hazirla(klasor: Path = analiz.ISLENMIS):
    binis, saatler, takvim = analiz.yukle(klasor)
    t = tahmin_verisi.tablo(binis, saatler, tahmin_verisi.hat_sec(binis), ilk="2021-11-01")
    return t, ozellikler.girdiler(t, takvim), takvim


def egitim_satirlari(t: pd.DataFrame, yillar: list[int]) -> pd.Series:
    """Güvenilir ve gerçek değeri olan satırlar (işaretler yalnızca satır seçer)."""
    return (t["tarih"].dt.year.isin(yillar) & t["binis"].notna()
            & ~t["dusuk_kayit"] & ~t["saat_kaymasi"])


def egit(X: pd.DataFrame, y: pd.Series, ayarlar: dict = AYARLAR,
         tur: int = TUR_SAYISI) -> lgb.Booster:
    """Son 4 haftanın ortancasından sapmayı öğrenir; bu, ham sayıdan daha kolaydır."""
    veri = lgb.Dataset(X, label=y - X[TABAN].fillna(0), categorical_feature=KATEGORIK)
    return lgb.train(ayarlar, veri, num_boost_round=tur)


def tahmin_et(model: lgb.Booster, X: pd.DataFrame) -> pd.Series:
    return (X[TABAN].fillna(0) + model.predict(X)).clip(lower=0)


def karsilastir(t: pd.DataFrame, takvim: pd.DataFrame, model_tahmini: pd.Series,
                yil: int) -> pd.DataFrame:
    """Modeli ve basit yöntemleri aynı satırlarda ölçer."""
    p = kiyas.tahminler(t)
    p["takvimli kural"] = kiyas.takvimli_kural(t, takvim)
    p["model"] = model_tahmini
    ortak = (t["tarih"].dt.year == yil) & t["binis"].notna() & p.notna().all(axis=1)
    gun = t["tarih"].map(takvim.set_index("tarih")["resmi_tatil"])
    okul = t["tarih"].map(takvim.set_index("tarih")["okul"])
    temiz = ortak & ~t["dusuk_kayit"] & ~t["saat_kaymasi"]
    kapsamlar = {"tüm saatler": ortak,
                 "sorunlu saatler hariç": temiz,
                 "okul günleri": temiz & ~gun & (okul == "acik"),
                 "okul tatili": temiz & ~gun & (okul == "tatil"),
                 "resmî tatil ve bayram": temiz & gun}
    return pd.DataFrame([
        {"kapsam": k, "yöntem": ad, "saat sayısı": int(m.sum()),
         **olc(t.loc[m, "binis"], p.loc[m, ad])}
        for k, m in kapsamlar.items() for ad in p.columns])


def hat_bazinda(t: pd.DataFrame, takvim: pd.DataFrame, model_tahmini: pd.Series,
                yil: int) -> pd.DataFrame:
    """Her hat için WAPE (sorunlu saatler hariç)."""
    p = pd.DataFrame({"takvimli kural": kiyas.takvimli_kural(t, takvim), "model": model_tahmini})
    m = (t["tarih"].dt.year == yil) & t["binis"].notna() & ~t["dusuk_kayit"] & ~t["saat_kaymasi"]
    return pd.DataFrame([
        {"hat": hat, "binis": int(g["binis"].sum()),
         **{f"{ad} WAPE %": olc(g["binis"], p.loc[g.index, ad])["WAPE %"] for ad in p.columns}}
        for hat, g in t[m].groupby("hat", sort=False)])


def main(argv: list[str] | None = None) -> int:
    a_ = argparse.ArgumentParser(description="Tahmin modelini eğitir ve ölçer.")
    a_.add_argument("--test", action="store_true", help="2025 test yılında ölç")
    a_.add_argument("--hedef", type=Path, default=KOK / "raporlar")
    a = a_.parse_args(argv)
    yil = 2025 if a.test else 2024

    t, X, takvim = hazirla()
    m = egitim_satirlari(t, [2022, 2023])
    model = egit(X[m], t.loc[m, "binis"])
    tahmin = tahmin_et(model, X)
    sonuc = karsilastir(t, takvim, tahmin, yil).round(2)

    a.hedef.mkdir(parents=True, exist_ok=True)
    sonuc.to_csv(a.hedef / f"model_{yil}.csv", index=False)
    hatlar = hat_bazinda(t, takvim, tahmin, yil).round(2)
    hatlar.to_csv(a.hedef / f"model_hat_{yil}.csv", index=False)
    print(sonuc.to_string(index=False))
    print(hatlar.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
