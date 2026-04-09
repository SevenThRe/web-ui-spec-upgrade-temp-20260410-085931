import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  base: '/static/portal-ui/',
  plugins: [tailwindcss(), react()],
  build: {
    emptyOutDir: true,
    outDir: '../scripts/static/portal-ui',
  },
})
