import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8003',
        changeOrigin: true,
      },
      '/admin/': {
        target: 'http://localhost:8003',
        changeOrigin: true,
      },
      '/auth': {
        target: 'http://localhost:8003',
        changeOrigin: true,
      },
      '/uploads': {
        target: 'http://localhost:8003',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://localhost:8003',
        ws: true,
      },
      '/notifications': {
        target: 'http://localhost:8003',
        changeOrigin: true,
      }
    }
  }
})
