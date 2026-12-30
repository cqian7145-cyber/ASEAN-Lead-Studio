import { defineConfig } from "vite";
export default defineConfig({
  server: {
    proxy: Object.fromEntries(
      ["/api", "/health", "/q/", "/t/"].map((p) => [
        p,
        "http://127.0.0.1:8000",
      ]),
    ),
  },
});
