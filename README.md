# Konya Toplu Taşıma Talebi: Analiz ve Tahmin

*Hourly public-transit demand analysis and week-ahead forecasting for Konya, Türkiye, using 2019-2025 smart-card boarding data.*

**Soru:** Konya'da toplu taşıma talebi hangi hatta, hangi saatte yoğunlaşıyor ve bir hafta sonrası ne kadar isabetle tahmin edilebilir?

> Proje geliştirme aşamasında. Şu an veri indirme, temizleme, takvim ve keşif analizi adımları hazır.

## Öne çıkan bulgular

Ayrıntı ve grafikler: [keşif analizi](notebooks/01_kesif_analizi.ipynb)

- Hafta içi en yoğun saatler 07:00 ve 16:00 çevresi.
- Okul açıkken tipik hafta içi binişi tatil günlerinden %37-47 yüksek (2022-2025).
- Ramazan'da iftar saatine denk gelen 19:00 binişi %63-77 düşük.
- 150 numaralı tramvay hattı tek başına ağın yaklaşık dörtte birini taşıyor (2025, tipik hafta içi).

## Çalıştırma

Python 3.10 veya üzeri gerekir.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m konya.indir
python -m konya.temizle
python -m konya.takvim
pytest
```

Not defterini açmak için: `pip install -e ".[analiz]"` ve `jupyter lab notebooks/`.

## Verinin sınırları

Veri, hat ve saat bazında Konyakart biniş sayısıdır. Durak, araç doluluğu ve iniş noktası bilgisi içermez; toplam yolcu sayısı değildir.

Ücretsiz günler, saat kayması gibi sorunlar silinmez, işaretlenir: [data/README.md](data/README.md)

Kaynak ve lisans: [data/README.md](data/README.md)
