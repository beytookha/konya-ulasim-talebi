# Konya Toplu Taşıma Talebi: Analiz ve Tahmin

*Hourly public-transit demand analysis and week-ahead forecasting for Konya, Türkiye, using 2019-2025 smart-card boarding data.*

**Soru:** Konya'da toplu taşıma talebi hangi hatta, hangi saatte yoğunlaşıyor ve bir hafta sonrası ne kadar isabetle tahmin edilebilir?

> Proje geliştirme aşamasında. Şu an veri indirme, temizleme ve takvim adımları hazır.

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

## Verinin sınırları

Veri, hat ve saat bazında Konyakart biniş sayısıdır. Durak, araç doluluğu ve iniş noktası bilgisi içermez; toplam yolcu sayısı değildir.

Ücretsiz günler, saat kayması gibi sorunlar silinmez, işaretlenir: [data/README.md](data/README.md)

Kaynak ve lisans: [data/README.md](data/README.md)
