<div align="center">

# 🚑 Acil Servis Triyaj Sistemi

**Acile gelen hastaları aciliyetine göre renklendiren, sırayı kendisi düzenleyen<br>ve bekleme süresi aşılınca doktoru uyaran web uygulaması**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![MUI](https://img.shields.io/badge/MUI-9-007FFF?logo=mui&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Testler](https://img.shields.io/badge/testler-162%20ge%C3%A7ti-2e7d32)
![Kapsam](https://img.shields.io/badge/kapsam-%2594-2e7d32)

BMB4009 Yazılım Kalitesi ve Sınaması · Grup 14 · Sürüm 1.0.0

<img src="docs/ekran-goruntuleri/07-pano.png" alt="Acil servis panosu" width="900">

</div>

> [!IMPORTANT]
> Triyaj kuralları ders projesi için **sadeleştirilmiştir, gerçek klinik kural değildir.** Sistem yalnızca **sentetik (uydurma) hasta verisiyle** kullanılmalıdır.

## 📑 İçindekiler

- [Proje hakkında](#-proje-hakkında)
- [Özellikler](#-özellikler)
- [Ekran görüntüleri](#-ekran-görüntüleri)
- [Triyaj kuralları](#-triyaj-kuralları)
- [Hızlı başlangıç](#-hızlı-başlangıç-docker)
- [Docker olmadan kurulum](#-docker-olmadan-kurulum)
- [Varsayılan kullanıcılar](#-varsayılan-kullanıcılar)
- [Mimari](#️-mimari)
- [Testler](#-testler)
- [Yardımcı betikler](#-yardımcı-betikler)
- [Dokümantasyon](#-dokümantasyon)
- [Proje yapısı](#-proje-yapısı)
- [Ekip](#-ekip)

---

## 💡 Proje hakkında

Acil servise gelen hasta **geliş sırasına göre değil, ne kadar acil olduğuna göre** muayene edilir. Triyaj hemşiresi hastanın vital bulgularını ölçer ve hastaya bir renk verir:

| Renk | Anlamı | En fazla bekleme |
|:---:|---|:---:|
| 🔴 **Kırmızı (K)** | Hayati tehlike var | Hemen (0 dk) |
| 🟡 **Sarı (S)** | Ciddi ama stabil | 30 dk |
| 🟢 **Yeşil (Y)** | Acil değil | 120 dk |

Bu sistem süreci dijitalleştirir: Hemşire bulguları girer, **renk kurallara göre otomatik hesaplanır**, bekleme sırası kendiliğinden düzenlenir. Bekleme süresi aşılırsa pano uyarı verir ve sorumlu hekime **e-posta** gider.

Proje, *Yazılım Kalitesi ve Sınaması* dersi kapsamında, başka bir grubun dersteki **bütün test teknikleriyle** sınayabileceği biçimde tasarlandı: sınır değerler, karar tabloları, durum geçişleri, roller, dış servis ve yük senaryoları.

## ✨ Özellikler

- 🩺 **Kural motoru:** 6 vital bulgu ayrı ayrı renklendirilir, hastanın rengini en kötü bulgu belirler. Göğüs ağrısı ve yaş ≥ 40 ise renk bir seviye yükselir.
- ⚡ **Canlı renk önizleme:** Hemşire bulguları girerken renk ve "bu rengi hangi bulgu belirledi" açıklaması anında görünür.
- 📋 **Akıllı sıra:** Önce renk (K > S > Y), aynı renkte önce gelen önce. İki doktor aynı anda "çağır"a bassa bile aynı hasta iki doktora düşmez.
- 🖥️ **Canlı acil panosu:** 5 saniyede bir güncellenir, her kartta bekleme sayacı var, süresi aşılan kart yanıp söner.
- 📧 **E-posta uyarısı:** Süre aşımında sorumlu hekime e-posta gider. E-posta servisi çökerse sistem çalışmaya devam eder.
- 👥 **Üç rol:** Triyaj hemşiresi, doktor ve yönetici. Her rol yalnızca kendi işlemlerini yapabilir.
- 📊 **Yönetici ekranı:** İstatistikler, kullanıcı yönetimi, silinemeyen işlem geçmişi, "toplu kaza" simülasyonu.
- 🔐 **Güvenlik:** bcrypt ile özetlenen şifreler, JWT ile oturum, sunucu tarafında giriş doğrulama.
- ♿ **Erişilebilirlik:** Renkler K / S / Y harfleriyle de belirtilir. Klavyeyle kullanılabilir. Hareket azaltma tercihine uyar.
- 🇹🇷 **Tamamen Türkçe:** Arayüz ve bütün hata mesajları ("Nabız 0–300 arasında olmalıdır.").
- 📱 **Mobil uyumlu:** Telefon ekranında da kullanılabilir.
- 🐳 **Tek komutla kurulum:** `docker compose up`

## 📸 Ekran görüntüleri

<table>
<tr>
<td width="50%"><img src="docs/ekran-goruntuleri/02-triyaj-formu.png" alt="Triyaj formu"><br><sub><b>Triyaj formu:</b> 55 yaş, göğüs ağrısı, nabız 120 (sarı) → yükseltme kuralıyla <b>Kırmızı</b></sub></td>
<td width="50%"><img src="docs/ekran-goruntuleri/03-hatali-giris.png" alt="Hatalı giriş"><br><sub><b>Giriş doğrulama:</b> aralık dışı nabız ve iki ondalıklı ateş, Türkçe mesajla reddedilir</sub></td>
</tr>
<tr>
<td><img src="docs/ekran-goruntuleri/06-doktor-muayene.png" alt="Doktor ekranı"><br><sub><b>Doktor:</b> muayene, vital geçmişi ve sonuçlandırma</sub></td>
<td><img src="docs/ekran-goruntuleri/08-yonetici.png" alt="Yönetici ekranı"><br><sub><b>Yönetici:</b> istatistikler ve renk dağılımı</sub></td>
</tr>
<tr>
<td><img src="docs/ekran-goruntuleri/04-bekleyenler.png" alt="Bekleyenler"><br><sub><b>Bekleyenler:</b> yeniden triyaj ve "ayrıldı"</sub></td>
<td><img src="docs/ekran-goruntuleri/11-mailpit.png" alt="E-posta uyarıları"><br><sub><b>E-posta uyarıları:</b> süre aşımında sorumlu hekime giden e-postalar (Mailpit)</sub></td>
</tr>
<tr>
<td><img src="docs/ekran-goruntuleri/01-giris.png" alt="Giriş"><br><sub><b>Giriş ekranı</b></sub></td>
<td align="center"><img src="docs/ekran-goruntuleri/10-mobil-pano.png" alt="Mobil pano" width="230"><br><sub><b>Mobil görünüm</b></sub></td>
</tr>
</table>

## 🩺 Triyaj kuralları

Her vital bulgu ayrı renklendirilir; hastanın rengi **en kötü bulgunun** rengidir.

| Bulgu | 🔴 Kırmızı | 🟡 Sarı | 🟢 Yeşil |
|---|:---:|:---:|:---:|
| Oksijen satürasyonu (%) | < 90 | 90 – 93 | ≥ 94 |
| Nabız (/dk) | < 40 veya > 130 | 40–49 veya 111–130 | 50 – 110 |
| Solunum sayısı (/dk) | < 8 veya > 30 | 8–11 veya 21–30 | 12 – 20 |
| Büyük tansiyon (mmHg) | < 90 | 90–99 veya ≥ 180 | 100 – 179 |
| Ateş (°C) | — | < 35,0 veya ≥ 39,0 | 35,0 – 38,9 |
| Bilinç | Ağrıya yanıt / Yanıtsız | Sese yanıt | Uyanık |

**Yükseltme kuralı:** Şikâyet *göğüs ağrısı* **ve** yaş ≥ 40 ise renk bir seviye yükselir (Yeşil → Sarı, Sarı → Kırmızı).

```mermaid
flowchart LR
    A[Vital bulgular] --> B["Her bulguyu ayrı<br/>renklendir"]
    B --> C["En kötü rengi seç"]
    C --> D{"Göğüs ağrısı<br/>VE yaş ≥ 40?"}
    D -- Evet --> E["Bir seviye yükselt"]
    D -- Hayır --> F(("Triyaj rengi"))
    E --> F
```

### Hastanın yolculuğu

```mermaid
stateDiagram-v2
    direction LR
    [*] --> KayitEdildi
    KayitEdildi --> MuayeneBekliyor: triyaj
    MuayeneBekliyor --> MuayeneBekliyor: yeniden triyaj
    MuayeneBekliyor --> Muayenede: doktor çağırır
    MuayeneBekliyor --> Ayrildi: muayene olmadan ayrıldı
    Muayenede --> Taburcu
    Muayenede --> Yatis
    Muayenede --> Sevk
```

Bütün kurallar, durum geçiş tablosu ve geçerli giriş aralıkları: **[docs/GEREKSINIMLER.md](docs/GEREKSINIMLER.md)**

---

## 🚀 Hızlı başlangıç (Docker)

**Gereken:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (açık ve çalışır durumda)

```bash
git clone https://github.com/berraakman/acil-triaj-sistemi.git
cd acil-triaj-sistemi
docker compose up -d --build
```

> Projeyi ZIP olarak aldıysanız (`Grup14 AcilTriyaj.zip`): önce ZIP'i bir klasöre çıkarın, ardından o klasörde (`docker-compose.yml` dosyasının bulunduğu yerde) `docker compose up -d --build` komutunu çalıştırın.

İlk kurulum 1–5 dakika sürer. Ardından:

| Adres | İçerik |
|---|---|
| **http://localhost:8000** | Uygulama |
| **http://localhost:8000/docs** | API dokümantasyonu (Swagger) |
| **http://localhost:8000/kilavuz** | Kullanıcı kılavuzu (PDF) |
| **http://localhost:8025** | Mailpit: süre aşımı e-postalarının düştüğü sahte e-posta kutusu |

```bash
docker compose ps        # çalışıyor mu? (healthy = hazır)
docker compose down      # durdur (veriler korunur)
docker compose down -v   # durdur ve bütün verileri sil
```

> [!TIP]
> Docker Desktop kurulumundan başlayarak adım adım anlatım için kılavuzlara bakın: **[macOS kılavuzu](docs/kullanımkılavuzu_mac.pdf)** · **[Windows kılavuzu](docs/kullanımkılavuzu_windows.pdf)**

## 🧰 Docker olmadan kurulum

**En kolay yol:** Proje klasöründeki **`baslat.command`** (macOS) veya **`baslat.bat`** (Windows) dosyasına çift tıklayın. Yalnızca **Python 3.11+** gerekir: betik sanal ortamı kurar, hazır derlenmiş arayüzü kullanır ve tarayıcıda **http://localhost:8000** adresini açar. Durdurmak için pencerede `Ctrl+C`. (macOS ilk açılışta uyarı verirse: dosyaya sağ tıklayıp **Aç**.)

**Elle kurulum:** **Gerekenler:** Python **3.11+**, Node.js **20.19+** veya **22.12+**

```bash
# 1) Arayüzü derle
cd frontend
npm install
npm run build

# 2) Backend'i kur ve başlat (arayüz de buradan sunulur)
cd ../backend
python3.11 -m venv .venv            # Windows: py -3.11 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --port 8000
```

Uygulama **http://localhost:8000** adresinde açılır. Arayüz üzerinde geliştirme yaparken `frontend` klasöründe `npm run dev` komutunu kullanabilirsiniz (http://localhost:5173, API çağrıları 8000'e yönlendirilir).

E-posta sunucusu olmadan da uygulama çalışır; uyarılar panoda görünür, e-postalar yönetici ekranında "Gönderilemedi" olarak listelenir. E-postaları görmek için yalnızca Mailpit'i çalıştırabilirsiniz:

```bash
docker run -d -p 8025:8025 -p 1025:1025 axllent/mailpit:v1.27
```

## 👥 Varsayılan kullanıcılar

İlk açılışta otomatik oluşturulur:

| Rol | Kullanıcı adı | Şifre | Yetkiler |
|---|---|---|---|
| 👩‍⚕️ Triyaj hemşiresi | `hemsire1`, `hemsire2` | `Hemsire123` | Hasta kaydı, triyaj, yeniden triyaj, "ayrıldı" |
| 🩺 Doktor | `doktor1`, `doktor2` | `Doktor123` | Sıradaki hastayı çağırma, muayeneyi sonuçlandırma |
| 🛠️ Yönetici | `yonetici` | `Yonetici123` | Kullanıcılar, istatistikler, işlem geçmişi, toplu kaza simülasyonu |

Bütün roller acil panosunu görebilir.

---

## 🏗️ Mimari

```mermaid
flowchart LR
    T["🌐 React + MUI"] -- "HTTP / JSON · JWT" --> A
    subgraph K["🐳 acil-triyaj"]
        A["FastAPI"] --> S["servisler.py"]
        S --> R["kurallar.py<br/><i>saf triyaj kuralları</i>"]
        S --> D[("SQLite")]
        S --> B["bildirim.py"]
        Z["⏱️ 30 sn'de bir<br/>süre aşımı kontrolü"] --> S
    end
    B -- SMTP --> M["📧 Mailpit"]
```

- **Tek doğruluk kaynağı:** Triyaj kuralları yalnızca [`backend/app/kurallar.py`](backend/app/kurallar.py) dosyasındadır. Arayüzdeki canlı önizleme de API'yi çağırır.
- **Saf fonksiyonlar:** Kurallar veritabanına, saate ya da ağa dokunmaz; bu sayede tek başına ve hızlıca test edilir.
- **Yarış durumuna karşı:** "Sıradaki hastayı çağır", koşullu tek bir `UPDATE` sorgusuyla yapılır. Aynı hasta iki doktora verilemez.

Veri modeli, bütün API uç noktaları ve hata kodları: **[docs/MIMARI.md](docs/MIMARI.md)**

## 🧪 Testler

```bash
cd backend
pytest                                       # 162 test
pytest --cov=app --cov-report=term-missing   # kapsam raporu
```

| | Test | Teknik |
|---|:---:|---|
| `test_kurallar.py` | 102 | Sınır değer analizi, eşdeğer bölümlendirme, karar tablosu, **35 hücrelik durum geçiş tablosunun tamamı** |
| `test_api.py` | 60 | Yetkilendirme, uçtan uca akış, **gerçekten paralel** eşzamanlılık testleri, e-posta servisi çökünce dayanıklılık, güvenlik |

`kurallar.py` için kapsam **%100**, toplam kapsam **%94**. Ayrıntılar ve ölçülen performans sonuçları: **[docs/TESTLER.md](docs/TESTLER.md)**

## 🛠️ Yardımcı betikler

Docker'da `docker compose exec uygulama python -m scripts.<betik>`, Docker'sız kurulumda `backend` klasöründe `python -m scripts.<betik>` ile çalıştırılır.

| Betik | Ne yapar |
|---|---|
| `scripts.ornek_veri --adet 10000` | 10.000 sentetik geçmiş kayıt üretir (hacim testi) |
| `scripts.ani_yuk --adet 30` | 30 hastayı **aynı anda** gönderir, süreleri ölçer (ani yük testi) |
| `scripts.yedekle` | Veritabanını yedekler |
| `scripts.geri_yukle` | En son yedeği geri yükler (uygulama durmuşken) |

Docker'da geri yükleme:

```bash
docker compose stop uygulama
docker compose run --rm uygulama python -m scripts.geri_yukle
docker compose start uygulama
```

## ⚙️ Ayarlar

| Ortam değişkeni | Varsayılan | Açıklama |
|---|---|---|
| `VERI_DIZINI` | `backend/veri` | Veritabanı ve yedeklerin klasörü |
| `JWT_GIZLI_ANAHTAR` | ilk açılışta rastgele üretilir | Token imzalama anahtarı. Verilmezse her kurulum kendi rastgele anahtarını üretip veri klasöründe saklar |
| `YEREL_SAAT_FARKI` | `3` | "Bugün" istatistiği için UTC'ye göre saat farkı (Türkiye: 3) |
| `OTURUM_SURESI_DK` | `480` | Oturum süresi (dakika) |
| `SMTP_SUNUCU` / `SMTP_PORT` | `localhost` / `1025` | E-posta sunucusu |
| `SORUMLU_DOKTOR_EPOSTA` | `sorumlu.hekim@hastane.local` | Uyarıların alıcısı |
| `SURE_KONTROL_ARALIGI_SN` | `30` | Süre aşımı kontrol aralığı (0 = kapalı) |

## 📚 Dokümantasyon

| Belge | İçerik |
|---|---|
| 📑 [Analiz Raporu (PDF)](docs/Analiz%20Raporu.pdf) | Test esası: gereksinim analizi, kural ve geçiş tabloları, sistem tasarımı, gereksinim–test tekniği eşleştirmesi |
| 📄 [Gereksinimler](docs/GEREKSINIMLER.md) | 39 numaralı gereksinim (G-01 … G-39), karar ve durum geçiş tabloları, kapsam dışı maddeler |
| 🏗️ [Mimari ve API](docs/MIMARI.md) | Katmanlar, veri modeli, bütün uç noktalar, hata kodları |
| 🧪 [Testler](docs/TESTLER.md) | Test teknikleri, gereksinim eşlemesi, performans ölçümleri |
| 📘 [Kullanıcı kılavuzu (PDF)](docs/kullanıcıkılavuzu.pdf) | Hemşire, doktor ve yönetici için uygulamanın adım adım kullanımı, sistem mesajları, sık sorulan sorular. **Uygulamanın içinden de açılır:** üst menüdeki veya giriş ekranındaki *Kullanım Kılavuzu* bağlantısı (http://localhost:8000/kilavuz) |
| 📖 [Kullanım](docs/KULLANIM.md) | Ekran görüntüleriyle kısa kullanım açıklaması |
| 🍎 [macOS kılavuzu (PDF)](docs/kullanımkılavuzu_mac.pdf) | Docker Desktop kurulumundan başlayarak adım adım kurulum ve kullanım |
| 🪟 [Windows kılavuzu (PDF)](docs/kullanımkılavuzu_windows.pdf) | Docker Desktop + WSL 2 kurulumu, kullanım, sorun giderme |

## 📁 Proje yapısı

```
acil-triaj-sistemi/
├── backend/
│   ├── app/
│   │   ├── kurallar.py        # triyaj kuralları (saf fonksiyonlar)
│   │   ├── servisler.py       # iş akışı: kayıt, triyaj, sıra, muayene, süre aşımı
│   │   ├── schemas.py         # giriş doğrulama, Türkçe hata mesajları
│   │   ├── guvenlik.py        # bcrypt, JWT, rol kontrolü
│   │   ├── bildirim.py        # e-posta (dış servis)
│   │   ├── models.py          # veritabanı tabloları
│   │   ├── main.py            # FastAPI uygulaması
│   │   └── routers/           # API uç noktaları
│   ├── scripts/               # örnek veri, ani yük, yedekleme
│   └── tests/                 # 162 pytest testi
├── frontend/src/
│   ├── pages/                 # Giris, Hemsire, Doktor, Pano, Yonetici
│   └── components/            # RenkEtiketi, HastaKarti, VitalForm, TriyajOnizleme
├── docs/                      # gereksinimler, mimari, testler, kılavuzlar, ekran görüntüleri
├── baslat.command / baslat.bat   # Docker'sız tek tıkla başlatma
├── Dockerfile
└── docker-compose.yml
```

## 🧱 Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2, PyJWT, bcrypt |
| Veritabanı | SQLite |
| Frontend | React 19, Vite 8, MUI 9, React Router 7 |
| Test | pytest, pytest-cov |
| Dış servis | Mailpit (sahte SMTP sunucusu) |
| Kurulum | Docker, Docker Compose |

## 🚫 Kapsam dışı

Gerçek hasta verisi, hastane bilgi sistemi entegrasyonu, ilaç ve tetkik süreçleri, şifre sıfırlama ve eşiklerin arayüzden değiştirilmesi bu sürümde bilerek yer almaz. Tam liste: [Gereksinimler — Bölüm 5](docs/GEREKSINIMLER.md#5-kapsam-dışı)

## 👩‍💻 Ekip

**BMB4009 Yazılım Kalitesi ve Sınaması — Grup 14**

| | |
|---|---|
| Berra Akman | [@berraakman](https://github.com/berraakman) |
| Dilara Cömert | [@dilaracomert](https://github.com/dilaracomert) |
| Beyzanur Postlu | [@beyzapo](https://github.com/beyzapo) |
| Sudem Kırmız | [@sudemkirmiz](https://github.com/sudemkirmiz) |
