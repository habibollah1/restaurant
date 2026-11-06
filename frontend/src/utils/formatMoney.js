/**
 * Format API decimal money (toman) for Persian UI display.
 * Backend stores values as Decimal strings, e.g. "385000.00".
 */
export function formatToman(value) {
  const amount = Number(value)
  if (!Number.isFinite(amount)) return '—'

  const rounded = Math.round(amount)
  return rounded.toLocaleString('fa-IR')
}

/**
 * Discount percent derived from list price vs final_price.
 * FoodListSerializer does not expose discount_percent.
 */
export function discountPercentFromPrices(price, finalPrice) {
  const original = Number(price)
  const final = Number(finalPrice)
  if (!Number.isFinite(original) || !Number.isFinite(final)) return null
  if (original <= 0 || final >= original) return null
  return Math.round((1 - final / original) * 100)
}
