import { formatToman } from './formatMoney'

export const ORDER_STATUS_UNPAID = 'u'
export const ORDER_STATUS_PAID = 'p'
export const ORDER_STATUS_CANCELED = 'C'

const STATUS_META = {
  [ORDER_STATUS_UNPAID]: {
    label: 'پرداخت‌نشده',
    className: 'bg-warning-surface text-warning',
  },
  [ORDER_STATUS_PAID]: {
    label: 'پرداخت‌شده',
    className: 'bg-success-surface text-success',
  },
  [ORDER_STATUS_CANCELED]: {
    label: 'لغوشده',
    className: 'bg-error-surface text-error',
  },
}

export function getOrderStatusMeta(status) {
  return (
    STATUS_META[status] ?? {
      label: status ? String(status) : 'نامشخص',
      className: 'bg-secondary text-text',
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
