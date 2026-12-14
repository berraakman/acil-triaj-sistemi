import { createTheme } from "@mui/material/styles";

export const tema = createTheme({
  palette: {
    primary: { main: "#0f2a44" },
    secondary: { main: "#1d6fa5" },
    error: { main: "#d32f2f" },
    warning: { main: "#f2b600", contrastText: "#3a2a00" },
    success: { main: "#2e7d32" },
    background: { default: "#f3f6fa", paper: "#ffffff" },
    text: { primary: "#1c2430", secondary: "#556070" },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
    h4: { fontWeight: 700, letterSpacing: "-0.3px" },
    h5: { fontWeight: 700 },
    h6: { fontWeight: 700 },
    button: { textTransform: "none", fontWeight: 600 },
  },
  components: {
    MuiPaper: { styleOverrides: { root: { backgroundImage: "none" } } },
    MuiCard: { defaultProps: { variant: "outlined" } },
    MuiTableCell: { styleOverrides: { head: { fontWeight: 700, color: "#0f2a44" } } },
  },
});
