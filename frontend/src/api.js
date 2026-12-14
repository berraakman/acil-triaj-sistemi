// API istemcisi: token ekler, hataları Türkçe mesajlarıyla fırlatır.

const TOKEN_ANAHTARI = "acil_triyaj_token";
const KULLANICI_ANAHTARI = "acil_triyaj_kullanici";

export const oturumDeposu = {
  token: () => localStorage.getItem(TOKEN_ANAHTARI),
  kullanici: () => {
    try {
      return JSON.parse(localStorage.getItem(KULLANICI_ANAHTARI));
    } catch {
      return null;
    }
  },
  kaydet: (token, kullanici) => {
    localStorage.setItem(TOKEN_ANAHTARI, token);
    localStorage.setItem(KULLANICI_ANAHTARI, JSON.stringify(kullanici));
  },
  temizle: () => {
    localStorage.removeItem(TOKEN_ANAHTARI);
    localStorage.removeItem(KULLANICI_ANAHTARI);
  },
};

export class ApiHatasi extends Error {
  constructor(mesaj, durumKodu, alanHatalari = {}) {
    super(mesaj);
    this.durumKodu = durumKodu;
    this.alanHatalari = alanHatalari; // { "nabiz": "Nabız 0–300 arasında olmalıdır." }
  }
}

let oturumBittiDinleyicisi = () => {};
export const oturumBittiginde = (fn) => {
  oturumBittiDinleyicisi = fn;
};

export async function istek(yol, { yontem = "GET", govde } = {}) {
  const basliklar = { "Content-Type": "application/json" };
  const token = oturumDeposu.token();
  if (token) basliklar.Authorization = `Bearer ${token}`;

  let yanit;
  try {
    yanit = await fetch(`/api${yol}`, {
      method: yontem,
      headers: basliklar,
      body: govde === undefined ? undefined : JSON.stringify(govde),
    });
  } catch {
    throw new ApiHatasi("Sunucuya bağlanılamadı. Bağlantınızı kontrol edin.", 0);
  }

  const metin = await yanit.text();
  let veri = null;
  try {
    veri = metin ? JSON.parse(metin) : null;
  } catch {
    veri = null;
  }

  if (!yanit.ok) {
    if (yanit.status === 401 && yol !== "/auth/giris") {
      oturumDeposu.temizle();
      oturumBittiDinleyicisi(veri?.detail);
    }
    const alanHatalari = {};
    for (const h of veri?.hatalar ?? []) {
      const alan = h.alan.split(".").pop();
      if (!alanHatalari[alan]) alanHatalari[alan] = h.mesaj;
    }
    throw new ApiHatasi(veri?.detail ?? `Beklenmeyen hata (${yanit.status}).`, yanit.status, alanHatalari);
  }
  return veri;
}

export const api = {
  giris: (kullanici_adi, sifre) => istek("/auth/giris", { yontem: "POST", govde: { kullanici_adi, sifre } }),
  ben: () => istek("/auth/ben"),
  sira: () => istek("/sira"),
  onizleme: (govde) => istek("/triyaj/onizleme", { yontem: "POST", govde }),
  hastaKaydet: (govde) => istek("/hastalar", { yontem: "POST", govde }),
  hasta: (id) => istek(`/hastalar/${id}`),
  triyaj: (id, bulgular) => istek(`/hastalar/${id}/triyaj`, { yontem: "POST", govde: bulgular }),
  yenidenTriyaj: (id, bulgular) => istek(`/hastalar/${id}/yeniden-triyaj`, { yontem: "POST", govde: bulgular }),
  ayrildi: (id) => istek(`/hastalar/${id}/ayrildi`, { yontem: "POST" }),
  siradakiniCagir: () => istek("/sira/siradakini-cagir", { yontem: "POST" }),
  benimHastam: () => istek("/sira/benim-hastam"),
  sonuclandir: (id, sonuc, notu) => istek(`/hastalar/${id}/sonuclandir`, { yontem: "POST", govde: { sonuc, notu } }),
  istatistikler: () => istek("/yonetim/istatistikler"),
  kullanicilar: () => istek("/yonetim/kullanicilar"),
  kullaniciEkle: (govde) => istek("/yonetim/kullanicilar", { yontem: "POST", govde }),
  kullaniciAktiflik: (id, aktif) => istek(`/yonetim/kullanicilar/${id}`, { yontem: "PATCH", govde: { aktif } }),
  islemGecmisi: (limit = 100) => istek(`/yonetim/islem-gecmisi?limit=${limit}`),
  bildirimler: (limit = 50) => istek(`/yonetim/bildirimler?limit=${limit}`),
  topluKaza: (adet) => istek("/yonetim/toplu-kaza", { yontem: "POST", govde: { adet } }),
};
