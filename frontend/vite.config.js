import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
const API_PROXY_TARGET = 'http://localhost:8000'

function bypassSpaNavigation(req) {
  if (req.headers.accept?.includes('text/html')) {
    return '/index.html'
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/categories': {
        target: API_PROXY_TARGET,
        bypass: bypassSpaNavigation,
      },
      // Browser reloads of /foods/:id and /orders must serve the SPA,
      // while JSON API calls still proxy to Django.
      '/foods': {
        target: API_PROXY_TARGET,
        bypass: bypassSpaNavigation,
      },
      '/orders': {
        target: API_PROXY_TARGET,
        bypass: bypassSpaNavigation,
      },
      '/auth': API_PROXY_TARGET,
      '/payments': API_PROXY_TARGET,
      '/coupons': API_PROXY_TARGET,
      '/customers': API_PROXY_TARGET,
      '/carts': API_PROXY_TARGET,
    },
  },
})
