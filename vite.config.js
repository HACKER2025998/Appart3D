import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// API_TARGET permet de viser une API locale hors Docker : API_TARGET=http://localhost:8000 npm run dev
const target = process.env.API_TARGET || 'http://api:8000'

export default defineConfig({
  // les images de public/ gardent leur adresse telle quelle
  plugins: [vue({ template: { transformAssetUrls: false } })],
  server: { host: '0.0.0.0', proxy: { '/api': target, '/media': target } },
  build: { chunkSizeWarningLimit: 900 },
})
