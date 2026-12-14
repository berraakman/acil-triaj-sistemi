import { Box, CircularProgress, Paper, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { api } from "../api";
import { RENKLER, VITAL_ALANLAR } from "../sabitler";
import { sayiyaCevir } from "../yardimcilar";

/** Bulgular girildikçe rengi backend'e sordurur (kurallar tek yerde: kurallar.py). */
export default function TriyajOnizleme({ yas, sikayet, bulgular }) {
  const [sonuc, setSonuc] = useState(null);
  const [hata, setHata] = useState(null);
  const [yukleniyor, setYukleniyor] = useState(false);

  const tamam =
    yas !== "" && sikayet && VITAL_ALANLAR.every((a) => String(bulgular[a.ad]).trim() !== "") && bulgular.bilinc;

  useEffect(() => {
    if (!tamam) {
      setSonuc(null);
      setHata(null);
      return;
    }
    let iptal = false;
    const zamanlayici = setTimeout(async () => {
      setYukleniyor(true);
      try {
        const govde = {
          yas: sayiyaCevir(yas),
          sikayet,
          bulgular: Object.fromEntries(
            Object.entries(bulgular).map(([k, v]) => [k, k === "bilinc" ? v : sayiyaCevir(v)]),
          ),
        };
        const s = await api.onizleme(govde);
        if (!iptal) {
          setSonuc(s);
          setHata(null);
        }
      } catch (e) {
        if (!iptal) {
          setSonuc(null);
          setHata(e.message);
        }
      } finally {
        if (!iptal) setYukleniyor(false);
      }
    }, 300);
    return () => {
      iptal = true;
      clearTimeout(zamanlayici);
    };
  }, [tamam, yas, sikayet, bulgular]);

  const r = sonuc ? RENKLER[sonuc.renk] : null;
  return (
    <Paper
      variant="outlined"
      role="status"
      aria-live="polite"
      sx={{
        p: 2.5,
        minHeight: 190,
        bgcolor: r ? r.acik : "background.default",
        borderColor: r ? r.ana : "divider",
        borderWidth: r ? 2 : 1,
        transition: "all .2s",
      }}
    >
      <Typography variant="overline" color="text.secondary">
        Hesaplanan triyaj rengi
      </Typography>
      {!tamam && (
        <Typography color="text.secondary" sx={{ mt: 1 }}>
          Yaş, şikâyet ve bütün vital bulgular girildiğinde renk burada otomatik hesaplanır.
        </Typography>
      )}
      {tamam && yukleniyor && !sonuc && <CircularProgress size={28} sx={{ mt: 2 }} />}
      {hata && (
        <Typography color="error" sx={{ mt: 1, fontWeight: 600 }}>
          {hata}
        </Typography>
      )}
      {sonuc && (
        <>
          <Box sx={{ display: "flex", alignItems: "center", gap: 2, mt: 1 }}>
            <Box
              aria-hidden
              sx={{
                width: 64,
                height: 64,
                borderRadius: "50%",
                bgcolor: r.ana,
                color: r.yazi,
                display: "grid",
                placeItems: "center",
                fontSize: 30,
                fontWeight: 800,
              }}
            >
              {r.harf}
            </Box>
            <Box>
              <Typography variant="h4" sx={{ color: sonuc.renk === "sari" ? "#7a5600" : r.ana }}>
                {r.ad.toLocaleUpperCase("tr-TR")}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                En fazla bekleme: {sonuc.azami_bekleme_dk === 0 ? "hemen" : `${sonuc.azami_bekleme_dk} dakika`}
              </Typography>
            </Box>
          </Box>
          <Typography variant="body2" sx={{ mt: 1.5 }}>
            {sonuc.aciklama}
          </Typography>
        </>
      )}
    </Paper>
  );
}
