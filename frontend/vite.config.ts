import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Frontend runs on its own dev server (http://localhost:5173) in its own
// terminal. API calls use relative paths (/health, /predict, ...) and this
// proxy forwards them to the FastAPI backend (http://localhost:8000), so
// no CORS or URL config is needed in dev.
// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/health': 'http://localhost:8000',
      '/predict': 'http://localhost:8000',
      '/predictions': 'http://localhost:8000',
    },
  },
})
