import assert from 'node:assert/strict'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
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

const { default: CheckoutPage, formatApiError } = await loadJsx('/src/pages/CheckoutPage.jsx')
const { AuthSessionProvider } = await loadJsx('/src/context/AuthSessionContext.jsx')
const { CartProvider } = await loadJsx('/src/context/CartContext.jsx')
const { ApiError } = await loadJsx('/src/services/api.js')

test('checkout renders for a signed-out visitor without a subject error', () => {
  const html = renderToStaticMarkup(
    createElement(
      MemoryRouter,
      null,
      createElement(
        AuthSessionProvider,
        null,
        createElement(CartProvider, null, createElement(CheckoutPage)),
      ),
    ),
  )

  assert.equal(html.includes('Cannot access'), false)
  assert.equal(typeof html, 'string')
})

test('checkout surfaces the backend address validation error', () => {
  const error = new ApiError({
    status: 400,
    message: 'Request failed',
    details: {
      address: ['برای ثبت سفارش، آدرس تحویل باید ثبت شده باشد.'],
    },
  })

  assert.equal(
    formatApiError(error, 'ثبت سفارش ناموفق بود. لطفاً دوباره تلاش کنید.'),
    'برای ثبت سفارش، آدرس تحویل باید ثبت شده باشد.',
  )
})
