"""Şifre özetleme, JWT ve rol tabanlı yetkilendirme."""

import base64
import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import config
from .database import get_db
from .models import ROL_ADI, Kullanici

_bearer = HTTPBearer(auto_error=False)


def _on_ozet(sifre: str) -> bytes:
    """bcrypt yalnızca 72 bayta kadar şifre kabul eder; Türkçe harfler UTF-8'de 2 bayttır.
    Bu yüzden şifre önce SHA-256 ile sabit uzunlukta (44 bayt) bir değere çevrilir."""
    return base64.b64encode(hashlib.sha256(sifre.encode("utf-8")).digest())


def sifre_ozetle(sifre: str) -> str:
    return bcrypt.hashpw(_on_ozet(sifre), bcrypt.gensalt()).decode("utf-8")


def sifre_dogru_mu(sifre: str, ozet: str) -> bool:
    try:
        if bcrypt.checkpw(_on_ozet(sifre), ozet.encode("utf-8")):
            return True
        # Geri uyumluluk: sürüm 1.0.0 ile doğrudan özetlenmiş eski kayıtlar
        ham = sifre.encode("utf-8")
        return len(ham) <= 72 and bcrypt.checkpw(ham, ozet.encode("utf-8"))
    except ValueError:
        return False


def token_olustur(kullanici: Kullanici) -> str:
    simdi = datetime.now(timezone.utc)
    yuk = {
        "sub": str(kullanici.id),
        "rol": kullanici.rol,
        "iat": simdi,
        "exp": simdi + timedelta(minutes=config.OTURUM_SURESI_DK),
    }
    return jwt.encode(yuk, config.JWT_GIZLI_ANAHTAR, algorithm=config.JWT_ALGORITMA)


def _yetkisiz(mesaj: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=mesaj,
        headers={"WWW-Authenticate": "Bearer"},
    )


def aktif_kullanici(
    kimlik: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Kullanici:
    """G-02: Token'sız veya geçersiz token'lı istekler 401 ile reddedilir."""
    if kimlik is None:
        raise _yetkisiz("Bu işlem için giriş yapmalısınız.")
    try:
        yuk = jwt.decode(
            kimlik.credentials, config.JWT_GIZLI_ANAHTAR, algorithms=[config.JWT_ALGORITMA]
        )
    except jwt.ExpiredSignatureError:
        raise _yetkisiz("Oturumunuzun süresi doldu. Lütfen yeniden giriş yapın.")
    except jwt.PyJWTError:
        raise _yetkisiz("Oturum bilgisi geçersiz. Lütfen yeniden giriş yapın.")

    try:
        kullanici_id = int(yuk.get("sub", 0))
    except (TypeError, ValueError):
        raise _yetkisiz("Oturum bilgisi geçersiz. Lütfen yeniden giriş yapın.")
    kullanici = db.get(Kullanici, kullanici_id)
    if kullanici is None or not kullanici.aktif:
        raise _yetkisiz("Hesap bulunamadı veya pasif durumda.")
    return kullanici


def rol_gerekli(*roller: str):
    """G-03: Kullanıcı yalnızca rolünün izin verdiği işlemleri yapabilir (aksi hâlde 403)."""

    def _kontrol(kullanici: Kullanici = Depends(aktif_kullanici)) -> Kullanici:
        if kullanici.rol not in roller:
            izinli = ", ".join(ROL_ADI[r] for r in roller)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Bu işlem için yetkiniz yok. İzin verilen rol: {izinli}.",
            )
        return kullanici

    return _kontrol
