import { Alert, Box, Button, Link, Paper, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { rolAnaSayfasi, useOturum } from "../oturum";
import { RENKLER, SURUM } from "../sabitler";

export default function Giris() {
  const { kullanici, giris, bildirim, bildirimiTemizle } = useOturum();
  const [kullaniciAdi, setKullaniciAdi] = useState("");
  const [sifre, setSifre] = useState("");
  const [hata, setHata] = useState(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const navigate = useNavigate();

  if (kullanici) return <Navigate to={rolAnaSayfasi(kullanici.rol)} replace />;

  const gonder = async (e) => {
    e.preventDefault();
    if (!kullaniciAdi.trim() || !sifre) {
      setHata("Kullanıcı adı ve şifre zorunludur.");
      return;
    }
    setGonderiliyor(true);
    setHata(null);
    bildirimiTemizle();
    try {
      const k = await giris(kullaniciAdi.trim(), sifre);
      navigate(rolAnaSayfasi(k.rol), { replace: true });
    } catch (err) {
      setHata(err.message);
    } finally {
      setGonderiliyor(false);
    }
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        p: 2,
        background: "linear-gradient(135deg, #0f2a44 0%, #1d4a73 100%)",
      }}
    >
      <Paper elevation={8} sx={{ p: { xs: 3, sm: 5 }, width: "100%", maxWidth: 420 }}>
        <Box sx={{ display: "flex", gap: 0.75, mb: 2 }} aria-hidden>
          {Object.values(RENKLER).map((r) => (
            <Box key={r.harf} sx={{ height: 6, flex: 1, borderRadius: 3, bgcolor: r.ana }} />
          ))}
        </Box>
        <Typography variant="h4" component="h1" gutterBottom>
          <span aria-hidden>🚑</span> Acil Triyaj
        </Typography>
        <Typography color="text.secondary" sx={{ mb: 3 }}>
          Acil servis triyaj ve hasta akış sistemi
        </Typography>

        {bildirim && (
          <Alert severity="info" sx={{ mb: 2 }}>
            {bildirim}
          </Alert>
        )}
        {hata && (
          <Alert severity="error" sx={{ mb: 2 }} role="alert">
            {hata}
          </Alert>
        )}

        <Box component="form" onSubmit={gonder} noValidate sx={{ display: "grid", gap: 2 }}>
          <TextField
            label="Kullanıcı adı"
            value={kullaniciAdi}
            onChange={(e) => setKullaniciAdi(e.target.value)}
            autoComplete="username"
            autoFocus
            required
          />
          <TextField
            label="Şifre"
            type="password"
            value={sifre}
            onChange={(e) => setSifre(e.target.value)}
            autoComplete="current-password"
            required
          />
          <Button type="submit" variant="contained" size="large" disabled={gonderiliyor}>
            {gonderiliyor ? "Giriş yapılıyor…" : "Giriş yap"}
          </Button>
        </Box>
        <Typography variant="body2" sx={{ mt: 2.5, textAlign: "center" }}>
          <Link href="/kilavuz" target="_blank" rel="noopener">
            Kullanım kılavuzunu aç (PDF)
          </Link>
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 2, textAlign: "center" }}>
          BMB4009 · Grup 14 · v{SURUM} · Kurallar sadeleştirilmiştir, gerçek klinik kullanım için değildir.
        </Typography>
      </Paper>
    </Box>
  );
}
