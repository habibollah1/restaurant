/**
 * Normalize Django REST Framework error payloads for forms and UI.
 * Preserves field-level validation arrays such as { email: ["..."] }.
 */
export function extractErrorDetails(payload) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return null
  }

  const details = {}
  for (const [key, value] of Object.entries(payload)) {
    if (key === 'detail' || key === 'code') continue
    details[key] = value
  }

  return Object.keys(details).length > 0 ? details : null
}

export function extractErrorMessage(payload, fallback) {
  if (payload == null) return fallback
  if (typeof payload === 'string') return payload
  if (Array.isArray(payload)) {
    return payload.map(String).join(' ')
  }
  if (typeof payload === 'object') {
    if (typeof payload.detail === 'string') return payload.detail
    if (Array.isArray(payload.detail)) return payload.detail.map(String).join(' ')
    if (Array.isArray(payload.non_field_errors)) {
      return payload.non_field_errors.map(String).join(' ')
    }
  }
  return fallback
}

export function statusToCode(status) {
  if (status === 0) return 'NETWORK_ERROR'
  if (status === 400) return 'VALIDATION_ERROR'
  if (status === 401) return 'UNAUTHORIZED'
  if (status === 403) return 'FORBIDDEN'
  if (status === 404) return 'NOT_FOUND'
  if (status === 409) return 'CONFLICT'
  if (status === 429) return 'TOO_MANY_REQUESTS'
  if (status >= 500) return 'SERVER_ERROR'
  return 'HTTP_ERROR'
}

export class ApiError extends Error {
  /**
   * @param {object} options
   * @param {string} options.message
   * @param {number} [options.status]
   * @param {string} [options.code]
   * @param {unknown} [options.data] Raw response body
   * @param {Record<string, unknown>|null} [options.details] DRF field errors
   */
  constructor({ message, status = 0, code = 'HTTP_ERROR', data = null, details = null }) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.data = data
    this.details = details
  }

  get isAuthError() {
    return this.code === 'UNAUTHORIZED'
  }

  get isNetworkError() {
    return this.code === 'NETWORK_ERROR'
  }

  get isValidationError() {
    return this.code === 'VALIDATION_ERROR'
  }
}
