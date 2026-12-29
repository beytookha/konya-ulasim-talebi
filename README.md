# Konya Toplu Taşıma Talebi: Analiz ve Tahmin

*Hourly public-transit demand analysis and week-ahead forecasting for Konya, Türkiye, using 2019-2025 smart-card boarding data.*

**English summary:** Seven years of open data are cleaned and joined with a holiday and school calendar. A LightGBM model forecasts hourly boardings one week ahead for the 20 lines that were busiest in 2023: 14.0% WAPE on the 2025 test year, against 17.5% for a calendar-blind baseline and 14.6% for a simple calendar-aware rule, so most of the gain comes from knowing the calendar. A Streamlit panel covers all lines. The rest of this document is in Turkish.

**Soru:** Konya'da toplu taşıma talebi hangi hatta, hangi saatte yoğunlaşıyor ve bir hafta sonrası ne kadar isabetle tahmin edilebilir?

![Panel: hat 150 için saatlik yoğunluk](docs/panel.png)

**Kısa cevap:** Hafta içi talep sabah 07:00 ve öğleden sonra 16:00 çevresinde toplanıyor, ağın yaklaşık dörtte biri tek bir tramvay hattında. 2023'ün en yoğun 20 hattı için bir hafta sonrasının saatlik binişi 2025'te %14,0 hatayla (WAPE) tahmin edildi; kazancın çoğu takvim bilgisinden geliyor.

## Öne çıkan bulgular

Ayrıntı ve grafikler: [keşif analizi](notebooks/01_kesif_analizi.ipynb)

- Hafta içi en yoğun saatler 07:00 ve 16:00 çevresi.
- Okul açıkken tipik hafta içi binişi tatil günlerinden %37-47 yüksek (2022-2025).
- Ramazan'da iftar saatine denk gelen 19:00 binişi %63-77 düşük.
- 150 numaralı tramvay hattı tek başına ağın yaklaşık dörtte birini taşıyor (2025, tipik hafta içi).

## Kıyas noktası: modelin geçmesi gereken çıta

Görev: en yoğun 20 hat (2023'e göre seçildi) için saatlik binişi bir hafta önceden tahmin etmek. 2024 sonuçları (WAPE: toplam mutlak hata / toplam biniş, düşük olan iyi):

| Yöntem | Tüm saatler | Sorunlu saatler hariç |
|---|---|---|
| Geçen hafta aynı saat | %18,0 | %16,6 |
| Son 4 haftanın ortalaması | %18,3 | %17,0 |
| Son 4 haftanın ortancası | **%17,7** | **%16,4** |

Basit yöntemler tatil ve bayram günlerinde çöküyor (WAPE %144-153), çünkü takvimi bilmiyorlar. Ayrıntı: `raporlar/kiyas_2024.csv`.

## Tahmin modeli: 2025 test sonucu

LightGBM, son 4 haftanın ortancasından sapmayı tahmin eder. 2022-2023 ile eğitildi, ayarlar 2024 üzerinde seçildi. 2025 eğitimde ve ayarda kullanılmadı (keşif analizindeki özetlerde 2025 verisi de vardır).

| WAPE, 2025 | Tüm saatler | Sorunlu saatler hariç |
|---|---|---|
| Son 4 haftanın ortancası | %17,5 | %15,9 |
| Takvimli kural | %14,6 | %13,6 |
| **Model** | **%14,0** | **%12,9** |

Dürüst okuma:

- Model, takvimsiz basit yönteme göre hatayı yaklaşık beşte bir azaltıyor; takvimi de kullanan basit kurala göre kazanç küçük (yaklaşık %4-5).
- 2024'te fark daha büyüktü (%12,1'e karşı %14,3). Ayarlar o yıla göre seçildiği için 2024 sonucu iyimserdi.
- 20 hattın 17'sinde model takvimli kuraldan iyi. 14, 44 ve 140 numaralı hatlarda daha kötü; 14 ve 44'te fark büyük.
- Resmî tatil ve bayramda ikisi de zayıf (yaklaşık %35).

Ayrıntı: `raporlar/model_2025.csv` ve `raporlar/model_hat_2025.csv`.

## Model nerede yanılıyor?

[Hata analizi](notebooks/02_hata_analizi.ipynb):

- 44 ve 14 numaralı hatların kayıtları 2025 içinde kesiliyor, aynı günlerde yeni numaralar başlıyor (hat değişikliği olduğu veriden çıkarım). Model eski hattı tahmin etmeye devam ediyor; toplam hatanın yaklaşık %5'i hattın hiç kayıt vermediği günlerden geliyor.
- En kötü günlerin çoğu bayram çevresi ve bayram sonrası ara tatil; model bu günlerde fazla tahmin ediyor.
- Aylar içinde en zoru Haziran.

## Panel

Genel bakış ve üç hat grubu (2025 binişine göre en yoğun 20, 21-100, kalanı). Ham veri indirmeden açılır:

```bash
pip install -e ".[panel]"
streamlit run app/panel.py
```

## Çalıştırma

Python 3.10 veya üzeri gerekir.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m konya.indir
python -m konya.temizle
python -m konya.takvim
python -m konya.kiyas
python -m konya.model          # 2024 üzerinde
python -m konya.model --test   # 2025 testi
python -m konya.panel_verisi   # panelin özet tablolarını yeniler
pytest
```

Not defterini açmak için: `pip install -e ".[analiz]"` ve `jupyter lab notebooks/`.

## Verinin sınırları

Veri, hat ve saat bazında Konyakart biniş sayısıdır. Durak, araç doluluğu ve iniş noktası bilgisi içermez; toplam yolcu sayısı değildir.

Ücretsiz günler, saat kayması gibi sorunlar silinmez, işaretlenir: [data/README.md](data/README.md)

Kaynak: Konya Büyükşehir Belediyesi Açık Veri Portalı, CC BY 4.0. Ayrıntı yine [data/README.md](data/README.md) içinde.

## Proje yapısı

```text
src/konya/   indirme, temizleme, takvim, özellikler, model, hata analizi
app/         Streamlit paneli
notebooks/   keşif ve hata analizi
raporlar/    skor tabloları
data/        takvim kaynakları ve panelin özet tabloları
tests/       testler
```

## Lisans

Kod [MIT](LICENSE) lisanslıdır. Veri ve ondan üretilen tablolar Konya Büyükşehir Belediyesi Açık Veri Portalı kaynaklıdır (CC BY 4.0).
