import CampaignIcon from "@mui/icons-material/Campaign";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Paper,
  Snackbar,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import { useCallback, useState } from "react";
import { api } from "../api";
import RenkEtiketi from "../components/RenkEtiketi";
import { BILINC, CINSIYET, RENKLER, RENK_SIRASI, SIKAYETLER, SONUCLAR } from "../sabitler";
import { beklemeDk, saat, sureMetni, useSimdi, useYoklama } from "../yardimcilar";

function Bilgi({ etiket, deger }) {
  return (
    <Box>
      <Typography variant="caption" color="text.secondary">
        {etiket}
      </Typography>
      <Typography sx={{ fontWeight: 600 }}>{deger}</Typography>
    </Box>
  );
}

function AktifHasta({ hasta, onSonuclandi }) {
  const [secilen, setSecilenDurum] = useState(null);
  const [notu, setNotu] = useState("");
  const [hata, setHata] = useState(null);
  const [notHatasi, setNotHatasi] = useState(null);
  const setSecilen = (deger) => {
    setSecilenDurum(deger);
    setHata(null);
    setNotHatasi(null);
  };
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const r = RENKLER[hasta.renk];

  const onayla = async () => {
    setGonderiliyor(true);
    setHata(null);
    try {
      const s = await api.sonuclandir(hasta.id, secilen, notu.trim() || null);
      setSecilen(null);
      onSonuclandi(`${s.protokol_no} sonuçlandırıldı: ${SONUCLAR[secilen]}`);
    } catch (e) {
      setHata(e.message);
      setNotHatasi(e.alanHatalari?.notu ?? null);
    } finally {
      setGonderiliyor(false);
    }
  };

  return (
    <Card sx={{ borderLeft: `8px solid ${r.ana}` }}>
      <CardContent sx={{ p: 3 }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap", mb: 2 }}>
          <Typography variant="h5" component="h2" sx={{ flexGrow: 1 }}>
            {hasta.ad_soyad}{" "}
            <Typography component="span" color="text.secondary">
              · {hasta.protokol_no}
            </Typography>
          </Typography>
          <RenkEtiketi renk={hasta.renk} boyut="medium" />
          <Chip label="Muayenede" color="primary" variant="outlined" />
        </Box>

        <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(5, 1fr)" }, gap: 2, mb: 2 }}>
          <Bilgi etiket="Yaş / Cinsiyet" deger={`${hasta.yas} · ${CINSIYET[hasta.cinsiyet]}`} />
          <Bilgi etiket="Şikâyet" deger={SIKAYETLER[hasta.sikayet]} />
          <Bilgi etiket="Geliş" deger={saat(hasta.gelis_zamani)} />
          <Bilgi etiket="Çağrılma" deger={saat(hasta.cagrilma_zamani)} />
          <Bilgi etiket="Bekleme süresi" deger={sureMetni(hasta.bekleme_dk)} />
        </Box>
        {hasta.sikayet_aciklamasi && (
          <Typography variant="body2" sx={{ mb: 1 }}>
            <b>Açıklama:</b> {hasta.sikayet_aciklamasi}
          </Typography>
        )}
        <Alert severity="info" icon={false} sx={{ mb: 2 }}>
          <b>Triyaj:</b> {hasta.triyaj_aciklamasi}
        </Alert>

        <Typography variant="subtitle1" component="h3" sx={{ fontWeight: 700, mb: 1 }}>
          Vital bulgu geçmişi
        </Typography>
        <TableContainer component={Paper} variant="outlined" sx={{ mb: 3 }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Saat</TableCell>
                <TableCell>SpO₂ %</TableCell>
                <TableCell>Nabız</TableCell>
                <TableCell>Solunum</TableCell>
                <TableCell>Tansiyon</TableCell>
                <TableCell>Ateş °C</TableCell>
                <TableCell>Bilinç</TableCell>
                <TableCell>Renk</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {hasta.vital_kayitlari.map((v) => (
                <TableRow key={v.id}>
                  <TableCell>{saat(v.zaman)}</TableCell>
                  <TableCell>{v.saturasyon}</TableCell>
                  <TableCell>{v.nabiz}</TableCell>
                  <TableCell>{v.solunum}</TableCell>
                  <TableCell>{v.sistolik}</TableCell>
                  <TableCell>{v.ates.toFixed(1).replace(".", ",")}</TableCell>
                  <TableCell>{BILINC[v.bilinc]}</TableCell>
                  <TableCell>
                    <RenkEtiketi renk={v.hesaplanan_renk} kisa />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>

        <Typography variant="subtitle1" component="h3" sx={{ fontWeight: 700, mb: 1 }}>
          Muayeneyi sonuçlandır
        </Typography>
        <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap" }}>
          <Button variant="contained" color="success" onClick={() => setSecilen("taburcu")}>
            Taburcu
          </Button>
          <Button variant="contained" color="secondary" onClick={() => setSecilen("yatis")}>
            Yatış
          </Button>
          <Button variant="contained" color="primary" onClick={() => setSecilen("sevk")}>
            Sevk
          </Button>
        </Box>
      </CardContent>

      <Dialog open={Boolean(secilen)} onClose={() => setSecilen(null)} maxWidth="sm" fullWidth>
        <DialogTitle>
          {hasta.protokol_no} — {SONUCLAR[secilen] ?? ""} olarak sonuçlandırılsın mı?
        </DialogTitle>
        <DialogContent>
          <TextField
            label="Not (isteğe bağlı)"
            error={Boolean(notHatasi)}
            value={notu}
            onChange={(e) => setNotu(e.target.value)}
            multiline
            minRows={3}
            fullWidth
            sx={{ mt: 1 }}
            helperText={notHatasi || "En fazla 1000 karakter"}
          />
          {hata && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {hata}
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSecilen(null)}>Vazgeç</Button>
          <Button variant="contained" onClick={onayla} disabled={gonderiliyor}>
            Onayla
          </Button>
        </DialogActions>
      </Dialog>
    </Card>
  );
}

export default function Doktor() {
  const [aktif, setAktif] = useState(undefined); // undefined: yükleniyor, null: yok
  const [sira, setSira] = useState(null);
  const [kayma, setKayma] = useState(0);
  const [hata, setHata] = useState(null);
  const [baglantiHatasi, setBaglantiHatasi] = useState(null);
  const [bildirim, setBildirim] = useState(null);
  const [cagriliyor, setCagriliyor] = useState(false);
  const simdi = useSimdi(1000);

  const yukle = useCallback(async () => {
    try {
      const [a, s] = await Promise.all([api.benimHastam(), api.sira()]);
      setAktif(a);
      setSira(s);
      setKayma(new Date(s.sunucu_zamani).getTime() - Date.now());
      setBaglantiHatasi(null);
    } catch (e) {
      setBaglantiHatasi(e.message);
    }
  }, []);
  useYoklama(yukle, 5000);

  const cagir = async () => {
    setCagriliyor(true);
    setHata(null);
    try {
      const h = await api.siradakiniCagir();
      setBildirim(`${h.protokol_no} muayeneye çağrıldı`);
      await yukle();
    } catch (e) {
      setHata(e.message);
      yukle();
    } finally {
      setCagriliyor(false);
    }
  };

  const siradaki = sira?.bekleyenler?.[0];

  return (
    <Box sx={{ p: { xs: 2, md: 3 }, maxWidth: 1200, mx: "auto" }}>
      <Typography variant="h5" component="h1" gutterBottom>
        Muayene
      </Typography>
      {hata && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setHata(null)}>
          {hata}
        </Alert>
      )}

      {baglantiHatasi && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          Ekran güncellenemedi: {baglantiHatasi}
        </Alert>
      )}
      {aktif === undefined && <CircularProgress />}

      {aktif && (
        <AktifHasta
          hasta={aktif}
          onSonuclandi={(m) => {
            setBildirim(m);
            yukle();
          }}
        />
      )}

      {aktif === null && (
        <Paper variant="outlined" sx={{ p: { xs: 3, md: 5 }, textAlign: "center" }}>
          <Typography variant="h6" component="h2" gutterBottom>
            Şu an muayene ettiğiniz hasta yok
          </Typography>
          <Box sx={{ display: "flex", justifyContent: "center", gap: 1, flexWrap: "wrap", mb: 3 }}>
            {RENK_SIRASI.map((r) => (
              <Chip
                key={r}
                label={`${RENKLER[r].ad}: ${sira?.sayilar?.[r] ?? 0}`}
                sx={{ bgcolor: RENKLER[r].ana, color: RENKLER[r].yazi, fontWeight: 700 }}
              />
            ))}
          </Box>
          {siradaki ? (
            <Typography sx={{ mb: 3 }} color="text.secondary">
              Sıradaki: <b>{siradaki.protokol_no}</b> · {RENKLER[siradaki.renk].ad} ·{" "}
              {SIKAYETLER[siradaki.sikayet]} · {sureMetni(beklemeDk(siradaki.gelis_zamani, simdi, kayma))}{" "}
              bekliyor
            </Typography>
          ) : (
            <Typography sx={{ mb: 3 }} color="text.secondary">
              Muayene bekleyen hasta yok.
            </Typography>
          )}
          <Button
            variant="contained"
            size="large"
            startIcon={<CampaignIcon />}
            onClick={cagir}
            disabled={cagriliyor || !siradaki}
            sx={{ px: 5, py: 1.5, fontSize: 18 }}
          >
            Sıradaki hastayı çağır
          </Button>
        </Paper>
      )}

      <Snackbar
        open={Boolean(bildirim)}
        autoHideDuration={4000}
        onClose={() => setBildirim(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      >
        <Alert severity="success" variant="filled" onClose={() => setBildirim(null)}>
          {bildirim}
        </Alert>
      </Snackbar>
    </Box>
  );
}
