import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, oturumBittiginde, oturumDeposu } from "./api";

const OturumBaglami = createContext(null);

export function OturumSaglayici({ children }) {
  const [kullanici, setKullanici] = useState(() => (oturumDeposu.token() ? oturumDeposu.kullanici() : null));
  const [bildirim, setBildirim] = useState(null);
  const navigate = useNavigate();

  const cikis = useCallback(
    (mesaj) => {
      oturumDeposu.temizle();
      setKullanici(null);
      if (mesaj) setBildirim(mesaj);
      navigate("/giris", { replace: true });
    },
    [navigate],
  );

  useEffect(() => {
    oturumBittiginde((mesaj) => cikis(mesaj || "Oturumunuz sona erdi. Lütfen yeniden giriş yapın."));
  }, [cikis]);

  // Sayfa yenilendiğinde token hâlâ geçerli mi?
  useEffect(() => {
    if (oturumDeposu.token()) api.ben().catch(() => {});
  }, []);

  const giris = useCallback(async (kullaniciAdi, sifre) => {
    const yanit = await api.giris(kullaniciAdi, sifre);
    oturumDeposu.kaydet(yanit.erisim_tokeni, yanit.kullanici);
    setKullanici(yanit.kullanici);
    setBildirim(null);
    return yanit.kullanici;
  }, []);

  const deger = useMemo(
    () => ({ kullanici, giris, cikis, bildirim, bildirimiTemizle: () => setBildirim(null) }),
    [kullanici, giris, cikis, bildirim],
  );
  return <OturumBaglami.Provider value={deger}>{children}</OturumBaglami.Provider>;
}

export const useOturum = () => useContext(OturumBaglami);

export const rolAnaSayfasi = (rol) => ({ hemsire: "/hemsire", doktor: "/doktor", yonetici: "/yonetici" })[rol] ?? "/pano";
