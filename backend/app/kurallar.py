"""Triyaj kuralları.

Bu modüldeki bütün fonksiyonlar SAF fonksiyonlardır: veritabanına, ağa veya
saate kendiliğinden erişmezler. Böylece her kural tek başına birim testine
sokulabilir (bkz. tests/test_kurallar.py).

ÖNEMLİ: Kurallar ders projesi için sadeleştirilmiştir, gerçek klinik kural
değildir. Gereksinim numaraları docs/GEREKSINIMLER.md dosyasındaki
maddelerle eşleşir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------

KIRMIZI = "kirmizi"
SARI = "sari"
YESIL = "yesil"

RENKLER = (KIRMIZI, SARI, YESIL)

# Küçük sayı = daha acil (sıralamada önce gelir).
RENK_ONCELIGI = {KIRMIZI: 0, SARI: 1, YESIL: 2}

RENK_ADI = {KIRMIZI: "Kırmızı", SARI: "Sarı", YESIL: "Yeşil"}

# G-14: Renge göre en fazla bekleme süresi (dakika).
AZAMI_BEKLEME_DK = {KIRMIZI: 0, SARI: 30, YESIL: 120}

# Bilinç düzeyleri
UYANIK = "uyanik"
SESE_YANIT = "sese_yanit"
AGRIYA_YANIT = "agriya_yanit"
YANITSIZ = "yanitsiz"
BILINC_DUZEYLERI = (UYANIK, SESE_YANIT, AGRIYA_YANIT, YANITSIZ)
BILINC_ADI = {
    UYANIK: "Uyanık",
    SESE_YANIT: "Sese yanıt",
    AGRIYA_YANIT: "Ağrıya yanıt",
    YANITSIZ: "Yanıtsız",
}

# Şikâyetler
GOGUS_AGRISI = "gogus_agrisi"
SIKAYETLER = {
    GOGUS_AGRISI: "Göğüs ağrısı",
    "nefes_darligi": "Nefes darlığı",
    "karin_agrisi": "Karın ağrısı",
    "bas_agrisi": "Baş ağrısı",
    "ates": "Ateş",
    "yaralanma": "Yaralanma / travma",
    "bilinc_degisikligi": "Bilinç değişikliği",
    "diger": "Diğer",
}

# G-12: Yükseltme kuralı için yaş eşiği
YUKSELTME_YAS_ESIGI = 40

# Hasta durumları
KAYIT_EDILDI = "kayit_edildi"
MUAYENE_BEKLIYOR = "muayene_bekliyor"
MUAYENEDE = "muayenede"
TABURCU = "taburcu"
YATIS = "yatis"
SEVK = "sevk"
AYRILDI = "ayrildi"

DURUM_ADI = {
    KAYIT_EDILDI: "Kayıt edildi",
    MUAYENE_BEKLIYOR: "Muayene bekliyor",
    MUAYENEDE: "Muayenede",
    TABURCU: "Taburcu",
    YATIS: "Yatış",
    SEVK: "Sevk",
    AYRILDI: "Muayene olmadan ayrıldı",
}

SONUCLAR = (TABURCU, YATIS, SEVK)
SON_DURUMLAR = (TABURCU, YATIS, SEVK, AYRILDI)

# İşlemler
TRIYAJ = "triyaj"
YENIDEN_TRIYAJ = "yeniden_triyaj"
CAGIR = "cagir"
SONUCLANDIR = "sonuclandir"
AYRILDI_ISLEMI = "ayrildi"

ISLEM_ADI = {
    TRIYAJ: "Triyaj",
    YENIDEN_TRIYAJ: "Yeniden triyaj",
    CAGIR: "Çağır",
    SONUCLANDIR: "Sonuçlandır",
    AYRILDI_ISLEMI: "Ayrıldı",
}


# ---------------------------------------------------------------------------
# Veri yapıları
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VitalBulgular:
    saturasyon: int  # %
    nabiz: int  # /dk
    solunum: int  # /dk
    sistolik: int  # büyük tansiyon, mmHg
    ates: float  # °C, tek ondalık
    bilinc: str  # BILINC_DUZEYLERI içinden


@dataclass(frozen=True)
class TriyajSonucu:
    renk: str
    vital_rengi: str
    belirleyen_bulgular: list[str] = field(default_factory=list)
    yukseltildi: bool = False

    @property
    def aciklama(self) -> str:
        parcalar = []
        if self.belirleyen_bulgular:
            parcalar.append(
                f"{RENK_ADI[self.vital_rengi]} bulgu: " + ", ".join(self.belirleyen_bulgular)
            )
        else:
            parcalar.append("Bütün vital bulgular normal aralıkta")
        if self.yukseltildi:
            parcalar.append(
                f"Göğüs ağrısı ve yaş ≥ {YUKSELTME_YAS_ESIGI} nedeniyle "
                f"{RENK_ADI[self.vital_rengi]} → {RENK_ADI[self.renk]} yükseltildi"
            )
        return ". ".join(parcalar) + "."


# ---------------------------------------------------------------------------
# G-06 … G-11: Her bulgunun ayrı renklendirilmesi
# ---------------------------------------------------------------------------


def saturasyon_rengi(deger: int) -> str:
    """G-06: < 90 kırmızı, 90–93 sarı, ≥ 94 yeşil."""
    if deger < 90:
        return KIRMIZI
    if deger <= 93:
        return SARI
    return YESIL


def nabiz_rengi(deger: int) -> str:
    """G-07: < 40 veya > 130 kırmızı; 40–49 veya 111–130 sarı; 50–110 yeşil."""
    if deger < 40 or deger > 130:
        return KIRMIZI
    if deger < 50 or deger > 110:
        return SARI
    return YESIL


def solunum_rengi(deger: int) -> str:
    """G-08: < 8 veya > 30 kırmızı; 8–11 veya 21–30 sarı; 12–20 yeşil."""
    if deger < 8 or deger > 30:
        return KIRMIZI
    if deger < 12 or deger > 20:
        return SARI
    return YESIL


def sistolik_rengi(deger: int) -> str:
    """G-09: < 90 kırmızı; 90–99 veya ≥ 180 sarı; 100–179 yeşil."""
    if deger < 90:
        return KIRMIZI
    if deger < 100 or deger >= 180:
        return SARI
    return YESIL


def ates_rengi(deger: float) -> str:
    """G-10: < 35,0 veya ≥ 39,0 sarı; 35,0–38,9 yeşil. Ateş tek başına kırmızı yapmaz."""
    if deger < 35.0 or deger >= 39.0:
        return SARI
    return YESIL


def bilinc_rengi(deger: str) -> str:
    """G-11: Ağrıya yanıt / Yanıtsız kırmızı; Sese yanıt sarı; Uyanık yeşil."""
    if deger in (AGRIYA_YANIT, YANITSIZ):
        return KIRMIZI
    if deger == SESE_YANIT:
        return SARI
    if deger == UYANIK:
        return YESIL
    raise ValueError(f"Bilinmeyen bilinç düzeyi: {deger}")


def _ates_metni(deger: float) -> str:
    return f"{deger:.1f}".replace(".", ",")


def en_kotu_renk(renkler: list[str]) -> str:
    """Verilen renklerden en acil olanı döner."""
    return min(renkler, key=lambda r: RENK_ONCELIGI[r])


def vital_rengi_hesapla(b: VitalBulgular) -> tuple[str, list[str]]:
    """G-05: Her bulgu ayrı renklenir, en kötü bulgu rengi belirler.

    Dönüş: (renk, rengi belirleyen bulguların okunur listesi).
    Renk yeşilse belirleyen liste boş döner.
    """
    degerlendirme = [
        (saturasyon_rengi(b.saturasyon), f"Satürasyon %{b.saturasyon}"),
        (nabiz_rengi(b.nabiz), f"Nabız {b.nabiz}/dk"),
        (solunum_rengi(b.solunum), f"Solunum {b.solunum}/dk"),
        (sistolik_rengi(b.sistolik), f"Tansiyon {b.sistolik} mmHg"),
        (ates_rengi(b.ates), f"Ateş {_ates_metni(b.ates)} °C"),
        (bilinc_rengi(b.bilinc), f"Bilinç: {BILINC_ADI[b.bilinc]}"),
    ]
    renk = en_kotu_renk([r for r, _ in degerlendirme])
    if renk == YESIL:
        return renk, []
    return renk, [metin for r, metin in degerlendirme if r == renk]


# ---------------------------------------------------------------------------
# G-12, G-13: Göğüs ağrısında bir seviye yükseltme
# ---------------------------------------------------------------------------


def yukseltme_gerekli_mi(sikayet: str, yas: int) -> bool:
    """G-12: Şikâyet göğüs ağrısı VE yaş ≥ 40 ise True."""
    return sikayet == GOGUS_AGRISI and yas >= YUKSELTME_YAS_ESIGI


def bir_seviye_yukselt(renk: str) -> str:
    """G-13: Yeşil → Sarı, Sarı → Kırmızı, Kırmızı değişmez."""
    if renk == YESIL:
        return SARI
    if renk == SARI:
        return KIRMIZI
    return KIRMIZI


def triyaj_rengi_hesapla(bulgular: VitalBulgular, yas: int, sikayet: str) -> TriyajSonucu:
    """Hastanın triyaj rengini hesaplar (G-05 … G-13)."""
    vital_renk, belirleyenler = vital_rengi_hesapla(bulgular)
    renk = vital_renk
    yukseltildi = False
    if yukseltme_gerekli_mi(sikayet, yas):
        yeni = bir_seviye_yukselt(vital_renk)
        yukseltildi = yeni != vital_renk
        renk = yeni
    return TriyajSonucu(
        renk=renk,
        vital_rengi=vital_renk,
        belirleyen_bulgular=belirleyenler,
        yukseltildi=yukseltildi,
    )


# ---------------------------------------------------------------------------
# G-14 … G-16: Bekleme süresi ve sıra
# ---------------------------------------------------------------------------


def bekleme_dk(gelis_zamani: datetime, simdi: datetime) -> int:
    """Geliş zamanından bu yana geçen tam dakika (negatif olamaz)."""
    saniye = (simdi - gelis_zamani).total_seconds()
    if saniye <= 0:
        return 0
    return int(saniye // 60)


def sure_asildi_mi(renk: str, gelis_zamani: datetime, simdi: datetime) -> bool:
    """G-14: Bekleme süresi, rengin azami süresini AŞARSA True (eşitlik aşım değildir)."""
    return bekleme_dk(gelis_zamani, simdi) > AZAMI_BEKLEME_DK[renk]


def sira_anahtari(renk: str, gelis_zamani: datetime, hasta_id: int) -> tuple:
    """G-15: Önce renk (K > S > Y), aynı renkte en erken gelen önce.

    Geliş zamanı da aynıysa küçük kayıt numarası önce gelir (kararlı sıra).
    """
    return (RENK_ONCELIGI[renk], gelis_zamani, hasta_id)


# ---------------------------------------------------------------------------
# G-17 … G-20: Durum geçişleri
# ---------------------------------------------------------------------------

# (şu anki durum, işlem) -> yeni durum.
# "sonuclandir" işleminde yeni durum, seçilen sonuca (taburcu/yatış/sevk) eşittir.
GECIS_TABLOSU: dict[tuple[str, str], str] = {
    (KAYIT_EDILDI, TRIYAJ): MUAYENE_BEKLIYOR,
    (MUAYENE_BEKLIYOR, YENIDEN_TRIYAJ): MUAYENE_BEKLIYOR,
    (MUAYENE_BEKLIYOR, CAGIR): MUAYENEDE,
    (MUAYENE_BEKLIYOR, AYRILDI_ISLEMI): AYRILDI,
    (MUAYENEDE, SONUCLANDIR): "<sonuc>",
}


class GecersizGecis(Exception):
    """İzin verilmeyen bir durum geçişi denendiğinde fırlatılır."""


def sonraki_durum(durum: str, islem: str, sonuc: str | None = None) -> str:
    """Geçiş geçerliyse yeni durumu döner, değilse GecersizGecis fırlatır."""
    hedef = GECIS_TABLOSU.get((durum, islem))
    if hedef is None:
        raise GecersizGecis(
            f"'{DURUM_ADI.get(durum, durum)}' durumundaki hastaya "
            f"'{ISLEM_ADI.get(islem, islem)}' işlemi uygulanamaz."
        )
    if hedef == "<sonuc>":
        if sonuc not in SONUCLAR:
            raise GecersizGecis("Sonuç Taburcu, Yatış veya Sevk olmalıdır.")
        return sonuc
    return hedef
