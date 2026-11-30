import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // in development, /api calls go to the FastAPI server (uvicorn src.app.api:app, port 8000)
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
