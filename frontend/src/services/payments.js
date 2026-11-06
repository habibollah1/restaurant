import api from './api'

/**
 * Payment endpoints under /payments/.
 *
 * - start: POST /payments/start/ with { order_id }
 * - status: GET /payments/status/?order_id=
 *
 * Gateway callback (GET /payments/callback/) is handled by the backend via
 * browser redirect — not called from this service layer.
 */

/**
 * POST /payments/start/
 * Success payload includes payment_id, order_id, amount, status, payment_url.
 */
export function startPayment({ order_id: orderId }, options = {}) {
  return api.post(
    '/payments/start/',
    { order_id: orderId },
    {
      auth: true,
      ...options,
    },
  )
}

/**
 * GET /payments/status/?order_id=
 * Trusted snapshot: order_status, payment_status, payment_id, amount.
 */
export function getPaymentStatus({ order_id: orderId }, options = {}) {
  return api.get('/payments/status/', {
    auth: true,
    query: { order_id: orderId },
    ...options,
  })
}
