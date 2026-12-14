"""Bileşen testleri: kurallar.py (saf fonksiyonlar).

Kara kutu teknikleri: sınır değer analizi (her eşiğin iki tarafı),
karar tablosu (göğüs ağrısı × yaş) ve durum geçiş tablosu (7 durum × 5 işlem).
"""

from datetime import datetime, timedelta

import pytest

from app import kurallar as k

NORMAL = dict(saturasyon=97, nabiz=80, solunum=16, sistolik=120, ates=36.8, bilinc=k.UYANIK)


def bulgu(**degisen) -> k.VitalBulgular:
    return k.VitalBulgular(**{**NORMAL, **degisen})


# ---------------------------------------------------------------------------
# G-06 … G-11: Sınır değerleri (iki değerli sınır analizi)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "deger, beklenen",
    [(0, k.KIRMIZI), (89, k.KIRMIZI), (90, k.SARI), (93, k.SARI), (94, k.YESIL), (100, k.YESIL)],
)
def test_saturasyon_sinirlari(deger, beklenen):
    assert k.saturasyon_rengi(deger) == beklenen


@pytest.mark.parametrize(
    "deger, beklenen",
    [
        (39, k.KIRMIZI), (40, k.SARI), (49, k.SARI), (50, k.YESIL),
        (110, k.YESIL), (111, k.SARI), (130, k.SARI), (131, k.KIRMIZI),
    ],
)
def test_nabiz_sinirlari(deger, beklenen):
    assert k.nabiz_rengi(deger) == beklenen


@pytest.mark.parametrize(
    "deger, beklenen",
    [
        (7, k.KIRMIZI), (8, k.SARI), (11, k.SARI), (12, k.YESIL),
        (20, k.YESIL), (21, k.SARI), (30, k.SARI), (31, k.KIRMIZI),
    ],
)
def test_solunum_sinirlari(deger, beklenen):
    assert k.solunum_rengi(deger) == beklenen


@pytest.mark.parametrize(
    "deger, beklenen",
    [(89, k.KIRMIZI), (90, k.SARI), (99, k.SARI), (100, k.YESIL), (179, k.YESIL), (180, k.SARI)],
)
def test_sistolik_sinirlari(deger, beklenen):
    assert k.sistolik_rengi(deger) == beklenen


@pytest.mark.parametrize(
    "deger, beklenen",
    [(34.9, k.SARI), (35.0, k.YESIL), (38.9, k.YESIL), (39.0, k.SARI), (45.0, k.SARI)],
)
def test_ates_sinirlari_ondalik_adim(deger, beklenen):
    assert k.ates_rengi(deger) == beklenen


@pytest.mark.parametrize(
    "deger, beklenen",
    [(k.UYANIK, k.YESIL), (k.SESE_YANIT, k.SARI), (k.AGRIYA_YANIT, k.KIRMIZI), (k.YANITSIZ, k.KIRMIZI)],
)
def test_bilinc(deger, beklenen):
    assert k.bilinc_rengi(deger) == beklenen


def test_bilinmeyen_bilinc_hata_verir():
    with pytest.raises(ValueError):
        k.bilinc_rengi("uyuyor")


# ---------------------------------------------------------------------------
# G-05: En kötü bulgu rengi belirler
# ---------------------------------------------------------------------------


def test_butun_bulgular_normalse_yesil():
    renk, belirleyen = k.vital_rengi_hesapla(bulgu())
    assert renk == k.YESIL and belirleyen == []


def test_tek_kirmizi_bulgu_hastayi_kirmizi_yapar():
    renk, belirleyen = k.vital_rengi_hesapla(bulgu(saturasyon=88))
    assert renk == k.KIRMIZI
    assert belirleyen == ["Satürasyon %88"]


def test_kirmizi_ve_sari_bir_aradaysa_kirmizi_kazanir():
    renk, belirleyen = k.vital_rengi_hesapla(bulgu(nabiz=120, sistolik=85))
    assert renk == k.KIRMIZI
    assert belirleyen == ["Tansiyon 85 mmHg"]


def test_birden_fazla_sari_bulgu_hepsi_listelenir():
    renk, belirleyen = k.vital_rengi_hesapla(bulgu(nabiz=120, ates=39.5))
    assert renk == k.SARI
    assert belirleyen == ["Nabız 120/dk", "Ateş 39,5 °C"]


# ---------------------------------------------------------------------------
# G-12, G-13: Karar tablosu — göğüs ağrısı × yaş ≥ 40
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sikayet, yas, beklenen",
    [
        (k.GOGUS_AGRISI, 40, True),   # Durum 1: Evet / Evet  (sınır: 40)
        (k.GOGUS_AGRISI, 39, False),  # Durum 2: Evet / Hayır (sınır: 39)
        ("bas_agrisi", 40, False),    # Durum 3: Hayır / Evet
        ("bas_agrisi", 39, False),    # Durum 4: Hayır / Hayır
    ],
)
def test_yukseltme_karar_tablosu(sikayet, yas, beklenen):
    assert k.yukseltme_gerekli_mi(sikayet, yas) is beklenen


@pytest.mark.parametrize(
    "onceki, sonraki", [(k.YESIL, k.SARI), (k.SARI, k.KIRMIZI), (k.KIRMIZI, k.KIRMIZI)]
)
def test_bir_seviye_yukselt(onceki, sonraki):
    assert k.bir_seviye_yukselt(onceki) == sonraki


def test_ornek_hasta_A_gogus_agrisi_55_yas_sari():
    sonuc = k.triyaj_rengi_hesapla(
        bulgu(saturasyon=96, nabiz=98, solunum=16, sistolik=135, ates=36.8), 55, k.GOGUS_AGRISI
    )
    assert (sonuc.renk, sonuc.vital_rengi, sonuc.yukseltildi) == (k.SARI, k.YESIL, True)


def test_ornek_hasta_B_saturasyon_88_kirmizi():
    sonuc = k.triyaj_rengi_hesapla(bulgu(saturasyon=88), 23, "nefes_darligi")
    assert sonuc.renk == k.KIRMIZI and not sonuc.yukseltildi


def test_ornek_hasta_C_ates_39_sari_38_9_yesil():
    assert k.triyaj_rengi_hesapla(bulgu(ates=39.0), 30, "ates").renk == k.SARI
    assert k.triyaj_rengi_hesapla(bulgu(ates=38.9), 30, "ates").renk == k.YESIL


def test_ornek_hasta_D_nabiz_120_gogus_agrisi_kirmizi():
    sonuc = k.triyaj_rengi_hesapla(bulgu(nabiz=120), 45, k.GOGUS_AGRISI)
    assert (sonuc.renk, sonuc.vital_rengi, sonuc.yukseltildi) == (k.KIRMIZI, k.SARI, True)


def test_kirmizi_hasta_yukseltmede_degismez_ve_yukseltildi_sayilmaz():
    sonuc = k.triyaj_rengi_hesapla(bulgu(saturasyon=85), 60, k.GOGUS_AGRISI)
    assert sonuc.renk == k.KIRMIZI and sonuc.yukseltildi is False


# ---------------------------------------------------------------------------
# G-14, G-15: Bekleme süresi ve sıra
# ---------------------------------------------------------------------------

T0 = datetime(2026, 12, 18, 10, 0, 0)


@pytest.mark.parametrize(
    "renk, dakika, saniye, beklenen",
    [
        (k.KIRMIZI, 0, 59, False),  # 0 dk: aşım yok
        (k.KIRMIZI, 1, 0, True),    # 1 dk: aşım
        (k.SARI, 30, 59, False),    # 30 dk: eşitlik aşım değil
        (k.SARI, 31, 0, True),
        (k.YESIL, 120, 0, False),
        (k.YESIL, 121, 0, True),
    ],
)
def test_sure_asimi_sinirlari(renk, dakika, saniye, beklenen):
    an = T0 + timedelta(minutes=dakika, seconds=saniye)
    assert k.sure_asildi_mi(renk, T0, an) is beklenen


def test_bekleme_dk_negatif_olamaz():
    assert k.bekleme_dk(T0, T0 - timedelta(minutes=5)) == 0


def test_sira_once_renk_sonra_gelis_zamani():
    hastalar = [
        (k.YESIL, T0 - timedelta(minutes=10), 1),
        (k.SARI, T0, 2),
        (k.SARI, T0 + timedelta(minutes=2), 3),
        (k.KIRMIZI, T0 + timedelta(minutes=5), 4),
    ]
    sirali = sorted(hastalar, key=lambda h: k.sira_anahtari(*h))
    assert [h[2] for h in sirali] == [4, 2, 3, 1]


def test_ayni_renk_ayni_zaman_kucuk_numara_once():
    assert k.sira_anahtari(k.SARI, T0, 5) < k.sira_anahtari(k.SARI, T0, 7)


# ---------------------------------------------------------------------------
# G-17 … G-20: Durum geçiş tablosu (bütün hücreler)
# ---------------------------------------------------------------------------

ISLEMLER = [k.TRIYAJ, k.YENIDEN_TRIYAJ, k.CAGIR, k.SONUCLANDIR, k.AYRILDI_ISLEMI]
DURUMLAR = [k.KAYIT_EDILDI, k.MUAYENE_BEKLIYOR, k.MUAYENEDE, k.TABURCU, k.YATIS, k.SEVK, k.AYRILDI]

GECERLI = {
    (k.KAYIT_EDILDI, k.TRIYAJ): k.MUAYENE_BEKLIYOR,
    (k.MUAYENE_BEKLIYOR, k.YENIDEN_TRIYAJ): k.MUAYENE_BEKLIYOR,
    (k.MUAYENE_BEKLIYOR, k.CAGIR): k.MUAYENEDE,
    (k.MUAYENE_BEKLIYOR, k.AYRILDI_ISLEMI): k.AYRILDI,
    (k.MUAYENEDE, k.SONUCLANDIR): k.YATIS,  # sonuç "yatis" ile denenir
}


@pytest.mark.parametrize("durum", DURUMLAR)
@pytest.mark.parametrize("islem", ISLEMLER)
def test_durum_gecis_tablosu(durum, islem):
    if (durum, islem) in GECERLI:
        assert k.sonraki_durum(durum, islem, sonuc=k.YATIS) == GECERLI[(durum, islem)]
    else:
        with pytest.raises(k.GecersizGecis):
            k.sonraki_durum(durum, islem, sonuc=k.YATIS)


@pytest.mark.parametrize("sonuc", [k.TABURCU, k.YATIS, k.SEVK])
def test_sonuclandir_her_sonuc(sonuc):
    assert k.sonraki_durum(k.MUAYENEDE, k.SONUCLANDIR, sonuc) == sonuc


def test_sonuclandir_gecersiz_sonuc():
    with pytest.raises(k.GecersizGecis):
        k.sonraki_durum(k.MUAYENEDE, k.SONUCLANDIR, "eve_gitti")
