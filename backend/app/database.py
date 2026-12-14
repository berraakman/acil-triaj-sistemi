"""Veritabanı bağlantısı (SQLite + SQLAlchemy)."""

from collections.abc import Iterator
from datetime import datetime, timezone

from sqlalchemy import URL, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from . import config


class Base(DeclarativeBase):
    pass


def _motor_olustur():
    config.VERI_DIZINI.mkdir(parents=True, exist_ok=True)
    # URL.create, klasör adında boşluk veya özel karakter olsa bile güvenlidir.
    url = URL.create("sqlite", database=str(config.VERITABANI_DOSYASI))
    motor = create_engine(url, connect_args={"check_same_thread": False, "timeout": 15})

    @event.listens_for(motor, "connect")
    def _sqlite_ayarlari(dbapi_baglanti, _):
        imlec = dbapi_baglanti.cursor()
        imlec.execute("PRAGMA foreign_keys=ON")
        imlec.execute("PRAGMA journal_mode=WAL")
        imlec.execute("PRAGMA busy_timeout=15000")
        imlec.close()

    return motor


motor = _motor_olustur()
OturumFabrikasi = sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)


def ek_kurallari_uygula() -> None:
    """G-18: Bir doktorun aynı anda yalnızca bir muayenedeki hastası olabilir (veritabanı düzeyinde)."""
    with motor.begin() as baglanti:
        baglanti.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_doktor_tek_muayene "
                "ON hastalar(doktor_id) WHERE durum = 'muayenede'"
            )
        )


def get_db() -> Iterator[Session]:
    db = OturumFabrikasi()
    try:
        yield db
    finally:
        db.close()


def simdi() -> datetime:
    """Veritabanında saklanan zaman: saat dilimi bilgisi olmayan UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
