from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import servisler
from ..database import get_db
from ..guvenlik import aktif_kullanici, rol_gerekli
from ..models import DOKTOR, Kullanici
from ..schemas import HastaDetayYanit, HastaYanit, SiraYaniti

router = APIRouter(prefix="/api/sira", tags=["Sıra ve muayene"])

doktor = rol_gerekli(DOKTOR)


@router.get("", response_model=SiraYaniti, summary="Acil servis panosu verisi (G-15, G-16)")
def sira(db: Session = Depends(get_db), _: Kullanici = Depends(aktif_kullanici)):
    return servisler.sira_getir(db)


@router.post("/siradakini-cagir", response_model=HastaYanit, summary="Sıradaki hastayı çağır (G-18)")
def siradakini_cagir(db: Session = Depends(get_db), kullanici: Kullanici = Depends(doktor)):
    return servisler.hasta_yanit(servisler.siradakini_cagir(db, kullanici))


@router.get(
    "/benim-hastam",
    response_model=HastaDetayYanit | None,
    summary="Doktorun şu an muayene ettiği hasta",
)
def benim_hastam(db: Session = Depends(get_db), kullanici: Kullanici = Depends(doktor)):
    hasta = servisler.doktorun_aktif_hastasi(db, kullanici)
    return servisler.hasta_yanit(hasta, detay=True) if hasta else None
