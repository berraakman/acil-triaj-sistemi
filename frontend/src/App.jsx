import { Box, Button, Typography } from "@mui/material";
import { Link, Navigate, Outlet, Route, Routes } from "react-router-dom";
import UstBar from "./components/UstBar";
import { rolAnaSayfasi, useOturum } from "./oturum";
import Doktor from "./pages/Doktor";
import Giris from "./pages/Giris";
import Hemsire from "./pages/Hemsire";
import Pano from "./pages/Pano";
import Yonetici from "./pages/Yonetici";

/** Giriş yapılmamışsa giriş sayfasına; rol uymuyorsa kendi ana sayfasına yönlendirir. */
function Korumali({ roller }) {
  const { kullanici } = useOturum();
  if (!kullanici) return <Navigate to="/giris" replace />;
  if (roller && !roller.includes(kullanici.rol)) return <Navigate to={rolAnaSayfasi(kullanici.rol)} replace />;
  return (
    <>
      <UstBar />
      <Box component="main">
        <Outlet />
      </Box>
    </>
  );
}

function Bulunamadi() {
  return (
    <Box sx={{ p: 6, textAlign: "center" }}>
      <Typography variant="h4" gutterBottom>
        Sayfa bulunamadı
      </Typography>
      <Button component={Link} to="/" variant="contained">
        Ana sayfaya dön
      </Button>
    </Box>
  );
}

function AnaYonlendirme() {
  const { kullanici } = useOturum();
  return <Navigate to={kullanici ? rolAnaSayfasi(kullanici.rol) : "/giris"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/giris" element={<Giris />} />
      <Route path="/" element={<AnaYonlendirme />} />
      <Route element={<Korumali />}>
        <Route path="/pano" element={<Pano />} />
      </Route>
      <Route element={<Korumali roller={["hemsire"]} />}>
        <Route path="/hemsire" element={<Hemsire />} />
      </Route>
      <Route element={<Korumali roller={["doktor"]} />}>
        <Route path="/doktor" element={<Doktor />} />
      </Route>
      <Route element={<Korumali roller={["yonetici"]} />}>
        <Route path="/yonetici" element={<Yonetici />} />
      </Route>
      <Route path="*" element={<Bulunamadi />} />
    </Routes>
  );
}
