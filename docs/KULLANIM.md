# Kısa Kullanım Açıklaması

Bu belge, bir hastanın acile gelişinden taburcu edilmesine kadar sistemin nasıl kullanıldığını adım adım gösterir. Bütün ekranları, pencereleri, sistem mesajlarını ve sık sorulan soruları içeren ayrıntılı anlatım için **[Kullanıcı Kılavuzu (PDF)](kullanıcıkılavuzu.pdf)** belgesine bakınız. Kılavuz, uygulamanın üst menüsündeki ve giriş ekranındaki **Kullanım Kılavuzu** bağlantısıyla doğrudan uygulamanın içinden de açılabilir. Kurulum için bkz. [README](../README.md); kurallar için bkz. [Gereksinimler](GEREKSINIMLER.md).

> Bütün hasta bilgileri sentetiktir. Triyaj kuralları ders projesi için sadeleştirilmiştir.

---

## 1. Giriş

`http://localhost:8000` adresini açın ve rolünüze uygun kullanıcıyla giriş yapın (kullanıcılar README'de). Her kullanıcı yalnızca kendi rolünün ekranlarını görür; giriş sonrası doğrudan kendi ana ekranına yönlendirilir.

![Giriş ekranı](ekran-goruntuleri/01-giris.png)

---

## 2. Hemşire: hasta kaydı ve triyaj

`hemsire1` ile giriş yapın. **Triyaj → Yeni hasta** sekmesinde:

1. Hasta bilgilerini girin: ad soyad, yaş, cinsiyet, şikâyet.
2. Vital bulguları girin: satürasyon, nabız, solunum, tansiyon, ateş, bilinç. Ateş virgülle (38,5) ya da noktayla (38.5) yazılabilir.
3. Bütün alanlar dolduğunda sağdaki kutuda **renk otomatik hesaplanır**. Kutuda rengi hangi bulgunun belirlediği ve yükseltme kuralı uygulandıysa bu da yazar.
4. **Kaydet ve triyaj et** düğmesine basın. Hasta sıraya girer.

Örnekteki hasta 55 yaşında ve göğüs ağrısı şikâyetiyle gelmiş, nabzı 120 (sarı). Göğüs ağrısı ve yaş ≥ 40 olduğu için renk bir seviye yükseltilip **Kırmızı** olur.

![Triyaj formu](ekran-goruntuleri/02-triyaj-formu.png)

Geçersiz bir değer girilirse ilgili alan kırmızıyla işaretlenir ve altında Türkçe açıklama çıkar:

![Hatalı giriş](ekran-goruntuleri/03-hatali-giris.png)

**Bekleyenler** sekmesinde sıradaki bütün hastalar listelenir. Buradan:

- **Yeniden triyaj:** Bekleyen hastanın bulguları yeniden girilir. Önceki ölçümler silinmez, hastanın geçmişine eklenir.
- **Ayrıldı:** Muayene olmadan acili terk eden hasta sıradan çıkarılır.

![Bekleyenler](ekran-goruntuleri/04-bekleyenler.png)

---

## 3. Acil servis panosu

Bütün roller **Acil Panosu** menüsünden panoyu görebilir. Pano 5 saniyede bir yenilenir:

- Hastalar renklere ayrılır ve muayene sırasına göre numaralanır (#1, #2…).
- Her kartta canlı bekleme sayacı vardır.
- Bekleme süresi aşılan (Kırmızı 0 dk, Sarı 30 dk, Yeşil 120 dk) kart ⚠ simgesiyle ve yanıp sönen çerçeveyle gösterilir. Sistem 30 saniyede bir kontrol ettiği için sorumlu hekime en geç 30 saniye içinde e-posta gider.
- Altta triyaj bekleyenler ve muayenedeki hastalar listelenir.

![Pano](ekran-goruntuleri/07-pano.png)

Pano telefon ekranında da kullanılabilir:

![Mobil pano](ekran-goruntuleri/10-mobil-pano.png)

---

## 4. Doktor: muayene

`doktor1` ile giriş yapın. Ekranda bekleyen hasta sayıları ve sıradaki hasta görünür. **Sıradaki hastayı çağır** düğmesi, sıranın en üstündeki hastayı size atar.

![Doktor ekranı](ekran-goruntuleri/05-doktor-cagir.png)

Muayene ekranında hastanın bilgileri, triyaj açıklaması ve vital bulgu geçmişi yer alır. Muayeneyi **Taburcu**, **Yatış** veya **Sevk** düğmelerinden biriyle sonuçlandırın; isteğe bağlı not ekleyebilirsiniz.

![Muayene](ekran-goruntuleri/06-doktor-muayene.png)

Kurallar:

- Muayenesi süren hastanızı sonuçlandırmadan yeni hasta çağıramazsınız.
- Bir hastayı yalnızca onu çağıran doktor sonuçlandırabilir.
- İki doktor aynı anda çağırsa bile aynı hasta iki doktora düşmez.

---

## 5. Yönetici

`yonetici` ile giriş yapın.

- **Özet:** Toplam hasta, şu an bekleyenler, süre aşımı sayısı, e-posta uyarıları, renk dağılımı, renklere göre ortalama bekleme süresi.
- **Kullanıcılar:** Yeni kullanıcı ekleme, kullanıcıyı aktif/pasif yapma. Pasif kullanıcı giriş yapamaz.
- **İşlem geçmişi:** Kim, ne zaman, hangi hastaya hangi işlemi yaptı.
- **E-posta uyarıları:** Gönderilen ve gönderilemeyen süre aşımı uyarıları.
- **Toplu kaza simülasyonu:** 1–50 sentetik hastayı aynı anda sıraya ekler. Panonun yoğunluk altındaki davranışını göstermek içindir.

![Yönetici özeti](ekran-goruntuleri/08-yonetici.png)

![İşlem geçmişi](ekran-goruntuleri/09-islem-gecmisi.png)

---

## 6. E-posta uyarılarını görme

Docker kurulumunda `http://localhost:8025` adresindeki Mailpit kutusu, sistemin gönderdiği süre aşımı e-postalarını gösterir. Örnek konu: `[ACİL] ACL-000011 — Kırmızı hasta 1 dakikadır bekliyor`.

E-posta servisi kapalıysa sistem çalışmaya devam eder. Uyarı panoda görünür, e-posta ise yönetici ekranında "Gönderilemedi" olarak listelenir.

---

## 7. API ile kullanım (testçiler için)

`http://localhost:8000/docs` adresinde bütün uç noktalar denenebilir:

1. `POST /api/auth/giris` ile giriş yapın ve yanıttaki `erisim_tokeni` değerini kopyalayın.
2. Sağ üstteki **Authorize** düğmesine tıklayıp token'ı yapıştırın.
3. Diğer uç noktaları **Try it out** ile çalıştırın.

Hata yanıtları her zaman `{"detail": "Türkçe mesaj"}` biçimindedir. Doğrulama hatalarında (422) ayrıca alan bazında bir `hatalar` listesi döner.
