/**
 * Single source of truth for API base URL.
 * Override in Vite with VITE_API_BASE_URL (see .env.example).
 *
 * An empty value means same-origin requests:
 * - development: Vite proxy
 * - production: reverse proxy on the same host as the SPA
 *
 * Production must not fall back to localhost.
 */
function resolveApiBaseUrl() {
  const configured = import.meta.env.VITE_API_BASE_URL
  if (configured !== undefined && String(configured).trim() !== '') {
    return String(configured).trim()
  }
  return ''
}

export const API_BASE_URL = resolveApiBaseUrl().replace(/\/$/, '')

/** Matches backend SIMPLE_JWT.AUTH_HEADER_TYPES — never use Bearer. */
export const AUTH_HEADER_PREFIX = 'JWT'

/** Default request timeout for the API client. */
export const API_TIMEOUT_MS = 15000
