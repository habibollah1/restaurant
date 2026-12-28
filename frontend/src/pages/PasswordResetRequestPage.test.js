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

const { resolveRequestError } = await loadJsx(
  '/src/pages/PasswordResetRequestPage.jsx',
)
const { ApiError } = await loadJsx('/src/services/api.js')

test('password reset maps HTTP 503 to the Persian email-unavailable message', () => {
  const error = new ApiError({
    status: 503,
    code: 'SERVER_ERROR',
    message: 'Account recovery is temporarily unavailable.',
  })

  assert.equal(
    resolveRequestError(error),
    'بازیابی رمز عبور فعلاً به دلیل غیرفعال بودن سرویس ایمیل در دسترس نیست.',
  )
})

test('password reset does not show the English backend 503 detail', () => {
  const error = new ApiError({
    status: 503,
    code: 'SERVER_ERROR',
    message: 'Account recovery is temporarily unavailable.',
  })

  assert.equal(
    resolveRequestError(error).includes(
      'Account recovery is temporarily unavailable.',
    ),
    false,
  )
})

test('password reset keeps the current network error message', () => {
  const error = new ApiError({
    status: 0,
    code: 'NETWORK_ERROR',
    message: 'خطا در برقراری ارتباط با سرور',
  })

  assert.equal(
    resolveRequestError(error),
    'خطا در برقراری ارتباط با سرور. اتصال اینترنت را بررسی کنید.',
  )
})

test('password reset keeps the current 429 message', () => {
  const error = new ApiError({
    status: 429,
    code: 'TOO_MANY_REQUESTS',
    message: 'Request was throttled.',
  })

  assert.equal(
    resolveRequestError(error),
    'تعداد درخواست‌ها بیش از حد مجاز است. کمی بعد دوباره تلاش کنید.',
  )
})

test('password reset keeps the current generic error message', () => {
  const error = new ApiError({
    status: 400,
    code: 'VALIDATION_ERROR',
    message: 'Enter a valid email address.',
  })

  assert.equal(
    resolveRequestError(error),
    'ارسال لینک بازیابی ناموفق بود. لطفاً دوباره تلاش کنید.',
  )
})
