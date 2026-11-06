import api, {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  isAuthenticated,
  setTokens,
} from './api'

/**
 * Thin auth endpoints for SimpleJWT + Djoser routes under /auth/.
 */

/** GET /auth/users/me/ — auth account fields (not customer address). */
export function getCurrentUser(options = {}) {
  return api.get('/auth/users/me/', {
    auth: true,
    ...options,
  })
}

export function login({ username, password }) {
  return api
    .post(
      '/auth/jwt/create/',
      { username, password },
      { auth: false, skipAuthRefresh: true },
    )
    .then((tokens) => {
      setTokens({
        access: tokens.access,
        refresh: tokens.refresh,
      })
      return tokens
    })
}

export function refreshSession() {
  const refresh = getRefreshToken()
  if (!refresh) {
    clearTokens()
    return Promise.reject(new Error('No refresh token'))
  }

  return api
    .post(
      '/auth/jwt/refresh/',
      { refresh },
      { auth: false, skipAuthRefresh: true },
    )
    .then((tokens) => {
      setTokens(
        {
          access: tokens.access,
          refresh: tokens.refresh || refresh,
        },
        { notifyAuthChange: false },
      )
      return tokens
    })
}

export function verifyAccessToken(token = getAccessToken()) {
  if (!token) {
    return Promise.resolve(false)
  }

  return api
    .post(
      '/auth/jwt/verify/',
      { token },
      { auth: false, skipAuthRefresh: true },
    )
    .then(() => true)
    .catch(() => false)
}

export async function logout() {
  const refresh = getRefreshToken()
  try {
    if (refresh) {
      await api.post(
        '/auth/jwt/logout/',
        { refresh },
        { auth: false, skipAuthRefresh: true },
      )
    }
  } catch {
    // Always clear local session even if blacklist call fails.
  } finally {
    clearTokens()
  }
}

export {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  isAuthenticated,
  setTokens,
}
