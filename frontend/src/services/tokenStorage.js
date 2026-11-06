const ACCESS_KEY = 'parsian.access_token'
const REFRESH_KEY = 'parsian.refresh_token'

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

export function setTokens({ access, refresh }) {
  if (access) {
    window.localStorage.setItem(ACCESS_KEY, access)
  }
  if (refresh) {
    window.localStorage.setItem(REFRESH_KEY, refresh)
  }
}

export function clearTokens() {
  window.localStorage.removeItem(ACCESS_KEY)
  window.localStorage.removeItem(REFRESH_KEY)
}

export function isAuthenticated() {
  return Boolean(getAccessToken() || getRefreshToken())
}
