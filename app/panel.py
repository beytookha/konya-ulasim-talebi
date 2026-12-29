"""Konya toplu taşıma talebi paneli.

Çalıştırma:  streamlit run app/panel.py
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

VERI = Path(__file__).resolve().parents[1] / "data" / "panel"
MAVI, TURUNCU, GRI = "#257de0", "#f47230", "#8a8a8a"
GUN_TIPLERI = ["Hafta içi", "Cumartesi", "Pazar"]


@st.cache_data
def oku(ad: str) -> pd.DataFrame:
    return pd.read_parquet(VERI / f"{ad}.parquet")


def sayi(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def hat_sec(hatlar: pd.DataFrame, anahtar: str) -> pd.Series:
    etiket = {r.hat: f"{r.hat}  ({'tramvay' if r.tur == 'tramvay' else 'otobüs'}, {r.sira}. sıra)"
              for r in hatlar.itertuples()}
    hat = st.selectbox("Hat", list(etiket), format_func=lambda h: etiket.get(h, h), key=f"hat_{anahtar}")
    return hatlar.set_index("hat").loc[hat]


def calisma_notu(o: pd.Series) -> None:
    if o["ilk"] > pd.Timestamp("2025-01-15") or o["son"] < pd.Timestamp("2025-12-15"):
        st.info(f"Bu hattın 2025 kayıtları {o['ilk']:%d.%m.%Y} - {o['son']:%d.%m.%Y} arasında "
                f"({o['gun']} gün). Düşük toplam, az talep değil kısa çalışma dönemi olabilir; "
                "hat değişikliği de olabilir.")


def ozet_kutulari(o: pd.Series) -> None:
    a, b, c = st.columns(3)
    a.metric("2025 biniş", sayi(o["binis"]))
    b.metric("Çalıştığı gün başına", sayi(o["gunluk"]))
    c.metric("Kaydı olan gün", int(o["gun"]))


def saatlik(hat: int, anahtar: str) -> None:
    st.subheader("Saatlik yoğunluk")
    p = oku("profil").query("hat == @hat")
    if p.empty:
        st.write("Bu hat için özet yok.")
        return
    yil = st.selectbox("Yıl", sorted(p["yil"].unique(), reverse=True), key=f"yil_{anahtar}")
    st.altair_chart(
        alt.Chart(p[p["yil"] == yil]).mark_line(strokeWidth=2).encode(
            x=alt.X("saat:Q", title="Saat", scale=alt.Scale(domain=[0, 23])),
            y=alt.Y("ortalama:Q", title="Ortalama biniş / saat"),
            color=alt.Color("gun_tipi:N", title="Gün", sort=GUN_TIPLERI,
                            scale=alt.Scale(domain=GUN_TIPLERI, range=[MAVI, TURUNCU, GRI])),
            tooltip=["gun_tipi", "saat", alt.Tooltip("ortalama:Q", format=".0f")],
        ), width="stretch")
    st.caption("Resmî tatiller ve sorunlu kayıtlı günler dışarıda. Kaydı olmayan saat sıfır sayılır.")


def yillar(hat: int) -> None:
    st.subheader("Yıllar içinde toplam biniş")
    y = oku("yillik").query("hat == @hat")
    st.altair_chart(
        alt.Chart(y).mark_bar(color=MAVI).encode(
            x=alt.X("yil:O", title="Yıl"), y=alt.Y("binis:Q", title="Biniş"),
            tooltip=["yil", alt.Tooltip("binis:Q", format=",")]),
        width="stretch")
    st.caption("Hat numaraları yıllar içinde güzergâh değiştirebilir.")


def tahmin(hat: int) -> None:
    st.subheader("Bir hafta önceden tahmin (2025 testi)")
    t = oku("tahmin")
    t = t[t["hat"] == hat]
    if t.empty:
        st.write("Tahmin modeli 2023'ün en yoğun 20 hattı için kuruldu; bu hat onlardan biri değil.")
        return
    gunler = t["tarih"].dt.date
    gun = st.date_input("Gün", value=pd.Timestamp("2025-10-07").date(), min_value=gunler.min(),
                        max_value=gunler.max(), key="tahmin_gunu")
    g = t[gunler == gun]
    if g.empty:
        st.write("Bu gün sorunlu kayıt olduğu için değerlendirme dışı.")
        return
    uzun = g.rename(columns={"binis": "gerçek", "model": "model tahmini"}).melt(
        id_vars="saat", value_vars=["gerçek", "model tahmini"], var_name="seri", value_name="biniş")
    st.altair_chart(
        alt.Chart(uzun).mark_line(strokeWidth=2).encode(
            x=alt.X("saat:Q", title="Saat", scale=alt.Scale(domain=[0, 23])),
            y=alt.Y("biniş:Q", title="Biniş"),
            color=alt.Color("seri:N", title=None,
                            scale=alt.Scale(domain=["gerçek", "model tahmini"], range=[MAVI, TURUNCU])),
            tooltip=["seri", "saat", alt.Tooltip("biniş:Q", format=".0f")],
        ), width="stretch")
    if g["binis"].sum() > 0:
        hata = (g["binis"] - g["model"]).abs().sum() / g["binis"].sum() * 100
        st.caption(f"Bu gün bu hatta hata (WAPE): %{hata:.0f}. Model 2022-2023 ile eğitildi.")
    else:
        st.caption("Bu gün hattın hiç kaydı yok; model hattın bittiğini bilmiyor.")


def genel(hatlar: pd.DataFrame) -> None:
    pay = hatlar.groupby("grup")["binis"].sum() / hatlar["binis"].sum() * 100
    adet = hatlar.groupby("grup").size()
    for sutun, grup in zip(st.columns(3), ["En yoğun", "Orta", "En az"]):
        sutun.metric(f"{grup}: {adet[grup]} hat", f"%{pay[grup]:.0f}", help="2025 binişindeki pay")

    st.subheader("Aylara göre günlük ortalama biniş, tüm ağ")
    st.altair_chart(
        alt.Chart(oku("ag_aylik")).mark_line(color=MAVI, strokeWidth=2).encode(
            x=alt.X("ay:T", title=None), y=alt.Y("gunluk_ortalama:Q", title="Biniş / gün"),
            tooltip=[alt.Tooltip("ay:T", format="%m.%Y"), alt.Tooltip("gunluk_ortalama:Q", format=",.0f")]),
        width="stretch")

    st.markdown("""
**Genel çıkarımlar**

- Hafta içi talep sabah 07:00 ve 16:00 çevresinde toplanıyor.
- Okul açıkken tipik hafta içi binişi tatil günlerinden %37-47 yüksek (2022-2025).
- Ramazan'da 19:00 binişi %63-77 düşük.
- 2020-2021 pandemi döneminde talep sert düştü, 2022'den itibaren 2019'un üzerinde.
""")


def main() -> None:
    st.set_page_config(page_title="Konya toplu taşıma talebi", layout="wide")
    st.title("Konya toplu taşıma talebi")
    st.caption("Veri: Konya Büyükşehir Belediyesi açık veri portalı, Konyakart saatlik biniş "
               "(CC BY 4.0). Sayılar biniştir; araç doluluğu veya durak bilgisi yoktur.")
    hatlar = oku("hatlar")
    g, yogun, orta, az = st.tabs(["Genel bakış", "En yoğun 20 hat", "Orta (21-100)", "En az yoğun"])

    with g:
        genel(hatlar)
    with yogun:
        o = hat_sec(hatlar[hatlar["grup"] == "En yoğun"], "yogun")
        ozet_kutulari(o)
        calisma_notu(o)
        saatlik(o.name, "yogun")
        yillar(o.name)
        tahmin(o.name)
    with orta:
        o = hat_sec(hatlar[hatlar["grup"] == "Orta"], "orta")
        ozet_kutulari(o)
        calisma_notu(o)
        saatlik(o.name, "orta")
        yillar(o.name)
    with az:
        st.warning("Az biniş, hattın gereksiz olduğu anlamına gelmez: kırsal erişim veya sınırlı "
                   "sefer sayısı olabilir. Bu grupta saatlik sayı çok küçük olduğu için günlük ve "
                   "haftalık biniş gösterilir.")
        o = hat_sec(hatlar[hatlar["grup"] == "En az"], "az")
        ozet_kutulari(o)
        calisma_notu(o)
        d = oku("gunluk").query("hat == @o.name").set_index("tarih")["binis"]
        d = d.reindex(pd.date_range("2025-01-01", "2025-12-31", name="tarih"), fill_value=0)
        for baslik, seri in [("Günlük biniş, 2025", d), ("Haftalık biniş, 2025", d.resample("W").sum())]:
            st.subheader(baslik)
            st.altair_chart(
                alt.Chart(seri.rename("binis").reset_index()).mark_line(color=MAVI).encode(
                    x=alt.X("tarih:T", title=None), y=alt.Y("binis:Q", title="Biniş"),
                    tooltip=[alt.Tooltip("tarih:T", format="%d.%m.%Y"), "binis"]),
                width="stretch")


main()
