import api, { isAuthenticated } from './api'

const GUEST_CART_ID_KEY = 'parsian.guest_cart_id'
const GUEST_CART_TOKEN_KEY = 'parsian.guest_cart_token'

/**
 * Guest cart token helpers — single place for X-Cart-Token persistence.
 * Authenticated shoppers should use getCurrentCart() instead of guest flow.
 */

export function getGuestCartToken() {
  return window.localStorage.getItem(GUEST_CART_TOKEN_KEY)
}

export function getGuestCartId() {
  return window.localStorage.getItem(GUEST_CART_ID_KEY)
}

export function getStoredGuestCart() {
  const id = getGuestCartId()
  const token = getGuestCartToken()
  if (!id || !token) return null
  return { id, token }
}

export function setGuestCartSession({ id, guest_token: guestToken }) {
  if (id) {
    window.localStorage.setItem(GUEST_CART_ID_KEY, String(id))
  }
  if (guestToken) {
    window.localStorage.setItem(GUEST_CART_TOKEN_KEY, guestToken)
  }
}

export function clearGuestCartSession() {
  window.localStorage.removeItem(GUEST_CART_ID_KEY)
  window.localStorage.removeItem(GUEST_CART_TOKEN_KEY)
}

function guestCartHeaders(token = getGuestCartToken()) {
  if (!token) return {}
  return { 'X-Cart-Token': token }
}

function isLoggedIn() {
  return isAuthenticated()
}

/**
 * Options for cart/item calls:
 * - authenticated: JWT only
 * - guest: X-Cart-Token only (auth disabled so anonymous cart stays guest)
 */
function cartRequestOptions({
  guest = !isLoggedIn(),
  token,
  headers,
  ...options
} = {}) {
  if (guest) {
    return {
      ...options,
      auth: false,
      headers: {
        ...guestCartHeaders(token),
        ...(headers || {}),
      },
    }
  }

  return {
    ...options,
    auth: true,
    headers,
  }
}

/**
 * POST /carts/ — AllowAny. Response includes guest_token for anonymous carts.
 * Persist id + guest_token for later guest operations.
 */
export async function createGuestCart(options = {}) {
  const cart = await api.post('/carts/', {}, {
    auth: false,
    skipAuthRefresh: true,
    ...options,
  })

  if (cart?.id && cart?.guest_token) {
    setGuestCartSession({ id: cart.id, guest_token: cart.guest_token })
  }

  return cart
}

/** Shared in-flight create so parallel ensureGuestCart calls do not spawn duplicate guest carts. */
let ensureGuestCartInFlight = null

/**
 * Ensure a guest cart session exists locally; creates one when missing.
 * Concurrent callers without a stored session share one create request.
 */
export async function ensureGuestCart(options = {}) {
  const stored = getStoredGuestCart()
  if (stored) {
    return getCart(stored.id, { guest: true, token: stored.token, ...options })
  }

  if (ensureGuestCartInFlight) {
    return ensureGuestCartInFlight
  }

  // Create without caller's AbortSignal so a cancelled cart *load* cannot
  // reject a shared in-flight create used by concurrent mutations.
  const { signal: _signal, ...createOptions } = options
  ensureGuestCartInFlight = createGuestCart(createOptions).finally(() => {
    ensureGuestCartInFlight = null
  })

  return ensureGuestCartInFlight
}

/** GET /carts/current/ — JWT; creates active customer cart if needed. */
export function getCurrentCart(options = {}) {
  return api.get('/carts/current/', {
    auth: true,
    ...options,
  })
}

/** GET /carts/{id}/ */
export function getCart(cartId, options = {}) {
  return api.get(`/carts/${cartId}/`, cartRequestOptions(options))
}

/**
 * POST /carts/{id}/items/
 * Body: { food, quantity } per AddCartItemSerializer
 */
export function addCartItem(cartId, { food, quantity }, options = {}) {
  return api.post(
    `/carts/${cartId}/items/`,
    { food, quantity },
    cartRequestOptions(options),
  )
}

/**
 * PATCH /carts/{cartId}/items/{itemId}/
 * Body: { quantity } per UpdateCartItemSerializer
 */
export function updateCartItem(cartId, itemId, { quantity }, options = {}) {
  return api.patch(
    `/carts/${cartId}/items/${itemId}/`,
    { quantity },
    cartRequestOptions(options),
  )
}

/** DELETE /carts/{cartId}/items/{itemId}/ */
export function removeCartItem(cartId, itemId, options = {}) {
  return api.delete(
    `/carts/${cartId}/items/${itemId}/`,
    cartRequestOptions(options),
  )
}

/**
 * POST /carts/{id}/apply_coupon/
 * Body: { code } — JWT customer carts only (backend rejects guests).
 */
export function applyCoupon(cartId, { code }, options = {}) {
  return api.post(
    `/carts/${cartId}/apply_coupon/`,
    { code },
    {
      auth: true,
      ...options,
    },
  )
}

/**
 * POST /carts/merge/ — JWT plus the guest cart token.
 * The cart id is only a consistency check; ownership is the token.
 */
export function mergeGuestCart({ id, token }, options = {}) {
  return api.post(
    '/carts/merge/',
    id ? { cart_id: id } : {},
    {
      auth: true,
      headers: {
        'X-Cart-Token': token,
      },
      ...options,
    },
  )
}

let guestMergeInFlight = null
let pendingMergeNotices = []

export function takeMergeNotices() {
  const notices = pendingMergeNotices
  pendingMergeNotices = []
  return notices
}

/**
 * Merge the stored guest cart once. Concurrent callers share the same request.
 * The guest session is cleared only after the backend accepts the merge.
 */
export async function mergeStoredGuestCart() {
  const stored = getStoredGuestCart()
  if (!stored) return null

  if (guestMergeInFlight) return guestMergeInFlight

  guestMergeInFlight = mergeGuestCart(stored)
    .then((result) => {
      clearGuestCartSession()
      pendingMergeNotices = Array.isArray(result?.notices) ? result.notices : []
      return result
    })
    .finally(() => {
      guestMergeInFlight = null
    })

  return guestMergeInFlight
}
