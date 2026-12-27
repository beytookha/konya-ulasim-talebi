import hashlib
from pathlib import Path

from konya import indir


def kayit(kaynak: Path, icerik: bytes) -> dict:
    return {"yil": 2000, "dosya": "2000.csv", "url": kaynak.as_uri(),
            "sha256": hashlib.sha256(icerik).hexdigest()}


def test_yedi_yil_tanimli():
    assert [k["yil"] for k in indir.kaynaklari_oku()] == list(range(2019, 2026))


def test_indirir_ve_dogrular(tmp_path):
    kaynak = tmp_path / "kaynak.csv"
    kaynak.write_bytes(b"a;b\n1;2\n")
    assert indir.indir(kayit(kaynak, b"a;b\n1;2\n"), tmp_path)
    assert (tmp_path / "2000.csv").read_bytes() == b"a;b\n1;2\n"
    assert not (tmp_path / "2000.csv.part").exists()


def test_degisen_dosyayi_bildirir(tmp_path, capsys):
    kaynak = tmp_path / "kaynak.csv"
    kaynak.write_bytes(b"yeni surum\n")
    assert not indir.indir(kayit(kaynak, b"eski surum\n"), tmp_path)
    assert "farklı" in capsys.readouterr().err


def test_dogru_dosya_varsa_tekrar_indirmez(tmp_path):
    (tmp_path / "2000.csv").write_bytes(b"x\n")
    olmayan = tmp_path / "olmayan.csv"
    assert indir.indir(kayit(olmayan, b"x\n"), tmp_path)
