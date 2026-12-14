import PersonAddIcon from "@mui/icons-material/PersonAdd";
import WarningIcon from "@mui/icons-material/Warning";
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  MenuItem,
  Paper,
  Snackbar,
  Switch,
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
import { useCallback, useState } from "react";
import { api } from "../api";
import { useOturum } from "../oturum";
import { DURUM, ISLEMLER, RENKLER, RENK_SIRASI, ROLLER } from "../sabitler";
import { sayiyaCevir, tarihSaat, useYoklama } from "../yardimcilar";

function Olcum({ baslik, deger, alt, renk }) {
  return (
    <Paper variant="outlined" sx={{ p: 2, borderTop: renk ? `4px solid ${renk}` : undefined }}>
      <Typography variant="caption" color="text.secondary">
        {baslik}
      </Typography>
      <Typography variant="h4" sx={{ fontVariantNumeric: "tabular-nums" }}>
        {deger}
      </Typography>
      {alt && (
        <Typography variant="body2" color="text.secondary">
          {alt}
        </Typography>
      )}
    </Paper>
  );
}

function Ozet({ ist }) {
  if (!ist) return null;
  const toplamRenk = RENK_SIRASI.reduce((t, r) => t + ist.renk_dagilimi[r], 0) || 1;
  return (
    <Box sx={{ display: "grid", gap: 2 }}>
      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(4, 1fr)" }, gap: 2 }}>
        <Olcum baslik="Toplam hasta" deger={ist.toplam_hasta.toLocaleString("tr-TR")} alt={`Bugün: ${ist.bugun_gelen}`} />
        <Olcum
          baslik="Şu an bekleyen"
          deger={ist.durum_dagilimi.muayene_bekliyor + ist.durum_dagilimi.kayit_edildi}
          alt={`Muayenede: ${ist.durum_dagilimi.muayenede}`}
        />
        <Olcum
          baslik="Süre aşımı"
          deger={ist.sure_asimi.gec_cagrilan + ist.sure_asimi.su_an_bekleyen + ist.sure_asimi.ayrilan}
          alt={`Geç çağrılan ${ist.sure_asimi.gec_cagrilan} · şu an ${ist.sure_asimi.su_an_bekleyen} · ayrılan ${ist.sure_asimi.ayrilan}`}
          renk="#d32f2f"
        />
        <Olcum
          baslik="E-posta uyarıları"
          deger={ist.bildirimler.gonderildi}
          alt={`Gönderilemeyen: ${ist.bildirimler.gonderilemedi}`}
        />
      </Box>

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" }, gap: 2 }}>
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 700, mb: 1.5 }}>
            Renk dağılımı
          </Typography>
          {RENK_SIRASI.map((r) => {
            const oran = (ist.renk_dagilimi[r] / toplamRenk) * 100;
            return (
              <Box key={r} sx={{ mb: 1.5 }}>
                <Box sx={{ display: "flex", justifyContent: "space-between" }}>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    {RENKLER[r].harf} · {RENKLER[r].ad}
                  </Typography>
                  <Typography variant="body2" sx={{ fontVariantNumeric: "tabular-nums" }}>
                    {ist.renk_dagilimi[r].toLocaleString("tr-TR")} (%{oran.toFixed(1).replace(".", ",")})
                  </Typography>
                </Box>
                <Box sx={{ height: 10, bgcolor: "#e9eef4", borderRadius: 5, overflow: "hidden" }}>
                  <Box sx={{ width: `${oran}%`, height: "100%", bgcolor: RENKLER[r].ana }} />
                </Box>
              </Box>
            );
          })}
        </Paper>
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" component="h2" sx={{ fontWeight: 700, mb: 1.5 }}>
            Ortalama bekleme (çağrılana kadar)
          </Typography>
          {RENK_SIRASI.map((r) => (
            <Box key={r} sx={{ display: "flex", justifyContent: "space-between", py: 0.75, borderBottom: "1px solid #eef1f5" }}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                {RENKLER[r].ad} <span style={{ color: "#6b7785" }}>(hedef ≤ {RENKLER[r].azamiDk} dk)</span>
              </Typography>
              <Typography variant="body2" sx={{ fontVariantNumeric: "tabular-nums" }}>
                {ist.ortalama_bekleme_dk[r] == null
                  ? "—"
                  : `${String(ist.ortalama_bekleme_dk[r]).replace(".", ",")} dk`}
              </Typography>
            </Box>
          ))}
          <Typography variant="subtitle2" sx={{ mt: 2, mb: 0.5 }}>
            Durumlar
          </Typography>
          <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.75 }}>
            {Object.entries(ist.durum_dagilimi).map(([d, n]) => (
              <Chip key={d} size="small" label={`${DURUM[d]}: ${n.toLocaleString("tr-TR")}`} />
            ))}
          </Box>
        </Paper>
      </Box>
    </Box>
  );
}

const BOS_KULLANICI = { kullanici_adi: "", ad_soyad: "", rol: "hemsire", sifre: "", eposta: "" };

function Kullanicilar({ onBildirim }) {
  const { kullanici: ben } = useOturum();
  const [liste, setListe] = useState([]);
  const [acik, setAcik] = useState(false);
  const [form, setForm] = useState(BOS_KULLANICI);
  const [hatalar, setHatalar] = useState({});
  const [hata, setHata] = useState(null);

  const yukle = useCallback(() => api.kullanicilar().then(setListe).catch((e) => setHata(e.message)), []);
  useYoklama(yukle, 30000);

  const [ekleniyor, setEkleniyor] = useState(false);
  const ekle = async () => {
    if (ekleniyor) return;
    setEkleniyor(true);
    setHatalar({});
    setHata(null);
    try {
      const k = await api.kullaniciEkle({ ...form, eposta: form.eposta || null });
      onBildirim(`${k.kullanici_adi} eklendi`);
      setAcik(false);
      setForm(BOS_KULLANICI);
      yukle();
    } catch (e) {
      setHatalar(e.alanHatalari ?? {});
      setHata(e.message);
    } finally {
      setEkleniyor(false);
    }
  };

  const aktiflik = async (k) => {
    try {
      await api.kullaniciAktiflik(k.id, !k.aktif);
      onBildirim(`${k.kullanici_adi} ${k.aktif ? "pasifleştirildi" : "aktifleştirildi"}`);
      yukle();
    } catch (e) {
      setHata(e.message);
    }
  };

  const alan = (ad) => ({
    value: form[ad],
    onChange: (e) => setForm({ ...form, [ad]: e.target.value }),
    error: Boolean(hatalar[ad]),
    helperText: hatalar[ad] || " ",
    fullWidth: true,
  });

  return (
    <>
      {hata && !acik && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setHata(null)}>
          {hata}
        </Alert>
      )}
      <Box sx={{ display: "flex", justifyContent: "flex-end", mb: 1 }}>
        <Button variant="contained" startIcon={<PersonAddIcon />} onClick={() => { setAcik(true); setHata(null); setHatalar({}); }}>
          Kullanıcı ekle
        </Button>
      </Box>
      <TableContainer component={Paper} variant="outlined">
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Kullanıcı adı</TableCell>
              <TableCell>Ad soyad</TableCell>
              <TableCell>Rol</TableCell>
              <TableCell>E-posta</TableCell>
              <TableCell>Aktif</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {liste.map((k) => (
              <TableRow key={k.id} hover>
                <TableCell>{k.kullanici_adi}</TableCell>
                <TableCell>{k.ad_soyad}</TableCell>
                <TableCell>{ROLLER[k.rol]}</TableCell>
                <TableCell>{k.eposta ?? "—"}</TableCell>
                <TableCell>
                  <Switch
                    checked={k.aktif}
                    onChange={() => aktiflik(k)}
                    disabled={k.id === ben?.id}
                    slotProps={{ input: { "aria-label": `${k.kullanici_adi} aktif` } }}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={acik} onClose={() => setAcik(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Yeni kullanıcı</DialogTitle>
        <DialogContent>
          <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" }, gap: 1.5, pt: 1 }}>
            <TextField label="Kullanıcı adı" required {...alan("kullanici_adi")} helperText={hatalar.kullanici_adi || "küçük harf, rakam, . _"} />
            <TextField label="Ad soyad" required {...alan("ad_soyad")} />
            <TextField select label="Rol" required {...alan("rol")}>
              {Object.entries(ROLLER).map(([k, v]) => (
                <MenuItem key={k} value={k}>
                  {v}
                </MenuItem>
              ))}
            </TextField>
            <TextField label="Şifre" type="password" required {...alan("sifre")} helperText={hatalar.sifre || "En az 8 karakter, harf ve rakam"} />
            <TextField label="E-posta (isteğe bağlı)" {...alan("eposta")} sx={{ gridColumn: "1 / -1" }} />
          </Box>
          {hata && <Alert severity="error">{hata}</Alert>}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAcik(false)}>Vazgeç</Button>
          <Button variant="contained" onClick={ekle} disabled={ekleniyor}>
            Ekle
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

function IslemGecmisi() {
  const [liste, setListe] = useState([]);
  const [hata, setHata] = useState(null);
  useYoklama(
    () =>
      api
        .islemGecmisi(200)
        .then((l) => {
          setListe(l);
          setHata(null);
        })
        .catch((e) => setHata(e.message)),
    10000,
  );
  return (
    <>
    {hata && <Alert severity="warning" sx={{ mb: 2 }}>İşlem geçmişi yüklenemedi: {hata}</Alert>}
    <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 560 }}>
      <Table size="small" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell>Zaman</TableCell>
            <TableCell>Kullanıcı</TableCell>
            <TableCell>İşlem</TableCell>
            <TableCell>Hasta</TableCell>
            <TableCell>Ayrıntı</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {liste.map((k) => (
            <TableRow key={k.id} hover>
              <TableCell sx={{ whiteSpace: "nowrap" }}>{tarihSaat(k.zaman)}</TableCell>
              <TableCell>{k.kullanici_adi}</TableCell>
              <TableCell>{ISLEMLER[k.islem] ?? k.islem}</TableCell>
              <TableCell>{k.protokol_no ?? "—"}</TableCell>
              <TableCell>{k.ayrinti ?? ""}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
    </>
  );
}

function Bildirimler() {
  const [liste, setListe] = useState([]);
  const [hata, setHata] = useState(null);
  useYoklama(
    () =>
      api
        .bildirimler(100)
        .then((l) => {
          setListe(l);
          setHata(null);
        })
        .catch((e) => setHata(e.message)),
    10000,
  );
  return (
    <>
    {hata && <Alert severity="warning" sx={{ mb: 2 }}>E-posta uyarıları yüklenemedi: {hata}</Alert>}
    <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 560 }}>
      <Table size="small" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell>Zaman</TableCell>
            <TableCell>Konu</TableCell>
            <TableCell>Alıcı</TableCell>
            <TableCell>Durum</TableCell>
            <TableCell>Hata nedeni</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {liste.length === 0 && (
            <TableRow>
              <TableCell colSpan={5} sx={{ color: "text.secondary", textAlign: "center", py: 3 }}>
                Henüz süre aşımı uyarısı yok.
              </TableCell>
            </TableRow>
          )}
          {liste.map((b) => (
            <TableRow key={b.id} hover>
              <TableCell sx={{ whiteSpace: "nowrap" }}>{tarihSaat(b.zaman)}</TableCell>
              <TableCell>{b.konu}</TableCell>
              <TableCell>{b.alici}</TableCell>
              <TableCell>
                {b.durum === "gonderildi" ? (
                  <Chip size="small" color="success" label="Gönderildi" />
                ) : (
                  <Chip size="small" color="error" label="Gönderilemedi" />
                )}
              </TableCell>
              <TableCell sx={{ color: "text.secondary", fontSize: 13, wordBreak: "break-word" }}>{b.hata ?? "—"}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
    </>
  );
}

export default function Yonetici() {
  const [sekme, setSekme] = useState(0);
  const [ist, setIst] = useState(null);
  const [bildirim, setBildirim] = useState(null);
  const [kazaAcik, setKazaAcik] = useState(false);
  const [kazaAdet, setKazaAdet] = useState("30");
  const [kazaHata, setKazaHata] = useState(null);

  const [istHata, setIstHata] = useState(null);
  const [kazaAdetHatasi, setKazaAdetHatasi] = useState(null);
  const [kazaBasliyor, setKazaBasliyor] = useState(false);
  const istYukle = useCallback(
    () =>
      api
        .istatistikler()
        .then((v) => {
          setIst(v);
          setIstHata(null);
        })
        .catch((e) => setIstHata(e.message)),
    [],
  );
  useYoklama(istYukle, 10000);

  const topluKaza = async () => {
    if (kazaBasliyor) return;
    setKazaBasliyor(true);
    setKazaHata(null);
    setKazaAdetHatasi(null);
    try {
      const s = await api.topluKaza(sayiyaCevir(kazaAdet));
      setKazaAcik(false);
      setBildirim(`${s.eklenen} sentetik hasta acile eklendi. Panoya bakın.`);
      istYukle();
    } catch (e) {
      setKazaHata(e.message);
      setKazaAdetHatasi(e.alanHatalari?.adet ?? null);
    } finally {
      setKazaBasliyor(false);
    }
  };

  return (
    <Box sx={{ p: { xs: 2, md: 3 } }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 2, mb: 2, flexWrap: "wrap" }}>
        <Typography variant="h5" component="h1" sx={{ flexGrow: 1 }}>
          Yönetim
        </Typography>
        <Button variant="outlined" color="error" startIcon={<WarningIcon />} onClick={() => { setKazaAcik(true); setKazaHata(null); setKazaAdetHatasi(null); }}>
          Toplu kaza simülasyonu
        </Button>
      </Box>
      <Tabs value={sekme} onChange={(_, v) => setSekme(v)} sx={{ mb: 2 }} variant="scrollable" allowScrollButtonsMobile>
        <Tab label="Özet" />
        <Tab label="Kullanıcılar" />
        <Tab label="İşlem geçmişi" />
        <Tab label="E-posta uyarıları" />
      </Tabs>
      {istHata && sekme === 0 && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          İstatistikler yüklenemedi: {istHata}
        </Alert>
      )}
      {sekme === 0 && <Ozet ist={ist} />}
      {sekme === 1 && <Kullanicilar onBildirim={setBildirim} />}
      {sekme === 2 && <IslemGecmisi />}
      {sekme === 3 && <Bildirimler />}

      <Dialog open={kazaAcik} onClose={() => setKazaAcik(false)}>
        <DialogTitle>Toplu kaza simülasyonu</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            Belirtilen sayıda <b>sentetik</b> hasta aynı anda triyaj edilmiş olarak sıraya eklenir. Ani yük
            senaryosunu göstermek içindir.
          </DialogContentText>
          <TextField
            label="Hasta sayısı"
            value={kazaAdet}
            onChange={(e) => setKazaAdet(e.target.value)}
            error={Boolean(kazaAdetHatasi)}
            helperText={kazaAdetHatasi || "1–50"}
            slotProps={{ htmlInput: { inputMode: "numeric" } }}
          />
          {kazaHata && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {kazaHata}
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setKazaAcik(false)}>Vazgeç</Button>
          <Button variant="contained" color="error" onClick={topluKaza} disabled={kazaBasliyor}>
            Başlat
          </Button>
        </DialogActions>
      </Dialog>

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
