import api, {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  isAuthenticated,
  setTokens,
} from './api'
import { getSessionEpoch } from './tokenStorage'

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

/**
 * POST /auth/users/ — create account (+ Customer via address).
 * Does not store tokens or emit auth-change; caller must send user to Login.
 */
export function register({
  username,
  email,
  password,
  address,
  first_name,
  last_name,
}) {
  const body = {
    username,
    email,
    password,
    address,
  }
  if (first_name != null && String(first_name).trim() !== '') {
    body.first_name = String(first_name).trim()
  }
  if (last_name != null && String(last_name).trim() !== '') {
    body.last_name = String(last_name).trim()
  }

  return api.post('/auth/users/', body, {
    auth: false,
    skipAuthRefresh: true,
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

/** POST /auth/users/reset_password/ — always opaque; does not reveal account existence. */
export function requestPasswordReset({ email }) {
  return api.post(
    '/auth/users/reset_password/',
    { email },
    { auth: false, skipAuthRefresh: true },
  )
}

/** POST /auth/users/reset_password_confirm/ — uid/token from the email link. */
export function confirmPasswordReset({ uid, token, newPassword }) {
  return api.post(
    '/auth/users/reset_password_confirm/',
    {
      uid,
      token,
      new_password: newPassword,
    },
    { auth: false, skipAuthRefresh: true },
  )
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
      // Logout may clear storage while this refresh is still in flight.
      if (!getRefreshToken()) {
        return Promise.reject(new Error('Session ended'))
      }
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
