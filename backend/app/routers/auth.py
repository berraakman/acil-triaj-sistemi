from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..guvenlik import aktif_kullanici, sifre_dogru_mu, token_olustur
from ..models import Kullanici
from ..schemas import GirisIstegi, GirisYaniti, KullaniciOzet
from ..servisler import islem_kaydet

router = APIRouter(prefix="/api/auth", tags=["Kimlik doğrulama"])


@router.post("/giris", response_model=GirisYaniti, summary="Giriş yap (G-01)")
def giris(istek: GirisIstegi, db: Session = Depends(get_db)):
    kullanici = db.scalar(select(Kullanici).where(Kullanici.kullanici_adi == istek.kullanici_adi))
    if kullanici is None or not sifre_dogru_mu(istek.sifre, kullanici.sifre_ozeti):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Kullanıcı adı veya şifre hatalı.")
    if not kullanici.aktif:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Hesabınız pasif durumda. Yöneticiye başvurun.")
    islem_kaydet(db, kullanici.id, "giris")
    db.commit()
    return GirisYaniti(
        erisim_tokeni=token_olustur(kullanici),
        gecerlilik_dk=config.OTURUM_SURESI_DK,
        kullanici=KullaniciOzet.model_validate(kullanici),
    )


@router.get("/ben", response_model=KullaniciOzet, summary="Oturumdaki kullanıcı")
def ben(kullanici: Kullanici = Depends(aktif_kullanici)):
    return kullanici
