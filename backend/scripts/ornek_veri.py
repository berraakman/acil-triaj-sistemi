"""Sentetik geçmiş veri üretir (hacim testi için). Gerçek hasta verisi İÇERMEZ.

Kullanım (backend klasöründe):
    python -m scripts.ornek_veri --adet 10000
    python -m scripts.ornek_veri --adet 500 --tohum 42
"""

import argparse
import random
import time
from datetime import timedelta

from sqlalchemy import select

from app import kurallar
from app.database import Base, OturumFabrikasi, motor, simdi
from app.models import DOKTOR, HEMSIRE, Hasta, Kullanici, VitalKaydi
from app.servisler import varsayilan_kullanicilari_olustur

ADLAR = ["Ali", "Ayşe", "Mehmet", "Fatma", "Mustafa", "Zeynep", "Emre", "Elif", "Can", "Deniz", "Ece", "Burak"]
SOYADLAR = ["Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Aydın", "Öztürk", "Arslan", "Doğan"]


def _bulgular(rng: random.Random) -> kurallar.VitalBulgular:
    return kurallar.VitalBulgular(
        saturasyon=max(70, min(100, int(rng.gauss(96, 3)))),
        nabiz=max(30, min(180, int(rng.gauss(88, 18)))),
        solunum=max(6, min(40, int(rng.gauss(17, 4)))),
        sistolik=max(60, min(220, int(rng.gauss(128, 20)))),
        ates=round(max(34.0, min(41.5, rng.gauss(37.0, 0.8))), 1),
        bilinc=rng.choices(kurallar.BILINC_DUZEYLERI, weights=[94, 4, 1.5, 0.5])[0],
    )


def uret(adet: int, tohum: int | None) -> None:
    rng = random.Random(tohum)
    Base.metadata.create_all(bind=motor)
    with OturumFabrikasi() as db:
        varsayilan_kullanicilari_olustur(db)
        hemsireler = db.scalars(select(Kullanici.id).where(Kullanici.rol == HEMSIRE)).all()
        doktorlar = db.scalars(select(Kullanici.id).where(Kullanici.rol == DOKTOR)).all()
        baslangic_no = (db.scalar(select(Hasta.id).order_by(Hasta.id.desc())) or 0) + 1
        an = simdi()
        t0 = time.perf_counter()
        for i in range(adet):
            no = baslangic_no + i
            yas = rng.randint(0, 95)
            sikayet = rng.choice(list(kurallar.SIKAYETLER))
            b = _bulgular(rng)
            sonuc = kurallar.triyaj_rengi_hesapla(b, yas, sikayet)
            gelis = an - timedelta(days=rng.randint(1, 180), minutes=rng.randint(0, 1439))
            bekleme = rng.randint(0, kurallar.AZAMI_BEKLEME_DK[sonuc.renk] + 20)
            cagrilma = gelis + timedelta(minutes=bekleme, seconds=rng.randint(0, 59))
            ayrildi = sonuc.renk == kurallar.YESIL and rng.random() < 0.04
            durum = kurallar.AYRILDI if ayrildi else rng.choices(kurallar.SONUCLAR, weights=[75, 20, 5])[0]
            db.add(
                Hasta(
                    id=no,
                    protokol_no=f"ACL-{no:06d}",
                    ad_soyad=f"{rng.choice(ADLAR)} {rng.choice(SOYADLAR)} (sentetik)",
                    yas=yas,
                    cinsiyet=rng.choice(["kadin", "erkek"]),
                    sikayet=sikayet,
                    durum=durum,
                    renk=sonuc.renk,
                    triyaj_aciklamasi=sonuc.aciklama,
                    gelis_zamani=gelis,
                    triyaj_zamani=gelis + timedelta(minutes=2),
                    cagrilma_zamani=None if ayrildi else cagrilma,
                    sonuc_zamani=cagrilma + timedelta(minutes=rng.randint(5, 90)),
                    kaydeden_id=rng.choice(hemsireler),
                    doktor_id=None if ayrildi else rng.choice(doktorlar),
                    uyari_gonderildi=True,
                )
            )
            db.add(
                VitalKaydi(
                    hasta_id=no,
                    hemsire_id=rng.choice(hemsireler),
                    zaman=gelis + timedelta(minutes=2),
                    **b.__dict__,
                    hesaplanan_renk=sonuc.renk,
                    yukseltildi=sonuc.yukseltildi,
                    aciklama=sonuc.aciklama,
                )
            )
            if (i + 1) % 2000 == 0:
                db.commit()
                print(f"  {i + 1}/{adet} kayıt...")
        db.commit()
        print(f"{adet} sentetik hasta kaydı {time.perf_counter() - t0:.1f} sn'de eklendi.")


if __name__ == "__main__":
    ayristirici = argparse.ArgumentParser(description="Sentetik geçmiş veri üretir.")
    ayristirici.add_argument("--adet", type=int, default=10000)
    ayristirici.add_argument("--tohum", type=int, default=None, help="Aynı veriyi yeniden üretmek için")
    arg = ayristirici.parse_args()
    uret(arg.adet, arg.tohum)
