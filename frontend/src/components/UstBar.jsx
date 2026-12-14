import LogoutIcon from "@mui/icons-material/Logout";
import MenuBookIcon from "@mui/icons-material/MenuBook";
import { AppBar, Box, Button, Chip, IconButton, Toolbar, Tooltip, Typography } from "@mui/material";
import { NavLink } from "react-router-dom";
import { useOturum } from "../oturum";
import { ROLLER, SURUM } from "../sabitler";

const BAGLANTILAR = {
  hemsire: [
    { yol: "/hemsire", ad: "Triyaj" },
    { yol: "/pano", ad: "Acil Panosu" },
  ],
  doktor: [
    { yol: "/doktor", ad: "Muayene" },
    { yol: "/pano", ad: "Acil Panosu" },
  ],
  yonetici: [
    { yol: "/yonetici", ad: "Yönetim" },
    { yol: "/pano", ad: "Acil Panosu" },
  ],
};

export default function UstBar() {
  const { kullanici, cikis } = useOturum();
  return (
    <AppBar position="sticky" elevation={0} sx={{ borderBottom: "1px solid rgba(255,255,255,0.12)" }}>
      <Toolbar sx={{ gap: 2, flexWrap: "wrap" }}>
        <Typography variant="h6" component="div" sx={{ display: "flex", alignItems: "center", gap: 1, mr: 2 }}>
          <span aria-hidden>🚑</span> Acil Triyaj
          <Typography component="span" variant="caption" sx={{ opacity: 0.6, ml: 0.5 }}>
            v{SURUM}
          </Typography>
        </Typography>
        <Box component="nav" aria-label="Ana menü" sx={{ display: "flex", gap: 0.5, flexGrow: 1 }}>
          {(BAGLANTILAR[kullanici?.rol] ?? []).map((b) => (
            <Button
              key={b.yol}
              component={NavLink}
              to={b.yol}
              color="inherit"
              sx={{
                opacity: 0.8,
                "&.active": { opacity: 1, bgcolor: "rgba(255,255,255,0.14)" },
              }}
            >
              {b.ad}
            </Button>
          ))}
        </Box>
        <Button
          color="inherit"
          href="/kilavuz"
          target="_blank"
          rel="noopener"
          startIcon={<MenuBookIcon />}
          sx={{ opacity: 0.85 }}
          aria-label="Kullanım kılavuzunu yeni sekmede aç"
        >
          <Box component="span" sx={{ display: { xs: "none", md: "inline" } }}>
            Kullanım Kılavuzu
          </Box>
        </Button>
        {kullanici && (
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Typography variant="body2" sx={{ display: { xs: "none", sm: "block" } }}>
              {kullanici.ad_soyad}
            </Typography>
            <Chip
              size="small"
              label={ROLLER[kullanici.rol]}
              sx={{ bgcolor: "rgba(255,255,255,0.16)", color: "inherit" }}
            />
            <Tooltip title="Çıkış yap">
              <IconButton color="inherit" onClick={() => cikis()} aria-label="Çıkış yap">
                <LogoutIcon />
              </IconButton>
            </Tooltip>
          </Box>
        )}
      </Toolbar>
    </AppBar>
  );
}
