# Veri

**Kaynak:** [Konyakart ile Saatlik Biniş Sayıları](https://acikveri.konya.bel.tr/dataset/elkart-ile-saatlik-binis-sayilari), Konya Büyükşehir Belediyesi Açık Veri Portalı
**Lisans:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.tr)

Ham dosyalar (2019-2025, yaklaşık 130 MB) repoda tutulmaz. `python -m konya.indir` komutu `data/raw/` altına indirir.

`kaynaklar.json` her yılın adresini, boyutunu, satır sayısını ve SHA-256 özetini tutar. Belediye bir dosyayı değiştirirse indirme komutu bunu bildirir.

## Temizlenmiş tablolar (`data/processed/`)

`binis.parquet`: her ham satır bir kez. `hat_no` ham numara, `hat` numara değişikliği giderilmiş kod, `tur` tramvay/otobüs.

- Tramvay 11 Ağustos 2021'de 10 numaradan 150-153'e geçmiş görünüyor. O güne kadarki 10, `hat` sütununda 150 olur (alt hat 2: 151). Alt hat 2 Kasım 2021'e kadar eski numarayla sürdüğü için tarihine bakılmadan 151 sayılır. 150 ve 151 eşlemesi biniş sayılarının sürekliliğinden çıkarıldı, resmî bir duyuruyla doğrulanmadı. Alt hat 3'ün 152'ye eşlenmesi (bisiklet tramvayı) yalnızca birkaç kayda dayanır ve ihmal edilebilir.

`saatler.parquet`: her tarih ve saat için ağ toplamı ve işaretler.

| Sütun | Anlamı |
|---|---|
| `veri_yok` | O gün hiç kayıt yok (3 ve 24 Mayıs 2020) |
| `dusuk_kayit` | Günlük toplam (veya 18-23 arasında saatlik toplam) aynı haftanın gününün çevre haftalardaki ortancasının %15'inin altında. Birçoğu bayram ve ücretsiz ulaşım günlerine benziyor, tek tek doğrulanmadı |
| `saat_kaymasi` | Saat dağılımının kaydığı görülen 9 gün |
| `pandemi` | 16 Mart 2020 - 30 Haziran 2021 |

**Modelleme uyarısı:** `dusuk_kayit` hem o günün binişinden hem sonraki 4 haftadan hesaplanır. Modele girdi olarak verilemez (veri sızıntısı). Yalnızca eğitim ve değerlendirmede hangi saatlerin dışarıda bırakılacağını seçmek için kullanılır; skorlar bu saatler dahil de raporlanır.

Pandemi kısıtlamalarındaki bazı çok düşük günler, komşu haftalar da düşük olduğu için `dusuk_kayit` almaz; `pandemi` sütunu bunları kapsar.

Bir saatte hiç satırı olmayan hat, "0 biniş" veya "sefer yok" olabilir; veri bunu ayırmıyor.
