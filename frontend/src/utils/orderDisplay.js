import { formatToman } from './formatMoney'

export const ORDER_STATUS_UNPAID = 'u'
export const ORDER_STATUS_PAID = 'p'
export const ORDER_STATUS_CANCELED = 'C'

const STATUS_META = {
  [ORDER_STATUS_UNPAID]: {
    label: 'پرداخت‌نشده',
    className: 'bg-accent/20 text-ink',
  },
  [ORDER_STATUS_PAID]: {
    label: 'پرداخت‌شده',
    className: 'bg-forest/15 text-forest',
  },
  [ORDER_STATUS_CANCELED]: {
    label: 'لغوشده',
    className: 'bg-muted/20 text-muted',
  },
}

export function getOrderStatusMeta(status) {
  return (
    STATUS_META[status] ?? {
      label: status ? String(status) : 'نامشخص',
      className: 'bg-sage/60 text-muted',
    }
  )
}

export function formatOrderDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleString('fa-IR', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function sumOrderItemQuantities(order) {
  const items = order?.items
  if (!Array.isArray(items) || items.length === 0) return 0
  return items.reduce((total, item) => total + (Number(item.quantity) || 0), 0)
}

export function formatOrderMoney(value) {
  return formatToman(value)
}

/**
 * True when payload looks like OrderSerializer and matches the URL id.
 */
export function isCompatibleOrderSeed(order, orderId) {
  if (!order || typeof order !== 'object') return false
  if (String(order.id) !== String(orderId)) return false
  if (!Array.isArray(order.items)) return false
  if (typeof order.status !== 'string') return false
  if (order.total_price == null) return false
  return true
}

/**
 * Normalize list payload: plain array (current backend) or DRF page object.
 */
export function normalizeOrdersListPayload(payload) {
  if (Array.isArray(payload)) {
    return {
      results: payload,
      count: payload.length,
      next: null,
      previous: null,
      paginated: false,
    }
  }

  if (payload && Array.isArray(payload.results)) {
    const next = payload.next ?? null
    const previous = payload.previous ?? null
    return {
      results: payload.results,
      count: typeof payload.count === 'number' ? payload.count : payload.results.length,
      next,
      previous,
      paginated: Boolean(next || previous),
    }
  }

  return {
    results: [],
    count: 0,
    next: null,
    previous: null,
    paginated: false,
  }
}
