import assert from 'node:assert/strict'
import test from 'node:test'

import { loadJsx } from '../test/loadJsx.js'

const store = new Map()
const storage = {
  getItem: (key) => (store.has(key) ? store.get(key) : null),
  setItem: (key, value) => store.set(key, String(value)),
  removeItem: (key) => store.delete(key),
}

globalThis.localStorage = storage
globalThis.sessionStorage = storage
globalThis.window = {
  localStorage: storage,
  sessionStorage: storage,
  addEventListener() {},
  removeEventListener() {},
  dispatchEvent() {
    return true
  },
  setTimeout,
  clearTimeout,
}

const { resolvePaymentStartError } = await loadJsx(
  '/src/pages/OrderDetailPage.jsx',
)
const { ApiError } = await loadJsx('/src/services/api.js')

test('payment start maps HTTP 503 to the Persian unavailable message', () => {
  const error = new ApiError({
    status: 503,
    code: 'SERVER_ERROR',
    message: 'Online payment is temporarily unavailable.',
  })

  const resolved = resolvePaymentStartError(error)

  assert.equal(
    resolved.text,
    'پرداخت آنلاین فعلاً در دسترس نیست. سفارش تا پرداخت موفق، پرداخت‌نشده باقی می‌ماند.',
  )
})

test('payment start does not show the English backend 503 detail', () => {
  const error = new ApiError({
    status: 503,
    code: 'SERVER_ERROR',
    message: 'Online payment is temporarily unavailable.',
  })

  const resolved = resolvePaymentStartError(error)

  assert.equal(
    resolved.text.includes('Online payment is temporarily unavailable.'),
    false,
  )
})

test('payment start marks HTTP 503 as unavailable', () => {
  const error = new ApiError({
    status: 503,
    code: 'SERVER_ERROR',
    message: 'Online payment is temporarily unavailable.',
  })

  assert.equal(resolvePaymentStartError(error).kind, 'unavailable')
})

test('payment start keeps the previous network error behavior', () => {
  const error = new ApiError({
    status: 0,
    code: 'NETWORK_ERROR',
    message: 'خطا در برقراری ارتباط با سرور',
  })

  assert.deepEqual(resolvePaymentStartError(error), {
    kind: 'generic',
    text: 'خطا در برقراری ارتباط با سرور',
  })
})

test('payment start keeps the previous already-paid 400 behavior', () => {
  const error = new ApiError({
    status: 400,
    code: 'VALIDATION_ERROR',
    message: 'This order has already been paid.',
  })

  assert.deepEqual(resolvePaymentStartError(error), {
    kind: 'already_paid',
    text: 'This order has already been paid.',
  })
})

test('payment start keeps the previous not-payable 400 behavior', () => {
  const error = new ApiError({
    status: 400,
    code: 'VALIDATION_ERROR',
    message: 'Canceled orders cannot be paid.',
  })

  assert.deepEqual(resolvePaymentStartError(error), {
    kind: 'not_payable',
    text: 'Canceled orders cannot be paid.',
  })
})

test('payment start keeps the previous generic error behavior', () => {
  const error = new ApiError({
    status: 500,
    code: 'SERVER_ERROR',
    message: 'Internal server error.',
  })

  assert.deepEqual(resolvePaymentStartError(error), {
    kind: 'generic',
    text: 'Internal server error.',
  })
})
