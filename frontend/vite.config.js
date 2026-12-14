import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Geliştirme sırasında /api istekleri FastAPI'ye (8000) yönlendirilir.
export default defineConfig({
  plugins: [react()],
  build: { chunkSizeWarningLimit: 1000 },
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000", "/kilavuz": "http://localhost:8000" },
  },
});
