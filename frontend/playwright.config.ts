import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: {
    baseURL: process.env.STUDIO_URL || "http://127.0.0.1:8078",
    viewport: { width: 1440, height: 960 },
  },
  timeout: 45000,
});
