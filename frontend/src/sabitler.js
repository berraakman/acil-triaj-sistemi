// Backend'deki kurallar.py ve models.py ile aynı kodlar.
// Renk HESAPLAMASI burada yapılmaz; her zaman API'den gelir (tek doğruluk kaynağı).

export const RENKLER = {
  kirmizi: { ad: "Kırmızı", harf: "K", ana: "#d32f2f", acik: "#fdecea", yazi: "#ffffff", azamiDk: 0, oncelik: 0 },
  sari: { ad: "Sarı", harf: "S", ana: "#f2b600", acik: "#fff6d6", yazi: "#3a2a00", azamiDk: 30, oncelik: 1 },
  yesil: { ad: "Yeşil", harf: "Y", ana: "#2e7d32", acik: "#e8f5e9", yazi: "#ffffff", azamiDk: 120, oncelik: 2 },
};
export const RENK_SIRASI = ["kirmizi", "sari", "yesil"];

export const SIKAYETLER = {
  gogus_agrisi: "Göğüs ağrısı",
  nefes_darligi: "Nefes darlığı",
  karin_agrisi: "Karın ağrısı",
  bas_agrisi: "Baş ağrısı",
  ates: "Ateş",
  yaralanma: "Yaralanma / travma",
  bilinc_degisikligi: "Bilinç değişikliği",
  diger: "Diğer",
};

export const BILINC = {
  uyanik: "Uyanık",
  sese_yanit: "Sese yanıt",
  agriya_yanit: "Ağrıya yanıt",
  yanitsiz: "Yanıtsız",
};

export const CINSIYET = { kadin: "Kadın", erkek: "Erkek", belirtilmedi: "Belirtilmedi" };

export const DURUM = {
  kayit_edildi: "Kayıt edildi",
  muayene_bekliyor: "Muayene bekliyor",
  muayenede: "Muayenede",
  taburcu: "Taburcu",
  yatis: "Yatış",
  sevk: "Sevk",
  ayrildi: "Muayene olmadan ayrıldı",
};

export const SONUCLAR = { taburcu: "Taburcu", yatis: "Yatış", sevk: "Sevk" };

export const ROLLER = { hemsire: "Triyaj hemşiresi", doktor: "Doktor", yonetici: "Yönetici" };

export const ISLEMLER = {
  giris: "Giriş",
  hasta_kaydi: "Hasta kaydı",
  triyaj: "Triyaj",
  yeniden_triyaj: "Yeniden triyaj",
  cagir: "Muayeneye çağırma",
  sonuclandir: "Sonuçlandırma",
  ayrildi: "Ayrıldı",
  sure_asimi_uyarisi: "Süre aşımı uyarısı",
  kullanici_ekle: "Kullanıcı ekleme",
  kullanici_aktif: "Kullanıcı aktifleştirme",
  kullanici_pasif: "Kullanıcı pasifleştirme",
  toplu_kaza: "Toplu kaza simülasyonu",
};

// Vital bulgu alanları: etiket, birim ve geçerli aralık (G-21) — yalnızca form ipucu için.
export const VITAL_ALANLAR = [
  { ad: "saturasyon", etiket: "Oksijen satürasyonu", birim: "%", min: 0, max: 100, adim: 1 },
  { ad: "nabiz", etiket: "Nabız", birim: "/dk", min: 0, max: 300, adim: 1 },
  { ad: "solunum", etiket: "Solunum sayısı", birim: "/dk", min: 0, max: 80, adim: 1 },
  { ad: "sistolik", etiket: "Büyük tansiyon", birim: "mmHg", min: 0, max: 300, adim: 1 },
  { ad: "ates", etiket: "Ateş", birim: "°C", min: 30, max: 45, adim: 0.1 },
];

export const SURUM = "1.0.0";
