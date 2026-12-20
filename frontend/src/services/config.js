/**
 * Single source of truth for API base URL.
 * Override in Vite with VITE_API_BASE_URL (see .env.example).
 */
function resolveApiBaseUrl() {
  const configured = import.meta.env.VITE_API_BASE_URL
  if (configured !== undefined && String(configured).trim() !== '') {
    return String(configured).trim()
  }
  // Dev: same-origin requests go through Vite proxy (see vite.config.js).
  if (import.meta.env.DEV) {
    return ''
  }
  return 'http://localhost:8000'
}

export const API_BASE_URL = resolveApiBaseUrl().replace(/\/$/, '')

/** Matches backend SIMPLE_JWT.AUTH_HEADER_TYPES — never use Bearer. */
export const AUTH_HEADER_PREFIX = 'JWT'

/** Default request timeout for the API client. */
export const API_TIMEOUT_MS = 15000
