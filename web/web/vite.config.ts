import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// In development, calls to /api go to the Django server, so the browser sees one address
// and no CORS setup is needed. In production set VITE_API_URL to the API's address.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8000" } },
  test: { environment: "node" },
});
