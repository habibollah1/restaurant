import api from './api'

/**
 * Customer profile endpoints (menu.CustomerViewSet).
 * Distinct from Djoser `/auth/users/me/`.
 */

/** GET /customers/me/ — address + coordinates for the authenticated user. */
export function getMyCustomer(options = {}) {
  return api.get('/customers/me/', {
    auth: true,
    ...options,
  })
}

/** PUT /customers/me/ — update address/coordinates (`user` is read-only). */
export function updateMyCustomer(payload, options = {}) {
  return api.put('/customers/me/', payload, {
    auth: true,
    ...options,
  })
}
