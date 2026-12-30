import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  // Relative URLs so the build works under a GitHub Pages project path.
  base: "./",
  plugins: [react()],
  server: {
    // `heckle serve` checks Host and Origin, so they are passed through unchanged.
    proxy: { "/api": "http://127.0.0.1:8765" },
  },
});
