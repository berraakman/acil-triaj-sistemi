"""Veritabanını yedekler (G-28). Uygulama çalışırken de güvenle kullanılabilir.

Kullanım (backend klasöründe):  python -m scripts.yedekle
Yedekler: veri/yedekler/acil_triyaj_YYYYMMDD_HHMMSS.db
"""

import sqlite3
from datetime import datetime

from app import config


def yedekle() -> str:
    if not config.VERITABANI_DOSYASI.exists():
        raise SystemExit(f"Veritabanı bulunamadı: {config.VERITABANI_DOSYASI}")
    config.YEDEK_DIZINI.mkdir(parents=True, exist_ok=True)
    hedef = config.YEDEK_DIZINI / f"acil_triyaj_{datetime.now():%Y%m%d_%H%M%S}.db"
    with sqlite3.connect(config.VERITABANI_DOSYASI) as kaynak, sqlite3.connect(hedef) as yedek:
        kaynak.backup(yedek)  # SQLite'ın çevrim içi yedekleme API'si
    return str(hedef)


if __name__ == "__main__":
    print(f"Yedek oluşturuldu: {yedekle()}")
