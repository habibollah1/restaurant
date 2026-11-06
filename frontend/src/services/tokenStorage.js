const ACCESS_KEY = 'parsian.access_token'
const REFRESH_KEY = 'parsian.refresh_token'

/** Same-tab signal when JWT tokens change (storage event only covers other tabs). */
export const AUTH_CHANGE_EVENT = 'parsian:auth-change'

function emitAuthChange() {
  window.dispatchEvent(new Event(AUTH_CHANGE_EVENT))
}

/**
 * Token persistence for JWT auth.
 * Backend uses Authorization headers (CORS_ALLOW_CREDENTIALS=False),
 * so localStorage is the appropriate simple store for this project stage.
 */
export function getAccessToken() {
  return window.localStorage.getItem(ACCESS_KEY)
}

export function getRefreshToken() {
  return window.localStorage.getItem(REFRESH_KEY)
}

/**
 * Persist JWT tokens.
 * @param {{ access?: string, refresh?: string }} tokens
 * @param {{ notifyAuthChange?: boolean }} [options]
 *   notifyAuthChange defaults to true (login / explicit session write).
 *   Pass false for access-token refresh so cart identity does not reload.
 */
export function setTokens({ access, refresh }, options = {}) {
  const { notifyAuthChange = true } = options

  if (access) {
    window.localStorage.setItem(ACCESS_KEY, access)
  }
  if (refresh) {
    window.localStorage.setItem(REFRESH_KEY, refresh)
  }
  if (notifyAuthChange) {
    emitAuthChange()
  }
}

export function clearTokens() {
  window.localStorage.removeItem(ACCESS_KEY)
  window.localStorage.removeItem(REFRESH_KEY)
  emitAuthChange()
}

export function isAuthenticated() {
  return Boolean(getAccessToken() || getRefreshToken())
}
