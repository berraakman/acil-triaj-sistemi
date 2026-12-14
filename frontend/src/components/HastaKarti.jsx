import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import { Box, Card, CardActionArea, CardContent, Typography } from "@mui/material";
import { keyframes } from "@mui/system";
import { CINSIYET, RENKLER, SIKAYETLER } from "../sabitler";
import { beklemeDk, sureMetni } from "../yardimcilar";
import RenkEtiketi from "./RenkEtiketi";

const yanipSon = keyframes`
  0%, 100% { box-shadow: 0 0 0 0 rgba(211,47,47,0.55); }
  50% { box-shadow: 0 0 0 6px rgba(211,47,47,0); }
`;

/** Panodaki hasta kartı: canlı bekleme sayacı ve süre aşımı uyarısı (G-16, G-22). */
export default function HastaKarti({ hasta, siraNo, simdi, kayma, onClick }) {
  const r = hasta.renk ? RENKLER[hasta.renk] : null;
  const dk = beklemeDk(hasta.gelis_zamani, simdi, kayma);
  const asildi = r ? dk > r.azamiDk : false;
  const son = hasta.son_bulgular;

  const icerik = (
    <CardContent sx={{ py: 1.25, "&:last-child": { pb: 1.25 } }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.5 }}>
        {siraNo != null && (
          <Typography variant="caption" sx={{ fontWeight: 800, color: "text.secondary", minWidth: 22 }}>
            #{siraNo}
          </Typography>
        )}
        <Typography variant="subtitle2" sx={{ fontWeight: 700, flexGrow: 1 }} noWrap>
          {hasta.protokol_no} · {hasta.yas} yaş · {CINSIYET[hasta.cinsiyet]}
        </Typography>
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 0.5,
            fontWeight: 700,
            fontSize: 14,
            color: asildi ? "error.main" : "text.secondary",
            fontVariantNumeric: "tabular-nums",
          }}
          aria-label={`Bekleme süresi ${sureMetni(dk)}${asildi ? ", süre aşıldı" : ""}`}
        >
          {asildi && <WarningAmberIcon fontSize="small" aria-hidden />}
          {sureMetni(dk)}
        </Box>
      </Box>
      <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
        {r && <RenkEtiketi renk={hasta.renk} kisa />}
        <Typography variant="body2" color="text.secondary" noWrap>
          {SIKAYETLER[hasta.sikayet]}
          {son ? ` · SpO₂ ${son.saturasyon} · Nabız ${son.nabiz}` : ""}
        </Typography>
      </Box>
      {asildi && (
        <Typography variant="caption" sx={{ color: "error.main", fontWeight: 700, display: "block", mt: 0.5 }}>
          Bekleme süresi aşıldı (en fazla {r.azamiDk} dk)
        </Typography>
      )}
    </CardContent>
  );

  return (
    <Card
      sx={{
        borderLeft: `6px solid ${r ? r.ana : "#9aa5b1"}`,
        borderColor: asildi ? "error.main" : undefined,
        borderWidth: asildi ? 2 : 1,
        borderLeftWidth: 6,
        animation: asildi ? `${yanipSon} 1.4s ease-in-out infinite` : "none",
        "@media (prefers-reduced-motion: reduce)": { animation: "none" },
      }}
    >
      {onClick ? <CardActionArea onClick={onClick}>{icerik}</CardActionArea> : icerik}
    </Card>
  );
}
