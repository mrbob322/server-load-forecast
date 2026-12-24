// Настройки Vite: в режиме разработки запросы /api идут через Nginx
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost" },
  },
});
