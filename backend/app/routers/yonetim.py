from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import servisler
from ..database import get_db
from ..guvenlik import rol_gerekli, sifre_ozetle
from .. import kurallar
from ..models import DOKTOR, YONETICI, Bildirim, Hasta, IslemKaydi, Kullanici
from ..schemas import (
    BildirimYanit,
    IslemKaydiYanit,
    KullaniciGuncelle,
    KullaniciOlustur,
    KullaniciYanit,
    TopluKazaIstegi,
)

router = APIRouter(prefix="/api/yonetim", tags=["Yönetim"])

yonetici = rol_gerekli(YONETICI)


@router.get("/kullanicilar", response_model=list[KullaniciYanit], summary="Kullanıcılar")
def kullanicilar(db: Session = Depends(get_db), _: Kullanici = Depends(yonetici)):
    return db.scalars(select(Kullanici).order_by(Kullanici.rol, Kullanici.kullanici_adi)).all()


@router.post(
    "/kullanicilar",
    response_model=KullaniciYanit,
    status_code=status.HTTP_201_CREATED,
    summary="Kullanıcı ekle (G-25)",
)
def kullanici_ekle(veri: KullaniciOlustur, db: Session = Depends(get_db), ben: Kullanici = Depends(yonetici)):
    if db.scalar(select(Kullanici).where(Kullanici.kullanici_adi == veri.kullanici_adi)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu kullanıcı adı zaten kullanılıyor.")
    yeni = Kullanici(
        kullanici_adi=veri.kullanici_adi,
        ad_soyad=veri.ad_soyad,
        rol=veri.rol,
        eposta=veri.eposta,
        sifre_ozeti=sifre_ozetle(veri.sifre),
    )
    db.add(yeni)
    db.flush()
    servisler.islem_kaydet(db, ben.id, "kullanici_ekle", None, f"{yeni.kullanici_adi} ({yeni.rol})")
    db.commit()
    db.refresh(yeni)
    return yeni


@router.patch("/kullanicilar/{kullanici_id}", response_model=KullaniciYanit, summary="Aktif/pasif yap (G-25)")
def kullanici_guncelle(
    kullanici_id: int,
    veri: KullaniciGuncelle,
    db: Session = Depends(get_db),
    ben: Kullanici = Depends(yonetici),
):
    hedef = db.get(Kullanici, kullanici_id)
    if hedef is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kullanıcı bulunamadı.")
    if hedef.id == ben.id and not veri.aktif:
        raise HTTPException(status.HTTP_409_CONFLICT, "Kendi hesabınızı pasifleştiremezsiniz.")
    if not veri.aktif and hedef.rol == DOKTOR and db.scalar(
        select(Hasta.id).where(Hasta.doktor_id == hedef.id, Hasta.durum == kurallar.MUAYENEDE)
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Muayenesi süren hastası olan doktor pasifleştirilemez. Önce muayene sonuçlandırılmalıdır.",
        )
    hedef.aktif = veri.aktif
    servisler.islem_kaydet(
        db, ben.id, "kullanici_aktif" if veri.aktif else "kullanici_pasif", None, hedef.kullanici_adi
    )
    db.commit()
    db.refresh(hedef)
    return hedef


@router.get("/istatistikler", summary="Özet ölçümler (G-26)")
def istatistikler(db: Session = Depends(get_db), _: Kullanici = Depends(yonetici)):
    return servisler.istatistikler(db)


@router.get("/islem-gecmisi", response_model=list[IslemKaydiYanit], summary="İşlem geçmişi (G-27)")
def islem_gecmisi(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: Kullanici = Depends(yonetici),
):
    kayitlar = db.scalars(
        select(IslemKaydi)
        .options(selectinload(IslemKaydi.kullanici))
        .order_by(IslemKaydi.zaman.desc(), IslemKaydi.id.desc())
        .limit(limit)
    ).all()
    hasta_idleri = {k.hasta_id for k in kayitlar if k.hasta_id}
    protokoller = (
        dict(db.execute(select(Hasta.id, Hasta.protokol_no).where(Hasta.id.in_(hasta_idleri))).all())
        if hasta_idleri
        else {}
    )
    return [
        IslemKaydiYanit(
            id=k.id,
            zaman=k.zaman,
            kullanici_adi=k.kullanici.kullanici_adi if k.kullanici else "sistem",
            islem=k.islem,
            hasta_id=k.hasta_id,
            protokol_no=protokoller.get(k.hasta_id),
            ayrinti=k.ayrinti,
        )
        for k in kayitlar
    ]


@router.get("/bildirimler", response_model=list[BildirimYanit], summary="E-posta bildirimleri (G-24)")
def bildirimler(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: Kullanici = Depends(yonetici),
):
    return db.scalars(select(Bildirim).order_by(Bildirim.zaman.desc()).limit(limit)).all()


@router.post("/toplu-kaza", summary="Toplu kaza simülasyonu (G-29)")
def toplu_kaza(istek: TopluKazaIstegi, db: Session = Depends(get_db), ben: Kullanici = Depends(yonetici)):
    adet = servisler.toplu_kaza_olustur(db, ben, istek.adet)
    return {"eklenen": adet}
