"""Acil Servis Triyaj Sistemi — FastAPI uygulaması.

Çalıştırma (backend klasöründe):  uvicorn app.main:app --reload
API dokümantasyonu:               http://localhost:8000/docs
"""

import asyncio
import contextlib
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config, servisler
from .database import Base, OturumFabrikasi, ek_kurallari_uygula, motor, simdi
from .routers import auth, hastalar, sira, yonetim
from .schemas import ALAN_ETIKETLERI, _utc_metin

logger = logging.getLogger("acil_triyaj")


# ---------------------------------------------------------------------------
# Arka plan görevi: süre aşımı kontrolü (G-22)
# ---------------------------------------------------------------------------


def _sure_kontrolu_bir_kez() -> int:
    with OturumFabrikasi() as db:
        return servisler.sure_asimlarini_kontrol_et(db)


async def _sure_kontrol_dongusu() -> None:
    while True:
        await asyncio.sleep(config.SURE_KONTROL_ARALIGI_SN)
        try:
            adet = await asyncio.to_thread(_sure_kontrolu_bir_kez)
            if adet:
                logger.info("Süre aşımı uyarısı: %s hasta", adet)
        except Exception:  # döngü hiçbir hatada durmamalı
            logger.exception("Süre aşımı kontrolü sırasında hata")


@asynccontextmanager
async def yasam_dongusu(_: FastAPI):
    Base.metadata.create_all(bind=motor)
    ek_kurallari_uygula()
    if config.VARSAYILAN_KULLANICILARI_OLUSTUR:
        with OturumFabrikasi() as db:
            servisler.varsayilan_kullanicilari_olustur(db)
    gorev = None
    if config.SURE_KONTROL_ARALIGI_SN > 0:
        gorev = asyncio.create_task(_sure_kontrol_dongusu())
    yield
    if gorev:
        gorev.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await gorev


app = FastAPI(
    title=config.UYGULAMA_ADI,
    version=config.SURUM,
    description=(
        "BMB4009 Yazılım Kalitesi ve Sınaması — Grup 14 projesi.\n\n"
        "Önce **POST /api/auth/giris** ile token alın, ardından sağ üstteki **Authorize** "
        "düğmesine token'ı yapıştırın. Varsayılan kullanıcılar README dosyasındadır.\n\n"
        "Triyaj kuralları ders projesi için sadeleştirilmiştir, gerçek klinik kural değildir."
    ),
    lifespan=yasam_dongusu,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_KAYNAKLARI,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Türkçe hata yanıtları
# ---------------------------------------------------------------------------

_EK_ETIKETLER = {"hasta_id": "Hasta numarası", "kullanici_id": "Kullanıcı numarası", "limit": "Limit"}


def _hata_mesaji(hata: dict) -> tuple[str, str]:
    konum = [str(p) for p in hata.get("loc", ()) if p not in ("body", "query", "path")]
    alan_yolu = ".".join(konum)
    alan = next((p for p in reversed(konum) if not p.isdigit()), "")
    etiket = ALAN_ETIKETLERI.get(alan) or _EK_ETIKETLER.get(alan) or alan or "İstek"
    tur = hata.get("type", "")
    if tur == "value_error":
        mesaj = str(hata.get("msg", "")).removeprefix("Value error, ")
    elif tur == "missing":
        mesaj = f"{etiket} zorunludur."
    elif tur in ("int_parsing", "int_type", "int_from_float"):
        mesaj = f"{etiket} tam sayı olmalıdır."
    elif tur in ("float_parsing", "float_type", "finite_number"):
        mesaj = f"{etiket} sayı olmalıdır."
    elif tur in ("string_type",):
        mesaj = f"{etiket} metin olmalıdır."
    elif tur in ("bool_parsing", "bool_type"):
        mesaj = f"{etiket} doğru veya yanlış (true/false) olmalıdır."
    elif tur in ("greater_than_equal", "less_than_equal"):
        mesaj = f"{etiket} izin verilen aralığın dışında."
    elif tur == "json_invalid":
        alan_yolu = ""
        mesaj = "İstek gövdesi geçerli bir JSON değil."
    elif tur in ("model_attributes_type", "dict_type", "model_type"):
        mesaj = "İstek gövdesi beklenen biçimde değil."
    else:
        mesaj = f"{etiket}: geçersiz değer."
    return alan_yolu, mesaj


@app.exception_handler(RequestValidationError)
async def _dogrulama_hatasi(_: Request, exc: RequestValidationError):
    hatalar = [dict(zip(("alan", "mesaj"), _hata_mesaji(h))) for h in exc.errors()]
    return JSONResponse(
        status_code=422,
        content={"detail": hatalar[0]["mesaj"] if hatalar else "Geçersiz istek.", "hatalar": hatalar},
    )


_HTTP_CEVIRI = {
    "Not Found": "Aranan adres bulunamadı.",
    "Method Not Allowed": "Bu adres bu HTTP yöntemini desteklemiyor.",
    "Internal Server Error": "Sunucuda beklenmeyen bir hata oluştu.",
}


@app.exception_handler(Exception)
async def _beklenmeyen_hata(_: Request, exc: Exception):
    """G-31, G-38: Beklenmeyen hatalar da Türkçe JSON döner; iç ayrıntı istemciye gösterilmez."""
    logger.exception("Beklenmeyen hata", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Sunucuda beklenmeyen bir hata oluştu."})


@app.exception_handler(StarletteHTTPException)
async def _http_hatasi(_: Request, exc: StarletteHTTPException):
    detay = _HTTP_CEVIRI.get(exc.detail, exc.detail) if isinstance(exc.detail, str) else exc.detail
    return JSONResponse(status_code=exc.status_code, content={"detail": detay}, headers=exc.headers)


# ---------------------------------------------------------------------------
# Router'lar
# ---------------------------------------------------------------------------

app.include_router(auth.router)
app.include_router(hastalar.router)
app.include_router(sira.router)
app.include_router(yonetim.router)


@app.get("/api/saglik", tags=["Sistem"], summary="Sağlık kontrolü ve sürüm")
def saglik():
    return {"durum": "calisiyor", "surum": config.SURUM, "zaman": _utc_metin(simdi())}


@app.get("/kilavuz", tags=["Sistem"], summary="Kullanıcı kılavuzu (PDF, G-39)")
def kilavuz():
    """G-39: Kullanıcı kılavuzu uygulamanın içinden, oturum gerektirmeden açılır."""
    if not config.KILAVUZ_DOSYASI.is_file():
        raise StarletteHTTPException(status_code=404, detail="Kullanıcı kılavuzu bulunamadı.")
    return FileResponse(
        config.KILAVUZ_DOSYASI,
        media_type="application/pdf",
        filename="Acil-Triyaj-Kullanici-Kilavuzu.pdf",
        content_disposition_type="inline",
    )


# ---------------------------------------------------------------------------
# Derlenmiş React arayüzü (varsa) aynı adresten sunulur
# ---------------------------------------------------------------------------

ARAYUZ_DIZINI = Path(
    os.getenv("ARAYUZ_DIZINI", str(config.BACKEND_DIZINI.parent / "frontend" / "dist"))
).resolve()

if ARAYUZ_DIZINI.is_dir():

    @app.get("/{yol:path}", include_in_schema=False)
    def arayuz(yol: str):
        if yol == "api" or yol.startswith("api/"):
            raise StarletteHTTPException(status_code=404, detail="Not Found")
        dosya = (ARAYUZ_DIZINI / yol).resolve()
        if yol and dosya.is_file() and ARAYUZ_DIZINI in dosya.parents:
            return FileResponse(dosya)
        return FileResponse(ARAYUZ_DIZINI / "index.html")
