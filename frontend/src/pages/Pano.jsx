import { Alert, Box, Chip, Paper, Stack, Typography } from "@mui/material";
import { useState } from "react";
import { api } from "../api";
import HastaKarti from "../components/HastaKarti";
import { RENKLER, RENK_SIRASI } from "../sabitler";
import { beklemeDk, saat, sureMetni, useSimdi, useYoklama } from "../yardimcilar";

/** Acil servis panosu (G-16): her 5 saniyede yenilenir, sayaçlar her saniye ilerler. */
export default function Pano() {
  const [veri, setVeri] = useState(null);
  const [kayma, setKayma] = useState(0);
  const [hata, setHata] = useState(null);
  const simdi = useSimdi(1000);

  useYoklama(async () => {
    try {
      const v = await api.sira();
      setKayma(new Date(v.sunucu_zamani).getTime() - Date.now());
      setVeri(v);
      setHata(null);
    } catch (e) {
      setHata(e.message);
    }
  }, 5000);

  const siraNo = new Map((veri?.bekleyenler ?? []).map((h, i) => [h.id, i + 1]));
  const asanSayisi = (veri?.bekleyenler ?? []).filter(
    (h) => beklemeDk(h.gelis_zamani, simdi, kayma) > RENKLER[h.renk].azamiDk,
  ).length;

  return (
    <Box sx={{ p: { xs: 2, md: 3 } }}>
      <Box sx={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 2, mb: 2 }}>
        <Typography variant="h5" component="h1" sx={{ flexGrow: 1 }}>
          Acil Servis Panosu
        </Typography>
        {RENK_SIRASI.map((r) => (
          <Chip
            key={r}
            label={`${RENKLER[r].harf} · ${RENKLER[r].ad}: ${veri?.sayilar?.[r] ?? 0}`}
            sx={{ bgcolor: RENKLER[r].ana, color: RENKLER[r].yazi, fontWeight: 700, fontSize: 15, px: 1 }}
          />
        ))}
        {asanSayisi > 0 && (
          <Chip color="error" variant="outlined" label={`⚠ Süresi aşan: ${asanSayisi}`} sx={{ fontWeight: 700 }} />
        )}
      </Box>

      {hata && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          Pano güncellenemedi: {hata}
        </Alert>
      )}

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "repeat(3, minmax(0, 1fr))" }, gap: 2 }}>
        {RENK_SIRASI.map((renk) => {
          const liste = (veri?.bekleyenler ?? []).filter((h) => h.renk === renk);
          return (
            <Paper key={renk} variant="outlined" sx={{ p: 1.5, bgcolor: RENKLER[renk].acik, minHeight: 200 }}>
              <Typography
                variant="subtitle1"
                component="h2"
                sx={{ fontWeight: 800, mb: 1, display: "flex", alignItems: "center", gap: 1 }}
              >
                <Box
                  aria-hidden
                  sx={{ width: 12, height: 12, borderRadius: "50%", bgcolor: RENKLER[renk].ana }}
                />
                {RENKLER[renk].ad} ({RENKLER[renk].harf})
                <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: "auto" }}>
                  {RENKLER[renk].azamiDk === 0 ? "hemen (0 dk)" : `en fazla ${RENKLER[renk].azamiDk} dk`}
                </Typography>
              </Typography>
              <Stack spacing={1}>
                {liste.length === 0 && (
                  <Typography variant="body2" color="text.secondary" sx={{ p: 1 }}>
                    Bekleyen hasta yok.
                  </Typography>
                )}
                {liste.map((h) => (
                  <HastaKarti key={h.id} hasta={h} siraNo={siraNo.get(h.id)} simdi={simdi} kayma={kayma} />
                ))}
              </Stack>
            </Paper>
          );
        })}
      </Box>

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "repeat(2, minmax(0, 1fr))" }, gap: 2, mt: 2 }}>
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 800, mb: 1 }}>
            Triyaj bekleyenler ({veri?.triyaj_bekleyenler?.length ?? 0})
          </Typography>
          {(veri?.triyaj_bekleyenler ?? []).map((h) => (
            <Typography key={h.id} variant="body2" sx={{ py: 0.25 }}>
              {h.protokol_no} · {h.yas} yaş · kayıt {saat(h.gelis_zamani)} ·{" "}
              {sureMetni(beklemeDk(h.gelis_zamani, simdi, kayma))}
            </Typography>
          ))}
          {!veri?.triyaj_bekleyenler?.length && (
            <Typography variant="body2" color="text.secondary">
              Yok.
            </Typography>
          )}
        </Paper>
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 800, mb: 1 }}>
            Muayenede ({veri?.muayenedekiler?.length ?? 0})
          </Typography>
          {(veri?.muayenedekiler ?? []).map((h) => (
            <Typography key={h.id} variant="body2" sx={{ py: 0.25 }}>
              {h.protokol_no} · {RENKLER[h.renk]?.harf} · {h.doktor_adi} · çağrılma {saat(h.cagrilma_zamani)}
            </Typography>
          ))}
          {!veri?.muayenedekiler?.length && (
            <Typography variant="body2" color="text.secondary">
              Yok.
            </Typography>
          )}
        </Paper>
      </Box>
    </Box>
  );
}
