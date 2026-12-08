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
        background_color: "#f4efe8",
        theme_color: "#231c18",
        icons: [
          { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "/icons/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        // La API nunca se cachea: los saldos deben ser siempre los del servidor.
        // Las páginas van primero a la red: así, si Cloudflare Access pide volver a entrar (PIN),
        // la redirección llega al navegador. Sin red, se usa la última copia.
        navigateFallback: null,
        // index.html fuera del precache: si no, el service worker respondería "/" sin pasar por la red.
        globIgnores: ["**/index.html"],
        runtimeCaching: [
          {
            urlPattern: ({ request, url }) =>
              request.mode === "navigate" && !/^\/(api|admin|static)\//.test(url.pathname),
            handler: "NetworkFirst",
            options: {
              cacheName: "paginas",
              networkTimeoutSeconds: 4,
              cacheableResponse: { statuses: [200] },
            },
          },
        ],
      },
    }),
  ],
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000", "/admin": "http://localhost:8000", "/static": "http://localhost:8000" },
  },
});
