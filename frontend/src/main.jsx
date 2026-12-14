import { CssBaseline, ThemeProvider } from "@mui/material";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { OturumSaglayici } from "./oturum";
import { tema } from "./tema";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <ThemeProvider theme={tema}>
      <CssBaseline />
      <BrowserRouter>
        <OturumSaglayici>
          <App />
        </OturumSaglayici>
      </BrowserRouter>
    </ThemeProvider>
  </StrictMode>,
);
