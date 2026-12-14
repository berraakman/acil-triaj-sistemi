import { Box, Chip } from "@mui/material";
import { RENKLER } from "../sabitler";

/** Triyaj rengi etiketi. Renk körü kullanıcılar için harf (K/S/Y) her zaman gösterilir. */
export default function RenkEtiketi({ renk, boyut = "small", kisa = false }) {
  if (!renk) return <Chip size={boyut} label="Triyaj bekliyor" variant="outlined" />;
  const r = RENKLER[renk];
  return (
    <Chip
      size={boyut}
      aria-label={`Triyaj rengi: ${r.ad}`}
      label={
        <Box component="span" sx={{ display: "inline-flex", alignItems: "center", gap: 0.75 }}>
          <Box
            component="span"
            aria-hidden
            sx={{
              fontWeight: 800,
              width: 18,
              height: 18,
              borderRadius: "50%",
              display: "inline-grid",
              placeItems: "center",
              fontSize: 11,
              bgcolor: "rgba(255,255,255,0.28)",
            }}
          >
            {r.harf}
          </Box>
          {!kisa && r.ad}
        </Box>
      }
      sx={{ bgcolor: r.ana, color: r.yazi, fontWeight: 700 }}
    />
  );
}
