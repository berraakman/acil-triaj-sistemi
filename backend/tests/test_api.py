"""Bileşen entegrasyon ve API testleri."""

from datetime import timedelta

from app import servisler
from app.database import OturumFabrikasi, simdi
from app.models import Hasta

from .conftest import NORMAL_BULGULAR

# ---------------------------------------------------------------------------
# G-01 … G-03: Kimlik doğrulama ve yetkilendirme
# ---------------------------------------------------------------------------


def test_hatali_sifre_401(istemci):
    yanit = istemci.post("/api/auth/giris", json={"kullanici_adi": "hemsire1", "sifre": "yanlis"})
    assert yanit.status_code == 401
    assert yanit.json()["detail"] == "Kullanıcı adı veya şifre hatalı."


def test_tokensiz_istek_401(istemci):
    assert istemci.get("/api/sira").status_code == 401


def test_bozuk_token_401(istemci):
    yanit = istemci.get("/api/sira", headers={"Authorization": "Bearer bozuk.token.degeri"})
    assert yanit.status_code == 401


def test_ben(istemci, doktor1):
    assert istemci.get("/api/auth/ben", headers=doktor1).json()["rol"] == "doktor"


def test_doktor_hasta_kaydedemez_403(istemci, doktor1):
    yanit = istemci.post(
        "/api/hastalar",
        json={"ad_soyad": "X Y", "yas": 30, "cinsiyet": "kadin", "sikayet": "diger"},
        headers=doktor1,
    )
    assert yanit.status_code == 403


def test_hemsire_hasta_cagiramaz_403(istemci, hemsire):
    assert istemci.post("/api/sira/siradakini-cagir", headers=hemsire).status_code == 403


def test_hemsire_yonetim_ekranina_giremez_403(istemci, hemsire):
    assert istemci.get("/api/yonetim/istatistikler", headers=hemsire).status_code == 403


# ---------------------------------------------------------------------------
# G-04 … G-21: Hasta kaydı, triyaj ve giriş doğrulama
# ---------------------------------------------------------------------------


def test_yeni_hasta_kayit_edildi_durumunda_baslar(hasta_olustur):
    hasta = hasta_olustur(triyaj=False)
    assert hasta["durum"] == "kayit_edildi"
    assert hasta["renk"] is None
    assert hasta["protokol_no"].startswith("ACL-")


def test_triyaj_rengi_hesaplanir_ve_kaydedilir(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur(yas=45, sikayet="gogus_agrisi", bulgular={**NORMAL_BULGULAR, "nabiz": 120})
    assert hasta["durum"] == "muayene_bekliyor"
    assert hasta["renk"] == "kirmizi"
    detay = istemci.get(f"/api/hastalar/{hasta['id']}", headers=hemsire).json()
    assert len(detay["vital_kayitlari"]) == 1
    assert detay["vital_kayitlari"][0]["yukseltildi"] is True


def test_onizleme_kaydetmez(istemci, hemsire):
    yanit = istemci.post(
        "/api/triyaj/onizleme",
        json={"yas": 30, "sikayet": "ates", "bulgular": {**NORMAL_BULGULAR, "ates": 39.0}},
        headers=hemsire,
    )
    assert yanit.status_code == 200
    assert yanit.json()["renk"] == "sari"
    assert yanit.json()["azami_bekleme_dk"] == 30
    assert istemci.get("/api/hastalar", headers=hemsire).json() == []


def test_aralik_disi_nabiz_turkce_mesaj(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur(triyaj=False)
    yanit = istemci.post(
        f"/api/hastalar/{hasta['id']}/triyaj", json={**NORMAL_BULGULAR, "nabiz": 301}, headers=hemsire
    )
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Nabız 0–300 arasında olmalıdır."


def test_metin_girilen_satürasyon_reddedilir(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur(triyaj=False)
    yanit = istemci.post(
        f"/api/hastalar/{hasta['id']}/triyaj", json={**NORMAL_BULGULAR, "saturasyon": "abc"}, headers=hemsire
    )
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Oksijen satürasyonu tam sayı olmalıdır."


def test_iki_ondalikli_ates_reddedilir(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur(triyaj=False)
    yanit = istemci.post(
        f"/api/hastalar/{hasta['id']}/triyaj", json={**NORMAL_BULGULAR, "ates": 38.95}, headers=hemsire
    )
    assert yanit.status_code == 422


def test_eksik_alan_zorunlu_mesaji(istemci, hemsire):
    yanit = istemci.post("/api/hastalar", json={"ad_soyad": "A B", "yas": 30, "cinsiyet": "kadin"}, headers=hemsire)
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Şikâyet zorunludur."


def test_olmayan_hasta_404(istemci, hemsire):
    yanit = istemci.get("/api/hastalar/999999", headers=hemsire)
    assert yanit.status_code == 404
    assert yanit.json()["detail"] == "Hasta bulunamadı."


# ---------------------------------------------------------------------------
# G-15 … G-20: Sıra ve durum akışı (uçtan uca)
# ---------------------------------------------------------------------------


def test_uctan_uca_hasta_akisi(istemci, hemsire, doktor1, hasta_olustur):
    hasta = hasta_olustur()
    cagrilan = istemci.post("/api/sira/siradakini-cagir", headers=doktor1).json()
    assert cagrilan["id"] == hasta["id"] and cagrilan["durum"] == "muayenede"

    aktif = istemci.get("/api/sira/benim-hastam", headers=doktor1).json()
    assert aktif["id"] == hasta["id"]

    yanit = istemci.post(
        f"/api/hastalar/{hasta['id']}/sonuclandir", json={"sonuc": "taburcu", "notu": "Kontrol önerildi"},
        headers=doktor1,
    )
    assert yanit.status_code == 200 and yanit.json()["durum"] == "taburcu"
    assert istemci.get("/api/sira/benim-hastam", headers=doktor1).json() is None


def test_sira_renge_gore_cagrilir(istemci, doktor1, hasta_olustur):
    yesil = hasta_olustur()
    sari = hasta_olustur(bulgular={**NORMAL_BULGULAR, "ates": 39.2})
    kirmizi = hasta_olustur(bulgular={**NORMAL_BULGULAR, "saturasyon": 85})
    sira = istemci.get("/api/sira", headers=doktor1).json()
    assert [h["id"] for h in sira["bekleyenler"]] == [kirmizi["id"], sari["id"], yesil["id"]]
    assert sira["sayilar"] == {"kirmizi": 1, "sari": 1, "yesil": 1}
    assert istemci.post("/api/sira/siradakini-cagir", headers=doktor1).json()["id"] == kirmizi["id"]


def test_triyajsiz_hasta_cagrilamaz(istemci, doktor1, hasta_olustur):
    hasta_olustur(triyaj=False)
    yanit = istemci.post("/api/sira/siradakini-cagir", headers=doktor1)
    assert yanit.status_code == 404
    assert yanit.json()["detail"] == "Muayene bekleyen hasta yok."


def test_doktor_aktif_hastasi_varken_yeni_hasta_cagiramaz(istemci, doktor1, hasta_olustur):
    hasta_olustur()
    hasta_olustur()
    assert istemci.post("/api/sira/siradakini-cagir", headers=doktor1).status_code == 200
    yanit = istemci.post("/api/sira/siradakini-cagir", headers=doktor1)
    assert yanit.status_code == 409


def test_iki_doktor_ayni_hastayi_alamaz(istemci, doktor1, doktor2, hasta_olustur):
    """Hocanın 'son kontenjana aynı anda iki kayıt' örneğinin karşılığı."""
    hasta_olustur()
    birinci = istemci.post("/api/sira/siradakini-cagir", headers=doktor1)
    ikinci = istemci.post("/api/sira/siradakini-cagir", headers=doktor2)
    assert birinci.status_code == 200
    assert ikinci.status_code == 404


def test_baska_doktorun_hastasini_sonuclandiramaz(istemci, doktor1, doktor2, hasta_olustur):
    hasta = hasta_olustur()
    istemci.post("/api/sira/siradakini-cagir", headers=doktor1)
    yanit = istemci.post(f"/api/hastalar/{hasta['id']}/sonuclandir", json={"sonuc": "yatis"}, headers=doktor2)
    assert yanit.status_code == 403


def test_gecersiz_gecis_409_ve_durum_degismez(istemci, hemsire, doktor1, hasta_olustur):
    hasta = hasta_olustur()
    istemci.post("/api/sira/siradakini-cagir", headers=doktor1)
    istemci.post(f"/api/hastalar/{hasta['id']}/sonuclandir", json={"sonuc": "taburcu"}, headers=doktor1)
    # Taburcu edilmiş hastaya yeniden triyaj yapılamaz
    yanit = istemci.post(f"/api/hastalar/{hasta['id']}/yeniden-triyaj", json=NORMAL_BULGULAR, headers=hemsire)
    assert yanit.status_code == 409
    assert istemci.get(f"/api/hastalar/{hasta['id']}", headers=hemsire).json()["durum"] == "taburcu"


def test_kayitli_hastaya_yeniden_triyaj_yapilamaz(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur(triyaj=False)
    yanit = istemci.post(f"/api/hastalar/{hasta['id']}/yeniden-triyaj", json=NORMAL_BULGULAR, headers=hemsire)
    assert yanit.status_code == 409


def test_yeniden_triyaj_renk_gunceller_gecmis_korunur(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur()
    yanit = istemci.post(
        f"/api/hastalar/{hasta['id']}/yeniden-triyaj", json={**NORMAL_BULGULAR, "saturasyon": 88}, headers=hemsire
    )
    assert yanit.json()["renk"] == "kirmizi"
    detay = istemci.get(f"/api/hastalar/{hasta['id']}", headers=hemsire).json()
    assert [v["hesaplanan_renk"] for v in detay["vital_kayitlari"]] == ["yesil", "kirmizi"]


def test_bekleyen_hasta_ayrildi(istemci, hemsire, hasta_olustur):
    hasta = hasta_olustur()
    yanit = istemci.post(f"/api/hastalar/{hasta['id']}/ayrildi", headers=hemsire)
    assert yanit.json()["durum"] == "ayrildi"
    assert istemci.get("/api/sira", headers=hemsire).json()["bekleyenler"] == []


# ---------------------------------------------------------------------------
# G-22 … G-24: Süre aşımı ve dış servis hatasına dayanıklılık
# ---------------------------------------------------------------------------


def _gelis_zamanini_geri_al(hasta_id: int, dakika: int) -> None:
    with OturumFabrikasi() as db:
        h = db.get(Hasta, hasta_id)
        h.gelis_zamani = simdi() - timedelta(minutes=dakika)
        db.commit()


def test_sure_asimi_bir_kez_uyari_gonderir(istemci, yonetici, hasta_olustur):
    hasta = hasta_olustur(bulgular={**NORMAL_BULGULAR, "ates": 39.5})  # sarı: 30 dk
    _gelis_zamanini_geri_al(hasta["id"], 31)
    gonderilenler = []

    def sahte_gonderici(alici, konu, govde):
        gonderilenler.append(konu)
        return True, None

    with OturumFabrikasi() as db:
        assert servisler.sure_asimlarini_kontrol_et(db, gonderici=sahte_gonderici) == 1
        assert servisler.sure_asimlarini_kontrol_et(db, gonderici=sahte_gonderici) == 0  # tekrar yok
    assert len(gonderilenler) == 1 and hasta["protokol_no"] in gonderilenler[0]
    bildirim = istemci.get("/api/yonetim/bildirimler", headers=yonetici).json()[0]
    assert bildirim["durum"] == "gonderildi"


def test_sure_dolmadiysa_uyari_yok(hasta_olustur):
    hasta = hasta_olustur(bulgular={**NORMAL_BULGULAR, "ates": 39.5})
    _gelis_zamanini_geri_al(hasta["id"], 30)  # eşitlik: aşım değil
    with OturumFabrikasi() as db:
        assert servisler.sure_asimlarini_kontrol_et(db, gonderici=lambda *a: (True, None)) == 0


def test_eposta_servisi_kapaliyken_sistem_cokmez(istemci, yonetici, hemsire, hasta_olustur):
    hasta = hasta_olustur(bulgular={**NORMAL_BULGULAR, "saturasyon": 85})  # kırmızı
    _gelis_zamanini_geri_al(hasta["id"], 2)
    with OturumFabrikasi() as db:
        # Gerçek gönderici; SMTP_PORT=1 olduğundan bağlantı reddedilir.
        assert servisler.sure_asimlarini_kontrol_et(db) == 1
    bildirim = istemci.get("/api/yonetim/bildirimler", headers=yonetici).json()[0]
    assert bildirim["durum"] == "gonderilemedi" and bildirim["hata"]
    sira = istemci.get("/api/sira", headers=hemsire).json()
    assert sira["bekleyenler"][0]["sure_asildi"] is True  # uyarı panoda yine görünür


# ---------------------------------------------------------------------------
# G-25 … G-29: Yönetim
# ---------------------------------------------------------------------------


def test_kullanici_ekle_ve_ayni_adla_tekrar_409(istemci, yonetici):
    veri = {"kullanici_adi": "hemsire_test", "ad_soyad": "Test Hemşire", "rol": "hemsire", "sifre": "Sifre1234"}
    ilk = istemci.post("/api/yonetim/kullanicilar", json=veri, headers=yonetici)
    assert ilk.status_code in (201, 409)  # test birden çok kez çalıştırılabilir
    assert istemci.post("/api/yonetim/kullanicilar", json=veri, headers=yonetici).status_code == 409


def test_zayif_sifre_reddedilir(istemci, yonetici):
    veri = {"kullanici_adi": "zayif_sifre", "ad_soyad": "Z S", "rol": "doktor", "sifre": "sadeceharf"}
    yanit = istemci.post("/api/yonetim/kullanicilar", json=veri, headers=yonetici)
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Şifre en az bir harf ve bir rakam içermelidir."


def test_pasif_kullanici_giris_yapamaz(istemci, yonetici):
    veri = {"kullanici_adi": "pasif_doktor", "ad_soyad": "Pasif Doktor", "rol": "doktor", "sifre": "Doktor123"}
    istemci.post("/api/yonetim/kullanicilar", json=veri, headers=yonetici)
    kullanici = next(
        k for k in istemci.get("/api/yonetim/kullanicilar", headers=yonetici).json()
        if k["kullanici_adi"] == "pasif_doktor"
    )
    istemci.patch(f"/api/yonetim/kullanicilar/{kullanici['id']}", json={"aktif": False}, headers=yonetici)
    yanit = istemci.post("/api/auth/giris", json={"kullanici_adi": "pasif_doktor", "sifre": "Doktor123"})
    assert yanit.status_code == 403


def test_yonetici_kendini_pasiflestiremez(istemci, yonetici):
    ben = istemci.get("/api/auth/ben", headers=yonetici).json()
    yanit = istemci.patch(f"/api/yonetim/kullanicilar/{ben['id']}", json={"aktif": False}, headers=yonetici)
    assert yanit.status_code == 409


def test_islem_gecmisi_kaydedilir(istemci, yonetici, hasta_olustur):
    hasta_olustur()
    islemler = [k["islem"] for k in istemci.get("/api/yonetim/islem-gecmisi", headers=yonetici).json()]
    assert "hasta_kaydi" in islemler and "triyaj" in islemler


def test_toplu_kaza_ve_istatistik(istemci, yonetici):
    yanit = istemci.post("/api/yonetim/toplu-kaza", json={"adet": 30}, headers=yonetici)
    assert yanit.json() == {"eklenen": 30}
    sira = istemci.get("/api/sira", headers=yonetici).json()
    assert len(sira["bekleyenler"]) == 30
    renkler = [h["renk"] for h in sira["bekleyenler"]]
    assert renkler == sorted(renkler, key=["kirmizi", "sari", "yesil"].index)  # sıra bozulmamış
    ist = istemci.get("/api/yonetim/istatistikler", headers=yonetici).json()
    assert ist["toplam_hasta"] == 30 and sum(ist["renk_dagilimi"].values()) == 30


def test_toplu_kaza_adet_siniri(istemci, yonetici):
    assert istemci.post("/api/yonetim/toplu-kaza", json={"adet": 51}, headers=yonetici).status_code == 422


def test_saglik(istemci):
    assert istemci.get("/api/saglik").json()["durum"] == "calisiyor"


# ---------------------------------------------------------------------------
# G-21: Tam sayı alanlarında sıkı tür denetimi
# ---------------------------------------------------------------------------

import pytest  # noqa: E402


@pytest.mark.parametrize("deger", [True, "90", 90.5, None])
def test_nabiz_tam_sayi_olmayan_degerleri_reddeder(istemci, hemsire, deger):
    yanit = istemci.post(
        "/api/triyaj/onizleme",
        json={"yas": 30, "sikayet": "diger", "bulgular": {**NORMAL_BULGULAR, "nabiz": deger}},
        headers=hemsire,
    )
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Nabız tam sayı olmalıdır."


@pytest.mark.parametrize("deger", [True, "30"])
def test_yas_tam_sayi_olmayan_degerleri_reddeder(istemci, hemsire, deger):
    yanit = istemci.post(
        "/api/hastalar", json={"ad_soyad": "A B", "yas": deger, "cinsiyet": "kadin", "sikayet": "diger"}, headers=hemsire
    )
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Yaş tam sayı olmalıdır."


@pytest.mark.parametrize("deger", [True, "38,5"])
def test_ates_sayi_olmayan_degerleri_reddeder(istemci, hemsire, deger):
    yanit = istemci.post(
        "/api/triyaj/onizleme",
        json={"yas": 30, "sikayet": "diger", "bulgular": {**NORMAL_BULGULAR, "ates": deger}},
        headers=hemsire,
    )
    assert yanit.status_code == 422
    assert yanit.json()["detail"] == "Ateş sayı olmalıdır."


def test_ates_tam_sayi_olarak_girilebilir(istemci, hemsire):
    yanit = istemci.post(
        "/api/triyaj/onizleme",
        json={"yas": 30, "sikayet": "diger", "bulgular": {**NORMAL_BULGULAR, "ates": 39}},
        headers=hemsire,
    )
    assert yanit.status_code == 200 and yanit.json()["renk"] == "sari"


def test_bozuk_json_anlamli_hata(istemci, hemsire):
    yanit = istemci.post(
        "/api/hastalar", content=b"{bozuk", headers={**hemsire, "Content-Type": "application/json"}
    )
    assert yanit.status_code == 422
    assert yanit.json()["hatalar"][0] == {"alan": "", "mesaj": "İstek gövdesi geçerli bir JSON değil."}


# ---------------------------------------------------------------------------
# Bağımsız denetimde bulunan hataların regresyon testleri
# ---------------------------------------------------------------------------

import threading  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

import jwt  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import config  # noqa: E402
from app.main import app  # noqa: E402


def _ayni_anda(*istekler):
    """Verilen istekleri paralel iş parçacıklarında, bir bariyerle tam aynı anda başlatır."""
    bariyer = threading.Barrier(len(istekler))

    def calistir(fn):
        bariyer.wait()
        return fn()

    with ThreadPoolExecutor(max_workers=len(istekler)) as havuz:
        return [g.result() for g in [havuz.submit(calistir, fn) for fn in istekler]]


def test_turkce_karakterli_64_karakterlik_sifre(istemci, yonetici):
    """G-25 üst sınırı Türkçe harflerle (127 bayt): 500 değil, kullanıcı oluşur ve giriş yapılır."""
    sifre = "ş" * 63 + "1"
    yanit = istemci.post(
        "/api/yonetim/kullanicilar",
        json={"kullanici_adi": "uzun_sifreli", "ad_soyad": "Uzun Şifre", "rol": "doktor", "sifre": sifre},
        headers=yonetici,
    )
    assert yanit.status_code in (201, 409)
    giris = istemci.post("/api/auth/giris", json={"kullanici_adi": "uzun_sifreli", "sifre": sifre})
    assert giris.status_code == 200
    yanlis = istemci.post("/api/auth/giris", json={"kullanici_adi": "uzun_sifreli", "sifre": "ş" * 62 + "12"})
    assert yanlis.status_code == 401


@pytest.mark.parametrize("ad", ["satirsonu\n", "bosluk ad", "Buyuk"])
def test_kullanici_adi_gecersiz_karakterler(istemci, yonetici, ad):
    yanit = istemci.post(
        "/api/yonetim/kullanicilar",
        json={"kullanici_adi": ad, "ad_soyad": "A B", "rol": "doktor", "sifre": "Sifre1234"},
        headers=yonetici,
    )
    assert yanit.status_code == 422


def test_sub_alani_bozuk_token_401(istemci):
    token = jwt.encode({"sub": "abc", "rol": "yonetici"}, config.JWT_GIZLI_ANAHTAR, algorithm="HS256")
    assert istemci.get("/api/auth/ben", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_baska_anahtarla_imzali_token_401(istemci):
    token = jwt.encode({"sub": "1", "rol": "yonetici"}, "tahmin-edilen-ama-yeterince-uzun-bir-anahtar-0123456789", algorithm="HS256")
    assert istemci.get("/api/auth/ben", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_beklenmeyen_hata_turkce_json(monkeypatch, hemsire):
    def patla(_db):
        raise RuntimeError("iç ayrıntı")

    monkeypatch.setattr(servisler, "sira_getir", patla)
    with TestClient(app, raise_server_exceptions=False) as c:
        yanit = c.get("/api/sira", headers=hemsire)
    assert yanit.status_code == 500
    assert yanit.json() == {"detail": "Sunucuda beklenmeyen bir hata oluştu."}


def test_iki_doktor_gercekten_ayni_anda_cagirir(istemci, doktor1, doktor2, hasta_olustur):
    hasta_olustur()
    yanitlar = _ayni_anda(
        lambda: istemci.post("/api/sira/siradakini-cagir", headers=doktor1),
        lambda: istemci.post("/api/sira/siradakini-cagir", headers=doktor2),
    )
    assert sorted(y.status_code for y in yanitlar) == [200, 404]


def test_ayni_doktor_ayni_anda_iki_kez_cagiramaz(istemci, doktor1, hasta_olustur):
    hasta_olustur()
    hasta_olustur()
    yanitlar = _ayni_anda(
        lambda: istemci.post("/api/sira/siradakini-cagir", headers=doktor1),
        lambda: istemci.post("/api/sira/siradakini-cagir", headers=doktor1),
    )
    assert sorted(y.status_code for y in yanitlar) == [200, 409]
    sira = istemci.get("/api/sira", headers=doktor1).json()
    assert len(sira["muayenedekiler"]) == 1 and len(sira["bekleyenler"]) == 1


def test_eski_durumla_yapilan_islem_uzerine_yazamaz(hasta_olustur, istemci, doktor1):
    """Hemşire hastayı açtıktan sonra doktor çağırırsa, hemşirenin yeniden triyajı muayenedeki hastayı geri almaz."""
    from fastapi import HTTPException

    from app.models import Kullanici
    from app.schemas import VitalBulgularGiris

    hasta = hasta_olustur()
    with OturumFabrikasi() as db:
        eski = db.get(Hasta, hasta["id"])  # hemşirenin ekranındaki "muayene bekliyor" hâli
        hemsire = db.query(Kullanici).filter_by(kullanici_adi="hemsire1").one()
        assert istemci.post("/api/sira/siradakini-cagir", headers=doktor1).status_code == 200
        with pytest.raises(HTTPException) as hata:
            servisler.triyaj_uygula(db, eski, VitalBulgularGiris(**NORMAL_BULGULAR), hemsire, "yeniden_triyaj")
        assert hata.value.status_code == 409
    assert istemci.get(f"/api/hastalar/{hasta['id']}", headers=doktor1).json()["durum"] == "muayenede"


def test_aktif_hastasi_olan_doktor_pasiflestirilemez(istemci, yonetici, doktor1, hasta_olustur):
    hasta_olustur()
    istemci.post("/api/sira/siradakini-cagir", headers=doktor1)
    doktor_id = istemci.get("/api/auth/ben", headers=doktor1).json()["id"]
    yanit = istemci.patch(f"/api/yonetim/kullanicilar/{doktor_id}", json={"aktif": False}, headers=yonetici)
    assert yanit.status_code == 409


def test_suresi_asip_ayrilan_hasta_istatistikte_sayilir(istemci, yonetici, hemsire, hasta_olustur):
    hasta = hasta_olustur(bulgular={**NORMAL_BULGULAR, "ates": 39.5})  # sarı: 30 dk
    _gelis_zamanini_geri_al(hasta["id"], 45)
    istemci.post(f"/api/hastalar/{hasta['id']}/ayrildi", headers=hemsire)
    ist = istemci.get("/api/yonetim/istatistikler", headers=yonetici).json()
    assert ist["sure_asimi"]["ayrilan"] == 1


def test_api_kok_adresi_404(istemci):
    assert istemci.get("/api").status_code == 404


def test_kullanici_kilavuzu_uygulama_icinden_acilir(istemci):
    """G-39: Kılavuz oturum gerektirmeden, tarayıcıda açılacak biçimde (inline) PDF olarak döner."""
    yanit = istemci.get("/kilavuz")
    assert yanit.status_code == 200
    assert yanit.headers["content-type"] == "application/pdf"
    assert yanit.headers["content-disposition"].startswith("inline")
    assert yanit.content[:4] == b"%PDF"
