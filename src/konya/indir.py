"""Ham biniş dosyalarını Konya Açık Veri Portalı'ndan indirir.

Kullanım:  python -m konya.indir [--hedef data/raw] [--yil 2024 2025]
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
KAYNAKLAR = KOK / "data" / "kaynaklar.json"
# Portal, Python'un varsayılan istemci adını reddediyor (403).
BASLIKLAR = {"User-Agent": "konya-ulasim-talebi/0.1"}


def ozet(yol: Path) -> str:
    """Dosyanın SHA-256 özetini döndürür."""
    h = hashlib.sha256()
    with yol.open("rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


def kaynaklari_oku(yol: Path = KAYNAKLAR) -> list[dict]:
    return json.loads(yol.read_text(encoding="utf-8"))


def indir(kayit: dict, hedef: Path) -> bool:
    """Bir yılın dosyasını indirir. İçerik kayıtlı özetle aynıysa True döner."""
    yol = hedef / kayit["dosya"]
    if yol.exists() and ozet(yol) == kayit["sha256"]:
        print(f"{kayit['yil']}: zaten var")
        return True

    # Yarım kalan indirme asıl dosyanın yerine geçmesin diye önce .part'a yazılır.
    gecici = yol.with_name(yol.name + ".part")
    istek = urllib.request.Request(kayit["url"], headers=BASLIKLAR)
    with urllib.request.urlopen(istek, timeout=120) as yanit, gecici.open("wb") as f:
        while parca := yanit.read(1 << 20):
            f.write(parca)
    gecici.replace(yol)

    if ozet(yol) != kayit["sha256"]:
        print(
            f"{kayit['yil']}: indirildi, ancak içerik kayıtlı sürümden farklı. "
            "Belediye dosyayı güncellemiş olabilir; sonuçlar değişebilir.",
            file=sys.stderr,
        )
        return False
    print(f"{kayit['yil']}: indirildi ve doğrulandı")
    return True


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Konya biniş verisini indirir.")
    p.add_argument("--hedef", type=Path, default=KOK / "data" / "raw")
    p.add_argument("--yil", type=int, nargs="*", help="yalnızca bu yıllar")
    a = p.parse_args(argv)

    kayitlar = kaynaklari_oku()
    if a.yil:
        bilinmeyen = set(a.yil) - {k["yil"] for k in kayitlar}
        if bilinmeyen:
            p.error(f"veri olmayan yıl: {sorted(bilinmeyen)}")
        kayitlar = [k for k in kayitlar if k["yil"] in a.yil]

    a.hedef.mkdir(parents=True, exist_ok=True)
    sonuc = [indir(k, a.hedef) for k in kayitlar]
    return 0 if all(sonuc) else 1


if __name__ == "__main__":
    sys.exit(main())
