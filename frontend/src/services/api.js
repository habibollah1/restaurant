import { API_BASE_URL, API_TIMEOUT_MS, AUTH_HEADER_PREFIX } from './config'
import {
  ApiError,
  extractErrorDetails,
  extractErrorMessage,
  statusToCode,
} from './errors'
import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  getSessionEpoch,
  setTokens,
} from './tokenStorage'

export { API_BASE_URL } from './config'
export { ApiError } from './errors'
export {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  isAuthenticated,
  setTokens,
} from './tokenStorage'

/** Shared in-flight refresh so parallel 401s trigger one refresh only. */
let refreshInFlight = null

function buildUrl(path, query) {
  const normalized = path.startsWith('http')
    ? path
    : `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`

  if (!query || typeof query !== 'object') {
    return normalized
  }

  const isAbsolute = /^https?:\/\//i.test(normalized)
  // Relative paths (empty API_BASE_URL + Vite proxy) cannot be passed to URL() alone.
  const url = isAbsolute
    ? new URL(normalized)
    : new URL(normalized, 'http://local.invalid')
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null) continue
    url.searchParams.set(key, String(value))
  }
  if (isAbsolute) {
    return url.toString()
  }
  return `${url.pathname}${url.search}`
}

async function parseBody(response) {
  if (response.status === 204 || response.status === 205) {
    return null
  }

  const text = await response.text()
  if (!text) return null

  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      return JSON.parse(text)
    } catch {
      return text
    }
  }

  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}

function toApiError(response, data) {
  const status = response?.status ?? 0
  const code = statusToCode(status)
  const fallback =
    code === 'NETWORK_ERROR'
      ? 'خطا در برقراری ارتباط با سرور'
      : `خطای درخواست (${status || 'شبکه'})`

  return new ApiError({
    message: extractErrorMessage(data, fallback),
    status,
    code,
    data,
    details: extractErrorDetails(data),
  })
}

async function refreshAccessToken() {
  if (refreshInFlight) {
    return refreshInFlight
  }

  refreshInFlight = (async () => {
    const refresh = getRefreshToken()
    const epoch = getSessionEpoch()
    if (!refresh) {
      clearTokens()
      throw new ApiError({
        message: 'نشست کاربری منقضی شده است',
        status: 401,
        code: 'UNAUTHORIZED',
      })
    }

    const response = await rawFetch('/auth/jwt/refresh/', {
      method: 'POST',
      body: { refresh },
      auth: false,
      skipAuthRefresh: true,
    })

    // Logout may clear storage while this refresh is still in flight.
    if (epoch !== getSessionEpoch() || !getRefreshToken()) {
      throw new ApiError({
        message: 'نشست کاربری منقضی شده است',
        status: 401,
        code: 'UNAUTHORIZED',
      })
    }

    const access = response?.access
    const nextRefresh = response?.refresh

    if (!access) {
      clearTokens()
      throw new ApiError({
        message: 'تمدید نشست ناموفق بود',
        status: 401,
        code: 'UNAUTHORIZED',
        data: response,
      })
    }

    // Backend ROTATE_REFRESH_TOKENS + BLACKLIST_AFTER_ROTATION:
    // store the new refresh when provided.
    // Do not emit AUTH_CHANGE — refresh keeps the same cart identity.
    setTokens(
      {
        access,
        refresh: nextRefresh || refresh,
      },
      { notifyAuthChange: false },
    )

    return access
  })()

  try {
    return await refreshInFlight
  } finally {
    refreshInFlight = null
  }
}

/**
 * Low-level fetch used by the public client and by refresh (no recursion).
 */
async function rawFetch(path, options = {}) {
  const {
    method = 'GET',
    body,
    query,
    headers = {},
    auth = true,
    skipAuthRefresh = false,
    includeStatus = false,
    timeoutMs = API_TIMEOUT_MS,
    signal,
  } = options

  const controller = new AbortController()
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs)

  if (signal) {
    if (signal.aborted) {
      controller.abort()
    } else {
      signal.addEventListener('abort', () => controller.abort(), { once: true })
    }
  }

  const finalHeaders = {
    Accept: 'application/json',
    ...headers,
  }

  let requestBody
  if (body !== undefined && body !== null) {
    if (body instanceof FormData) {
      requestBody = body
    } else {
      finalHeaders['Content-Type'] = finalHeaders['Content-Type'] || 'application/json'
      requestBody = typeof body === 'string' ? body : JSON.stringify(body)
    }
  }

  if (auth) {
    const access = getAccessToken()
    if (access) {
      finalHeaders.Authorization = `${AUTH_HEADER_PREFIX} ${access}`
    }
  }

  let response
  try {
    response = await fetch(buildUrl(path, query), {
      method,
      headers: finalHeaders,
      body: requestBody,
      signal: controller.signal,
    })
  } catch (error) {
    window.clearTimeout(timeoutId)
    const aborted = error?.name === 'AbortError'
    throw new ApiError({
      message: aborted ? 'زمان درخواست به پایان رسید' : 'خطا در برقراری ارتباط با سرور',
      status: 0,
      code: 'NETWORK_ERROR',
      data: { cause: error?.message || String(error) },
    })
  } finally {
    window.clearTimeout(timeoutId)
  }

  const data = await parseBody(response)

  if (!response.ok) {
    const apiError = toApiError(response, data)

    if (
      response.status === 401 &&
      auth &&
      !skipAuthRefresh
    ) {
      try {
        await refreshAccessToken()
      } catch (refreshError) {
        clearTokens()
        throw refreshError instanceof ApiError
          ? refreshError
          : new ApiError({
              message: 'نشست کاربری منقضی شده است',
              status: 401,
              code: 'UNAUTHORIZED',
            })
      }

      return rawFetch(path, {
        ...options,
        skipAuthRefresh: true,
      })
    }

    throw apiError
  }

  if (includeStatus) {
    return { status: response.status, data }
  }

  return data
}

export async function apiRequest(path, options = {}) {
  return rawFetch(path, options)
}

export function get(path, options = {}) {
  return apiRequest(path, { ...options, method: 'GET' })
}

export function post(path, body, options = {}) {
  return apiRequest(path, { ...options, method: 'POST', body })
}

export function put(path, body, options = {}) {
  return apiRequest(path, { ...options, method: 'PUT', body })
}

export function patch(path, body, options = {}) {
  return apiRequest(path, { ...options, method: 'PATCH', body })
}

export function del(path, options = {}) {
  return apiRequest(path, { ...options, method: 'DELETE' })
}

const api = {
  request: apiRequest,
  get,
  post,
  put,
  patch,
  delete: del,
}

export default api
