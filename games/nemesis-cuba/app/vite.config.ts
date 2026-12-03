import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Solo los hosts de preview indicados por variable de entorno; nunca comodines.
const allowedHosts = (process.env.PREVIEW_ALLOWED_HOSTS ?? "")
  .split(",")
  .map((host) => host.trim())
  .filter(Boolean);

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 3002,
    strictPort: true,
    allowedHosts,
  },
  preview: {
    host: "0.0.0.0",
    port: 3002,
    strictPort: true,
  },
});
