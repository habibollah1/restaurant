const ACCESS_KEY = 'parsian.access_token'
const REFRESH_KEY = 'parsian.refresh_token'

/** Bumped on logout so an in-flight refresh cannot restore the session. */
let sessionEpoch = 0

export function getSessionEpoch() {
  return sessionEpoch
}

/** Same-tab signal when JWT tokens change (storage event only covers other tabs). */
export const AUTH_CHANGE_EVENT = 'parsian:auth-change'

function emitAuthChange() {
  window.dispatchEvent(new Event(AUTH_CHANGE_EVENT))
}

export function isAuthStorageKey(key) {
  return key === ACCESS_KEY || key === REFRESH_KEY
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

function decodeJwtPayload(token) {
  const parts = String(token).split('.')
  if (parts.length < 2) return null

  try {
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4)
    return JSON.parse(window.atob(padded))
  } catch {
    return null
  }
}

/**
 * Stable account identity for UI (login / logout / user switch).
 * Silent access-token refresh keeps the same subject, so carts do not reload.
 * Presence of a refresh token alone is not an identity.
 */
export function getAuthSubject(access = getAccessToken()) {
  if (!access) return null

  const payload = decodeJwtPayload(access)
  const subject = payload?.user_id ?? payload?.userId ?? payload?.sub
  if (subject == null || String(subject).trim() === '') {
    return 'authenticated'
  }
  return String(subject)
}

export function getAuthSnapshot() {
  const access = getAccessToken()
  return {
    isAuthenticated: Boolean(access),
    subject: getAuthSubject(access),
  }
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
  sessionEpoch += 1
  window.localStorage.removeItem(ACCESS_KEY)
  window.localStorage.removeItem(REFRESH_KEY)
  emitAuthChange()
}

/** UI / guards: access token present. Refresh-only is not treated as signed in. */
export function isAuthenticated() {
  return Boolean(getAccessToken())
}
