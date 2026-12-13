import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true, // password reset links point at this port (APP_URL)
    proxy: { '/api': process.env.BACKEND_URL || 'http://127.0.0.1:5000' },
  },
})
