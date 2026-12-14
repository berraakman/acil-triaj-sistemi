"""API'ye giren ve çıkan veri şemaları (Pydantic).

Geçerli giriş aralıkları (G-21) burada denetlenir. Hata mesajları Türkçedir;
biçimlendirme main.py içindeki hata yakalayıcıda yapılır.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from . import kurallar
from .models import ROLLER


def _utc_metin(d: datetime | None) -> str | None:
    if d is None:
        return None
    return d.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


# Veritabanındaki saat dilimsiz UTC zamanları "...Z" biçiminde döner.
UTCZaman = Annotated[datetime, PlainSerializer(_utc_metin, return_type=str)]

# Alan adlarının kullanıcıya gösterilen karşılıkları (hata mesajları için)
ALAN_ETIKETLERI = {
    "kullanici_adi": "Kullanıcı adı",
    "sifre": "Şifre",
    "ad_soyad": "Ad soyad",
    "yas": "Yaş",
    "cinsiyet": "Cinsiyet",
    "sikayet": "Şikâyet",
    "sikayet_aciklamasi": "Şikâyet açıklaması",
    "saturasyon": "Oksijen satürasyonu",
    "nabiz": "Nabız",
    "solunum": "Solunum sayısı",
    "sistolik": "Büyük tansiyon",
    "ates": "Ateş",
    "bilinc": "Bilinç",
    "sonuc": "Sonuç",
    "notu": "Not",
    "rol": "Rol",
    "eposta": "E-posta",
    "aktif": "Aktif",
    "adet": "Adet",
    "bulgular": "Vital bulgular",
}

CINSIYETLER = ("kadin", "erkek", "belirtilmedi")


def _kati_tam_sayi(deger, bilgi):
    """G-21: Yalnızca gerçek tam sayıları kabul eder (true, "90", 90.5 reddedilir)."""
    if isinstance(deger, bool) or not isinstance(deger, int):
        raise ValueError(f"{ALAN_ETIKETLERI.get(bilgi.field_name, bilgi.field_name)} tam sayı olmalıdır.")
    return deger


def _kati_sayi(deger, bilgi):
    """Sayı alanlarında true/false ve metin değerlerini reddeder."""
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        raise ValueError(f"{ALAN_ETIKETLERI.get(bilgi.field_name, bilgi.field_name)} sayı olmalıdır.")
    return deger


def _kati_mantiksal(deger, bilgi):
    if not isinstance(deger, bool):
        raise ValueError(f"{ALAN_ETIKETLERI.get(bilgi.field_name, bilgi.field_name)} true veya false olmalıdır.")
    return deger


def _tam_sayi_araligi(deger: int, alan: str, alt: int, ust: int) -> int:
    if deger < alt or deger > ust:
        raise ValueError(f"{ALAN_ETIKETLERI[alan]} {alt}–{ust} arasında olmalıdır.")
    return deger


# ---------------------------------------------------------------------------
# Kimlik doğrulama
# ---------------------------------------------------------------------------


class GirisIstegi(BaseModel):
    kullanici_adi: str
    sifre: str


class KullaniciOzet(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kullanici_adi: str
    ad_soyad: str
    rol: str


class GirisYaniti(BaseModel):
    erisim_tokeni: str
    token_turu: str = "bearer"
    gecerlilik_dk: int
    kullanici: KullaniciOzet


# ---------------------------------------------------------------------------
# Hasta ve triyaj
# ---------------------------------------------------------------------------


class VitalBulgularGiris(BaseModel):
    """G-21: Geçerli giriş aralıkları."""

    saturasyon: int
    nabiz: int
    solunum: int
    sistolik: int
    ates: float
    bilinc: str

    _tam_sayilar = field_validator("saturasyon", "nabiz", "solunum", "sistolik", mode="before")(_kati_tam_sayi)
    _sayilar = field_validator("ates", mode="before")(_kati_sayi)

    @field_validator("saturasyon")
    @classmethod
    def _sat(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "saturasyon", 0, 100)

    @field_validator("nabiz")
    @classmethod
    def _nabiz(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "nabiz", 0, 300)

    @field_validator("solunum")
    @classmethod
    def _solunum(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "solunum", 0, 80)

    @field_validator("sistolik")
    @classmethod
    def _sistolik(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "sistolik", 0, 300)

    @field_validator("ates")
    @classmethod
    def _ates(cls, v: float) -> float:
        if v < 30.0 or v > 45.0:
            raise ValueError("Ateş 30,0–45,0 arasında olmalıdır.")
        if round(v, 1) != v:
            raise ValueError("Ateş en fazla bir ondalık basamakla girilmelidir (örnek: 38,5).")
        return v

    @field_validator("bilinc")
    @classmethod
    def _bilinc(cls, v: str) -> str:
        if v not in kurallar.BILINC_DUZEYLERI:
            raise ValueError("Bilinç Uyanık, Sese yanıt, Ağrıya yanıt veya Yanıtsız olmalıdır.")
        return v

    def kurala_cevir(self) -> kurallar.VitalBulgular:
        return kurallar.VitalBulgular(**self.model_dump())


class HastaOlustur(BaseModel):
    ad_soyad: str
    yas: int
    cinsiyet: str
    sikayet: str
    sikayet_aciklamasi: str | None = None

    _tam_sayilar = field_validator("yas", mode="before")(_kati_tam_sayi)

    @field_validator("ad_soyad")
    @classmethod
    def _ad(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2 or len(v) > 60:
            raise ValueError("Ad soyad 2–60 karakter olmalıdır.")
        return v

    @field_validator("yas")
    @classmethod
    def _yas(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "yas", 0, 120)

    @field_validator("cinsiyet")
    @classmethod
    def _cinsiyet(cls, v: str) -> str:
        if v not in CINSIYETLER:
            raise ValueError("Cinsiyet Kadın, Erkek veya Belirtilmedi olmalıdır.")
        return v

    @field_validator("sikayet")
    @classmethod
    def _sikayet(cls, v: str) -> str:
        if v not in kurallar.SIKAYETLER:
            raise ValueError("Şikâyet listedeki seçeneklerden biri olmalıdır.")
        return v

    @field_validator("sikayet_aciklamasi")
    @classmethod
    def _aciklama(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if len(v) > 500:
            raise ValueError("Şikâyet açıklaması en fazla 500 karakter olabilir.")
        return v or None


class TriyajOnizlemeIstegi(BaseModel):
    yas: int
    sikayet: str
    bulgular: VitalBulgularGiris

    _tam_sayilar = field_validator("yas", mode="before")(_kati_tam_sayi)

    @field_validator("yas")
    @classmethod
    def _yas(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "yas", 0, 120)

    @field_validator("sikayet")
    @classmethod
    def _sikayet(cls, v: str) -> str:
        if v not in kurallar.SIKAYETLER:
            raise ValueError("Şikâyet listedeki seçeneklerden biri olmalıdır.")
        return v


class TriyajSonucuYanit(BaseModel):
    renk: str
    vital_rengi: str
    belirleyen_bulgular: list[str]
    yukseltildi: bool
    aciklama: str
    azami_bekleme_dk: int


class SonuclandirIstegi(BaseModel):
    sonuc: str
    notu: str | None = None

    @field_validator("sonuc")
    @classmethod
    def _sonuc(cls, v: str) -> str:
        if v not in kurallar.SONUCLAR:
            raise ValueError("Sonuç Taburcu, Yatış veya Sevk olmalıdır.")
        return v

    @field_validator("notu")
    @classmethod
    def _notu(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 1000:
            raise ValueError("Not en fazla 1000 karakter olabilir.")
        return v


class VitalKaydiYanit(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    zaman: UTCZaman
    saturasyon: int
    nabiz: int
    solunum: int
    sistolik: int
    ates: float
    bilinc: str
    hesaplanan_renk: str
    yukseltildi: bool
    aciklama: str


class HastaYanit(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    protokol_no: str
    ad_soyad: str
    yas: int
    cinsiyet: str
    sikayet: str
    sikayet_aciklamasi: str | None
    durum: str
    renk: str | None
    triyaj_aciklamasi: str | None
    gelis_zamani: UTCZaman
    triyaj_zamani: UTCZaman | None
    cagrilma_zamani: UTCZaman | None
    sonuc_zamani: UTCZaman | None
    doktor_id: int | None
    doktor_adi: str | None = None
    sonuc_notu: str | None
    # Hesaplanan alanlar
    bekleme_dk: int = 0
    sure_asildi: bool = False
    son_bulgular: VitalKaydiYanit | None = None


class HastaDetayYanit(HastaYanit):
    vital_kayitlari: list[VitalKaydiYanit] = []


class SiraYaniti(BaseModel):
    sunucu_zamani: UTCZaman
    sayilar: dict[str, int]
    bekleyenler: list[HastaYanit]
    triyaj_bekleyenler: list[HastaYanit]
    muayenedekiler: list[HastaYanit]


# ---------------------------------------------------------------------------
# Yönetim
# ---------------------------------------------------------------------------

_KULLANICI_ADI_DESENI = re.compile(r"[a-z0-9._]{3,30}")
_EPOSTA_DESENI = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class KullaniciOlustur(BaseModel):
    kullanici_adi: str
    ad_soyad: str
    rol: str
    sifre: str
    eposta: str | None = None

    @field_validator("kullanici_adi")
    @classmethod
    def _kadi(cls, v: str) -> str:
        if not _KULLANICI_ADI_DESENI.fullmatch(v):
            raise ValueError(
                "Kullanıcı adı 3–30 karakter olmalı; yalnızca küçük harf, rakam, nokta ve alt çizgi içerebilir."
            )
        return v

    @field_validator("ad_soyad")
    @classmethod
    def _ad(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2 or len(v) > 60:
            raise ValueError("Ad soyad 2–60 karakter olmalıdır.")
        return v

    @field_validator("rol")
    @classmethod
    def _rol(cls, v: str) -> str:
        if v not in ROLLER:
            raise ValueError("Rol hemşire, doktor veya yönetici olmalıdır.")
        return v

    @field_validator("sifre")
    @classmethod
    def _sifre(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 64:
            raise ValueError("Şifre 8–64 karakter olmalıdır.")
        if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]", v) or not re.search(r"\d", v):
            raise ValueError("Şifre en az bir harf ve bir rakam içermelidir.")
        return v

    @field_validator("eposta")
    @classmethod
    def _eposta(cls, v: str | None) -> str | None:
        if v is None or v.strip() == "":
            return None
        v = v.strip()
        if not _EPOSTA_DESENI.fullmatch(v):
            raise ValueError("E-posta adresi geçerli değil.")
        return v


class KullaniciGuncelle(BaseModel):
    aktif: bool

    _mantiksal = field_validator("aktif", mode="before")(_kati_mantiksal)


class KullaniciYanit(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kullanici_adi: str
    ad_soyad: str
    rol: str
    eposta: str | None
    aktif: bool
    olusturulma: UTCZaman


class IslemKaydiYanit(BaseModel):
    id: int
    zaman: UTCZaman
    kullanici_adi: str | None
    islem: str
    hasta_id: int | None
    protokol_no: str | None
    ayrinti: str | None


class BildirimYanit(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    zaman: UTCZaman
    hasta_id: int | None
    alici: str
    konu: str
    durum: str
    hata: str | None


class TopluKazaIstegi(BaseModel):
    adet: int = Field(default=30)

    _tam_sayilar = field_validator("adet", mode="before")(_kati_tam_sayi)

    @field_validator("adet")
    @classmethod
    def _adet(cls, v: int) -> int:
        return _tam_sayi_araligi(v, "adet", 1, 50)
