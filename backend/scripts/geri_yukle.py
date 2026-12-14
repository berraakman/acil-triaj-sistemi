"""Bir yedeği geri yükler (G-28). UYGULAMA DURDURULMUŞKEN çalıştırın.

Kullanım (backend klasöründe):
    python -m scripts.geri_yukle                 # en son yedeği yükler
    python -m scripts.geri_yukle <yedek_dosyası>
"""

import shutil
import sqlite3
import sys
from pathlib import Path

from app import config


def geri_yukle(yedek: Path) -> None:
    if not yedek.is_file():
        raise SystemExit(f"Yedek dosyası bulunamadı: {yedek}")
    baglanti = sqlite3.connect(yedek)
    try:
        saglam = baglanti.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        baglanti.close()
    if not saglam:
        raise SystemExit("Yedek dosyası bozuk; geri yükleme yapılmadı.")
    for ek in ("-wal", "-shm"):
        Path(str(config.VERITABANI_DOSYASI) + ek).unlink(missing_ok=True)
    config.VERI_DIZINI.mkdir(parents=True, exist_ok=True)
    shutil.copy2(yedek, config.VERITABANI_DOSYASI)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        dosya = Path(sys.argv[1])
    else:
        yedekler = sorted(config.YEDEK_DIZINI.glob("acil_triyaj_*.db"))
        if not yedekler:
            raise SystemExit(f"{config.YEDEK_DIZINI} klasöründe yedek yok.")
        dosya = yedekler[-1]
    geri_yukle(dosya)
    print(f"Geri yüklendi: {dosya}")
