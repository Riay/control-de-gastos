import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "prompt",
      includeAssets: ["icons/favicon.svg"],
      manifest: {
        name: "Mis Finanzas",
        short_name: "Finanzas",
        description: "Gastos, tarjetas de crédito y meta de ahorro.",
        lang: "es-MX",
        start_url: "/",
        display: "standalone",
        background_color: "#f6f7f9",
        theme_color: "#1240e0",
        icons: [
          { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "/icons/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        // La API nunca se cachea: los saldos deben ser siempre los del servidor.
        navigateFallbackDenylist: [/^\/api\//, /^\/admin\//, /^\/static\//],
        runtimeCaching: [],
      },
    }),
  ],
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000", "/admin": "http://localhost:8000", "/static": "http://localhost:8000" },
  },
});
