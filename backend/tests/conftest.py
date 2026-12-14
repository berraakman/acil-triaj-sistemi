"""Test ortamı: her test oturumu geçici bir veritabanı kullanır."""

import os
import tempfile

# Uygulama içe aktarılmadan ÖNCE ayarlanmalı.
os.environ["VERI_DIZINI"] = tempfile.mkdtemp(prefix="acil_triyaj_test_")
os.environ["SURE_KONTROL_ARALIGI_SN"] = "0"  # arka plan döngüsü testlerde kapalı
os.environ["SMTP_PORT"] = "1"  # gerçek e-posta gönderilmesin

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.database import OturumFabrikasi  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Bildirim, Hasta, IslemKaydi, VitalKaydi  # noqa: E402

NORMAL_BULGULAR = {
    "saturasyon": 97,
    "nabiz": 80,
    "solunum": 16,
    "sistolik": 120,
    "ates": 36.8,
    "bilinc": "uyanik",
}


@pytest.fixture(scope="session")
def istemci():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def temiz_veritabani():
    """Her testten önce hasta ile ilgili tabloları boşaltır (kullanıcılar kalır)."""
    with OturumFabrikasi() as db:
        for tablo in (Bildirim, IslemKaydi, VitalKaydi, Hasta):
            db.execute(delete(tablo))
        db.commit()
    yield


def _baslik(istemci: TestClient, kullanici_adi: str, sifre: str) -> dict:
    yanit = istemci.post("/api/auth/giris", json={"kullanici_adi": kullanici_adi, "sifre": sifre})
    assert yanit.status_code == 200, yanit.text
    return {"Authorization": f"Bearer {yanit.json()['erisim_tokeni']}"}


@pytest.fixture(scope="session")
def hemsire(istemci):
    return _baslik(istemci, "hemsire1", "Hemsire123")


@pytest.fixture(scope="session")
def doktor1(istemci):
    return _baslik(istemci, "doktor1", "Doktor123")


@pytest.fixture(scope="session")
def doktor2(istemci):
    return _baslik(istemci, "doktor2", "Doktor123")


@pytest.fixture(scope="session")
def yonetici(istemci):
    return _baslik(istemci, "yonetici", "Yonetici123")


@pytest.fixture
def hasta_olustur(istemci, hemsire):
    """Hasta kaydeder, istenirse triyajını da yapar."""

    def _olustur(yas=30, sikayet="diger", bulgular=None, triyaj=True):
        yanit = istemci.post(
            "/api/hastalar",
            json={"ad_soyad": "Deneme Hasta", "yas": yas, "cinsiyet": "kadin", "sikayet": sikayet},
            headers=hemsire,
        )
        assert yanit.status_code == 201, yanit.text
        hasta = yanit.json()
        if triyaj:
            yanit = istemci.post(
                f"/api/hastalar/{hasta['id']}/triyaj",
                json=bulgular or NORMAL_BULGULAR,
                headers=hemsire,
            )
            assert yanit.status_code == 200, yanit.text
            hasta = yanit.json()
        return hasta

    return _olustur
