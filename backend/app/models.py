"""Veritabanı tabloları."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base, simdi

HEMSIRE = "hemsire"
DOKTOR = "doktor"
YONETICI = "yonetici"
ROLLER = (HEMSIRE, DOKTOR, YONETICI)
ROL_ADI = {HEMSIRE: "Triyaj hemşiresi", DOKTOR: "Doktor", YONETICI: "Yönetici"}


class Kullanici(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    ad_soyad: Mapped[str] = mapped_column(String(60))
    rol: Mapped[str] = mapped_column(String(20))
    eposta: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sifre_ozeti: Mapped[str] = mapped_column(String(100))
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    olusturulma: Mapped[datetime] = mapped_column(DateTime, default=simdi)


class Hasta(Base):
    __tablename__ = "hastalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    protokol_no: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    ad_soyad: Mapped[str] = mapped_column(String(60))
    yas: Mapped[int] = mapped_column(Integer)
    cinsiyet: Mapped[str] = mapped_column(String(15))
    sikayet: Mapped[str] = mapped_column(String(30))
    sikayet_aciklamasi: Mapped[str | None] = mapped_column(Text, nullable=True)

    durum: Mapped[str] = mapped_column(String(20), index=True)
    renk: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)
    triyaj_aciklamasi: Mapped[str | None] = mapped_column(Text, nullable=True)

    gelis_zamani: Mapped[datetime] = mapped_column(DateTime, default=simdi, index=True)
    triyaj_zamani: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cagrilma_zamani: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sonuc_zamani: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    kaydeden_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    doktor_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"), nullable=True)
    sonuc_notu: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Süre aşımı uyarısı bu renk için gönderildi mi? (renk değişince sıfırlanır)
    uyari_gonderildi: Mapped[bool] = mapped_column(Boolean, default=False)

    doktor: Mapped["Kullanici | None"] = relationship(foreign_keys=[doktor_id])
    vital_kayitlari: Mapped[list["VitalKaydi"]] = relationship(
        back_populates="hasta", order_by="[VitalKaydi.zaman, VitalKaydi.id]", cascade="all, delete-orphan"
    )


class VitalKaydi(Base):
    """Her triyaj veya yeniden triyajda girilen bulgular (geçmiş silinmez)."""

    __tablename__ = "vital_kayitlari"

    id: Mapped[int] = mapped_column(primary_key=True)
    hasta_id: Mapped[int] = mapped_column(ForeignKey("hastalar.id"), index=True)
    hemsire_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    zaman: Mapped[datetime] = mapped_column(DateTime, default=simdi)

    saturasyon: Mapped[int] = mapped_column(Integer)
    nabiz: Mapped[int] = mapped_column(Integer)
    solunum: Mapped[int] = mapped_column(Integer)
    sistolik: Mapped[int] = mapped_column(Integer)
    ates: Mapped[float] = mapped_column(Float)
    bilinc: Mapped[str] = mapped_column(String(20))

    hesaplanan_renk: Mapped[str] = mapped_column(String(10))
    yukseltildi: Mapped[bool] = mapped_column(Boolean, default=False)
    aciklama: Mapped[str] = mapped_column(Text)

    hasta: Mapped[Hasta] = relationship(back_populates="vital_kayitlari")


class IslemKaydi(Base):
    """İşlem geçmişi: kim, ne zaman, ne yaptı (inkâr edememe)."""

    __tablename__ = "islem_kayitlari"

    id: Mapped[int] = mapped_column(primary_key=True)
    zaman: Mapped[datetime] = mapped_column(DateTime, default=simdi, index=True)
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanicilar.id"), nullable=True)
    islem: Mapped[str] = mapped_column(String(40))
    hasta_id: Mapped[int | None] = mapped_column(ForeignKey("hastalar.id"), nullable=True)
    ayrinti: Mapped[str | None] = mapped_column(Text, nullable=True)

    kullanici: Mapped["Kullanici | None"] = relationship()


class Bildirim(Base):
    """Gönderilen (veya gönderilemeyen) e-posta uyarıları."""

    __tablename__ = "bildirimler"

    id: Mapped[int] = mapped_column(primary_key=True)
    zaman: Mapped[datetime] = mapped_column(DateTime, default=simdi, index=True)
    hasta_id: Mapped[int | None] = mapped_column(ForeignKey("hastalar.id"), nullable=True)
    alici: Mapped[str] = mapped_column(String(120))
    konu: Mapped[str] = mapped_column(String(200))
    durum: Mapped[str] = mapped_column(String(20))  # gonderildi / gonderilemedi
    hata: Mapped[str | None] = mapped_column(Text, nullable=True)
