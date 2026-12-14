# Mimari ve API Başvurusu

## 1. Genel yapı

```mermaid
flowchart LR
    T["🌐 Tarayıcı<br/>React + MUI"] -- "HTTP / JSON<br/>JWT token" --> A
    subgraph K["🐳 acil-triyaj konteyneri"]
        A["FastAPI<br/>routers/"] --> S["servisler.py<br/>iş akışı"]
        S --> R["kurallar.py<br/>saf triyaj kuralları"]
        S --> D[("SQLite<br/>acil_triyaj.db")]
        S --> B["bildirim.py"]
        Z["⏱️ Arka plan görevi<br/>30 sn'de bir"] --> S
    end
    B -- SMTP --> M["📧 Mailpit<br/>sahte e-posta kutusu"]
```

| Katman | Dosya | Sorumluluk |
|---|---|---|
| Sunum | `frontend/src/` | Ekranlar; renk **hesaplamaz**, her zaman API'ye sorar |
| API | `backend/app/routers/` | HTTP uç noktaları, rol kontrolü, giriş doğrulama |
| İş akışı | `backend/app/servisler.py` | Kayıt, triyaj, sıra, muayene, süre aşımı, istatistik |
| Kurallar | `backend/app/kurallar.py` | Renk eşikleri, yükseltme, bekleme süresi, sıra, durum geçişleri. Veritabanına ya da ağa dokunmayan **saf fonksiyonlar** |
| Veri | `backend/app/models.py` | SQLAlchemy tabloları |
| Dış servis | `backend/app/bildirim.py` | SMTP ile e-posta. Hata olursa yakalanır, sistem çökmez |
| Güvenlik | `backend/app/guvenlik.py` | bcrypt, JWT, `rol_gerekli()` |

### Tasarım kararları

- **Tek doğruluk kaynağı:** Triyaj kuralları yalnızca `kurallar.py` dosyasındadır. Arayüzdeki canlı önizleme de `POST /api/triyaj/onizleme` ucunu çağırır; kurallar arayüzde yeniden yazılmaz.
- **Saf kurallar:** `kurallar.py` saat, veritabanı ya da ağ kullanmaz. Zaman parametre olarak verilir. Böylece her kural tek başına ve hızlıca test edilir.
- **Aynı doktora iki hasta verilmez:** Veritabanında koşullu bir benzersiz indeks (`uq_doktor_tek_muayene`: `durum = 'muayenede'` olan kayıtlarda `doktor_id` benzersiz) vardır. Aynı doktor iki sekmeden aynı anda çağırsa bile yalnızca biri başarılı olur, diğeri `409` alır.
- **Bütün durum değişiklikleri koşulludur:** Triyaj, yeniden triyaj, ayrıldı ve sonuçlandır işlemleri de hastayı yalnızca durumu hâlâ beklenen durumsa günceller. Aynı hastaya aynı anda iki işlem gelirse ikincisi `409` alır, eski durumun üzerine yazamaz.
- **Gizli anahtar kodda yok:** JWT imzalama anahtarı her kurulumda ilk açılışta rastgele üretilip veri klasöründe saklanır.
- **Yarış durumuna karşı koşullu güncelleme:** "Sıradaki hastayı çağır" işlemi, hastanın durumunu yalnızca hâlâ `muayene_bekliyor` ise değiştiren tek bir `UPDATE ... WHERE durum = 'muayene_bekliyor'` sorgusuyla yapılır. İki doktor aynı anda çağırırsa ikincisinin güncellemesi etkisiz kalır ve sıradaki hastaya geçilir.
- **Dış servise dayanıklılık:** E-posta gönderimi başarısız olsa bile bildirim `gonderilemedi` olarak kaydedilir, işlem devam eder.
- **Tek adres:** Derlenmiş React arayüzü de FastAPI tarafından sunulur. Arayüz, API ve dokümantasyon aynı adrestedir (`:8000`).

---

## 2. Hasta durum makinesi

```mermaid
stateDiagram-v2
    [*] --> KayitEdildi: hasta kaydı
    KayitEdildi --> MuayeneBekliyor: triyaj
    MuayeneBekliyor --> MuayeneBekliyor: yeniden triyaj
    MuayeneBekliyor --> Muayenede: çağır
    MuayeneBekliyor --> Ayrildi: ayrıldı
    Muayenede --> Taburcu: sonuçlandır
    Muayenede --> Yatis: sonuçlandır
    Muayenede --> Sevk: sonuçlandır
    Taburcu --> [*]
    Yatis --> [*]
    Sevk --> [*]
    Ayrildi --> [*]
```

Tablodaki diğer bütün geçişler `409 Conflict` ile reddedilir ve hastanın durumu değişmez. Tam tablo için bkz. [Gereksinimler — G-17](GEREKSINIMLER.md#35-hasta-durumları-durum-geçişi).

---

## 3. Veri modeli

```mermaid
erDiagram
    KULLANICILAR ||--o{ HASTALAR : "kaydeder / muayene eder"
    HASTALAR ||--o{ VITAL_KAYITLARI : "her triyajda"
    KULLANICILAR ||--o{ ISLEM_KAYITLARI : yapar
    HASTALAR ||--o{ BILDIRIMLER : "süre aşımı"

    KULLANICILAR {
        int id PK
        string kullanici_adi UK
        string ad_soyad
        string rol "hemsire | doktor | yonetici"
        string sifre_ozeti "bcrypt"
        bool aktif
    }
    HASTALAR {
        int id PK
        string protokol_no UK "ACL-000001"
        int yas
        string sikayet
        string durum
        string renk "kirmizi | sari | yesil"
        datetime gelis_zamani
        datetime cagrilma_zamani
        int doktor_id FK
        bool uyari_gonderildi
    }
    VITAL_KAYITLARI {
        int id PK
        int hasta_id FK
        int saturasyon
        int nabiz
        int solunum
        int sistolik
        float ates
        string bilinc
        string hesaplanan_renk
        bool yukseltildi
    }
    ISLEM_KAYITLARI {
        int id PK
        datetime zaman
        int kullanici_id FK
        string islem
        int hasta_id FK
    }
    BILDIRIMLER {
        int id PK
        int hasta_id FK
        string konu
        string durum "gonderildi | gonderilemedi"
        string hata
    }
```

---

## 4. API uç noktaları

Bütün uç noktalar `http://localhost:8000/docs` adresinde (Swagger) denenebilir. `🔓` işaretliler dışındakiler `Authorization: Bearer <token>` başlığı ister.

| Yöntem | Uç nokta | Rol | Açıklama | Gereksinim |
|---|---|---|---|---|
| `POST` | `/api/auth/giris` | 🔓 | Giriş; `erisim_tokeni` döner | G-01 |
| `GET` | `/api/auth/ben` | Herkes | Oturumdaki kullanıcı | G-02 |
| `GET` | `/api/saglik` | 🔓 | Sağlık kontrolü ve sürüm | — |
| `GET` | `/kilavuz` | 🔓 | Kullanıcı kılavuzu (PDF, tarayıcıda açılır) | G-39 |
| `POST` | `/api/triyaj/onizleme` | Hemşire | Kaydetmeden renk hesaplar | G-05 … G-13 |
| `POST` | `/api/hastalar` | Hemşire | Yeni hasta kaydı | G-04 |
| `GET` | `/api/hastalar?durum=&limit=` | Herkes | Hasta listesi | — |
| `GET` | `/api/hastalar/{id}` | Herkes | Hasta ayrıntısı ve vital geçmişi | — |
| `POST` | `/api/hastalar/{id}/triyaj` | Hemşire | Triyaj | G-05 … G-17 |
| `POST` | `/api/hastalar/{id}/yeniden-triyaj` | Hemşire | Yeniden triyaj | G-17 |
| `POST` | `/api/hastalar/{id}/ayrildi` | Hemşire | Muayene olmadan ayrıldı | G-17 |
| `POST` | `/api/hastalar/{id}/sonuclandir` | Doktor | Taburcu / Yatış / Sevk | G-19, G-20 |
| `GET` | `/api/sira` | Herkes | Pano verisi (sıralı bekleyenler, sayılar) | G-15, G-16 |
| `POST` | `/api/sira/siradakini-cagir` | Doktor | Sıradaki hastayı muayeneye al | G-18 |
| `GET` | `/api/sira/benim-hastam` | Doktor | Doktorun muayenedeki hastası | — |
| `GET` | `/api/yonetim/kullanicilar` | Yönetici | Kullanıcı listesi | G-25 |
| `POST` | `/api/yonetim/kullanicilar` | Yönetici | Kullanıcı ekle | G-25 |
| `PATCH` | `/api/yonetim/kullanicilar/{id}` | Yönetici | Aktif / pasif yap | G-25 |
| `GET` | `/api/yonetim/istatistikler` | Yönetici | Özet ölçümler | G-26 |
| `GET` | `/api/yonetim/islem-gecmisi?limit=` | Yönetici | İşlem geçmişi | G-27 |
| `GET` | `/api/yonetim/bildirimler?limit=` | Yönetici | E-posta uyarıları | G-24 |
| `POST` | `/api/yonetim/toplu-kaza` | Yönetici | 1–50 sentetik hasta ekle | G-29 |

### Örnek istekler

```bash
# Giriş
curl -s -X POST localhost:8000/api/auth/giris \
  -H 'Content-Type: application/json' \
  -d '{"kullanici_adi":"hemsire1","sifre":"Hemsire123"}'

# Renk önizleme (TOKEN = yukarıdaki erisim_tokeni)
curl -s -X POST localhost:8000/api/triyaj/onizleme \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"yas":55,"sikayet":"gogus_agrisi","bulgular":{"saturasyon":96,"nabiz":120,"solunum":16,"sistolik":135,"ates":36.8,"bilinc":"uyanik"}}'
```

```json
{
  "renk": "kirmizi",
  "vital_rengi": "sari",
  "belirleyen_bulgular": ["Nabız 120/dk"],
  "yukseltildi": true,
  "aciklama": "Sarı bulgu: Nabız 120/dk. Göğüs ağrısı ve yaş ≥ 40 nedeniyle Sarı → Kırmızı yükseltildi.",
  "azami_bekleme_dk": 0
}
```

### Hata yanıtları

| Kod | Ne zaman | Örnek `detail` |
|---|---|---|
| `401` | Token yok, geçersiz veya süresi dolmuş; hatalı şifre | `"Bu işlem için giriş yapmalısınız."` |
| `403` | Rol yetkisiz; pasif hesap; başka doktorun hastası | `"Bu işlem için yetkiniz yok. İzin verilen rol: Doktor."` |
| `404` | Hasta yok; bekleyen hasta yok | `"Muayene bekleyen hasta yok."` |
| `409` | Geçersiz durum geçişi; aktif muayene varken çağırma; aynı hastaya eşzamanlı ikinci işlem; aynı kullanıcı adı; kendini veya aktif hastası olan doktoru pasifleştirme | `"'Taburcu' durumundaki hastaya 'Yeniden triyaj' işlemi uygulanamaz."` |
| `422` | Giriş doğrulama hatası | `"Nabız 0–300 arasında olmalıdır."` |
| `500` | Beklenmeyen sunucu hatası (iç ayrıntı gösterilmez) | `"Sunucuda beklenmeyen bir hata oluştu."` |

422 yanıtlarında ayrıca alan bazında bir liste döner:

```json
{
  "detail": "Nabız tam sayı olmalıdır.",
  "hatalar": [
    {"alan": "nabiz", "mesaj": "Nabız tam sayı olmalıdır."},
    {"alan": "ates", "mesaj": "Ateş en fazla bir ondalık basamakla girilmelidir (örnek: 38,5)."}
  ]
}
```
