import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const __dirname = dirname(fileURLToPath(import.meta.url));

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const port = env.VITE_DEV_PORT ? parseInt(env.VITE_DEV_PORT, 10) : 5173;
  return {
    plugins: [react()],
    resolve: { alias: { "@": resolve(__dirname, "src") } },
    server: {
      port,
      proxy: {
        "/api": { target: "http://127.0.0.1:8000", changeOrigin: true },
      },
    },
  };
});
