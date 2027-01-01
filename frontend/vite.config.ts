import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  // Vite 8 only aims at newer browsers. Keep the older phones that worked before.
  build: { target: ["es2020", "chrome87", "edge88", "firefox78", "safari14"] },
  // The same as vercel.json does online. "vite preview" uses it too.
  server: { proxy: { "/api": "http://localhost:8000" } },
  resolve: {
    alias: { "@": path.resolve(import.meta.dirname, "./src") },
  },
});
