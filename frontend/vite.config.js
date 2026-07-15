import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Dev convenience: the frontend talks to /api, Vite forwards to the backend.
      "/api": "http://localhost:8000",
    },
  },
});
