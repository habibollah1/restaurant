/**
 * Only same-origin relative paths (e.g. /checkout?x=1).
 * Rejects protocol-relative //host, absolute URLs, and backslashes.
 */
export function resolveReturnPath(from) {
  if (typeof from !== 'string' || from.length === 0) return '/'
  if (!from.startsWith('/') || from.startsWith('//')) return '/'
  if (from.includes('://') || from.includes('\\')) return '/'
  const pathOnly = from.split('?')[0]
  if (pathOnly === '/login' || pathOnly === '/register') return '/'
  return from
}

/**
 * Build location.state for Login ↔ Register hops.
 * Preserves a sanitized `from` when present; merges optional extras
 * (e.g. signupSuccess) without inventing a destination.
 */
export function carryAuthState(locationState, extra = {}) {
  const state = { ...extra }
  if (typeof locationState?.from === 'string' && locationState.from.length > 0) {
    state.from = resolveReturnPath(locationState.from)
  }
  return state
}
