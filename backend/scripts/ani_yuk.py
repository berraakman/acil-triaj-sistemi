"""Toplu kaza senaryosu: N hastayı AYNI ANDA API'ye gönderir (ani yük testi).

Yalnızca Python standart kütüphanesini kullanır. Uygulama çalışırken kullanılır.
Sonunda süre istatistiklerini ve sıranın renge göre doğru dizilip dizilmediğini yazdırır.

Kullanım (backend klasöründe):
    python -m scripts.ani_yuk --adet 30
    python -m scripts.ani_yuk --adet 100 --adres http://localhost:8000
"""

import argparse
import json
import math
import random
import statistics
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

NORMAL = dict(saturasyon=97, nabiz=82, solunum=16, sistolik=125, ates=36.9, bilinc="uyanik")
DEGISIKLIKLER = [{}, {}, {"nabiz": 122}, {"ates": 39.4}, {"saturasyon": 86}, {"sistolik": 84}]


def _istek(adres: str, yol: str, govde: dict | None = None, token: str | None = None) -> dict:
    veri = json.dumps(govde).encode() if govde is not None else None
    istek = urllib.request.Request(adres + yol, data=veri, method="POST" if veri else "GET")
    istek.add_header("Content-Type", "application/json")
    if token:
        istek.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(istek, timeout=60) as yanit:
        return json.loads(yanit.read() or "null")


def calistir(adres: str, adet: int) -> None:
    token = _istek(adres, "/api/auth/giris", {"kullanici_adi": "hemsire1", "sifre": "Hemsire123"})["erisim_tokeni"]
    baslama = threading.Barrier(adet)  # bütün iş parçacıkları aynı anda başlasın

    def bir_hasta(i: int) -> float:
        rng = random.Random(i)
        baslama.wait()
        t0 = time.perf_counter()
        hasta = _istek(adres, "/api/hastalar", {
            "ad_soyad": f"Ani Yük Hastası {i:03d}", "yas": rng.randint(5, 85),
            "cinsiyet": rng.choice(["kadin", "erkek"]), "sikayet": "yaralanma",
        }, token)
        _istek(adres, f"/api/hastalar/{hasta['id']}/triyaj", {**NORMAL, **rng.choice(DEGISIKLIKLER)}, token)
        return time.perf_counter() - t0

    t0 = time.perf_counter()
    sureler, hatalar = [], []
    with ThreadPoolExecutor(max_workers=adet) as havuz:
        for gelecek in [havuz.submit(bir_hasta, i + 1) for i in range(adet)]:
            try:
                sureler.append(gelecek.result())
            except Exception as hata:  # noqa: BLE001
                hatalar.append(hata)
    toplam = time.perf_counter() - t0
    sureler.sort()

    print(f"{adet} hasta eş zamanlı gönderildi — toplam {toplam:.2f} sn")
    print(f"  Başarılı: {len(sureler)}   Hatalı: {len(hatalar)}")
    if sureler:
        p95 = sureler[max(0, math.ceil(len(sureler) * 0.95) - 1)]
        print(f"  Hasta başına (kayıt + triyaj): ort {statistics.mean(sureler):.2f} sn, "
              f"%95'lik {p95:.2f} sn, en uzun {sureler[-1]:.2f} sn")
    for h in hatalar[:5]:
        print(f"  Hata: {h!r}")

    sira = _istek(adres, "/api/sira", token=token)
    renkler = [h["renk"] for h in sira["bekleyenler"]]
    dogru = renkler == sorted(renkler, key=["kirmizi", "sari", "yesil"].index)
    print(f"  Panodaki sayılar: {sira['sayilar']}   Sıra renge göre doğru mu? {'EVET' if dogru else 'HAYIR'}")


if __name__ == "__main__":
    ayristirici = argparse.ArgumentParser(description="Ani yük (toplu kaza) testi")
    ayristirici.add_argument("--adet", type=int, default=30)
    ayristirici.add_argument("--adres", default="http://localhost:8000")
    arg = ayristirici.parse_args()
    calistir(arg.adres.rstrip("/"), arg.adet)
