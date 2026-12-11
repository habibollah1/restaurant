import { createServer } from 'vite'
import { fileURLToPath } from 'node:url'

let server

export async function loadJsx(url) {
  if (!server) {
    server = await createServer({
      root: fileURLToPath(new URL('../..', import.meta.url)),
      server: { middlewareMode: true, hmr: false, watch: null, ws: false },
      appType: 'custom',
      logLevel: 'error',
    })
    process.on('beforeExit', () => {
      server.close()
    })
  }
  return server.ssrLoadModule(url)
}
