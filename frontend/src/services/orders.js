import api from './api'

/**
 * Order endpoints backed by menu.OrderViewset.
 *
 * Create body: { cart_id } (UUID of the authenticated customer's active cart).
 * Cancel: POST /orders/{id}/cancel/ — unpaid only; paid or payment in progress → 409.
 * Direct PATCH status updates are rejected by the backend (400).
 */

/** POST /orders/ */
export function createOrder({ cart_id: cartId }, options = {}) {
  return api.post(
    '/orders/',
    { cart_id: cartId },
    {
      auth: true,
      ...options,
    },
  )
}

/** GET /orders/ */
export function listOrders(options = {}) {
  return api.get('/orders/', {
    auth: true,
    ...options,
  })
}

/**
 * Follow DRF absolute pagination links when the list response is paginated.
 * Current OrderViewSet returns a plain array (no pagination_class).
 */
export function listOrdersByUrl(url, options = {}) {
  if (!url) {
    return Promise.reject(new Error('Pagination URL is required'))
  }

  return api.get(url, {
    auth: true,
    ...options,
  })
}

/** GET /orders/{id}/ */
export function getOrder(orderId, options = {}) {
  return api.get(`/orders/${orderId}/`, {
    auth: true,
    ...options,
  })
}

/**
 * POST /orders/{id}/cancel/
 * Idempotent when already canceled; 409 when not cancelable
 * (paid, or a pending/successful payment exists).
 */
export function cancelOrder(orderId, options = {}) {
  return api.post(
    `/orders/${orderId}/cancel/`,
    null,
    {
      auth: true,
      ...options,
    },
  )
}
