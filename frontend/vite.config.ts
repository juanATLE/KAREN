import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Por defecto Vite escucha solo en IPv6 (::1). En Windows, "localhost"
    // a veces resuelve a 127.0.0.1 primero y la conexion falla/demora.
    host: "127.0.0.1",
  },
})
