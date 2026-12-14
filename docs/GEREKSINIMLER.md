# Acil Servis Triyaj Sistemi — Gereksinim Listesi

**Proje:** BMB4009 Yazılım Kalitesi ve Sınaması — Grup 14
**Sürüm:** 1.0.0
**Ekip:** Berra Akman, Dilara Cömert, Beyzanur Postlu, Sudem Kırmız

> **Önemli:** Bu sistemdeki triyaj kuralları ders projesi için **sadeleştirilmiştir, gerçek klinik kural değildir.** Testlerde beklenen sonuç bu belgedeki kurallardır. Sistem yalnızca **sentetik (uydurma) hasta verisiyle** kullanılmalıdır.

Her gereksinimin numarası (G-01, G-02, …) kaynak koddaki yorumlarda da geçer. Böylece hangi kodun hangi gereksinimi karşıladığı izlenebilir.

---

## 1. Tanımlar

| Terim | Anlamı |
|---|---|
| **Triyaj** | Hastanın aciliyetinin vital bulgulara göre belirlenip renk verilmesi |
| **Renk** | Kırmızı (K), Sarı (S) veya Yeşil (Y). Aciliyet sırası: K > S > Y |
| **Vital bulgular** | Oksijen satürasyonu, nabız, solunum sayısı, büyük (sistolik) tansiyon, ateş, bilinç |
| **Bekleme süresi** | Hastanın **kayıt (geliş) zamanından** itibaren geçen **tam dakika** sayısı (aşağı yuvarlanır) |
| **Sıra** | Muayene bekleyen hastaların çağrılma sırası |

## 2. Kullanıcılar ve roller

| Rol | Yetkiler |
|---|---|
| Triyaj hemşiresi | Hasta kaydı, triyaj, yeniden triyaj, "muayene olmadan ayrıldı" işaretleme, panoyu görme |
| Doktor | Sıradaki hastayı çağırma, kendi hastasını sonuçlandırma, panoyu görme |
| Yönetici | Kullanıcı ekleme/aktif-pasif yapma, istatistikler, işlem geçmişi, e-posta uyarıları, toplu kaza simülasyonu, panoyu görme |

---

## 3. Fonksiyonel gereksinimler

### 3.1 Kimlik doğrulama ve yetkilendirme

| No | Gereksinim |
|---|---|
| **G-01** | Kullanıcı, kullanıcı adı ve şifre ile giriş yapar. Hatalı bilgide **401** ve "Kullanıcı adı veya şifre hatalı." mesajı döner. Pasif hesap giriş yapamaz (**403**). Başarılı girişte oturum **480 dakika (8 saat)** geçerlidir. |
| **G-02** | Giriş, sağlık kontrolü (`/api/saglik`) ve API dokümantasyonu (`/docs`) dışındaki bütün işlemler oturum gerektirir. Token'sız, geçersiz, başka bir anahtarla imzalanmış veya süresi dolmuş token'lı istek **401** ile reddedilir. Oturum açıkken hesabı pasifleştirilen kullanıcının sonraki istekleri de **401** ile reddedilir. |
| **G-03** | Kullanıcı yalnızca rolünün yetkili olduğu işlemleri yapabilir (Bölüm 2). Yetkisiz işlem **403** ile reddedilir ve hiçbir veri değişmez. Arayüzde de kullanıcı yalnızca kendi rolünün ekranlarını görür. |

### 3.2 Hasta kaydı

| No | Gereksinim |
|---|---|
| **G-04** | Hemşire yeni hasta kaydı açar. Zorunlu alanlar: ad soyad (2–60 karakter), yaş, cinsiyet (Kadın / Erkek / Belirtilmedi), şikâyet (listeden). Şikâyet açıklaması isteğe bağlıdır (en fazla 500 karakter). Sistem `ACL-000001` biçiminde benzersiz bir protokol numarası verir. Yeni hasta **"Kayıt edildi"** durumunda başlar ve henüz rengi yoktur. |

Şikâyet listesi: Göğüs ağrısı, Nefes darlığı, Karın ağrısı, Baş ağrısı, Ateş, Yaralanma / travma, Bilinç değişikliği, Diğer.

### 3.3 Triyaj kuralları

| No | Gereksinim |
|---|---|
| **G-05** | Her vital bulgu aşağıdaki tablolara göre **ayrı ayrı** renklendirilir. Hastanın vital rengi, bulguların **en acil (en kötü)** olanıdır. |
| **G-06** | Oksijen satürasyonu (%): **< 90 → K**, **90–93 → S**, **≥ 94 → Y** |
| **G-07** | Nabız (/dk): **< 40 veya > 130 → K**, **40–49 veya 111–130 → S**, **50–110 → Y** |
| **G-08** | Solunum sayısı (/dk): **< 8 veya > 30 → K**, **8–11 veya 21–30 → S**, **12–20 → Y** |
| **G-09** | Büyük tansiyon (mmHg): **< 90 → K**, **90–99 veya ≥ 180 → S**, **100–179 → Y** |
| **G-10** | Ateş (°C): **< 35,0 veya ≥ 39,0 → S**, **35,0–38,9 → Y**. Ateş tek başına kırmızı yapmaz. |
| **G-11** | Bilinç: **Ağrıya yanıt veya Yanıtsız → K**, **Sese yanıt → S**, **Uyanık → Y** |
| **G-12** | Şikâyet **"Göğüs ağrısı"** **VE** yaş **≥ 40** ise yükseltme kuralı uygulanır. |
| **G-13** | Yükseltme kuralında vital renk **bir seviye** yükselir: Y → S, S → K. Kırmızı değişmez. |

Karar tablosu (G-12):

| | Durum 1 | Durum 2 | Durum 3 | Durum 4 |
|---|---|---|---|---|
| Şikâyet göğüs ağrısı mı? | Evet | Evet | Hayır | Hayır |
| Yaş ≥ 40 mı? | Evet | Hayır | Evet | Hayır |
| **Renk yükseltilir mi?** | **Evet** | Hayır | Hayır | Hayır |

Sistem rengin yanında **hangi bulgunun rengi belirlediğini** ve yükseltme uygulandıysa bunu açıklama olarak gösterir (örnek: "Sarı bulgu: Nabız 120/dk. Göğüs ağrısı ve yaş ≥ 40 nedeniyle Sarı → Kırmızı yükseltildi.").

### 3.4 Bekleme, sıra ve pano

| No | Gereksinim |
|---|---|
| **G-14** | Renge göre en fazla bekleme süresi: **K: 0 dk, S: 30 dk, Y: 120 dk.** Bekleme süresi bu değeri **aşarsa** (eşitlik aşım değildir) süre aşılmış sayılır. Örnek: Sarı hasta 30. dakikada aşmamış, 31. dakikada aşmıştır. Kırmızı hasta 1. dakikada aşmıştır. |
| **G-15** | Muayene sırası: önce renk (**K > S > Y**), aynı renkte **geliş zamanı en erken** olan önce. Geliş zamanı da aynıysa protokol numarası küçük olan önce gelir. |
| **G-16** | Acil servis panosu muayene bekleyen hastaları renklere ayrılmış hâlde, sıra numarası ve canlı bekleme sayacıyla gösterir. Pano en geç **5 saniyede bir** güncellenir. Süresi aşılan hastanın kartı **uyarı simgesi ve yanıp sönen çerçeve** ile gösterilir. Panoda ayrıca renklere göre hasta sayıları, triyaj bekleyenler ve muayenedekiler yer alır. |

### 3.5 Hasta durumları (durum geçişi)

| No | Gereksinim |
|---|---|
| **G-17** | Hasta durumları: Kayıt edildi, Muayene bekliyor, Muayenede, Taburcu, Yatış, Sevk, Muayene olmadan ayrıldı. Geçerli geçişler aşağıdaki tablodadır; diğer bütün geçişler **409** ile reddedilir ve hastanın durumu **değişmez**. Aynı hastaya aynı anda iki işlem gelirse (ör. doktor çağırırken hemşire yeniden triyaj yaparsa) önce işlenen geçerli olur; ikincisi **409** ve "Hastanın durumu başka bir işlemle değişti." mesajıyla reddedilir. |
| **G-18** | Doktor "Sıradaki hastayı çağır" dediğinde G-15'e göre sıranın **en üstündeki** hasta "Muayenede" durumuna geçer. Bekleyen hasta yoksa **404** ve "Muayene bekleyen hasta yok." döner. Doktorun muayenesi süren bir hastası varsa yeni hasta çağıramaz (**409**); aynı doktor iki sekmeden aynı anda çağırsa bile yalnızca biri başarılı olur. **İki doktor aynı anda çağırsa bile aynı hasta iki doktora verilmez.** |
| **G-19** | Muayeneyi **yalnızca hastayı çağıran doktor** sonuçlandırabilir (başka doktor: **403**). |
| **G-20** | Sonuç Taburcu, Yatış veya Sevk olmalıdır. İsteğe bağlı not en fazla 1000 karakterdir. |

Durum geçiş tablosu (G-17):

| Şu anki durum ↓ / İşlem → | Triyaj | Yeniden triyaj | Çağır | Sonuçlandır | Ayrıldı |
|---|---|---|---|---|---|
| **Kayıt edildi** | → Muayene bekliyor | Ret | Ret | Ret | Ret |
| **Muayene bekliyor** | Ret | → Muayene bekliyor (renk güncellenir) | → Muayenede | Ret | → Muayene olmadan ayrıldı |
| **Muayenede** | Ret | Ret | Ret | → Taburcu / Yatış / Sevk | Ret |
| **Taburcu / Yatış / Sevk / Ayrıldı** | Ret | Ret | Ret | Ret | Ret |

Yeniden triyajda önceki bulgular **silinmez**; her değerlendirme hastanın vital geçmişine eklenir. Yeniden triyaj bekleme süresini sıfırlamaz (bekleme, geliş zamanından sayılır).

### 3.6 Giriş doğrulama

| No | Gereksinim |
|---|---|
| **G-21** | Geçerli giriş aralıkları: **Yaş 0–120** (tam sayı), **Satürasyon 0–100**, **Nabız 0–300**, **Solunum 0–80**, **Büyük tansiyon 0–300** (tam sayı), **Ateş 30,0–45,0** (en fazla bir ondalık basamak). Aralık dışı, boş, metin veya yanlış biçimli değerler **422** ile ve alanı belirten **Türkçe** mesajla reddedilir (örnek: "Nabız 0–300 arasında olmalıdır."). Arayüzde ateş virgülle (38,5) veya noktayla (38.5) girilebilir. |

### 3.7 Süre aşımı uyarısı (dış servis)

| No | Gereksinim |
|---|---|
| **G-22** | Sistem bekleyen hastaları **30 saniyede bir** kontrol eder. Süresi aşılan (G-14) her hasta için sorumlu hekime **e-posta uyarısı** gönderir. |
| **G-23** | Her hasta için uyarı **bir kez** gönderilir. Yeniden triyajda renk değişirse yeni renk için tekrar değerlendirilir. E-posta konusunda protokol numarası, renk ve bekleme süresi bulunur. |
| **G-24** | E-posta servisi çalışmıyorsa sistem **çökmez**: uyarı panoda görünmeye devam eder, bildirim "gönderilemedi" olarak hata nedeniyle birlikte kaydedilir ve yönetici ekranında listelenir. |

### 3.8 Yönetim

| No | Gereksinim |
|---|---|
| **G-25** | Yönetici kullanıcı ekler. Zorunlu alanlar: kullanıcı adı 3–30 karakter (yalnızca küçük harf, rakam, nokta, alt çizgi; benzersiz, tekrarında **409**), ad soyad 2–60 karakter, rol (hemşire / doktor / yönetici), şifre 8–64 karakter ve en az bir harf ile bir rakam (Türkçe harfler kullanılabilir). E-posta isteğe bağlıdır; verilirse `ad@alan.uzanti` biçiminde olmalıdır. Kurallara uymayan giriş **422** ile reddedilir. Yönetici kullanıcıları aktif/pasif yapabilir; **kendi hesabını pasifleştiremez (409)** ve **muayenesi süren hastası olan doktoru pasifleştiremez (409)**. Şifreler veritabanında **bcrypt özeti** olarak saklanır. |
| **G-26** | Yönetici ekranı şu ölçümleri gösterir: toplam hasta ve bugün gelen hasta ("bugün" Türkiye saatine, UTC+3, göre gece yarısından itibaren), durum ve renk dağılımı, renklere göre ortalama bekleme süresi (çağrılana kadar), süre aşımı sayısı (geç çağrılan + şu an süresi aşan + süresini aştıktan sonra ayrılan), gönderilen ve gönderilemeyen e-posta sayısı. |
| **G-27** | Giriş, hasta kaydı, triyaj, yeniden triyaj, çağırma, sonuçlandırma, ayrıldı, süre aşımı uyarısı, kullanıcı ekleme ve aktif/pasif yapma işlemleri **kim, ne zaman, hangi hasta** bilgisiyle işlem geçmişine kaydedilir. İşlem geçmişi arayüzden silinemez veya değiştirilemez. |
| **G-28** | Veritabanı uygulama çalışırken yedeklenebilir (`python -m scripts.yedekle`). Yedekten geri yükleme ise **uygulama durdurulmuşken** yapılır (`python -m scripts.geri_yukle`); bozuk yedek dosyası yüklenmez. Komutlar `backend` klasöründe çalıştırılır. |
| **G-29** | Yönetici "toplu kaza simülasyonu" ile **1–50** arası sentetik hastayı aynı anda, triyajı yapılmış olarak sıraya ekleyebilir. |

---

## 4. Fonksiyonel olmayan gereksinimler

| No | Özellik | Gereksinim | Doğrulama |
|---|---|---|---|
| **G-30** | Performans | **30 eşzamanlı** kayıt + triyaj isteğinde hepsi başarılı olmalı ve isteklerin **%95'i 2 saniyenin altında** tamamlanmalı. Pano verisi (`GET /api/sira`), **10.000 geçmiş kayıt** varken 1 saniyenin altında dönmeli. | `scripts/ani_yuk.py`, `scripts/ornek_veri.py` |
| **G-31** | Güvenlik | Şifreler bcrypt ile özetlenir; oturum JWT ile yönetilir. JWT imzalama anahtarı kaynak kodda bulunmaz: her kurulum ilk açılışta kendi rastgele anahtarını üretir (veya `JWT_GIZLI_ANAHTAR` ile verilir). Kullanıcı girdileri sunucu tarafında doğrulanır. Beklenmeyen hatalar dahil bütün hata yanıtları Türkçe JSON'dur ve iç sistem bilgisi (yığın izi, SQL) içermez (`500`: "Sunucuda beklenmeyen bir hata oluştu."). | Güvenlik testi |
| **G-32** | Kullanılabilirlik | Bütün arayüz ve hata mesajları Türkçedir. Hatalı alan formda işaretlenir ve mesajı alanın altında gösterilir. Hemşire formunda renk, bulgular girildikçe kaydetmeden önce gösterilir. | Kullanılabilirlik testi |
| **G-33** | Erişilebilirlik | Renkler yalnızca renkle değil **K / S / Y harfleriyle** de ayırt edilir. Bütün form alanlarının etiketi vardır ve işlemler klavyeyle yapılabilir. Hareket azaltma tercih edilmişse yanıp sönme kapatılır. | Erişilebilirlik testi |
| **G-34** | Uyumluluk | Arayüz güncel Chrome, Firefox, Edge ve Safari'de ve **360 px** genişliğe kadar (telefon) kullanılabilir. | Uyumluluk testi |
| **G-35** | Güvenilirlik | E-posta servisi kapalıyken sistem çalışmaya devam eder (G-24). Uygulama yeniden başlatıldığında veriler korunur. | Hata toleransı testi |
| **G-36** | Kurulabilirlik | Sistem `docker compose up --build` tek komutuyla kurulur. Docker olmadan kurulum adımları README'de yer alır. | Operasyonel kabul testi |
| **G-37** | Bakım yapılabilirlik | Triyaj kuralları tek bir dosyada (`backend/app/kurallar.py`) saf fonksiyonlar olarak tutulur ve birim testleriyle sınanır. | Kod incelemesi, `pytest` |
| **G-38** | API | API dokümantasyonu `/docs` adresinde (Swagger) sunulur. Hata yanıtları `{"detail": "..."}` biçimindedir; doğrulama hatalarında ayrıca `hatalar` listesi bulunur. | API testi |
| **G-39** | Yardım | Kullanıcı kılavuzu uygulamanın içinden açılabilir: üst menüdeki ve giriş ekranındaki **Kullanım Kılavuzu** bağlantısı, kılavuzu (PDF) yeni sekmede açar. Kılavuz `/kilavuz` adresinden oturum gerektirmeden sunulur. | Kullanılabilirlik testi |

---

## 5. Kapsam dışı

Aşağıdakiler bu sürümde **bilerek yer almaz**:

- Gerçek hasta verisi ve gerçek klinik karar desteği
- Hastane bilgi yönetim sistemi (HBYS), e-Nabız veya MERNIS entegrasyonu
- İlaç, tetkik, görüntüleme ve reçete süreçleri
- Hasta adı/TC kimlik numarası ile arama
- Şifre sıfırlama, iki adımlı doğrulama
- Triyaj eşiklerinin arayüzden değiştirilmesi (eşikler koddadır, G-37)
- Muayene sonuçlandıktan sonra kaydın düzeltilmesi veya geri alınması
- Birden fazla acil servis / şube desteği
- Çoklu dil desteği

## 6. Varsayımlar

- Sistem tek bir acil servisin tek bir sunucusunda çalışır.
- Bütün kullanıcıların saatleri sunucu saatiyle uyumludur; arayüz bekleme süresini sunucu saatine göre hesaplar.
- E-posta için test ortamında Mailpit (sahte e-posta sunucusu) kullanılır; gerçek e-posta gönderilmez.
