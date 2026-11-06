/**
 * Single source of truth for API base URL.
 * Override in Vite with VITE_API_BASE_URL (see .env.example).
 */
export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
).replace(/\/$/, '')

/** Matches backend SIMPLE_JWT.AUTH_HEADER_TYPES — never use Bearer. */
export const AUTH_HEADER_PREFIX = 'JWT'

/** Default request timeout for the API client. */
export const API_TIMEOUT_MS = 15000
