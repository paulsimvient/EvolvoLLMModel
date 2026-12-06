import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { execSync } from "node:child_process";

function gitSha(): string {
  try {
    return execSync("git rev-parse --short HEAD", { encoding: "utf8" }).trim();
  } catch {
    return "nogit";
  }
}

const buildId = `${gitSha()}-${Date.now().toString(36)}`;
const buildTime = new Date().toISOString();

export default defineConfig({
  plugins: [react()],
  define: {
    __EVO_BUILD_ID__: JSON.stringify(buildId),
    __EVO_BUILD_TIME__: JSON.stringify(buildTime),
  },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8765",
    },
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
