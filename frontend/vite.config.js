import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true, // Needed for docker container mapping
    watch: {
      usePolling: true, // Needed for windows file changes inside Docker
    },
  },
})
