import { Box, MenuItem, TextField } from "@mui/material";
import { BILINC, VITAL_ALANLAR } from "../sabitler";

export const BOS_BULGULAR = { saturasyon: "", nabiz: "", solunum: "", sistolik: "", ates: "", bilinc: "uyanik" };

/** Vital bulgu alanları. Hata mesajları backend'den gelir (G-21). */
export default function VitalForm({ deger, onChange, hatalar = {}, devreDisi = false, otomatikOdak = false }) {
  const degistir = (ad) => (e) => onChange({ ...deger, [ad]: e.target.value });
  return (
    <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(3, 1fr)" }, gap: 2 }}>
      {VITAL_ALANLAR.map((a, i) => (
        <TextField
          key={a.ad}
          label={`${a.etiket} (${a.birim})`}
          value={deger[a.ad]}
          onChange={degistir(a.ad)}
          error={Boolean(hatalar[a.ad])}
          helperText={hatalar[a.ad] || `${String(a.min).replace(".", ",")}–${String(a.max).replace(".", ",")}`}
          disabled={devreDisi}
          required
          autoFocus={otomatikOdak && i === 0}
          slotProps={{
            htmlInput: {
              inputMode: a.adim < 1 ? "decimal" : "numeric",
              name: a.ad,
            },
          }}
        />
      ))}
      <TextField
        select
        label="Bilinç"
        value={deger.bilinc}
        onChange={degistir("bilinc")}
        error={Boolean(hatalar.bilinc)}
        helperText={hatalar.bilinc || " "}
        disabled={devreDisi}
        required
        slotProps={{ htmlInput: { name: "bilinc" } }}
      >
        {Object.entries(BILINC).map(([k, v]) => (
          <MenuItem key={k} value={k}>
            {v}
          </MenuItem>
        ))}
      </TextField>
    </Box>
  );
}
