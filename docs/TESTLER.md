# Kendi Testlerimiz

Projede **162 otomatik test** vardır. Hepsi geçer; satır kapsamı **%94**, triyaj kurallarının bulunduğu `kurallar.py` dosyasında **%100**'dür.

| Dosya | Test sayısı | Seviye | İçerik |
|---|---|---|---|
| `backend/tests/test_kurallar.py` | 102 | Bileşen (birim) testi | `kurallar.py` içindeki saf fonksiyonlar |
| `backend/tests/test_api.py` | 60 | Bileşen entegrasyon / API testi | API + servis + veritabanı birlikte |

## Çalıştırma

```bash
cd backend
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pytest                              # bütün testler
pytest --cov=app --cov-report=term-missing   # kapsam raporu
pytest tests/test_kurallar.py -v    # yalnızca kural testleri, ayrıntılı
```

Testler her oturumda **geçici bir veritabanı** kullanır; e-posta gönderimi kapalıdır (`SMTP_PORT=1`) ve süre aşımı arka plan görevi durdurulur.

---

## 1. Kara kutu teknikleri

### 1.1 Sınır değer analizi (iki değerli)

Her eşiğin iki yanı ayrı ayrı denenir:

| Bulgu | Denenen değerler | Gereksinim |
|---|---|---|
| Satürasyon | 0, **89 / 90**, **93 / 94**, 100 | G-06 |
| Nabız | **39 / 40**, **49 / 50**, **110 / 111**, **130 / 131** | G-07 |
| Solunum | **7 / 8**, **11 / 12**, **20 / 21**, **30 / 31** | G-08 |
| Büyük tansiyon | **89 / 90**, **99 / 100**, **179 / 180** | G-09 |
| Ateş (adım 0,1) | **34,9 / 35,0**, **38,9 / 39,0**, 45,0 | G-10 |
| Yaş (yükseltme) | **39 / 40** | G-12 |
| Süre aşımı | Kırmızı **0 dk 59 sn / 1 dk**; Sarı **30 dk 59 sn / 31 dk**; Yeşil **120 / 121 dk** | G-14 |
| Toplu kaza adedi | **51** (red) | G-29 |
| Nabız geçerli aralığı | **301** (red) | G-21 |

### 1.2 Eşdeğer bölümlendirme

Her bulgunun kırmızı, sarı ve yeşil bölümlerinden temsilci değerler; bilinç için dört değerin hepsi ve geçersiz bir değer (`"uyuyor"`). Geçersiz giriş bölümleri: metin (`"abc"`), iki ondalık (`38,95`), eksik alan, aralık dışı değer.

### 1.3 Karar tablosu — Göğüs ağrısı × yaş ≥ 40 (G-12)

| | Durum 1 | Durum 2 | Durum 3 | Durum 4 |
|---|---|---|---|---|
| Göğüs ağrısı | E | E | H | H |
| Yaş ≥ 40 | E (40) | H (39) | E (40) | H (39) |
| Beklenen | Yükselt | — | — | — |

Karar kuralı kapsamı: **4 / 4 = %100.** Yükseltmenin kendisi de üç renk için ayrıca test edilir (Y→S, S→K, K→K).

### 1.4 Durum geçiş testi (G-17)

**7 durum × 5 işlem = 35 hücrenin tamamı** ayrı ayrı test edilir: 5 geçerli geçiş ve 30 reddedilmesi gereken işlem. Geçiş kapsamı ve hücre kapsamı **%100**'dür. API düzeyinde ayrıca reddedilen işlemden sonra **durumun değişmediği** kontrol edilir (`test_gecersiz_gecis_409_ve_durum_degismez`).

### 1.5 Senaryo örnekleri

Proje önerisindeki çözümlü örneklerin hepsi test edilir: Hasta A (55 yaş, göğüs ağrısı → Sarı), Hasta B (SpO₂ 88 → Kırmızı), Hasta C (ateş 39,0 → Sarı, 38,9 → Yeşil), Hasta D (nabız 120 + göğüs ağrısı → Kırmızı).

---

## 2. Beyaz kutu

- `kurallar.py`: **%100 satır kapsamı.** Her eşik fonksiyonunun bütün dalları (örneğin `nabiz_rengi` için `< 40`, `> 130`, `< 50`, `> 110` ve varsayılan yeşil) en az bir testle çalıştırılır.
- Kapsam raporunu görmek için: `pytest --cov=app --cov-report=html` → `htmlcov/index.html`

---

## 3. API, güvenlik ve entegrasyon testleri (`test_api.py`)

| Konu | Testler | Gereksinim |
|---|---|---|
| Kimlik doğrulama | hatalı şifre 401, token'sız istek 401, bozuk token 401, pasif kullanıcı 403 | G-01, G-02 |
| Yetkilendirme | doktor hasta kaydedemez, hemşire hasta çağıramaz, hemşire yönetime giremez (403) | G-03 |
| Uçtan uca akış | kayıt → triyaj → çağır → sonuçlandır → doktorun aktif hastası boşalır | G-04, G-18 … G-20 |
| Sıra | Yeşil, Sarı, Kırmızı sırasıyla gelen hastalar K → S → Y sırasıyla çağrılır | G-15 |
| **Eşzamanlılık** (gerçek paralel istekler: iş parçacıkları + bariyer) | İki doktor aynı tek hastayı **aynı anda** çağırır → biri 200, diğeri 404. Aynı doktor iki sekmeden **aynı anda** çağırır → biri 200, diğeri 409, muayenede tek hasta. Eski durumla yapılan yeniden triyaj, muayenedeki hastayı geri alamaz (409) | G-17, G-18 |
| İş kuralları | aktif muayene varken çağırma 409, başka doktorun hastası 403, triyajsız hasta çağrılamaz | G-18, G-19 |
| Geçmiş | yeniden triyajda renk güncellenir, eski vital kaydı korunur | G-17 |
| Giriş doğrulama | Türkçe mesajlar: aralık dışı, metin, iki ondalık, eksik alan, bozuk JSON; tam sayı alanlarında `true`, `"90"`, `90.5`, `null` reddedilir; ateş tam sayı (39) olarak girilebilir | G-21 |
| **Dış servis** | Süre aşımında e-posta **bir kez** gönderilir; süre dolmadan gönderilmez; **e-posta servisi kapalıyken sistem çökmez**, bildirim "gonderilemedi" olur, uyarı panoda kalır | G-22 … G-24 |
| Yönetim | aynı kullanıcı adı 409, zayıf şifre 422, geçersiz karakterli kullanıcı adı (satır sonu, boşluk, büyük harf) 422, **Türkçe harfli 64 karakterlik şifreyle kullanıcı ekleme ve giriş**, kendini pasifleştirme 409, aktif hastası olan doktoru pasifleştirme 409, işlem geçmişi kaydı | G-25, G-27 |
| Toplu kaza ve istatistik | 30 hasta eklenir, sıra renge göre doğru, istatistikler tutarlı; 51 reddedilir; süresini aşıp ayrılan hasta süre aşımı sayısına dahil | G-26, G-29 |
| Güvenlik ve hata yönetimi | bozuk `sub` alanlı token 401, başka anahtarla imzalanmış token 401, beklenmeyen hata Türkçe JSON 500 (iç ayrıntı yok), `/api` 404 | G-02, G-31, G-38 |
| Kullanıcı kılavuzu | `/kilavuz` oturumsuz açılır, tarayıcıda gösterilecek biçimde (inline) PDF döner | G-39 |

---

## 4. Elle çalıştırılan fonksiyonel olmayan testler

| Test | Komut | Ölçülen sonuç (MacBook, Docker) |
|---|---|---|
| Ani yük (G-30) | `python -m scripts.ani_yuk --adet 30` | 30/30 başarılı; %95'lik süre **0,31 sn**; sıra renge göre doğru |
| Hacim (G-30) | `python -m scripts.ornek_veri --adet 10000` | 10.000 kayıt 1,3 sn'de eklendi; pano yanıtı **0,009 sn**, istatistik **0,06 sn** |
| Yedekle / geri yükle (G-28) | `scripts.yedekle`, `scripts.geri_yukle` | 10.000 kayıt yedeklendi ve aynen geri yüklendi |
| E-posta (G-22) | Kırmızı hasta 1 dk bekletildi | Uyarılar Mailpit'e ulaştı |
| Arayüz | Chrome ile bütün roller ve ekranlar gezildi, 390 px mobil görünüm | Tarayıcı konsolunda hata yok |
