import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  MenuItem,
  Paper,
  Snackbar,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import { useState } from "react";
import { api } from "../api";
import RenkEtiketi from "../components/RenkEtiketi";
import TriyajOnizleme from "../components/TriyajOnizleme";
import VitalForm, { BOS_BULGULAR } from "../components/VitalForm";
import { CINSIYET, RENKLER, SIKAYETLER } from "../sabitler";
import { beklemeDk, saat, sayiyaCevir, sureMetni, useSimdi, useYoklama } from "../yardimcilar";

const BOS_HASTA = { ad_soyad: "", yas: "", cinsiyet: "", sikayet: "", sikayet_aciklamasi: "" };

const bulgulariHazirla = (b) =>
  Object.fromEntries(Object.entries(b).map(([k, v]) => [k, k === "bilinc" ? v : sayiyaCevir(v)]));

// ---------------------------------------------------------------------------
// Yeni hasta kaydı + triyaj
// ---------------------------------------------------------------------------

function YeniHasta({ onKaydedildi }) {
  const [hasta, setHasta] = useState(BOS_HASTA);
  const [bulgular, setBulgular] = useState(BOS_BULGULAR);
  const [hatalar, setHatalar] = useState({});
  const [genelHata, setGenelHata] = useState(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  // Kayıt başarılı olup triyaj başarısız olursa, tekrar denemede yeni kayıt açılmaz.
  const [kayitliHasta, setKayitliHasta] = useState(null);

  const alan = (ad) => ({
    value: hasta[ad],
    onChange: (e) => setHasta({ ...hasta, [ad]: e.target.value }),
    error: Boolean(hatalar[ad]),
    disabled: Boolean(kayitliHasta) || gonderiliyor,
  });

  const temizle = () => {
    setHasta(BOS_HASTA);
    setBulgular(BOS_BULGULAR);
    setHatalar({});
    setGenelHata(null);
    setKayitliHasta(null);
  };

  const gonder = async (e) => {
    e.preventDefault();
    setGonderiliyor(true);
    setHatalar({});
    setGenelHata(null);
    try {
      let kayit = kayitliHasta;
      if (!kayit) {
        // Önce bulguları doğrula; hatalıysa kayıt hiç açılmaz (yarım kalmış kayıt oluşmaz).
        await api.onizleme({
          yas: sayiyaCevir(hasta.yas),
          sikayet: hasta.sikayet,
          bulgular: bulgulariHazirla(bulgular),
        });
        kayit = await api.hastaKaydet({
          ad_soyad: hasta.ad_soyad,
          yas: sayiyaCevir(hasta.yas),
          cinsiyet: hasta.cinsiyet,
          sikayet: hasta.sikayet,
          sikayet_aciklamasi: hasta.sikayet_aciklamasi || null,
        });
        setKayitliHasta(kayit);
      }
      const sonuc = await api.triyaj(kayit.id, bulgulariHazirla(bulgular));
      onKaydedildi(`${sonuc.protokol_no} kaydedildi — ${RENKLER[sonuc.renk].ad}`);
      temizle();
    } catch (err) {
      setHatalar(err.alanHatalari ?? {});
      setGenelHata(err.message);
    } finally {
      setGonderiliyor(false);
    }
  };

  return (
    <Box component="form" onSubmit={gonder} noValidate>
      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", lg: "3fr 2fr" }, gap: 3 }}>
        <Box sx={{ display: "grid", gap: 3 }}>
          <Paper variant="outlined" sx={{ p: 2.5 }}>
            <Typography variant="h6" component="h2" gutterBottom>
              1. Hasta bilgileri
            </Typography>
            {kayitliHasta && (
              <Alert severity="info" sx={{ mb: 2 }}>
                {kayitliHasta.protokol_no} kaydı açıldı; triyajı tamamlamak için bulguları düzeltip yeniden
                kaydedin.
              </Alert>
            )}
            <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "2fr 1fr 1fr" }, gap: 2 }}>
              <TextField label="Ad soyad" required autoFocus helperText={hatalar.ad_soyad || " "} {...alan("ad_soyad")} />
              <TextField
                label="Yaş"
                required
                helperText={hatalar.yas || "0–120"}
                slotProps={{ htmlInput: { inputMode: "numeric" } }}
                {...alan("yas")}
              />
              <TextField select label="Cinsiyet" required helperText={hatalar.cinsiyet || " "} {...alan("cinsiyet")}>
                {Object.entries(CINSIYET).map(([k, v]) => (
                  <MenuItem key={k} value={k}>
                    {v}
                  </MenuItem>
                ))}
              </TextField>
            </Box>
            <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "1fr 2fr" }, gap: 2, mt: 1 }}>
              <TextField select label="Şikâyet" required helperText={hatalar.sikayet || " "} {...alan("sikayet")}>
                {Object.entries(SIKAYETLER).map(([k, v]) => (
                  <MenuItem key={k} value={k}>
                    {v}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Açıklama (isteğe bağlı)"
                helperText={hatalar.sikayet_aciklamasi || "En fazla 500 karakter"}
                {...alan("sikayet_aciklamasi")}
              />
            </Box>
          </Paper>

          <Paper variant="outlined" sx={{ p: 2.5 }}>
            <Typography variant="h6" component="h2" gutterBottom>
              2. Vital bulgular
            </Typography>
            <VitalForm deger={bulgular} onChange={setBulgular} hatalar={hatalar} devreDisi={gonderiliyor} />
          </Paper>
        </Box>

        <Box sx={{ display: "grid", gap: 2, alignContent: "start", position: { lg: "sticky" }, top: { lg: 88 } }}>
          <TriyajOnizleme yas={hasta.yas} sikayet={hasta.sikayet} bulgular={bulgular} />
          {genelHata && (
            <Alert severity="error" role="alert">
              {genelHata}
            </Alert>
          )}
          <Button type="submit" variant="contained" size="large" disabled={gonderiliyor}>
            {gonderiliyor ? "Kaydediliyor…" : kayitliHasta ? "Triyajı kaydet" : "Kaydet ve triyaj et"}
          </Button>
          <Button onClick={temizle} disabled={gonderiliyor}>
            Formu temizle
          </Button>
          <Typography variant="caption" color="text.secondary">
            Kurallar ders projesi için sadeleştirilmiştir; gerçek klinik karar için kullanılamaz.
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}

// ---------------------------------------------------------------------------
// Bekleyen hastalar: triyaj / yeniden triyaj / ayrıldı
// ---------------------------------------------------------------------------

function TriyajDialog({ hasta, onKapat, onTamam }) {
  const ilk = hasta?.son_bulgular
    ? Object.fromEntries(Object.keys(BOS_BULGULAR).map((k) => [k, String(hasta.son_bulgular[k]).replace(".", ",")]))
    : BOS_BULGULAR;
  const [bulgular, setBulgular] = useState(ilk);
  const [hatalar, setHatalar] = useState({});
  const [hata, setHata] = useState(null);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const yeniden = hasta?.durum === "muayene_bekliyor";

  const kaydet = async () => {
    setGonderiliyor(true);
    setHatalar({});
    setHata(null);
    try {
      const fn = yeniden ? api.yenidenTriyaj : api.triyaj;
      const s = await fn(hasta.id, bulgulariHazirla(bulgular));
      onTamam(`${s.protokol_no} ${yeniden ? "yeniden değerlendirildi" : "triyaj edildi"} — ${RENKLER[s.renk].ad}`);
    } catch (e) {
      setHatalar(e.alanHatalari ?? {});
      setHata(e.message);
    } finally {
      setGonderiliyor(false);
    }
  };

  return (
    <Dialog open onClose={onKapat} maxWidth="md" fullWidth>
      <DialogTitle>
        {yeniden ? "Yeniden triyaj" : "Triyaj"} — {hasta.protokol_no} ({hasta.yas} yaş, {SIKAYETLER[hasta.sikayet]})
      </DialogTitle>
      <DialogContent>
        <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "3fr 2fr" }, gap: 2, pt: 1 }}>
          <VitalForm deger={bulgular} onChange={setBulgular} hatalar={hatalar} devreDisi={gonderiliyor} otomatikOdak />
          <TriyajOnizleme yas={hasta.yas} sikayet={hasta.sikayet} bulgular={bulgular} />
        </Box>
        {hata && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {hata}
          </Alert>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onKapat}>Vazgeç</Button>
        <Button variant="contained" onClick={kaydet} disabled={gonderiliyor}>
          Kaydet
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function Bekleyenler({ onBildirim }) {
  const [veri, setVeri] = useState(null);
  const [kayma, setKayma] = useState(0);
  const [triyajHasta, setTriyajHasta] = useState(null);
  const [ayrilanHasta, setAyrilanHasta] = useState(null);
  const [hata, setHata] = useState(null);
  const [baglantiHatasi, setBaglantiHatasi] = useState(null);
  const [ayriliyor, setAyriliyor] = useState(false);
  const simdi = useSimdi(15000);

  const yukle = async () => {
    try {
      const v = await api.sira();
      setKayma(new Date(v.sunucu_zamani).getTime() - Date.now());
      setVeri(v);
      setBaglantiHatasi(null);
    } catch (e) {
      setBaglantiHatasi(e.message);
    }
  };
  useYoklama(yukle, 10000);

  const ayrildiOnayla = async () => {
    if (ayriliyor) return;
    setAyriliyor(true);
    try {
      const s = await api.ayrildi(ayrilanHasta.id);
      onBildirim(`${s.protokol_no} muayene olmadan ayrıldı olarak işaretlendi`);
    } catch (e) {
      setHata(e.message);
    }
    setAyriliyor(false);
    setAyrilanHasta(null);
    yukle();
  };

  const satirlar = [...(veri?.triyaj_bekleyenler ?? []), ...(veri?.bekleyenler ?? [])];

  return (
    <>
      {baglantiHatasi && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          Liste güncellenemedi: {baglantiHatasi}
        </Alert>
      )}
      {hata && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setHata(null)}>
          {hata}
        </Alert>
      )}
      <TableContainer component={Paper} variant="outlined">
        <Table size="small" aria-label="Bekleyen hastalar">
          <TableHead>
            <TableRow>
              <TableCell>Sıra</TableCell>
              <TableCell>Protokol</TableCell>
              <TableCell>Hasta</TableCell>
              <TableCell>Şikâyet</TableCell>
              <TableCell>Renk</TableCell>
              <TableCell>Geliş</TableCell>
              <TableCell>Bekleme</TableCell>
              <TableCell align="right">İşlemler</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {satirlar.length === 0 && (
              <TableRow>
                <TableCell colSpan={8} sx={{ color: "text.secondary", py: 4, textAlign: "center" }}>
                  Bekleyen hasta yok.
                </TableCell>
              </TableRow>
            )}
            {satirlar.map((h) => {
              const dk = beklemeDk(h.gelis_zamani, simdi, kayma);
              const asildi = h.renk && dk > RENKLER[h.renk].azamiDk;
              const sira = veri.bekleyenler.findIndex((b) => b.id === h.id);
              return (
                <TableRow key={h.id} hover>
                  <TableCell>{sira >= 0 ? sira + 1 : "—"}</TableCell>
                  <TableCell>{h.protokol_no}</TableCell>
                  <TableCell>
                    {h.ad_soyad} · {h.yas} · {CINSIYET[h.cinsiyet]}
                  </TableCell>
                  <TableCell>{SIKAYETLER[h.sikayet]}</TableCell>
                  <TableCell>
                    <RenkEtiketi renk={h.renk} />
                  </TableCell>
                  <TableCell>{saat(h.gelis_zamani)}</TableCell>
                  <TableCell sx={{ color: asildi ? "error.main" : undefined, fontWeight: asildi ? 700 : undefined }}>
                    {sureMetni(dk)}
                    {asildi ? " ⚠" : ""}
                  </TableCell>
                  <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                    <Button size="small" onClick={() => setTriyajHasta(h)}>
                      {h.durum === "kayit_edildi" ? "Triyaj yap" : "Yeniden triyaj"}
                    </Button>
                    {h.durum === "muayene_bekliyor" && (
                      <Button size="small" color="inherit" onClick={() => setAyrilanHasta(h)}>
                        Ayrıldı
                      </Button>
                    )}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>

      {triyajHasta && (
        <TriyajDialog
          key={triyajHasta.id}
          hasta={triyajHasta}
          onKapat={() => setTriyajHasta(null)}
          onTamam={(m) => {
            setTriyajHasta(null);
            onBildirim(m);
            yukle();
          }}
        />
      )}

      <Dialog open={Boolean(ayrilanHasta)} onClose={() => setAyrilanHasta(null)}>
        <DialogTitle>Muayene olmadan ayrıldı mı?</DialogTitle>
        <DialogContent>
          <DialogContentText>
            {ayrilanHasta?.protokol_no} sıradan çıkarılacak. Bu işlem geri alınamaz.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAyrilanHasta(null)}>Vazgeç</Button>
          <Button color="error" variant="contained" onClick={ayrildiOnayla} disabled={ayriliyor}>
            Evet, ayrıldı
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

export default function Hemsire() {
  const [sekme, setSekme] = useState(0);
  const [bildirim, setBildirim] = useState(null);
  return (
    <Box sx={{ p: { xs: 2, md: 3 } }}>
      <Typography variant="h5" component="h1" gutterBottom>
        Triyaj
      </Typography>
      <Tabs value={sekme} onChange={(_, v) => setSekme(v)} sx={{ mb: 2 }} aria-label="Triyaj sekmeleri">
        <Tab label="Yeni hasta" />
        <Tab label="Bekleyenler" />
      </Tabs>
      {sekme === 0 ? <YeniHasta onKaydedildi={setBildirim} /> : <Bekleyenler onBildirim={setBildirim} />}
      <Snackbar
        open={Boolean(bildirim)}
        autoHideDuration={5000}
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
