"""İş akışı: hasta kaydı, triyaj, sıra, muayene, süre aşımı ve istatistikler.

Kurallar kurallar.py'den gelir; bu modül onları veritabanıyla birleştirir.
"""

from __future__ import annotations

import random
import uuid
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from . import config, kurallar
from .bildirim import eposta_gonder
from .database import simdi
from .guvenlik import sifre_ozetle
from .models import DOKTOR, HEMSIRE, YONETICI, Bildirim, Hasta, IslemKaydi, Kullanici, VitalKaydi
from .schemas import (
    HastaDetayYanit,
    HastaOlustur,
    HastaYanit,
    SiraYaniti,
    SonuclandirIstegi,
    VitalBulgularGiris,
    VitalKaydiYanit,
)

# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------


def islem_kaydet(
    db: Session,
    kullanici_id: int | None,
    islem: str,
    hasta_id: int | None = None,
    ayrinti: str | None = None,
) -> None:
    """G-27: Her önemli işlem kim/ne zaman/ne bilgisiyle kaydedilir."""
    db.add(IslemKaydi(kullanici_id=kullanici_id, islem=islem, hasta_id=hasta_id, ayrinti=ayrinti))


def _bulunamadi(mesaj: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=mesaj)


def _cakisma(mesaj: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=mesaj)


def _gecis_uygula(hasta: Hasta, islem: str, sonuc: str | None = None) -> str:
    try:
        return kurallar.sonraki_durum(hasta.durum, islem, sonuc)
    except kurallar.GecersizGecis as hata:
        raise _cakisma(str(hata))


def _kosullu_guncelle(db: Session, hasta: Hasta, beklenen_durum: str, **degerler) -> None:
    """Hastayı yalnızca durumu hâlâ `beklenen_durum` ise günceller.

    Aynı hastaya iki işlem aynı anda gelirse (ör. doktor çağırırken hemşire yeniden
    triyaj yaparsa) ikinci işlem eski durumun üzerine yazamaz; 409 döner.
    """
    sonuc = db.execute(
        update(Hasta).where(Hasta.id == hasta.id, Hasta.durum == beklenen_durum).values(**degerler)
    )
    if sonuc.rowcount != 1:
        db.rollback()
        raise _cakisma("Hastanın durumu başka bir işlemle değişti. Sayfayı yenileyip tekrar deneyin.")


def hasta_getir(db: Session, hasta_id: int) -> Hasta:
    hasta = db.get(Hasta, hasta_id)
    if hasta is None:
        raise _bulunamadi("Hasta bulunamadı.")
    return hasta


# ---------------------------------------------------------------------------
# Yanıt dönüştürme
# ---------------------------------------------------------------------------


def hasta_yanit(hasta: Hasta, an: datetime | None = None, detay: bool = False) -> HastaYanit:
    an = an or simdi()
    son = hasta.vital_kayitlari[-1] if hasta.vital_kayitlari else None
    if hasta.durum == kurallar.MUAYENE_BEKLIYOR:
        bekleme = kurallar.bekleme_dk(hasta.gelis_zamani, an)
        asildi = hasta.renk is not None and kurallar.sure_asildi_mi(hasta.renk, hasta.gelis_zamani, an)
    elif hasta.durum == kurallar.KAYIT_EDILDI:
        bekleme = kurallar.bekleme_dk(hasta.gelis_zamani, an)
        asildi = False
    else:
        bitis = hasta.cagrilma_zamani or hasta.sonuc_zamani or an
        bekleme = kurallar.bekleme_dk(hasta.gelis_zamani, bitis)
        asildi = False

    sinif = HastaDetayYanit if detay else HastaYanit
    veri = dict(
        id=hasta.id,
        protokol_no=hasta.protokol_no,
        ad_soyad=hasta.ad_soyad,
        yas=hasta.yas,
        cinsiyet=hasta.cinsiyet,
        sikayet=hasta.sikayet,
        sikayet_aciklamasi=hasta.sikayet_aciklamasi,
        durum=hasta.durum,
        renk=hasta.renk,
        triyaj_aciklamasi=hasta.triyaj_aciklamasi,
        gelis_zamani=hasta.gelis_zamani,
        triyaj_zamani=hasta.triyaj_zamani,
        cagrilma_zamani=hasta.cagrilma_zamani,
        sonuc_zamani=hasta.sonuc_zamani,
        doktor_id=hasta.doktor_id,
        doktor_adi=hasta.doktor.ad_soyad if hasta.doktor else None,
        sonuc_notu=hasta.sonuc_notu,
        bekleme_dk=bekleme,
        sure_asildi=asildi,
        son_bulgular=VitalKaydiYanit.model_validate(son) if son else None,
    )
    if detay:
        veri["vital_kayitlari"] = [VitalKaydiYanit.model_validate(v) for v in hasta.vital_kayitlari]
    return sinif(**veri)


# ---------------------------------------------------------------------------
# Hasta kaydı ve triyaj
# ---------------------------------------------------------------------------


def hasta_olustur(db: Session, veri: HastaOlustur, hemsire: Kullanici) -> Hasta:
    """G-04: Hemşire yeni hasta kaydı açar; hasta 'Kayıt edildi' durumunda başlar."""
    hasta = Hasta(
        protokol_no=f"GECICI-{uuid.uuid4().hex[:12]}",
        ad_soyad=veri.ad_soyad,
        yas=veri.yas,
        cinsiyet=veri.cinsiyet,
        sikayet=veri.sikayet,
        sikayet_aciklamasi=veri.sikayet_aciklamasi,
        durum=kurallar.KAYIT_EDILDI,
        gelis_zamani=simdi(),
        kaydeden_id=hemsire.id,
    )
    db.add(hasta)
    db.flush()
    hasta.protokol_no = f"ACL-{hasta.id:06d}"
    islem_kaydet(db, hemsire.id, "hasta_kaydi", hasta.id, f"{hasta.protokol_no} kaydedildi")
    db.commit()
    db.refresh(hasta)
    return hasta


def triyaj_onizle(yas: int, sikayet: str, bulgular: VitalBulgularGiris) -> kurallar.TriyajSonucu:
    return kurallar.triyaj_rengi_hesapla(bulgular.kurala_cevir(), yas, sikayet)


def triyaj_uygula(
    db: Session, hasta: Hasta, bulgular: VitalBulgularGiris, hemsire: Kullanici, islem: str
) -> Hasta:
    """G-05 … G-13 ve G-17: Triyaj ya da yeniden triyaj."""
    onceki_durum = hasta.durum
    yeni_durum = _gecis_uygula(hasta, islem)
    sonuc = kurallar.triyaj_rengi_hesapla(bulgular.kurala_cevir(), hasta.yas, hasta.sikayet)
    an = simdi()
    onceki_renk = hasta.renk

    degerler = dict(renk=sonuc.renk, triyaj_aciklamasi=sonuc.aciklama, durum=yeni_durum)
    if hasta.triyaj_zamani is None:
        degerler["triyaj_zamani"] = an
    if onceki_renk != sonuc.renk:
        degerler["uyari_gonderildi"] = False  # yeni renk için süre aşımı yeniden değerlendirilir
    _kosullu_guncelle(db, hasta, onceki_durum, **degerler)

    db.add(
        VitalKaydi(
            hasta_id=hasta.id,
            hemsire_id=hemsire.id,
            zaman=an,
            **bulgular.model_dump(),
            hesaplanan_renk=sonuc.renk,
            yukseltildi=sonuc.yukseltildi,
            aciklama=sonuc.aciklama,
        )
    )
    ayrinti = f"Renk: {kurallar.RENK_ADI[sonuc.renk]}"
    if onceki_renk and onceki_renk != sonuc.renk:
        ayrinti = f"Renk: {kurallar.RENK_ADI[onceki_renk]} → {kurallar.RENK_ADI[sonuc.renk]}"
    islem_kaydet(db, hemsire.id, islem, hasta.id, ayrinti)
    db.commit()
    db.refresh(hasta)
    return hasta


def ayrildi_isaretle(db: Session, hasta: Hasta, hemsire: Kullanici) -> Hasta:
    yeni_durum = _gecis_uygula(hasta, kurallar.AYRILDI_ISLEMI)
    _kosullu_guncelle(db, hasta, kurallar.MUAYENE_BEKLIYOR, durum=yeni_durum, sonuc_zamani=simdi())
    islem_kaydet(db, hemsire.id, "ayrildi", hasta.id, "Muayene olmadan ayrıldı")
    db.commit()
    db.refresh(hasta)
    return hasta


# ---------------------------------------------------------------------------
# Sıra ve muayene
# ---------------------------------------------------------------------------


def doktorun_aktif_hastasi(db: Session, doktor: Kullanici) -> Hasta | None:
    return db.scalars(
        select(Hasta).where(Hasta.doktor_id == doktor.id, Hasta.durum == kurallar.MUAYENEDE)
    ).first()


def _bekleyenler_sirali(db: Session) -> list[Hasta]:
    bekleyenler = db.scalars(
        select(Hasta)
        .where(Hasta.durum == kurallar.MUAYENE_BEKLIYOR)
        .options(selectinload(Hasta.vital_kayitlari), selectinload(Hasta.doktor))
    ).all()
    return sorted(bekleyenler, key=lambda h: kurallar.sira_anahtari(h.renk, h.gelis_zamani, h.id))


def siradakini_cagir(db: Session, doktor: Kullanici) -> Hasta:
    """G-15, G-18, G-19: Sıranın en üstündeki hasta muayeneye alınır.

    İki doktor aynı anda çağırsa bile aynı hasta iki doktora verilmez:
    güncelleme yalnızca hasta hâlâ 'muayene bekliyor' durumundaysa yapılır.
    """
    if doktorun_aktif_hastasi(db, doktor) is not None:
        raise _cakisma("Muayenesi süren hastanızı sonuçlandırmadan yeni hasta çağıramazsınız.")

    for aday in _bekleyenler_sirali(db):
        try:
            sonuc = db.execute(
                update(Hasta)
                .where(Hasta.id == aday.id, Hasta.durum == kurallar.MUAYENE_BEKLIYOR)
                .values(durum=kurallar.MUAYENEDE, doktor_id=doktor.id, cagrilma_zamani=simdi())
            )
        except IntegrityError:
            # Aynı doktor iki sekmeden aynı anda çağırdı: veritabanındaki benzersiz indeks
            # bir doktorun aynı anda yalnızca bir muayenedeki hastası olmasına izin verir.
            db.rollback()
            raise _cakisma("Muayenesi süren hastanızı sonuçlandırmadan yeni hasta çağıramazsınız.")
        if sonuc.rowcount == 1:
            islem_kaydet(db, doktor.id, "cagir", aday.id, f"{aday.protokol_no} muayeneye alındı")
            db.commit()
            db.refresh(aday)
            return aday
        db.rollback()  # başka bir doktor bu hastayı az önce aldı; sıradakine geç
    raise _bulunamadi("Muayene bekleyen hasta yok.")


def sonuclandir(db: Session, hasta: Hasta, doktor: Kullanici, istek: SonuclandirIstegi) -> Hasta:
    """G-19, G-20: Muayeneyi yalnızca hastayı çağıran doktor sonuçlandırabilir."""
    if hasta.durum == kurallar.MUAYENEDE and hasta.doktor_id != doktor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu hastayı yalnızca muayeneyi başlatan doktor sonuçlandırabilir.",
        )
    yeni_durum = _gecis_uygula(hasta, kurallar.SONUCLANDIR, istek.sonuc)
    _kosullu_guncelle(
        db, hasta, kurallar.MUAYENEDE,
        durum=yeni_durum, sonuc_zamani=simdi(), sonuc_notu=(istek.notu or "").strip() or None,
    )
    islem_kaydet(db, doktor.id, "sonuclandir", hasta.id, f"Sonuç: {kurallar.DURUM_ADI[istek.sonuc]}")
    db.commit()
    db.refresh(hasta)
    return hasta


def sira_getir(db: Session) -> SiraYaniti:
    an = simdi()
    bekleyenler = _bekleyenler_sirali(db)
    triyaj_bekleyenler = db.scalars(
        select(Hasta)
        .where(Hasta.durum == kurallar.KAYIT_EDILDI)
        .order_by(Hasta.gelis_zamani)
        .options(selectinload(Hasta.vital_kayitlari))
    ).all()
    muayenedekiler = db.scalars(
        select(Hasta)
        .where(Hasta.durum == kurallar.MUAYENEDE)
        .order_by(Hasta.cagrilma_zamani)
        .options(selectinload(Hasta.vital_kayitlari), selectinload(Hasta.doktor))
    ).all()
    sayilar = Counter(h.renk for h in bekleyenler)
    return SiraYaniti(
        sunucu_zamani=an,
        sayilar={r: sayilar.get(r, 0) for r in kurallar.RENKLER},
        bekleyenler=[hasta_yanit(h, an) for h in bekleyenler],
        triyaj_bekleyenler=[hasta_yanit(h, an) for h in triyaj_bekleyenler],
        muayenedekiler=[hasta_yanit(h, an) for h in muayenedekiler],
    )


# ---------------------------------------------------------------------------
# G-22 … G-24: Süre aşımı uyarısı
# ---------------------------------------------------------------------------


def sure_asimlarini_kontrol_et(
    db: Session,
    an: datetime | None = None,
    gonderici: Callable[[str, str, str], tuple[bool, str | None]] = eposta_gonder,
) -> int:
    """Süresi aşılan ve henüz uyarısı gönderilmemiş hastalar için e-posta gönderir.

    Her hasta ve renk için bir kez uyarı gönderilir. E-posta gönderilemese de
    (servis kapalı) işlem devam eder ve bildirim 'gonderilemedi' olarak kaydedilir.
    Dönüş: işlenen uyarı sayısı.
    """
    an = an or simdi()
    sayac = 0
    for hasta in _bekleyenler_sirali(db):
        if hasta.uyari_gonderildi or not kurallar.sure_asildi_mi(hasta.renk, hasta.gelis_zamani, an):
            continue
        bekleme = kurallar.bekleme_dk(hasta.gelis_zamani, an)
        renk_adi = kurallar.RENK_ADI[hasta.renk]
        konu = f"[ACİL] {hasta.protokol_no} — {renk_adi} hasta {bekleme} dakikadır bekliyor"
        govde = (
            f"Hasta: {hasta.protokol_no} ({hasta.yas} yaş)\n"
            f"Şikâyet: {kurallar.SIKAYETLER.get(hasta.sikayet, hasta.sikayet)}\n"
            f"Triyaj rengi: {renk_adi}\n"
            f"Bekleme süresi: {bekleme} dk (izin verilen en fazla "
            f"{kurallar.AZAMI_BEKLEME_DK[hasta.renk]} dk)\n"
            f"Triyaj açıklaması: {hasta.triyaj_aciklamasi}\n"
        )
        basarili, hata = gonderici(config.SORUMLU_DOKTOR_EPOSTA, konu, govde)
        db.add(
            Bildirim(
                hasta_id=hasta.id,
                alici=config.SORUMLU_DOKTOR_EPOSTA,
                konu=konu,
                durum="gonderildi" if basarili else "gonderilemedi",
                hata=hata,
            )
        )
        hasta.uyari_gonderildi = True
        islem_kaydet(
            db,
            None,
            "sure_asimi_uyarisi",
            hasta.id,
            "E-posta gönderildi" if basarili else f"E-posta gönderilemedi: {hata}",
        )
        sayac += 1
    db.commit()
    return sayac


# ---------------------------------------------------------------------------
# Yönetim
# ---------------------------------------------------------------------------

VARSAYILAN_KULLANICILAR = [
    ("hemsire1", "Ayşe Yılmaz", HEMSIRE, "Hemsire123", "hemsire1@hastane.local"),
    ("hemsire2", "Elif Kaya", HEMSIRE, "Hemsire123", "hemsire2@hastane.local"),
    ("doktor1", "Dr. Mehmet Demir", DOKTOR, "Doktor123", "doktor1@hastane.local"),
    ("doktor2", "Dr. Zeynep Arslan", DOKTOR, "Doktor123", "doktor2@hastane.local"),
    ("yonetici", "Sistem Yöneticisi", YONETICI, "Yonetici123", "yonetici@hastane.local"),
]


def varsayilan_kullanicilari_olustur(db: Session) -> None:
    if db.scalar(select(func.count(Kullanici.id))):
        return
    for kadi, ad, rol, sifre, eposta in VARSAYILAN_KULLANICILAR:
        db.add(
            Kullanici(
                kullanici_adi=kadi,
                ad_soyad=ad,
                rol=rol,
                eposta=eposta,
                sifre_ozeti=sifre_ozetle(sifre),
            )
        )
    db.commit()


def _rastgele_bulgular(rng: random.Random, hedef: str) -> VitalBulgularGiris:
    """Toplu kaza simülasyonu için hedef renge uygun sentetik bulgular üretir."""
    b = dict(
        saturasyon=rng.randint(95, 99),
        nabiz=rng.randint(65, 100),
        solunum=rng.randint(13, 19),
        sistolik=rng.randint(110, 150),
        ates=round(rng.uniform(36.2, 37.6), 1),
        bilinc=kurallar.UYANIK,
    )
    if hedef == kurallar.SARI:
        alan = rng.choice(["saturasyon", "nabiz", "sistolik", "solunum"])
        b[alan] = {"saturasyon": rng.randint(90, 93), "nabiz": rng.randint(111, 130),
                   "sistolik": rng.randint(90, 99), "solunum": rng.randint(21, 30)}[alan]
    elif hedef == kurallar.KIRMIZI:
        alan = rng.choice(["saturasyon", "nabiz", "sistolik", "bilinc"])
        b[alan] = {"saturasyon": rng.randint(80, 89), "nabiz": rng.randint(131, 160),
                   "sistolik": rng.randint(70, 89), "bilinc": kurallar.AGRIYA_YANIT}[alan]
    return VitalBulgularGiris(**b)


def toplu_kaza_olustur(db: Session, yonetici: Kullanici, adet: int, tohum: int | None = None) -> int:
    """G-29: Yönetici için 'toplu kaza' simülasyonu (ani yük senaryosu)."""
    rng = random.Random(tohum)
    an = simdi()
    for i in range(adet):
        hedef = rng.choices(kurallar.RENKLER, weights=[2, 3, 5])[0]
        bulgular = _rastgele_bulgular(rng, hedef)
        yas = rng.randint(5, 85)
        sikayet = rng.choice(["yaralanma", "yaralanma", "yaralanma", "nefes_darligi", "gogus_agrisi"])
        sonuc = kurallar.triyaj_rengi_hesapla(bulgular.kurala_cevir(), yas, sikayet)
        hasta = Hasta(
            protokol_no=f"GECICI-{uuid.uuid4().hex[:12]}",
            ad_soyad=f"Toplu Kaza Hastası {i + 1:02d}",
            yas=yas,
            cinsiyet=rng.choice(["kadin", "erkek"]),
            sikayet=sikayet,
            sikayet_aciklamasi="Toplu kaza simülasyonu (sentetik veri)",
            durum=kurallar.MUAYENE_BEKLIYOR,
            renk=sonuc.renk,
            triyaj_aciklamasi=sonuc.aciklama,
            gelis_zamani=an + timedelta(microseconds=i),
            triyaj_zamani=an + timedelta(microseconds=i),
            kaydeden_id=yonetici.id,
        )
        db.add(hasta)
        db.flush()
        hasta.protokol_no = f"ACL-{hasta.id:06d}"
        db.add(
            VitalKaydi(
                hasta_id=hasta.id,
                hemsire_id=yonetici.id,
                zaman=an,
                **bulgular.model_dump(),
                hesaplanan_renk=sonuc.renk,
                yukseltildi=sonuc.yukseltildi,
                aciklama=sonuc.aciklama,
            )
        )
    islem_kaydet(db, yonetici.id, "toplu_kaza", None, f"{adet} sentetik hasta eklendi")
    db.commit()
    return adet


def istatistikler(db: Session) -> dict:
    """G-26: Yönetici ekranı için özet ölçümler."""
    an = simdi()
    durumlar = dict(db.execute(select(Hasta.durum, func.count()).group_by(Hasta.durum)).all())
    renkler = dict(
        db.execute(
            select(Hasta.renk, func.count()).where(Hasta.renk.is_not(None)).group_by(Hasta.renk)
        ).all()
    )

    cagrilanlar = db.execute(
        select(Hasta.renk, Hasta.gelis_zamani, Hasta.cagrilma_zamani).where(
            Hasta.cagrilma_zamani.is_not(None), Hasta.renk.is_not(None)
        )
    ).all()
    toplam_bekleme: dict[str, int] = Counter()
    adet: dict[str, int] = Counter()
    gec_cagrilan = 0
    for renk, gelis, cagrilma in cagrilanlar:
        dk = kurallar.bekleme_dk(gelis, cagrilma)
        toplam_bekleme[renk] += dk
        adet[renk] += 1
        if dk > kurallar.AZAMI_BEKLEME_DK[renk]:
            gec_cagrilan += 1

    ayrilan_asan = sum(
        1
        for renk, gelis, bitis in db.execute(
            select(Hasta.renk, Hasta.gelis_zamani, Hasta.sonuc_zamani).where(
                Hasta.durum == kurallar.AYRILDI, Hasta.renk.is_not(None), Hasta.sonuc_zamani.is_not(None)
            )
        ).all()
        if kurallar.bekleme_dk(gelis, bitis) > kurallar.AZAMI_BEKLEME_DK[renk]
    )
    su_an_asan = sum(
        1 for h in _bekleyenler_sirali(db) if kurallar.sure_asildi_mi(h.renk, h.gelis_zamani, an)
    )
    bildirim = dict(db.execute(select(Bildirim.durum, func.count()).group_by(Bildirim.durum)).all())
    # "Bugün": yerel saate (varsayılan UTC+3) göre gece yarısından beri
    fark = timedelta(hours=config.YEREL_SAAT_FARKI)
    bugun_basi = (an + fark).replace(hour=0, minute=0, second=0, microsecond=0) - fark

    return {
        "toplam_hasta": sum(durumlar.values()),
        "bugun_gelen": db.scalar(select(func.count(Hasta.id)).where(Hasta.gelis_zamani >= bugun_basi)) or 0,
        "durum_dagilimi": {d: durumlar.get(d, 0) for d in kurallar.DURUM_ADI},
        "renk_dagilimi": {r: renkler.get(r, 0) for r in kurallar.RENKLER},
        "ortalama_bekleme_dk": {
            r: (round(toplam_bekleme[r] / adet[r], 1) if adet[r] else None) for r in kurallar.RENKLER
        },
        "sure_asimi": {"gec_cagrilan": gec_cagrilan, "su_an_bekleyen": su_an_asan, "ayrilan": ayrilan_asan},
        "bildirimler": {"gonderildi": bildirim.get("gonderildi", 0), "gonderilemedi": bildirim.get("gonderilemedi", 0)},
    }
