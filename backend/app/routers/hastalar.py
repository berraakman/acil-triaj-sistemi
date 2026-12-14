from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import kurallar, servisler
from ..database import get_db
from ..guvenlik import aktif_kullanici, rol_gerekli
from ..models import DOKTOR, HEMSIRE, Hasta, Kullanici
from ..schemas import (
    HastaDetayYanit,
    HastaOlustur,
    HastaYanit,
    SonuclandirIstegi,
    TriyajOnizlemeIstegi,
    TriyajSonucuYanit,
    VitalBulgularGiris,
)

router = APIRouter(prefix="/api", tags=["Hastalar ve triyaj"])

hemsire = rol_gerekli(HEMSIRE)
doktor = rol_gerekli(DOKTOR)


@router.post(
    "/triyaj/onizleme",
    response_model=TriyajSonucuYanit,
    summary="Kaydetmeden triyaj rengini hesapla",
)
def triyaj_onizleme(istek: TriyajOnizlemeIstegi, _: Kullanici = Depends(hemsire)):
    sonuc = servisler.triyaj_onizle(istek.yas, istek.sikayet, istek.bulgular)
    return TriyajSonucuYanit(
        renk=sonuc.renk,
        vital_rengi=sonuc.vital_rengi,
        belirleyen_bulgular=sonuc.belirleyen_bulgular,
        yukseltildi=sonuc.yukseltildi,
        aciklama=sonuc.aciklama,
        azami_bekleme_dk=kurallar.AZAMI_BEKLEME_DK[sonuc.renk],
    )


@router.post(
    "/hastalar",
    response_model=HastaYanit,
    status_code=status.HTTP_201_CREATED,
    summary="Yeni hasta kaydı (G-04)",
)
def hasta_kaydet(veri: HastaOlustur, db: Session = Depends(get_db), kullanici: Kullanici = Depends(hemsire)):
    return servisler.hasta_yanit(servisler.hasta_olustur(db, veri, kullanici))


@router.get("/hastalar", response_model=list[HastaYanit], summary="Hastaları listele")
def hastalari_listele(
    durum: str | None = Query(default=None, description="Durum filtresi (örn. muayene_bekliyor)"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: Kullanici = Depends(aktif_kullanici),
):
    sorgu = (
        select(Hasta)
        .options(selectinload(Hasta.vital_kayitlari), selectinload(Hasta.doktor))
        .order_by(Hasta.gelis_zamani.desc())
        .limit(limit)
    )
    if durum:
        sorgu = sorgu.where(Hasta.durum == durum)
    return [servisler.hasta_yanit(h) for h in db.scalars(sorgu).all()]


@router.get("/hastalar/{hasta_id}", response_model=HastaDetayYanit, summary="Hasta ayrıntısı")
def hasta_ayrintisi(hasta_id: int, db: Session = Depends(get_db), _: Kullanici = Depends(aktif_kullanici)):
    return servisler.hasta_yanit(servisler.hasta_getir(db, hasta_id), detay=True)


@router.post("/hastalar/{hasta_id}/triyaj", response_model=HastaYanit, summary="Triyaj yap (G-05…G-13)")
def triyaj(
    hasta_id: int,
    bulgular: VitalBulgularGiris,
    db: Session = Depends(get_db),
    kullanici: Kullanici = Depends(hemsire),
):
    hasta = servisler.hasta_getir(db, hasta_id)
    return servisler.hasta_yanit(servisler.triyaj_uygula(db, hasta, bulgular, kullanici, kurallar.TRIYAJ))


@router.post("/hastalar/{hasta_id}/yeniden-triyaj", response_model=HastaYanit, summary="Yeniden triyaj")
def yeniden_triyaj(
    hasta_id: int,
    bulgular: VitalBulgularGiris,
    db: Session = Depends(get_db),
    kullanici: Kullanici = Depends(hemsire),
):
    hasta = servisler.hasta_getir(db, hasta_id)
    return servisler.hasta_yanit(
        servisler.triyaj_uygula(db, hasta, bulgular, kullanici, kurallar.YENIDEN_TRIYAJ)
    )


@router.post("/hastalar/{hasta_id}/ayrildi", response_model=HastaYanit, summary="Muayene olmadan ayrıldı")
def ayrildi(hasta_id: int, db: Session = Depends(get_db), kullanici: Kullanici = Depends(hemsire)):
    hasta = servisler.hasta_getir(db, hasta_id)
    return servisler.hasta_yanit(servisler.ayrildi_isaretle(db, hasta, kullanici))


@router.post("/hastalar/{hasta_id}/sonuclandir", response_model=HastaYanit, summary="Muayeneyi sonuçlandır")
def sonuclandir(
    hasta_id: int,
    istek: SonuclandirIstegi,
    db: Session = Depends(get_db),
    kullanici: Kullanici = Depends(doktor),
):
    hasta = servisler.hasta_getir(db, hasta_id)
    return servisler.hasta_yanit(servisler.sonuclandir(db, hasta, kullanici, istek))
